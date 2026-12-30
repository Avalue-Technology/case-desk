from datetime import date

from psycopg import sql
from pydantic import BaseModel

from backend.core.db import pg_connect, demo_table
from backend.modules.ae.repo import R, _s

PIPELINE = ["received", "accepted", "dispatched", "repaired", "shipped"]

RP = demo_table("rma_part")

class RmaRow(BaseModel):

    id: str
    model: str
    material: str
    barcode: str
    customer_name: str
    status: str
    trouble_code: str
    accept_date: date | None
    out_of_warranty: bool
    doa: bool
    repair_round: int
    ticket_id: str
    parts: int

_COLS = sql.SQL(
    "r.rma_id, r.model, r.material, r.barcode, r.customer_name, r.rma_status,"
    " r.trouble_code, r.accept_date, r.out_of_warranty, r.doa, r.repair_round, r.ticket_id"
)

def list_rmas() -> list[RmaRow]:
    q = sql.SQL(
        "SELECT {c}, count(p.id) AS parts"
        " FROM {t} r LEFT JOIN {p} p ON p.rma_id = r.rma_id"
        " GROUP BY {c}"
        " ORDER BY r.accept_date DESC NULLS LAST, r.rma_id DESC"
    ).format(c=_COLS, t=R, p=RP)
    with pg_connect() as conn:
        rows = conn.execute(q).fetchall()
    return [
        RmaRow(
            id=_s(r[0]), model=_s(r[1]), material=_s(r[2]), barcode=_s(r[3]),
            customer_name=_s(r[4]), status=_s(r[5]), trouble_code=_s(r[6]),
            accept_date=r[7] if isinstance(r[7], date) else None,
            out_of_warranty=bool(r[8]), doa=bool(r[9]), repair_round=int(_s(r[10]) or 1),
            ticket_id=_s(r[11]), parts=int(r[12] or 0),
        )
        for r in rows
    ]
