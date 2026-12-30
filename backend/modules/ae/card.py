import hashlib
import re
from datetime import date, datetime
from pathlib import Path
from typing import Literal

from psycopg import sql
from pydantic import BaseModel

from backend.core.db import demo_table, own_table, pg_connect
from backend.core.lang import DEFAULT, cap as _cap, norm as norm_lang
from backend.core.llm import JsonObject, LLMError, chat_json, model_name

PROMPTS: dict[str, str] = {
    "zh-TW": "card.v8",
    "en": "card.en.v2",
}

def prompt_version(lang: str) -> str:
    return PROMPTS[norm_lang(lang)]

STATUSES = ["Open", "Handling on AE", "Handling on PM", "Handling on QA", "Handling on SW RD",
            "Handling by Customer", "Handling by Vender", "Pending on AE", "Pending on PM",
            "Pending on QA", "Pending on SW RD", "Pending on waiting Customer reply"]
SIDES = ["us", "agent", "end_customer", "factory"]
KINDS = ["pick", "steps", "parallel"]

MONTHS_EN = {m: str(i + 1) for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june",
     "july", "august", "september", "october", "november", "december"])}

PART = re.compile(r"\b[A-Za-z][A-Za-z-]*\d[A-Za-z0-9/-]*\b")
QTY = re.compile(r"(\d+(?:\.\d+)?)\s*(?:K?[ΩΩ]|ohm|pcs|台|天|次|小時|hr|V\b|MHz|KB|MB|GB)")
TICKET = re.compile(r"\b(?:TCK|RMA|CFQR)-[A-Z0-9]+-?\d*\b", re.I)
CHUNK_ID = re.compile(r"^M\d{1,3}$")
VERSION = re.compile(r"^v\d", re.I)

class Chunk(BaseModel):
    cid: str
    text: str
    ticket_id: str

class CardResult(BaseModel):
    status: Literal["ok", "empty", "skipped", "error"]
    reason: str = ""
    reason_args: dict[str, str] = {}
    card: dict[str, object]
    stages: list[tuple[str, date]]
    dropped: list[str]
    fixed: list[str]
    cached: bool
    model: str
    prompt_version: str
    seconds: float
    generated_at: datetime

QUOTE_CHARS = str.maketrans({c: "" for c in "\u201c\u201d\u2018\u2019\u00ab\u00bb\uff02\uff07\"'"}
                            | {c: "-" for c in "\u2010\u2011\u2012\u2013\u2014\uff0d"})

def norm(s: str) -> str:
    return re.sub(r"[\s\u3000]+", " ", s.translate(QUOTE_CHARS)).lower()

def months(text: str) -> set[tuple[str, str]]:
    out: set[tuple[str, str]] = set()
    for y, m in re.findall(r"(20\d{2})\s*[-/年]\s*(\d{1,2})", text):
        out.add((y, m.lstrip("0")))
    for name, y in re.findall(r"([A-Z][a-z]{2,8})\s+\d{1,2},\s*(20\d{2})", text):
        if name.lower() in MONTHS_EN:
            out.add((y, MONTHS_EN[name.lower()]))
    return out

def grounded(text: str, cited: str, whole: str) -> list[str]:
    c, w = norm(cited), norm(whole)
    bad: list[str] = []
    for y, m in sorted(months(text) - months(cited)):
        bad.append(f"日期 {y}-{m}")
    for tok in PART.findall(text):
        for piece in re.split(r"/", tok):
            if CHUNK_ID.match(piece) or VERSION.match(piece) or len(piece) < 3:
                continue
            if norm(piece) not in w:
                bad.append(f"料號 {piece}")
    for tid in TICKET.findall(text):
        if norm(tid) not in w:
            bad.append(f"單號 {tid}")
    for num in QTY.findall(text):
        if num not in c and num.rstrip("0").rstrip(".") not in c:
            bad.append(f"數量 {num}")
    return sorted(set(bad))

def quoted(quotes: list[str], cited: str) -> list[str]:
    c = norm(cited)
    bad: list[str] = []
    if not quotes:
        return ["(沒抄)"]
    for q in quotes:
        parts = [x.strip() for x in re.split(r"\.{3,}|\u2026", q) if len(x.strip()) >= 8]
        if not parts:
            parts = [q]
        at = 0
        for part in parts:
            i = c.find(norm(part), at)
            if i < 0:
                bad.append(q)
                break
            at = i + len(norm(part))
    return bad

def chunks_for_ticket(ticket_id: str) -> tuple[list[Chunk], list[tuple[str, date]], list[dict[str, object]]]:
    with pg_connect() as conn, conn.cursor() as cur:
        st = demo_table("service_ticket")
        pg = demo_table("ticket_progress")
        cur.execute(sql.SQL("SELECT id, model, account, service_category, ticket_status "
                            "FROM {} WHERE id = %s").format(st), (ticket_id,))
        row = cur.fetchone()
        if not row:
            return [], [], []
        cur.execute(sql.SQL("SELECT happened_on, actor, status_after, body FROM {} "
                            "WHERE ticket_id = %s ORDER BY happened_on, id").format(pg), (ticket_id,))
        prog = cur.fetchall()
    parts = [f"Ticket: {row[0]} / Model: {row[1]} / Customer: {row[2]} / "
             f"Category: {row[3]} / Status: {row[4]}"]
    parts += [f"Progress {d} [{a}] (status after: {s}) {b}" for d, a, s, b in prog]
    cs = [Chunk(cid=f"M{i + 1:02d}", text=p, ticket_id=ticket_id) for i, p in enumerate(parts)]

    stages: list[tuple[str, date]] = []
    for day, _a, status, _b in prog:
        if stages and stages[-1][0] == status:
            stages[-1] = (status, day)
        else:
            stages.append((status, day))
    rows = [{"happened_on": d, "actor": a, "status_after": s, "body": b} for d, a, s, b in prog]
    return cs, stages, rows

def _src(enum: list[str]) -> JsonObject:
    return {"type": "array", "maxItems": 3, "items": {"type": "string", "enum": enum}}

def _para(enum: list[str], lang: str, quote: bool = False) -> JsonObject:
    props: JsonObject = {
        "text": {"type": "string", "minLength": 10, "maxLength": _cap(400, lang)},
        "sources": _src(enum),
        "evidence_text": {"type": "string", "maxLength": _cap(200, lang)},
        "evidence_sources": _src(enum),
    }
    req = ["text", "sources", "evidence_text", "evidence_sources"]
    if quote:
        props["quotes"] = {"type": "array", "minItems": 1, "maxItems": 3,
                           "items": {"type": "string", "minLength": 15, "maxLength": 250}}
        req.append("quotes")
    return {"type": "object", "additionalProperties": False, "required": req, "properties": props}

def card_schema(enum: list[str], lang: str = DEFAULT) -> JsonObject:
    quotes: JsonObject = {"type": "array", "minItems": 1, "maxItems": 2,
                          "items": {"type": "string", "minLength": 15, "maxLength": 250}}
    node: JsonObject = {
        "type": "object", "additionalProperties": False,
        "required": ["node", "note", "hot", "sources", "quotes"],
        "properties": {"node": {"type": "string", "minLength": 1, "maxLength": 80},
                       "note": {"type": "string", "maxLength": _cap(120, lang)},
                       "hot": {"type": "boolean"},
                       "sources": _src(enum), "quotes": quotes},
    }
    lane: JsonObject = {**node, "required": ["from", "node", "note", "hot", "sources", "quotes"],
                        "properties": {**node["properties"],
                                       "from": {"type": "string", "minLength": 1, "maxLength": _cap(60, lang)}}}
    chain: JsonObject = {**node,
                         "required": ["node", "note", "hot", "edge_note", "is_outcome", "sources", "quotes"],
                         "properties": {**node["properties"],
                                        "edge_note": {"type": "string", "maxLength": _cap(100, lang)},
                                        "is_outcome": {"type": "boolean"}}}
    step: JsonObject = {
        "type": "object", "additionalProperties": False,
        "required": ["label", "text", "sources", "quotes"],
        "properties": {"label": {"type": "string", "maxLength": _cap(20, lang)},
                       "text": {"type": "string", "maxLength": _cap(300, lang)},
                       "quotes": {"type": "array", "minItems": 1, "maxItems": 2,
                                  "items": {"type": "string", "minLength": 15, "maxLength": 250}},
                       "sources": _src(enum)},
    }
    return {
        "type": "object", "additionalProperties": False,
        "required": ["current_status", "baton_note", "diagram", "when", "what", "why", "how", "participants"],
        "properties": {
            "current_status": {"type": "string", "enum": STATUSES},
            "baton_note": {"type": "string", "minLength": 8, "maxLength": _cap(160, lang)},
            "diagram": {
                "type": "object", "additionalProperties": False,
                "required": ["lanes", "join_note", "join_sources", "join_quotes", "chain"],
                "properties": {
                    "join_sources": _src(enum),
                    "join_quotes": {"type": "array", "maxItems": 2,
                                    "items": {"type": "string", "minLength": 15, "maxLength": 250}},
                    "lanes": {"type": "array", "minItems": 1, "maxItems": 4, "items": lane},
                    "join_note": {"type": "string", "maxLength": _cap(120, lang)},
                    "chain": {"type": "array", "minItems": 1, "maxItems": 5, "items": chain},
                },
            },
            "when": _para(enum, lang, quote=True), "what": _para(enum, lang, quote=True),
            "why": _para(enum, lang),
            "how": {"type": "array", "maxItems": 3, "items": {
                "type": "object", "additionalProperties": False,
                "required": ["kind", "title", "options", "steps", "tracks"],
                "properties": {
                    "kind": {"type": "string", "enum": KINDS},
                    "title": {"type": "string", "maxLength": _cap(40, lang)},
                    "options": {"type": "array", "maxItems": 3, "items": {
                        "type": "object", "additionalProperties": False,
                        "required": ["title", "detail"],
                        "properties": {"title": {"type": "string", "maxLength": _cap(30, lang)},
                                       "detail": {"type": "string", "maxLength": _cap(200, lang)}}}},
                    "steps": {"type": "array", "maxItems": 4, "items": step},
                    "tracks": {"type": "array", "maxItems": 3, "items": {
                        "type": "object", "additionalProperties": False,
                        "required": ["owner", "text"],
                        "properties": {"owner": {"type": "string", "maxLength": 20},
                                       "text": {"type": "string", "maxLength": _cap(200, lang)}}}},
                }}},
            "participants": {"type": "array", "maxItems": 6, "items": {
                "type": "object", "additionalProperties": False,
                "required": ["name", "role", "side"],
                "properties": {"name": {"type": "string", "maxLength": 40},
                               "role": {"type": "string", "maxLength": 30},
                               "side": {"type": "string", "enum": SIDES}}}},
        },
    }

def check(card: dict[str, object], cs: list[Chunk]) -> tuple[list[str], list[str]]:
    text_of = {c.cid: c.text for c in cs}
    valid = set(text_of)
    whole = " ".join(text_of.values())
    dropped: list[str] = []
    fixed: list[str] = []

    def cited(ids: list[str]) -> str:
        return " ".join(text_of[s] for s in ids if s in valid)

    def gate(obj: dict[str, object], where: str, need_quote: bool, text: str | None = None) -> bool:
        if text is None:
            text = str(obj.get("text") or "")
        good = [s for s in (obj.get("sources") or []) if s in valid]
        head = text[:36]
        if not good:
            dropped.append(f"{where}：沒有有效代號　{head}…")
            return False
        bad = grounded(text, cited(good), whole)
        if bad:
            dropped.append(f"{where}：引了 {good} 但那幾段沒有 {'、'.join(bad)}　{head}…")
            return False
        if need_quote:
            miss = quoted(list(obj.get("quotes") or []), cited(good))
            for q in list(miss):
                here = [c for c, txt in text_of.items() if norm(q) in norm(txt)]
                if here:
                    good += [h for h in here[:1] if h not in good]
                    obj["sources"] = good
                    fixed.append(f"{where}：出處補上 {here[0]}")
                    miss.remove(q)
            if miss:
                dropped.append(f"{where}：抄的原文整份材料都找不到　「{miss[0][:60]}…」")
                return False
        return True

    for key in ("when", "what", "why"):
        p = card.get(key)
        if not isinstance(p, dict):
            continue
        if not gate(p, key, need_quote=key in ("when", "what")):
            p["text"], p["sources"], p["quotes"] = "", [], []
        if p.get("evidence_text"):
            ev = [s for s in (p.get("evidence_sources") or []) if s in valid]
            if not ev or grounded(str(p.get("evidence_text")), cited(ev), whole):
                p["evidence_text"], p["evidence_sources"] = "", []
    dg = card.get("diagram")
    if isinstance(dg, dict):
        lanes = [ln for ln in (dg.get("lanes") or [])
                 if gate(ln, "方塊圖來源", True, f'{ln.get("from", "")} {ln.get("node", "")} {ln.get("note", "")}')]
        chain = [ch for ch in (dg.get("chain") or [])
                 if gate(ch, "方塊圖節點", True,
                         f'{ch.get("node", "")} {ch.get("note", "")} {ch.get("edge_note", "")}')]
        dg["lanes"], dg["chain"] = lanes, chain
        if dg.get("join_note"):
            jn = {"sources": dg.get("join_sources"), "quotes": dg.get("join_quotes")}
            if not gate(jn, "方塊圖匯流", True, str(dg["join_note"])):
                dg["join_note"], dg["join_sources"], dg["join_quotes"] = "", [], []
            else:
                dg["join_sources"] = jn["sources"]
        if not lanes or not chain:
            dropped.append("方塊圖：剩下的節點不夠畫一張圖，整張不畫")
            card["diagram"] = None

    for h in card.get("how") or []:
        h["steps"] = [s for s in (h.get("steps") or []) if gate(s, "step", need_quote=True)]
    people = card.get("participants")
    if isinstance(people, list):
        keep = []
        for p in people:
            name = str(p.get("name") or "")
            if name and not re.fullmatch(r"[A-Z/ -]{2,12}", name) and norm(name) not in norm(whole):
                dropped.append(f"participant：材料裡沒有這個人　{name}")
                continue
            keep.append(p)
        card["participants"] = keep
    return dropped, fixed

def to_ticket_ids(card: dict[str, object], cs: list[Chunk]) -> None:
    owner = {c.cid: c.ticket_id for c in cs}

    def conv(ids: list[str]) -> list[str]:
        out: list[str] = []
        for i in ids or []:
            tid = owner.get(i)
            if tid and tid not in out:
                out.append(tid)
        return out

    for key in ("when", "what", "why"):
        p = card.get(key)
        if isinstance(p, dict):
            p["sources"] = conv(list(p.get("sources") or []))
            p["evidence_sources"] = conv(list(p.get("evidence_sources") or []))
    for h in card.get("how") or []:
        for s in h.get("steps") or []:
            s["sources"] = conv(list(s.get("sources") or []))

def _prompt(lang: str) -> str:
    path = Path(__file__).resolve().parents[2] / "prompts" / f"{prompt_version(lang)}.md"
    text = path.read_text(encoding="utf-8")
    return text.split("\n---\n", 1)[1].strip() if "\n---\n" in text else text.strip()

def _hash(material: str, lang: str) -> str:
    return hashlib.sha256((material + "\n--\n" + _prompt(lang)).encode("utf-8")).hexdigest()[:32]

def _read_cache(ticket_id: str, lang: str, src_hash: str) -> tuple[dict[str, object], datetime] | None:
    with pg_connect() as conn, conn.cursor() as cur:
        cur.execute(sql.SQL("SELECT card, generated_at FROM {} "
                            "WHERE ticket_id = %s AND lang = %s AND source_hash = %s")
                    .format(own_table("ticket_card")), (ticket_id, lang, src_hash))
        row = cur.fetchone()
    return (dict(row[0]), row[1]) if row else None

def _write_cache(ticket_id: str, lang: str, src_hash: str, card: dict[str, object]) -> None:
    import json

    with pg_connect(read_only=False) as conn, conn.cursor() as cur:
        cur.execute(sql.SQL("INSERT INTO {} (ticket_id, lang, card, source_hash, generated_at) "
                            "VALUES (%s, %s, %s::jsonb, %s, now()) "
                            "ON CONFLICT (ticket_id, lang) DO UPDATE SET card = EXCLUDED.card, "
                            "source_hash = EXCLUDED.source_hash, generated_at = now()")
                    .format(own_table("ticket_card")),
                    (ticket_id, lang, json.dumps(card, ensure_ascii=False), src_hash))
        conn.commit()

def _result(status: Literal["ok", "empty", "skipped", "error"], lang: str, reason: str = "",
            reason_args: dict[str, str] | None = None,
            card: dict[str, object] | None = None, stages: list[tuple[str, date]] | None = None,
            dropped: list[str] | None = None, fixed: list[str] | None = None,
            cached: bool = False, seconds: float = 0.0,
            generated_at: datetime | None = None) -> CardResult:
    return CardResult(status=status, reason=reason, reason_args=reason_args or {},
                      card=card or {}, stages=stages or [],
                      dropped=dropped or [], fixed=fixed or [], cached=cached, model=model_name(),
                      prompt_version=prompt_version(lang), seconds=seconds,
                      generated_at=generated_at or datetime.now())

def build(ticket_id: str, refresh: bool = False, generate: bool = True,
          lang: str = DEFAULT) -> CardResult:
    lang = norm_lang(lang)
    cs, stages, _rows = chunks_for_ticket(ticket_id)
    if not cs:
        return _result("skipped", lang, "notFound", {"id": ticket_id})
    if len(cs) < 3:
        return _result("skipped", lang, "skipNoProgress", stages=stages)

    material = "\n\n".join(f"[{c.cid}] {c.text}" for c in cs)
    src_hash = _hash(material, lang)
    if not refresh:
        hit = _read_cache(ticket_id, lang, src_hash)
        if hit:
            return _result("ok", lang, card=hit[0], stages=stages, cached=True, generated_at=hit[1])
    if not generate:
        return _result("empty", lang, "emptyReason", stages=stages)

    try:
        card, secs = chat_json([{"role": "system", "content": _prompt(lang)},
                                {"role": "user", "content": material}],
                               card_schema([c.cid for c in cs], lang), timeout=600, max_tokens=4000)
    except LLMError as e:
        return _result("error", lang, "llmDown", {"err": str(e)}, stages=stages)

    dropped, fixed = check(card, cs)
    to_ticket_ids(card, cs)
    _write_cache(ticket_id, lang, src_hash, card)
    return _result("ok", lang, card=card, stages=stages, dropped=dropped, fixed=fixed, seconds=secs)
