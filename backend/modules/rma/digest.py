import re
from datetime import datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel

from backend.core.lang import DEFAULT, cap, norm
from backend.core.llm import JsonObject, LLMError, chat_json, model_name
from backend.modules.ae import repo
from backend.modules.rma import related

PROMPTS: dict[str, str] = {"zh-TW": "rma_digest.v5", "en": "rma_digest.en.v5"}

MAX_POINTS = 3
TEXT_CAP = 700

SectionKey = Literal["handling", "background", "check"]
SECTIONS: list[SectionKey] = ["handling", "background", "check"]

_LEAD_ID = re.compile(r"^\s*(?:(?:RMA|TCK)-[0-9A-Z-]+\s*[、,，:：]?\s*)+")

_TOKEN = re.compile(r"[A-Za-z][A-Za-z0-9./-]*\d[A-Za-z0-9./-]*")

def _flat(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9]", "", text).upper()

_TERM = {"zh-TW": re.compile(r"[A-Za-z]{3,}"),
         "en": re.compile(r"\b(?=[A-Za-z]{3,}\b)[A-Za-z]*[A-Z][A-Za-z]*[A-Z][A-Za-z]*\b")}
QUOTE_MIN = 4

def _plain(text: str) -> str:
    return re.sub(r"[\W_]+", "", text).casefold()

Field = Literal["problem_description", "identification_result", "root_cause", "repair_status",
                "cause_of_malfunction", "parts", "subject", "work_description"]
FIELD_OF: dict[str, Field] = {
    "sym": "problem_description", "ident": "identification_result", "cause": "root_cause",
    "fix": "repair_status", "why": "cause_of_malfunction", "parts": "parts",
    "subject": "subject", "work": "work_description"}

class Quote(BaseModel):
    field: Field
    text: str

class Point(BaseModel):
    text: str
    sources: list[str]
    quotes: dict[str, list[Quote]] = {}
    score: int = 0
    lead: bool = False

class Section(BaseModel):
    key: SectionKey
    points: list[Point]

class DigestResult(BaseModel):
    status: Literal["ok", "skipped", "error"]
    reason: str = ""
    reason_args: dict[str, str] = {}
    sections: list[Section] = []
    scope: related.Scope = "material"
    scope_label: str = ""
    pool_count: int = 0
    rma_ids: list[str] = []
    ticket_ids: list[str] = []
    tiers: dict[str, str] = {}
    dropped: int = 0
    model: str = ""
    prompt_version: str = ""
    seconds: float = 0.0
    generated_at: datetime | None = None

def prompt_version(lang: str) -> str:
    return PROMPTS[norm(lang)]

def _system_prompt(lang: str) -> str:
    f = Path(__file__).resolve().parents[2] / "prompts" / f"{prompt_version(lang)}.md"
    return f.read_text(encoding="utf-8").split("\n---\n", 1)[1].strip()

WORDS: dict[str, dict[str, str]] = {
    "zh-TW": {
        "cut": "…（後略）", "own_h": "## 這張單", "own": "這張", "model": "機種",
        "material": "料號", "code": "不良代碼", "status": "狀態", "none": "（無）",
        "sym": "症狀", "ident": "研判", "cause": "真因", "fix": "處置",
        "why": "故障原因", "parts": "換掉的零件", "nopart": "沒有換料",
        "notyet": "還沒維修（受理中）", "oow": "已過保", "round2": "二次返修",
        "rel_h": "## 過去的維修單（{scope}，這一層共 {n} 張）",
        "tck_h": "## 相關的客服案件（同機種 {model}）", "tck_none": "## 相關的客服案件：無",
        "same_code": "同代碼", "same_small": "同細類", "same_class": "同大類",
        "only_kw": "只有關鍵字重疊", "cls": "分類",
        "subject": "主旨", "work": "客戶申告",
        "sc_material": "同料號 {x}", "sc_model": "同機種 {x}",
        "only_big": "這一層沒有同代碼或同細類的案子，最接近的只到同大類。",
    },
    "en": {
        "cut": "…(truncated)", "own_h": "## This case", "own": "this", "model": "Model",
        "material": "Part number", "code": "Trouble code", "status": "Status", "none": "(none)",
        "sym": "Symptom", "ident": "Diagnosis", "cause": "Root cause", "fix": "Repair action",
        "why": "Cause of malfunction", "parts": "Parts replaced", "nopart": "nothing replaced",
        "notyet": "not repaired yet (accepted)", "oow": "out of warranty",
        "round2": "second repair",
        "rel_h": "## Past repair cases ({scope}, {n} in this pool)",
        "tck_h": "## Related support tickets (same model {model})",
        "tck_none": "## Related support tickets: none",
        "same_code": "same code", "same_small": "same subclass", "same_class": "same big class",
        "only_kw": "keyword overlap only", "cls": "class",
        "subject": "Subject", "work": "Customer report",
        "sc_material": "same part number {x}", "sc_model": "same model {x}",
        "only_big": "This pool has no same-code or same-subclass case; the closest tier is the big class.",
    },
}

def _cut(text: str, w: dict[str, str]) -> str:
    text = text.strip()
    return text[:TEXT_CAP] + w["cut"] if len(text) > TEXT_CAP else text

def _own_class(own: repo.Rma) -> str:
    return " / ".join(c for c in related.CLASS_OF.get(own.trouble_code, ("", "")) if c)

def _rma_block(r: repo.Rma, label: str, w: dict[str, str], cls: str = "") -> str:
    flags = "".join(f" | {w[k]}" for k, on in
                    (("oow", r.out_of_warranty), ("round2", r.repair_round > 1)) if on)
    head = (f"[{r.id}] ({label}) {w['model']} {r.model} | {w['material']} {r.material}"
            f" | {w['code']} {r.trouble_code}{flags}")
    if cls:
        head += f" | {w['cls']} {cls}"
    out = [head]
    for key, val in (("sym", r.problem_description), ("ident", r.identification_result),
                     ("cause", r.root_cause), ("fix", r.repair_status),
                     ("why", r.cause_of_malfunction)):
        if val.strip():
            out.append(f"{w[key]}: {_cut(val, w)}")
    if r.parts:
        out.append(w["parts"] + ": " + "；".join(
            " ".join(x for x in (p.location, p.part_no, p.description) if x) for p in r.parts))
    elif not r.repair_date:
        out.append(f"{w['parts']}: {w['notyet']}")
    else:
        out.append(f"{w['parts']}: {w['nopart']}")
    return "\n".join(out)

def tier(i: related.RmaRef, own_cls: str) -> str:
    if i.same_code:
        return "same_code"
    if own_cls and i.trouble_class == own_cls:
        return "same_small"
    return "same_class" if i.same_class else "only_kw"

def _label(i: related.RmaRef, own_cls: str, w: dict[str, str]) -> str:
    cls = f"{w['cls']} {i.trouble_class}" if i.trouble_class else ""
    return " / ".join(x for x in (w[tier(i, own_cls)], cls) if x)

def _material(own: repo.Rma, rel: related.RelatedForRma,
              lang: str) -> tuple[str, dict[str, str]]:
    w = WORDS[norm(lang)]
    scope = w[f"sc_{rel.scope}"].format(x=rel.material if rel.scope == "material" else rel.model)
    own_cls = _own_class(own)
    parts = [w["own_h"], _rma_block(own, w["own"], w, own_cls),
             w["rel_h"].format(scope=scope, n=rel.pool_count)]
    tiers = {tier(i, own_cls) for i in rel.rmas}
    if not tiers & {"same_code", "same_small"} and "same_class" in tiers:
        parts.append(w["only_big"])

    src: dict[str, str] = {}
    for i in rel.rmas:
        src[i.rma.id] = _rma_block(i.rma, _label(i, own_cls, w), w)
        parts.append(src[i.rma.id])
    if rel.tickets:
        parts.append(w["tck_h"].format(model=rel.model))
        for i in rel.tickets:
            src[i.ticket.id] = (f"[{i.ticket.id}] {w['status']} {i.ticket.status}\n"
                                f"{w['subject']}: {i.ticket.subject}\n"
                                f"{w['work']}: {_cut(i.ticket.work_description, w) or w['none']}")
            parts.append(src[i.ticket.id])
    else:
        parts.append(w["tck_none"])
    return "\n\n".join(parts), src

def _schema(fixed_ids: list[str], rma_ids: list[str], ticket_ids: list[str], lang: str) -> JsonObject:
    def section(ids: list[str]) -> JsonObject:
        if not ids:
            return {"type": "array", "maxItems": 0, "items": {"type": "string"}}
        return {
            "type": "array",
            "maxItems": MAX_POINTS,
            "items": {
                "type": "object",
                "properties": {
                    "sources": {"type": "array", "minItems": 1, "maxItems": 4, "items": {
                        "type": "object",
                        "properties": {"id": {"type": "string", "enum": ids},
                                       "quote": {"type": "string", "maxLength": 160}},
                        "required": ["id", "quote"]}},
                    "text": {"type": "string", "maxLength": cap(120, lang)},
                },
                "required": ["sources", "text"],
            },
        }

    both = [*rma_ids, *ticket_ids]
    return {
        "type": "object",
        "properties": {"handling": section(fixed_ids), "background": section(both),
                       "check": section(both)},
        "required": SECTIONS,
    }

def _locate(block: str, q: str, w: dict[str, str]) -> list[Quote]:
    body = block.partition("\n")[2]
    chars = [(c, i) for i, ch in enumerate(body) for c in _plain(ch)]
    at = "".join(c for c, _ in chars).find(q)
    if at < 0:
        return []
    start, end = chars[at][1], chars[at + len(q) - 1][1] + 1
    while end < len(body) and body[end] in ")]）」.。":
        end += 1

    out: list[Quote] = []
    field: Field | None = None
    pos = 0
    for line in body.split("\n"):
        a, b = pos, pos + len(line)
        pos = b + 1
        for key, name in FIELD_OF.items():
            if line.startswith(w[key] + ": "):
                field = name
                a += len(w[key]) + 2
                break
        for piece in re.finditer(r"[^；]+" if field == "parts" else r".+", body[a:b]):
            text = body[max(start, a + piece.start()):min(end, a + piece.end())].strip()
            text = text.removesuffix(w["cut"])
            if field and text and text not in (w["nopart"], w["notyet"]):
                out.append(Quote(field=field, text=text))
    return out

def _cited(srcs: list, allowed: set[str], bodies: dict[str, str]) -> dict[str, list[str]]:
    ids: dict[str, list[str]] = {}
    for s in srcs:
        if not isinstance(s, dict):
            continue
        qs = [_plain(x) for x in re.split(r"\.{3,}|…+", str(s.get("quote", "")))]
        qs = [q for q in qs if q]
        if not qs or min(map(len, qs)) < QUOTE_MIN:
            continue
        found = [i for i in bodies if i in allowed and all(q in bodies[i] for q in qs)]
        for i in [s["id"]] if s.get("id") in found else found[:1]:
            ids[i] = [*ids.get(i, []), *(q for q in qs if q not in ids.get(i, []))]
    return ids

def _validate(raw: JsonObject, fixed_ids: list[str], rma_ids: list[str], ticket_ids: list[str],
              src_text: dict[str, str], lang: str) -> tuple[list[Section], int]:
    bodies = {i: _plain(t.partition("\n")[2]) for i, t in src_text.items()}
    dropped = 0
    out: list[Section] = []
    for key in SECTIONS:
        allowed = set(fixed_ids) if key == "handling" else set(rma_ids) | set(ticket_ids)
        points: list[Point] = []
        items = raw.get(key)
        for item in items if isinstance(items, list) else []:
            if not isinstance(item, dict):
                dropped += 1
                continue
            text = _LEAD_ID.sub("", str(item.get("text", ""))).strip()
            srcs = item.get("sources")
            ids = _cited(srcs if isinstance(srcs, list) else [], allowed, bodies)
            if not text or not ids:
                dropped += 1
                continue
            basis = _flat("".join(src_text.get(i, "") for i in ids))
            if any(_flat(tok) not in basis for tok in [*_TOKEN.findall(text), *_TERM[lang].findall(text)]):
                dropped += 1
                continue
            w = WORDS[lang]
            points.append(Point(text=text, sources=list(ids), quotes={
                i: [x for q in qs for x in _locate(src_text[i], q, w)] for i, qs in ids.items()}))
        out.append(Section(key=key, points=points[:MAX_POINTS]))
    return out, dropped

def _scores(rel: related.RelatedForRma) -> dict[str, int]:
    out = {i.rma.id: i.score for i in rel.rmas}
    out.update({i.ticket.id: i.score for i in rel.tickets})
    return out

def _hard(own: repo.Rma, rel: related.RelatedForRma) -> set[str]:
    own_cls = _own_class(own)
    return {i.rma.id for i in rel.rmas
            if tier(i, own_cls) in ("same_code", "same_small") and i.rma.parts}

def _mark_lead(sections: list[Section], scores: dict[str, int], hard: set[str]) -> None:
    for sec in sections:
        for p in sec.points:
            ext = [s for s in p.sources if s in scores]
            p.score = (max(scores[s] for s in ext) + (1 if len(ext) >= 2 else 0)) if ext else 0
        if sec.key != "handling":
            continue
        cand = [i for i, p in enumerate(sec.points) if hard & set(p.sources)]
        if not cand:
            continue
        top = max(sec.points[i].score for i in cand)
        best = [i for i in cand if sec.points[i].score == top]
        if len(best) == 1:
            sec.points[best[0]].lead = True

_cache: dict[tuple[str, str, str], DigestResult] = {}

def digest(own: repo.Rma, lang: str = DEFAULT, refresh: bool = False) -> DigestResult:
    lang = norm(lang)
    key = (own.id, prompt_version(lang), lang)
    if not refresh and key in _cache:
        return _cache[key]

    rel = related.find(own)
    label = rel.material if rel.scope == "material" else rel.model
    base = {"scope": rel.scope, "scope_label": label, "pool_count": rel.pool_count,
            "model": model_name(), "prompt_version": prompt_version(lang)}
    if not rel.rmas:
        return DigestResult(status="skipped", reason="noRelated", **base)

    rma_ids = [i.rma.id for i in rel.rmas]
    fixed_ids = [i.rma.id for i in rel.rmas if i.rma.repair_date]
    ticket_ids = [i.ticket.id for i in rel.tickets]
    material, src_text = _material(own, rel, lang)
    messages = [{"role": "system", "content": _system_prompt(lang)},
                {"role": "user", "content": material}]
    try:
        raw, secs = chat_json(messages, _schema(fixed_ids, rma_ids, ticket_ids, lang), max_tokens=4000)
    except LLMError as e:
        return DigestResult(status="error", reason="llmDown", reason_args={"err": str(e)},
                            rma_ids=rma_ids, ticket_ids=ticket_ids, **base)

    sections, dropped = _validate(raw, fixed_ids, rma_ids, ticket_ids, src_text, lang)
    _mark_lead(sections, _scores(rel), _hard(own, rel))
    own_cls = _own_class(own)
    tiers = {i.rma.id: tier(i, own_cls) for i in rel.rmas}
    res = DigestResult(status="ok", tiers=tiers, sections=sections, rma_ids=rma_ids, ticket_ids=ticket_ids,
                       dropped=dropped, seconds=secs, generated_at=datetime.now(), **base)
    _cache[key] = res
    return res
