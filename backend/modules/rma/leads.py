import re
from pathlib import Path
from typing import Literal

from pydantic import BaseModel

from backend.core.lang import DEFAULT, cap, norm
from backend.core.llm import JsonObject, LLMError, chat_json, model_name
from backend.modules.ae import repo as ae_repo
from backend.modules.rma import board

PROMPTS: dict[str, str] = {"zh-TW": "rma_leads.v2", "en": "rma_leads.en.v2"}

TOP_N = 3
CASES_PER = 3
TEXT_CAP = 400

_TOKEN = re.compile(r"[A-Za-z][A-Za-z0-9./-]*\d[A-Za-z0-9./-]*")

Tier = Literal["top", "high", "some"]

class Lead(BaseModel):
    rank: int
    ref: str
    name: str
    spec: str
    part_no: str = ""
    part_kinds: int = 0
    count: int = 0
    tier: Tier = "some"
    mine: bool = False
    rma_ids: list[str] = []
    why: str = ""

class LeadsResult(BaseModel):
    status: Literal["ok", "skipped", "error"]
    reason: str = ""
    reason_args: dict[str, str] = {}
    items: list[Lead] = []
    rest: int = 0
    scope: board.Scope = "model"
    scope_label: str = ""
    model: str = ""
    prompt_version: str = ""
    seconds: float = 0.0

def prompt_version(lang: str) -> str:
    return PROMPTS[norm(lang)]

def _system_prompt(lang: str) -> str:
    f = Path(__file__).resolve().parents[2] / "prompts" / f"{prompt_version(lang)}.md"
    return f.read_text(encoding="utf-8").split("\n---\n", 1)[1].strip()

WORDS: dict[str, dict[str, str]] = {
    "zh-TW": {"own_h": "## 這張單", "code": "不良代碼", "sym": "症狀",
              "pos_h": "## 要寫的位置", "deg": "程度", "part": "料號",
              "past": "過去換過這個位置的單", "none": "（無）", "cut": "…（後略）",
              "top": "這一層換最多次", "high": "這一層換得多", "some": "這一層換過",
              "scoped": "（範圍：同一類症狀 {sc}）", "all": "（範圍：整個機種）"},
    "en": {"own_h": "## This case", "code": "Trouble code", "sym": "Symptom",
           "pos_h": "## Positions to write about", "deg": "Degree", "part": "Part number",
           "past": "Past cases that replaced this position", "none": "(none)",
           "cut": "…(truncated)", "top": "replaced most in this pool",
           "high": "replaced often in this pool", "some": "replaced in this pool",
           "scoped": "(pool: the same class of symptom {sc})", "all": "(pool: the whole model)"},
}

def _cut(text: str, w: dict[str, str]) -> str:
    text = text.strip()
    return text[:TEXT_CAP] + w["cut"] if len(text) > TEXT_CAP else text

def tier_of(count: int, top: int) -> Tier:
    if count == top:
        return "top"
    return "high" if count * 2 >= top else "some"

def pick(v: board.BoardView, own_id: str = "") -> list[Lead]:
    rows = [s for s in v.spots if s.count > 0]
    rows.sort(key=lambda s: (not s.mine, -s.count, s.ref))
    top = max((s.count for s in rows), default=0)
    out = []
    for i, s in enumerate(rows[:TOP_N], 1):
        out.append(Lead(
            rank=i, ref=s.ref, name=s.name, spec=s.spec,
            part_no=s.part_nos[0] if s.part_nos else "",
            part_kinds=len(s.part_nos), count=s.count,
            tier=tier_of(s.count, top), mine=s.mine,
            rma_ids=[i for i in s.rma_ids if i != own_id],
        ))
    return out

def _cases(lead: Lead) -> list[ae_repo.Rma]:
    got = [r for r in (ae_repo.get_rma(i) for i in lead.rma_ids) if r is not None]
    got.sort(key=lambda r: (not r.repair_status.strip(),
                            -(r.accept_date.toordinal() if r.accept_date else 0)))
    return got[:CASES_PER]

def _block(lead: Lead, cases: list[ae_repo.Rma], w: dict[str, str]) -> str:
    head = f"### {lead.ref} {lead.name}" + (f"（{lead.spec}）" if lead.spec else "")
    out = [head, f"{w['deg']}: {w[lead.tier]}"]
    if lead.part_no:
        out.append(f"{w['part']}: {lead.part_no}")
    out.append(f"{w['past']}:")
    if not cases:
        out.append(w["none"])
    for r in cases:
        bits = [x for x in (r.problem_description, r.identification_result,
                            r.root_cause, r.repair_status, r.cause_of_malfunction) if x.strip()]
        out.append(f"[{r.id}] " + _cut(" / ".join(bits), w))
    return "\n".join(out)

def _material(v: board.BoardView, own: ae_repo.Rma, leads: list[Lead],
              blocks: dict[str, str], lang: str) -> str:
    w = WORDS[norm(lang)]
    scope = w["scoped"].format(sc=v.scope_label) if v.scope_label else w["all"]
    parts = [w["own_h"],
             f"{w['code']}: {own.trouble_code}\n{w['sym']}: {_cut(own.problem_description, w)}",
             f"{w['pos_h']} {scope}"]
    parts += [blocks[x.ref] for x in leads]
    return "\n\n".join(parts)

def _schema(refs: list[str], lang: str) -> JsonObject:
    return {
        "type": "object",
        "properties": {"leads": {
            "type": "array", "maxItems": len(refs),
            "items": {
                "type": "object",
                "properties": {
                    "ref": {"type": "string", "enum": refs},
                    "why": {"type": "string", "maxLength": cap(48, lang)},
                },
                "required": ["ref", "why"],
            },
        }},
        "required": ["leads"],
    }

def _flat(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9]", "", text).upper()

def _apply(raw: JsonObject, leads: list[Lead], blocks: dict[str, str]) -> int:
    dropped = 0
    by_ref = {x.ref: x for x in leads}
    items = raw.get("leads")
    for item in items if isinstance(items, list) else []:
        if not isinstance(item, dict):
            dropped += 1
            continue
        ref = str(item.get("ref") or "")
        why = str(item.get("why") or "").strip()
        lead = by_ref.get(ref)
        if lead is None or not why:
            dropped += 1
            continue
        basis = _flat(blocks[ref])
        if any(_flat(t) not in basis for t in _TOKEN.findall(why)) or re.search(r"\d", _strip(why, ref, lead)):
            dropped += 1
            continue
        lead.why = why
    return dropped

def _strip(text: str, ref: str, lead: Lead) -> str:
    out = text
    for token in sorted({ref, lead.name, lead.spec, lead.part_no} | set(_TOKEN.findall(text)),
                        key=len, reverse=True):
        if token:
            out = out.replace(token, " ")
    return out

_cache: dict[tuple[str, str, bool, str], LeadsResult] = {}

def leads(own: ae_repo.Rma, lang: str = DEFAULT, refresh: bool = False,
          widen: bool = False) -> LeadsResult:
    lang = norm(lang)
    key = (own.id, prompt_version(lang), widen, lang)
    if not refresh and key in _cache:
        return _cache[key]

    v = board.board_view(own.model, {p.location for p in own.parts if p.location},
                         own.trouble_code, widen, pending=not own.repair_date)
    if v is None:
        return LeadsResult(status="skipped", reason="noBoard")
    if v.thin:
        return LeadsResult(status="skipped", reason="thin")
    picked = pick(v, own.id)
    base = {"scope": v.scope, "scope_label": v.scope_label,
            "model": model_name(), "prompt_version": prompt_version(lang)}
    if not picked:
        return LeadsResult(status="skipped", reason="noHistory", **base)
    rest = len([s for s in v.spots if s.count > 0]) - len(picked)

    w = WORDS[lang]
    blocks = {x.ref: _block(x, _cases(x), w) for x in picked}
    told = [x for x in picked if x.rma_ids]
    if not told:
        return LeadsResult(status="ok", items=picked, rest=rest, **base)
    messages = [{"role": "system", "content": _system_prompt(lang)},
                {"role": "user", "content": _material(v, own, told, blocks, lang)}]
    try:
        raw, secs = chat_json(messages, _schema([x.ref for x in told], lang), max_tokens=900)
    except LLMError as e:
        return LeadsResult(status="ok", reason="llmDown", reason_args={"err": str(e)},
                           items=picked, rest=rest, **base)

    _apply(raw, told, blocks)
    res = LeadsResult(status="ok", items=picked, rest=rest, seconds=secs, **base)
    _cache[key] = res
    return res
