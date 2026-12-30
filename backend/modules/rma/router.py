from fastapi import APIRouter, HTTPException

from backend.modules.ae import repo as ae_repo
from backend.core.lang import DEFAULT
from backend.modules.rma import board, digest as digest_mod, leads as leads_mod, replay as replay_mod, repo

router = APIRouter(prefix="/api/rma")

@router.get("/rmas")
def rmas() -> list[repo.RmaRow]:
    return repo.list_rmas()

@router.get("/rmas/{rma_id}")
def rma(rma_id: str) -> ae_repo.Rma:
    r = ae_repo.get_rma(rma_id)
    if r is None:
        raise HTTPException(404, f"找不到 RMA {rma_id}")
    return r

@router.get("/rmas/{rma_id}/board")
def rma_board(rma_id: str, widen: bool = False) -> board.BoardView | None:
    r = ae_repo.get_rma(rma_id)
    if r is None:
        raise HTTPException(404, f"找不到 RMA {rma_id}")
    mine = {p.location for p in r.parts if p.location}
    return board.board_view(r.model, mine, r.trouble_code, widen, pending=not r.repair_date)

@router.get("/rmas/{rma_id}/digest")
def rma_digest(rma_id: str, lang: str = DEFAULT, refresh: bool = False) -> digest_mod.DigestResult:
    r = ae_repo.get_rma(rma_id)
    if r is None:
        raise HTTPException(404, f"找不到 RMA {rma_id}")
    return digest_mod.digest(r, lang, refresh)

@router.get("/rmas/{rma_id}/leads")
def rma_leads(rma_id: str, lang: str = DEFAULT, refresh: bool = False,
              widen: bool = False) -> leads_mod.LeadsResult:
    r = ae_repo.get_rma(rma_id)
    if r is None:
        raise HTTPException(404, f"找不到 RMA {rma_id}")
    return leads_mod.leads(r, lang, refresh, widen)

@router.get("/rmas/{rma_id}/stage")
def rma_stage(rma_id: str) -> replay_mod.Stage:
    r = ae_repo.get_rma(rma_id)
    if r is None:
        raise HTTPException(404, f"找不到 RMA {rma_id}")
    return replay_mod.stage(r.model)

@router.get("/rmas/{rma_id}/replay")
def rma_replay(rma_id: str, lang: str = DEFAULT, refresh: bool = False) -> replay_mod.ReplayResult:
    r = ae_repo.get_rma(rma_id)
    if r is None:
        raise HTTPException(404, f"找不到 RMA {rma_id}")
    return replay_mod.replay(r, lang, refresh)
