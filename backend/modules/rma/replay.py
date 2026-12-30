import json
import re
from pathlib import Path
from typing import Literal

from pydantic import BaseModel

from backend.core.lang import DEFAULT, cap, norm
from backend.core.llm import JsonObject, LLMError, Message, chat_json, model_name
from backend.modules.ae import repo as ae_repo
from backend.modules.rma import board, replay_check, shapes
from backend.scripts.render_board import render

PROMPTS: dict[str, str] = {"zh-TW": "rma_replay.v4", "en": "rma_replay.en.v1"}

ACTIONS = ["swap", "bios", "firmware", "os", "clean", "calibrate", "inspect", "test", "giveup", "other"]
Kind = Literal["said", "found", "swap", "bios", "firmware", "os", "clean", "calibrate",
               "inspect", "test", "giveup", "other"]
PartKind = Literal["pcb", "memory", "lan", "usb", "power", "connector", "part"]

_PART_KINDS: list[tuple[PartKind, str]] = [
    ("pcb", r"^PCB\b"), ("memory", r"DDR|DIMM"), ("lan", r"RJ45"), ("usb", r"USB\S*-[ABC]"),
    ("power", r"ADAPTER|AC/DC|POWER SUPPLY|PSU"), ("connector", r"^PH\b|CONNECTOR"),
]
UNREPAIRED = re.compile(
    r"cannot be repaired|can't be repaired|unable to repair|unrepairable|beyond repair|not repairable"
    r"|no spare|declared scrap|無法維修|無法修復|不執行維修|不修此板", re.I)
_PASS = re.compile(r"pass|\bok\b|normal|success|works?\b|eliminated|cleared|verified|正常|通過", re.I)
_FAIL = re.compile(r"\b(fail(ed)?|ng|n/a)\b", re.I)
_CJK = re.compile(r"[\u4e00-\u9fff]")
_TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9./+-]*")

class Raw(BaseModel):

    field: str
    text: str

class Step(BaseModel):
    kind: Kind
    text: str = ""
    refs: list[str] = []
    parts: list["Part"] = []
    raws: list[Raw] = []

class Part(BaseModel):
    location: str
    part_no: str
    description: str
    kind: PartKind

class Stage(BaseModel):

    svg: str = ""
    width: float = 0
    height: float = 0
    spots: dict[str, list[float]] = {}
    bios: str = ""
    shape: shapes.Shape | None = None

class ReplayResult(BaseModel):
    status: Literal["ok", "skipped", "error"]
    reason: str = ""
    reason_args: dict[str, str] = {}
    steps: list[Step] = []
    fixed: bool = True
    tested: bool = False
    test_raw: str = ""
    days: int | None = None
    model: str = ""
    prompt_version: str = ""
    seconds: float = 0.0

WORDS: dict[str, dict[str, str]] = {
    "zh-TW": {"parts": "換掉的零件：", "none": "沒有", "loc": "板位", "noloc": "（沒有記錄）"},
    "en": {"parts": "Replaced parts:", "none": "none", "loc": "position", "noloc": "(not recorded)"},
}
_FIELD = {"P": "rma.problem", "I": "rma.ident", "C": "rma.cause", "R": "rma.fix", "F": "rma.test"}

def lines_of(text: str) -> list[str]:
    parts = re.split(r"\n+|(?<=[^\d\s])\s*(?=\b\d{1,2}\.\s+[A-Z\u4e00-\u9fff])", text.strip())
    return [p.strip() for p in parts if p.strip()]

def material(r: ae_repo.Rma, lang: str = DEFAULT) -> tuple[str, dict[str, str], list[str]]:
    w = WORDS[norm(lang)]
    src = {k: v.strip() for k, v in (("P", r.problem_description), ("I", r.identification_result),
                                     ("C", r.root_cause)) if v.strip()}
    src |= {f"R{i}": ln for i, ln in enumerate(lines_of(r.repair_status), 1)}
    if r.function_test.strip():
        src["F"] = r.function_test.strip()
    ks = [f"K{i}" for i in range(1, len(r.parts) + 1)]
    text = "\n".join(f"[{k}] {v}" for k, v in src.items()) + f"\n\n{w['parts']}"
    if ks:
        text += "".join(f"\n[{k}] {w['loc']} {p.location or w['noloc']}｜{p.part_no}｜{p.description}"
                        for k, p in zip(ks, r.parts, strict=True))
    else:
        text += w["none"]
    return text, src, ks

def schema(src: dict[str, str], ks: list[str], lang: str = DEFAULT) -> JsonObject:
    def s(n: int) -> JsonObject:
        return {"type": "string", "maxLength": cap(n, lang)}

    refs = [k for k in src if k[0] in "RF"]
    parts: JsonObject = {"type": "array", "maxItems": len(ks), "items": {"type": "string"}}
    if ks:
        parts["items"] = {"type": "string", "enum": ks}
    step: JsonObject = {"type": "object", "properties": {
        "sources": {"type": "array", "minItems": 1, "maxItems": 4, "items": {"type": "string", "enum": refs}},
        "action": {"type": "string", "enum": ACTIONS if ks else ACTIONS[1:]},
        "parts": parts, "text": s(40)}, "required": ["sources", "action", "parts", "text"]}
    props: JsonObject = {"said": s(40), "found": s(50),
                         "steps": {"type": "array", "minItems": 1, "maxItems": 8, "items": step}}
    return {"type": "object", "properties": props, "required": list(props)}

def system_prompt(version: str) -> str:
    f = Path(__file__).resolve().parents[2] / "prompts" / f"{version}.md"
    return f.read_text(encoding="utf-8").split("\n---\n", 1)[1].strip()

def ask(r: ae_repo.Rma, version: str, lang: str = DEFAULT) -> tuple[JsonObject, float, dict[str, list[str]]]:
    text, src, ks = material(r, lang)
    messages: list[Message] = [{"role": "system", "content": system_prompt(version)},
                               {"role": "user", "content": text}]
    out, secs = chat_json(messages, schema(src, ks, lang), max_tokens=1200, timeout=60)

    def check(o: JsonObject) -> dict[str, list[str]]:
        return replay_check.problems(str(o.get("said") or ""), str(o.get("found") or ""), src, lang)

    bad = check(out)
    if not bad:
        return out, secs, {}
    messages += [{"role": "assistant", "content": json.dumps(out, ensure_ascii=False)},
                 {"role": "user", "content": replay_check.feedback(bad, lang)}]
    try:
        again, more = chat_json(messages, schema(src, ks, lang), max_tokens=1200, timeout=60)
    except LLMError:
        again, more = {}, 0.0
    still = check(again) if again else bad
    for field in bad:
        out[field] = "" if field in still else again.get(field)
    out["raw_found"] = "found" in bad and "found" in still
    return out, round(secs + more, 1), bad

def _flat(t: str) -> str:
    return re.sub(r"[^A-Za-z0-9]", "", t).upper()

def unknown_tokens(text: str, basis: str) -> list[str]:
    return [t for t in _TOKEN.findall(text) if re.search(r"\d", t) and _flat(t) not in basis]

def basis_of(r: ae_repo.Rma, src: dict[str, str]) -> str:
    return _flat(" ".join(src.values()) + " " + " ".join(p.location + p.part_no + p.description for p in r.parts))

def part_kind(desc: str) -> PartKind:
    for k, pat in _PART_KINDS:
        if re.search(pat, desc.strip(), re.I):
            return k
    return "part"

def verdict(r: ae_repo.Rma) -> tuple[bool, bool]:
    failed = bool(_FAIL.search(r.function_test))
    tested = bool(_PASS.search(r.function_test)) and not failed
    return not (failed or UNREPAIRED.search(r.repair_status)), tested

def _r_no(sources: list[str]) -> int:
    return min((int(k[1:]) for k in sources if k[0] == "R"), default=99)

def _strs(v: object) -> list[str]:
    return [str(x) for x in v] if isinstance(v, list) else []

def build(raw: JsonObject, r: ae_repo.Rma, src: dict[str, str], ks: list[str],
          on_board: set[str], lang: str = DEFAULT) -> list[Step]:
    basis = basis_of(r, src)

    def clean(v: object) -> str:
        t = str(v or "").strip().rstrip("。.")
        wrong_lang = bool(_CJK.search(t)) == (norm(lang) == "en")
        return "" if wrong_lang or unknown_tokens(t, basis) else t

    def raws(keys: list[str]) -> list[Raw]:
        return [Raw(field=_FIELD[k[0]], text=src[k]) for k in dict.fromkeys(keys) if k in src]

    items = raw.get("steps")
    left = list(ks)
    rows: list[tuple[list[str], str, list[str], str]] = []
    for it in items if isinstance(items, list) else []:
        if not isinstance(it, dict):
            continue
        action = str(it.get("action"))
        sources = [k for k in _strs(it.get("sources")) if k in src]
        mine = [k for k in dict.fromkeys(_strs(it.get("parts"))) if k in left] if action == "swap" else []
        if not sources or action not in ACTIONS or (action == "swap" and not mine):
            continue
        action = replay_check.fix_action(action, " ".join(src[k] for k in sources if k[0] == "R"))
        left = [k for k in left if k not in mine]
        rows.append((sources, action, mine, clean(it.get("text"))))
    if left:
        at = next((i for i, x in enumerate(rows) if x[1] == "swap"), None)
        if at is None:
            rows.append((["R1"] if "R1" in src else [], "swap", left, ""))
        else:
            s, a, p, t = rows[at]
            rows[at] = (s, a, p + left, t)
    cited = {k for x in rows for k in x[0]}
    last = rows.pop() if rows and rows[-1][1] == "test" and "F" in rows[-1][0] else None
    rows += [([k], "other", [], "") for k in src if k[0] == "R" and k not in cited]
    rows.sort(key=lambda x: _r_no(x[0]))
    if last:
        rows.append(last)

    steps = [Step(kind="said", text=clean(raw.get("said")), raws=raws(["P"]))]
    found = clean(raw.get("found"))
    if found or raw.get("raw_found"):
        why = src.get("I", "") + " " + src.get("C", "")
        steps.append(Step(kind="found", text=found, raws=raws(["I", "C"]),
                          refs=[x for x in dict.fromkeys(re.findall(r"[A-Z]+\d+", why)) if x in on_board]))
    by_k = dict(zip(ks, r.parts, strict=True))
    for sources, action, mine, text in rows:
        parts = [Part(location=by_k[k].location, part_no=by_k[k].part_no,
                      description=by_k[k].description, kind=part_kind(by_k[k].description)) for k in mine]
        steps.append(Step(kind=action, text="" if action == "swap" else text, parts=parts,
                          refs=[p.location for p in parts if p.location in on_board], raws=raws(sources)))
    return steps

def stage(model: str) -> Stage:
    d = board.load_def(model)
    if d is None:
        shape = shapes.shape_of(model)
        if shape is None:
            return Stage()
        return Stage(svg=shapes.draw(shape), width=shapes.WIDTH, height=shapes.HEIGHT, shape=shape)
    k, m = d["scale"], d["margin"]
    spots = {p["ref"]: [m + p["mm"][0] * k, m + p["mm"][1] * k, p["size_mm"][0] * k, p["size_mm"][1] * k]
             for p in d["parts"] if p["ref"]}
    return Stage(svg=render(d, spots=False), width=m * 2 + d["size_mm"][0] * k,
                 height=m * 2 + d["size_mm"][1] * k, spots=spots,
                 bios=next((p["ref"] for p in d["parts"] if "BIOS" in p["name"]), ""))

_cache: dict[tuple[str, str], ReplayResult] = {}

def replay(r: ae_repo.Rma, lang: str = DEFAULT, refresh: bool = False) -> ReplayResult:
    lang = norm(lang)
    version = PROMPTS[lang]
    if not r.repair_date or not r.repair_status.strip():
        return ReplayResult(status="skipped", reason="notDone")
    key = (r.id, version)
    if not refresh and key in _cache:
        return _cache[key]
    fixed, tested = verdict(r)
    base = {"fixed": fixed, "tested": tested, "test_raw": r.function_test.strip(),
            "days": (r.repair_date - r.accept_date).days if r.accept_date else None,
            "model": model_name(), "prompt_version": version}
    try:
        raw, secs, _ = ask(r, version, lang)
    except LLMError as e:
        return ReplayResult(status="error", reason="llmDown", reason_args={"err": str(e)}, **base)
    _, src, ks = material(r, lang)
    d = board.load_def(r.model)
    on_board = {p["ref"] for p in d["parts"] if p["ref"]} if d else set()
    res = ReplayResult(status="ok", steps=build(raw, r, src, ks, on_board, lang), seconds=secs, **base)
    _cache[key] = res
    return res
