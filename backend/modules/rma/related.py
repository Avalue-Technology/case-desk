import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel

from backend.modules.ae import repo
from backend.modules.ae.related import keywords

CODES_PATH = Path(__file__).resolve().parents[3] / "config" / "rma_trouble_codes.json"

_RMA_STOP = {
    "replaced", "replace", "replacement", "component", "components", "defective", "defect",
    "failure", "failed", "restored", "resolve", "resolved", "confirmed", "inspection",
    "verified", "verify", "result", "results", "normal", "unit", "units", "repair", "repaired",
}

MIN_SAME = 5
POOL = 60
TOP_RMA = 8
TOP_TICKET = 4

Scope = Literal["material", "model"]

class RmaRef(BaseModel):
    rma: repo.Rma
    score: int
    matched: list[str]
    same_code: bool
    same_class: bool
    trouble_class: str

class TicketRef(BaseModel):
    ticket: repo.Ticket
    score: int
    matched: list[str]

class RelatedForRma(BaseModel):
    scope: Scope
    material: str
    model: str
    pool_count: int
    rmas: list[RmaRef]
    tickets: list[TicketRef]

def _classes() -> dict[str, tuple[str, str]]:
    raw = json.loads(CODES_PATH.read_text(encoding="utf-8"))["codes"]
    return {c["code"]: (c["big_class"], c["small_class"]) for c in raw}

CLASS_OF = _classes()

def kw(text: str, model: str) -> set[str]:
    return keywords(text, model) - _RMA_STOP

def case_text(r: repo.Rma) -> str:
    return " ".join([r.problem_description, r.identification_result,
                     r.root_cause, r.repair_status, r.cause_of_malfunction])

def _score(own: repo.Rma, x: repo.Rma, words: set[str]) -> RmaRef:
    matched = sorted(words & kw(case_text(x), x.model))
    own_c = CLASS_OF.get(own.trouble_code, ("", ""))
    his_c = CLASS_OF.get(x.trouble_code, ("", ""))
    same_code = bool(x.trouble_code) and x.trouble_code == own.trouble_code
    score = min(len(matched), 4)
    if same_code:
        score += 6
    elif own_c[1] and his_c == own_c:
        score += 4
    elif own_c[0] and his_c[0] == own_c[0]:
        score += 2
    score += 2 if x.parts else 0
    score += 1 if x.repair_status else 0
    return RmaRef(rma=x, score=score, matched=matched, same_code=same_code,
                  same_class=bool(own_c[0]) and his_c[0] == own_c[0],
                  trouble_class=" / ".join(c for c in his_c if c))

def find(own: repo.Rma) -> RelatedForRma:
    words = kw(case_text(own), own.model)

    pool = [x for x in repo.rmas_by_material(own.material, POOL) if x.id != own.id]
    scope: Scope = "material"
    if len(pool) < MIN_SAME:
        pool = [x for x in repo.rmas_by_model(own.model, POOL) if x.id != own.id]
        scope = "model"

    rmas = sorted((_score(own, x, words) for x in pool),
                  key=lambda i: (-i.score, -(i.rma.accept_date.toordinal() if i.rma.accept_date else 0)))

    tickets: list[TicketRef] = []
    for t in repo.tickets_by_model(own.model, own.ticket_id or "-"):
        m = sorted(words & kw(t.work_description + " " + t.subject, t.model))
        if m:
            tickets.append(TicketRef(ticket=t, score=min(len(m), 5) + (1 if t.status.startswith("Closed") else 0),
                                     matched=m))
    tickets.sort(key=lambda i: -i.score)

    return RelatedForRma(scope=scope, material=own.material, model=own.model,
                         pool_count=len(pool), rmas=rmas[:TOP_RMA], tickets=tickets[:TOP_TICKET])
