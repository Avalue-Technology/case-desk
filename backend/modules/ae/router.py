from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from backend.modules.ae import card as card_mod
from backend.modules.ae import repo
from backend.core.lang import DEFAULT
from backend.modules.ae.related import (RelatedResult, RelatedRmaResult,
                                        find_related, find_related_rma, series_prefix)
from backend.modules.ae.summary import SummaryResult, summarize

router = APIRouter(prefix="/api/ae")

@router.get("/people")
def people() -> list[repo.AePerson]:
    return repo.list_people()

@router.get("/tickets")
def tickets() -> list[repo.TicketRow]:
    return repo.list_open_tickets()

def _ticket_or_404(ticket_id: str) -> repo.Ticket:
    t = repo.get_ticket(ticket_id)
    if t is None:
        raise HTTPException(404, f"找不到 ticket {ticket_id}")
    return t

@router.get("/tickets/{ticket_id}")
def ticket(ticket_id: str) -> repo.Ticket:
    return _ticket_or_404(ticket_id)

@router.get("/tickets/{ticket_id}/related")
def related(ticket_id: str) -> RelatedResult:
    return find_related(_ticket_or_404(ticket_id))

@router.get("/tickets/{ticket_id}/related-rma")
def related_rma(ticket_id: str) -> RelatedRmaResult:
    return find_related_rma(_ticket_or_404(ticket_id))

@router.get("/rmas/{rma_id}")
def rma(rma_id: str) -> repo.Rma:
    r = repo.get_rma(rma_id)
    if r is None:
        raise HTTPException(404, f"找不到 RMA {rma_id}")
    return r

class PastCount(BaseModel):

    level: str
    value: str
    tickets: int
    rmas: int

@router.post("/past-counts")
def past_counts(ids: list[str]) -> dict[str, PastCount]:
    rows = {t.id: t for t in repo.list_open_tickets() if t.id in set(ids)}
    models = sorted({t.model for t in rows.values() if t.model})
    series = sorted({p for m in models if (p := series_prefix(m))})
    tm, rm = repo.ticket_counts("model", models), repo.rma_counts("model", models)
    ts, rs = repo.ticket_counts("series", series), repo.rma_counts("series", series)

    out: dict[str, PastCount] = {}
    for tid in ids:
        t = rows.get(tid)
        if t is None or not t.model:
            out[tid] = PastCount(level="none", value="", tickets=0, rmas=0)
            continue
        nt, nr = tm.get(t.model, 0) - 1, rm.get(t.model, 0)
        if nt > 0 or nr > 0:
            out[tid] = PastCount(level="model", value=t.model, tickets=max(nt, 0), rmas=nr)
            continue
        p = series_prefix(t.model)
        nt, nr = (ts.get(p, 0) - 1, rs.get(p, 0)) if p else (0, 0)
        if nt > 0 or nr > 0:
            out[tid] = PastCount(level="series", value=p, tickets=max(nt, 0), rmas=nr)
        else:
            out[tid] = PastCount(level="empty", value=t.model, tickets=0, rmas=0)
    return out

@router.get("/tickets/{ticket_id}/summary")
def summary(ticket_id: str, refresh: bool = False, lang: str = DEFAULT) -> SummaryResult:
    return summarize(_ticket_or_404(ticket_id), refresh, lang)

@router.get("/tickets/{ticket_id}/card")
def card(ticket_id: str, refresh: bool = False, generate: bool = False,
         lang: str = DEFAULT) -> card_mod.CardResult:
    _ticket_or_404(ticket_id)
    return card_mod.build(ticket_id, refresh, generate or refresh, lang)
