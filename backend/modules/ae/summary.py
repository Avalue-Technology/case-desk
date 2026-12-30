import re
from datetime import datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel

from backend.core.llm import JsonObject, LLMError, chat_json, model_name
from backend.modules.ae import repo
from backend.core.lang import DEFAULT, cap, norm
from backend.modules.ae.related import (Evidence, RelatedResult, RelatedRmaResult,
                                        evidence, find_related, find_related_rma,
                                        lead_index, point_score, source_scores)

PROMPTS: dict[str, str] = {
    "zh-TW": "review_summary.v3",
    "en": "review_summary.en.v2",
}

def prompt_version(lang: str) -> str:
    return PROMPTS[norm(lang)]

def _prompt_file(lang: str) -> Path:
    return Path(__file__).resolve().parents[2] / "prompts" / f"{prompt_version(lang)}.md"

MAX_POINTS = 3
_LEAD_ID = re.compile(r"^\s*(?:TCK-[0-9A-Z]+-\d+\s*[、,，:：]?\s*)+")
TEXT_CAP = 900

SectionKey = Literal["handle", "similar", "repair", "ask"]
SECTIONS: list[SectionKey] = ["handle", "similar", "repair", "ask"]

class Point(BaseModel):
    text: str
    sources: list[str]
    score: int = 0
    lead: bool = False

class Section(BaseModel):
    key: SectionKey
    points: list[Point]

class SummaryResult(BaseModel):
    status: Literal["ok", "skipped", "error"]
    reason: str = ""
    reason_args: dict[str, str] = {}
    sections: list[Section]
    ref_ids: list[str]
    rma_ids: list[str] = []
    evidence: Evidence | None = None
    dropped: int
    model: str
    prompt_version: str
    seconds: float
    generated_at: datetime

def _system_prompt(lang: str) -> str:
    text = _prompt_file(lang).read_text(encoding="utf-8")
    return text.split("\n---\n", 1)[1].strip()

WORDS: dict[str, dict[str, str]] = {
    "zh-TW": {"cut": "…（後略）", "own_h": "## 本張 ticket", "own": "本張", "model": "機種",
              "cat": "案件型態", "status": "狀態", "desc": "案件內容", "notes": "紀錄", "none": "（無）",
              "rel_h": "## 相關 ticket（{scope}，共 {n} 張）", "same_model": "同機種", "same_series": "同系列",
              "rma_h": "## 相關 RMA（{scope}，共 {n} 張）", "rma_none": "## 相關 RMA：無",
              "code": "不良代碼", "sym": "客戶描述", "ident": "研判", "cause": "真因",
              "fix": "處置", "parts": "換掉的零件", "nopart": "沒有換料", "oow": "已過保",
              "round2": "二次返修"},
    "en": {"cut": "…(truncated)", "own_h": "## This ticket", "own": "this", "model": "Model",
           "cat": "Case type", "status": "Status", "desc": "Case description", "notes": "Notes",
           "none": "(none)", "rel_h": "## Related tickets ({scope}, {n} in total)",
           "same_model": "same model", "same_series": "same series",
           "rma_h": "## Related RMAs ({scope}, {n} in total)", "rma_none": "## Related RMAs: none",
           "code": "Trouble code", "sym": "Customer report", "ident": "Diagnosis",
           "cause": "Root cause", "fix": "Repair action", "parts": "Parts replaced",
           "nopart": "no parts replaced", "oow": "out of warranty", "round2": "second repair"},
}

def _cap(text: str, w: dict[str, str]) -> str:
    text = text.strip()
    return text[:TEXT_CAP] + w["cut"] if len(text) > TEXT_CAP else text

def _block(t: repo.Ticket, label: str, w: dict[str, str], prog: str = "") -> str:
    cat = " / ".join(x for x in (t.category, t.category_name) if x)
    out = (f"[{t.id}] ({label}) {w['model']} {t.model} | {w['cat']} {cat} | {w['status']} {t.status}\n"
           f"{w['desc']}:\n{_cap(prog or t.work_description, w) or w['none']}")
    if t.notes.strip():
        out += f"\n{w['notes']}:\n{_cap(t.notes, w)}"
    return out

def _rma_block(r: repo.Rma, label: str, w: dict[str, str]) -> str:
    flags = "".join(f" | {w[k]}" for k, on in
                    (("oow", r.out_of_warranty), ("round2", r.repair_round > 1)) if on)
    out = [f"[{r.id}] ({label}) {w['model']} {r.model} | {w['code']} {r.trouble_code}"
           f" | {w['status']} {r.status}{flags}"]
    for key, val in (("sym", r.problem_description), ("ident", r.identification_result),
                     ("cause", r.root_cause), ("fix", r.repair_status)):
        if val.strip():
            out.append(f"{w[key]}: {_cap(val, w)}")
    if r.parts:
        out.append(w["parts"] + ": " + "；".join(
            f"{p.location} {p.part_no} {p.description}".strip() for p in r.parts))
    else:
        out.append(f"{w['parts']}: {w['nopart']}")
    return "\n".join(out)

def _material(t: repo.Ticket, rel: RelatedResult, rma: RelatedRmaResult, lang: str) -> str:
    w = WORDS[norm(lang)]
    scope = (f"{w['same_model']} {t.model}" if rel.scope == "model"
             else f"{w['same_model']} {t.model} + {w['same_series']} {rel.series_prefix}")
    prog = repo.progress_text([t.id] + [i.ticket.id for i in rel.items])
    parts = [w["own_h"], _block(t, w["own"], w, prog.get(t.id, "")),
             w["rel_h"].format(scope=scope, n=len(rel.items))]
    parts += [_block(i.ticket, w["same_model"] if i.scope == "model" else w["same_series"], w,
                     prog.get(i.ticket.id, ""))
              for i in rel.items]
    if rma.items:
        rscope = (f"{w['same_model']} {t.model}" if rma.scope == "model"
                  else f"{w['same_model']} {t.model} + {w['same_series']} {rma.series_prefix}")
        parts.append(w["rma_h"].format(scope=rscope, n=len(rma.items)))
        parts += [_rma_block(i.rma, w["same_model"] if i.scope == "model" else w["same_series"], w)
                  for i in rma.items]
    else:
        parts.append(w["rma_none"])
    return "\n\n".join(parts)

def _schema(own_id: str, ref_ids: list[str], rma_ids: list[str], lang: str) -> JsonObject:
    def section(ids: list[str]) -> JsonObject:
        return {
            "type": "array",
            "maxItems": MAX_POINTS,
            "items": {
                "type": "object",
                "properties": {
                    "text": {"type": "string", "maxLength": cap(120, lang)},
                    "sources": {"type": "array", "minItems": 1, "maxItems": 4, "items": {"type": "string", "enum": ids}},
                },
                "required": ["text", "sources"],
            },
        }

    every = [own_id, *ref_ids, *rma_ids]
    props = {"handle": section(every), "similar": section(ref_ids), "ask": section(every)}
    if rma_ids:
        props["repair"] = section(rma_ids)
    return {"type": "object", "properties": props, "required": list(props)}

def _validate(raw: JsonObject, own_id: str, ref_ids: list[str],
              rma_ids: list[str]) -> tuple[list[Section], int]:
    dropped = 0
    out: list[Section] = []
    for key in SECTIONS:
        if key == "similar":
            allowed = set(ref_ids)
        elif key == "repair":
            allowed = set(rma_ids)
        else:
            allowed = {own_id, *ref_ids, *rma_ids}
        points: list[Point] = []
        items = raw.get(key)
        for item in items if isinstance(items, list) else []:
            if not isinstance(item, dict):
                dropped += 1
                continue
            text = _LEAD_ID.sub("", str(item.get("text", ""))).strip()
            srcs = item.get("sources")
            ids = list(dict.fromkeys(s for s in (srcs if isinstance(srcs, list) else []) if s in allowed))
            if not text or not ids:
                dropped += 1
                continue
            points.append(Point(text=text, sources=ids))
        out.append(Section(key=key, points=points[:MAX_POINTS]))
    return out, dropped

def _mark_lead(sections: list[Section], rel: RelatedResult, rma: RelatedRmaResult) -> None:
    scores = source_scores(rel, rma)
    for sec in sections:
        for p in sec.points:
            p.score = point_score(p.sources, scores)
        if sec.key == "handle":
            idx = lead_index([p.sources for p in sec.points], scores)
            if idx is not None:
                sec.points[idx].lead = True

def _result(status: Literal["ok", "skipped", "error"], lang: str, reason: str = "",
            reason_args: dict[str, str] | None = None, sections: list[Section] | None = None,
            ref_ids: list[str] | None = None, dropped: int = 0, seconds: float = 0.0,
            rma_ids: list[str] | None = None, ev: Evidence | None = None) -> SummaryResult:
    return SummaryResult(
        status=status, reason=reason, reason_args=reason_args or {}, sections=sections or [],
        ref_ids=ref_ids or [], rma_ids=rma_ids or [], evidence=ev,
        dropped=dropped, model=model_name(),
        prompt_version=prompt_version(lang), seconds=seconds, generated_at=datetime.now(),
    )

_cache: dict[tuple[str, str], SummaryResult] = {}

def summarize(t: repo.Ticket, refresh: bool = False, lang: str = DEFAULT) -> SummaryResult:
    lang = norm(lang)
    key = (t.id, prompt_version(lang))
    if not refresh and key in _cache:
        return _cache[key]

    if not (repo.progress_text([t.id]).get(t.id, "").strip()
            or t.work_description.strip() or t.notes.strip()):
        return _result("skipped", lang, "skipNoDesc")
    rel = find_related(t)
    rma = find_related_rma(t)
    if not rel.items and not rma.items:
        return _result("skipped", lang, "skipNoRelated")

    ref_ids = [i.ticket.id for i in rel.items]
    rma_ids = [i.rma.id for i in rma.items]
    ev = evidence(rel, rma)
    messages = [{"role": "system", "content": _system_prompt(lang)},
                {"role": "user", "content": _material(t, rel, rma, lang)}]
    try:
        raw, secs = chat_json(messages, _schema(t.id, ref_ids, rma_ids, lang), max_tokens=2200)
    except LLMError as e:
        return _result("error", lang, "llmDown", {"err": str(e)},
                       ref_ids=ref_ids, rma_ids=rma_ids, ev=ev)

    sections, dropped = _validate(raw, t.id, ref_ids, rma_ids)
    _mark_lead(sections, rel, rma)
    res = _result("ok", lang, sections=sections, ref_ids=ref_ids, rma_ids=rma_ids,
                  ev=ev, dropped=dropped, seconds=secs)
    _cache[key] = res
    return res
