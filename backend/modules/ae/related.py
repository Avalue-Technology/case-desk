import re
from typing import Literal

from pydantic import BaseModel

from backend.modules.ae import repo

TOP_N = 8
MIN_SAME_MODEL = 3
KEYWORD_CAP = 5

_STOP = {
    "with", "from", "that", "this", "have", "were", "been", "will", "into", "after", "before", "unit",
    "units", "customer", "issue", "check", "checked", "checking", "started", "initial", "received",
    "waiting", "provided", "pending", "update", "updated", "confirmed", "verified", "request",
    "requested", "support", "testing", "tested", "test", "sent", "need", "needs", "also", "still",
    "further", "proceed", "full", "application", "reported", "opened", "ticket", "requires", "required",
    "awaiting", "data", "review", "reviewed", "feedback", "client", "provide", "shared", "sample", "samples", "using", "used", "their", "they", "them", "when", "then", "than",
}

def keywords(text: str, model: str) -> set[str]:
    words = {w.lower() for w in re.findall(r"[A-Za-z][A-Za-z0-9.+_-]{3,}", text)}
    model_parts = {p.lower() for p in re.split(r"[-\s]", model) if p}
    return {w.strip(".-_") for w in words} - _STOP - model_parts - {model.lower()}

def series_prefix(model: str) -> str:
    head, sep, _ = model.partition("-")
    return head + sep if sep else ""

class RelatedItem(BaseModel):
    ticket: repo.Ticket
    score: int
    matched: list[str]
    same_category_name: bool
    scope: Literal["model", "series"]

class RelatedResult(BaseModel):
    scope: Literal["model", "series"]
    series_prefix: str
    same_model_count: int
    series_count: int
    items: list[RelatedItem]

def find_related(t: repo.Ticket) -> RelatedResult:
    kw = keywords(t.work_description + " " + t.subject, t.model)
    same = repo.tickets_by_model(t.model, t.id)
    pool: list[tuple[repo.Ticket, Literal["model", "series"]]] = [(x, "model") for x in same]
    series: list[repo.Ticket] = []
    scope: Literal["model", "series"] = "model"
    prefix = series_prefix(t.model)
    if len(same) < MIN_SAME_MODEL and prefix:
        series = repo.tickets_by_model_prefix(prefix, t.model)
        pool += [(x, "series") for x in series]
        scope = "series"

    items: list[RelatedItem] = []
    for x, sc in pool:
        matched = sorted(kw & keywords(x.work_description + " " + x.subject, x.model))
        same_cn = bool(t.category_name) and x.category_name == t.category_name
        score = (3 if same_cn else 0) + (1 if x.category == t.category else 0)
        score += min(len(matched), KEYWORD_CAP) + (1 if x.status == "Closed" else 0)
        score += 2 if sc == "model" else 0
        items.append(RelatedItem(ticket=x, score=score, matched=matched, same_category_name=same_cn, scope=sc))
    items.sort(key=lambda i: (-i.score, -(i.ticket.reported_on.timestamp() if i.ticket.reported_on else 0)))

    return RelatedResult(scope=scope, series_prefix=prefix, same_model_count=len(same), series_count=len(series),
                         items=items[:TOP_N])

RMA_TOP_N = 6
RMA_POOL = 40

class RelatedRmaItem(BaseModel):
    rma: repo.Rma
    score: int
    matched: list[str]
    scope: Literal["model", "series"]

class RelatedRmaResult(BaseModel):
    scope: Literal["model", "series"]
    series_prefix: str
    same_model_count: int
    series_count: int
    items: list[RelatedRmaItem]
    own_rma: repo.Rma | None = None

def _rma_text(r: repo.Rma) -> str:
    return " ".join([r.problem_description, r.root_cause, r.repair_status,
                     r.identification_result, r.cause_of_malfunction])

def find_related_rma(t: repo.Ticket) -> RelatedRmaResult:
    own = repo.get_rma(t.rma_id) if t.rma_id else None
    kw = keywords(t.work_description + " " + t.subject, t.model)

    same = [r for r in repo.rmas_by_model(t.model, RMA_POOL) if r.id != t.rma_id]
    pool: list[tuple[repo.Rma, Literal["model", "series"]]] = [(x, "model") for x in same]
    series: list[repo.Rma] = []
    scope: Literal["model", "series"] = "model"
    prefix = series_prefix(t.model)
    if len(same) < MIN_SAME_MODEL and prefix:
        series = [r for r in repo.rmas_by_model_prefix(prefix, t.model, RMA_POOL) if r.id != t.rma_id]
        pool += [(x, "series") for x in series]
        scope = "series"

    items: list[RelatedRmaItem] = []
    for x, sc in pool:
        matched = sorted(kw & keywords(_rma_text(x), x.model))
        score = min(len(matched), KEYWORD_CAP)
        score += 2 if x.parts else 0
        score += 1 if x.repair_status else 0
        score += 2 if sc == "model" else 0
        items.append(RelatedRmaItem(rma=x, score=score, matched=matched, scope=sc))
    items.sort(key=lambda i: (-i.score, -(i.rma.accept_date.toordinal() if i.rma.accept_date else 0)))

    return RelatedRmaResult(scope=scope, series_prefix=prefix, same_model_count=len(same),
                            series_count=len(series), items=items[:RMA_TOP_N], own_rma=own)

SIM_FULL = 3

class Evidence(BaseModel):

    ticket_vol: float
    ticket_ref: float
    rma_vol: float
    rma_ref: float
    ticket_n: int
    ticket_closed: int
    rma_n: int
    rma_parts: int

def _ref(hit: int, total: int, sims: list[int]) -> float:
    if not total:
        return 0.0
    sim = sum(sims) / len(sims) / SIM_FULL if sims else 0.0
    return round(hit / total * 0.6 + min(sim, 1.0) * 0.4, 3)

def evidence(rel: RelatedResult, rma: RelatedRmaResult) -> Evidence:
    tk, rm = rel.items, rma.items
    closed = sum(1 for i in tk if i.ticket.status.startswith("Closed"))
    parts = sum(1 for i in rm if i.rma.parts)
    return Evidence(
        ticket_vol=round(min(len(tk) / TOP_N, 1.0), 3),
        rma_vol=round(min(len(rm) / RMA_TOP_N, 1.0), 3),
        ticket_ref=_ref(closed, len(tk), [len(i.matched) for i in tk]),
        rma_ref=_ref(parts, len(rm), [len(i.matched) for i in rm]),
        ticket_n=len(tk), ticket_closed=closed, rma_n=len(rm), rma_parts=parts,
    )

LEAD_MIN = 8
SIM_CAP = 3

def source_scores(rel: RelatedResult, rma: RelatedRmaResult) -> dict[str, int]:
    out: dict[str, int] = {}
    for i in rel.items:
        out[i.ticket.id] = ((4 if i.ticket.status.startswith("Closed") else 0)
                            + min(len(i.matched), SIM_CAP) + (2 if i.scope == "model" else 0))
    for i in rma.items:
        close = 4 if i.rma.parts else (2 if i.rma.repair_status.strip() else 0)
        out[i.rma.id] = (close + min(len(i.matched), SIM_CAP)
                         + (2 if i.scope == "model" else 0))
    return out

def point_score(sources: list[str], scores: dict[str, int]) -> int:
    ext = [s for s in sources if s in scores]
    if not ext:
        return 0
    return max(scores[s] for s in ext) + (1 if len(ext) >= 2 else 0)

def lead_index(points: list[list[str]], scores: dict[str, int]) -> int | None:
    vals = [point_score(p, scores) for p in points]
    if not vals:
        return None
    top = max(vals)
    return vals.index(top) if top >= LEAD_MIN and vals.count(top) == 1 else None
