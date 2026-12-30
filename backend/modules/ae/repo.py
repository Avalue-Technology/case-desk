from datetime import date, datetime

from psycopg import sql
from pydantic import BaseModel

from backend.core.case_types import CaseType, completion_due, lookup
from backend.core.db import demo_table, pg_connect

CLOSED_STATUS = "Closed"

T = demo_table("service_ticket")

class AePerson(BaseModel):
    name: str
    open_count: int
    total_count: int

class TicketRow(BaseModel):

    id: str
    model: str
    category: str
    category_name: str
    status: str
    reported_on: datetime | None
    account: str

class Ticket(TicketRow):

    case_type: CaseType | None = None
    completion_due: date | None = None

    subject: str
    contact: str
    erp_material: str
    rma_id: str
    cfqr_id: str
    processor: str
    work_description: str
    notes: str
    progress: list["Progress"] = []

class Progress(BaseModel):

    happened_on: date
    actor: str
    status_after: str
    body: str

def _s(v: object) -> str:
    return "" if v is None else str(v)

_ROW_COLS = sql.SQL(
    "id, model, service_category, service_category_name, ticket_status, reported_on, account"
)
_FULL_COLS = sql.SQL(
    "id, model, service_category, service_category_name, ticket_status, reported_on, account,"
    " subject, contact, erp_material, rma_id, cfqr_id, processor_party_name, work_description, notes"
)

def _row(r: tuple[object, ...]) -> TicketRow:
    return TicketRow(
        id=_s(r[0]), model=_s(r[1]), category=_s(r[2]), category_name=_s(r[3]), status=_s(r[4]),
        reported_on=r[5] if isinstance(r[5], datetime) else None, account=_s(r[6]),
    )

def _full(r: tuple[object, ...]) -> Ticket:
    base = _row(r)
    ct = lookup(base.category_name)
    return Ticket(
        **base.model_dump(), subject=_s(r[7]), contact=_s(r[8]), erp_material=_s(r[9]), rma_id=_s(r[10]),
        cfqr_id=_s(r[11]), processor=_s(r[12]), work_description=_s(r[13]), notes=_s(r[14]),
        case_type=ct, completion_due=completion_due(base.reported_on.date() if base.reported_on else None, ct),
    )

def list_people() -> list[AePerson]:
    q = sql.SQL(
        """SELECT processor_party_name,
                  COUNT(*) FILTER (WHERE ticket_status = ANY(%s)),
                  COUNT(*)
             FROM {t}
            WHERE COALESCE(processor_party_name, '') <> ''
            GROUP BY 1
            ORDER BY 1"""
    ).format(t=T)
    with pg_connect() as conn:
        rows = conn.execute(q, (CLOSED_STATUS,)).fetchall()
    return [AePerson(name=_s(r[0]), open_count=int(_s(r[1])), total_count=int(_s(r[2]))) for r in rows]

def list_open_tickets() -> list[TicketRow]:
    q = sql.SQL(
        "SELECT {cols} FROM {t} WHERE ticket_status <> %s ORDER BY reported_on DESC NULLS LAST, id"
    ).format(cols=_ROW_COLS, t=T)
    with pg_connect() as conn:
        rows = conn.execute(q, (CLOSED_STATUS,)).fetchall()
    return [_row(r) for r in rows]

def get_ticket(ticket_id: str) -> Ticket | None:
    q = sql.SQL("SELECT {cols} FROM {t} WHERE id = %s").format(cols=_FULL_COLS, t=T)
    pq = sql.SQL("SELECT happened_on, actor, status_after, body FROM {t} "
                 "WHERE ticket_id = %s ORDER BY happened_on, id").format(t=PROGRESS_T)
    with pg_connect() as conn:
        r = conn.execute(q, (ticket_id,)).fetchone()
        if not r:
            return None
        t = _full(r)
        t.progress = [Progress(happened_on=d, actor=a, status_after=s, body=b)
                      for d, a, s, b in conn.execute(pq, (ticket_id,)).fetchall()]
    return t

def tickets_by_model(model: str, exclude_id: str) -> list[Ticket]:
    q = sql.SQL("SELECT {cols} FROM {t} WHERE model = %s AND id <> %s").format(cols=_FULL_COLS, t=T)
    with pg_connect() as conn:
        rows = conn.execute(q, (model, exclude_id)).fetchall()
    return [_full(r) for r in rows]

def tickets_by_model_prefix(prefix: str, exclude_model: str) -> list[Ticket]:
    q = sql.SQL("SELECT {cols} FROM {t} WHERE model LIKE %s AND model <> %s").format(cols=_FULL_COLS, t=T)
    with pg_connect() as conn:
        rows = conn.execute(q, (prefix.replace("%", r"\%").replace("_", r"\_") + "%", exclude_model)).fetchall()
    return [_full(r) for r in rows]

R = demo_table("rma")
RP = demo_table("rma_part")

class RmaPart(BaseModel):
    location: str
    part_no: str
    description: str
    qty: int
    action_code: str

class Rma(BaseModel):

    id: str
    model: str
    material: str
    barcode: str
    status: str
    trouble_code: str
    accept_date: date | None
    repair_date: date | None
    out_of_warranty: bool
    doa: bool
    repair_round: int
    problem_description: str
    identification_result: str
    root_cause: str
    repair_status: str
    cause_of_malfunction: str
    attached_description: str = ""
    ticket_id: str = ""
    customer_name: str = ""
    warranty_date: date | None = None
    engineer: str = ""
    function_test: str = ""
    parts: list[RmaPart] = []

_RMA_COLS = sql.SQL(
    "rma_id, model, material, barcode, rma_status, trouble_code, accept_date, repair_date,"
    " out_of_warranty, doa, repair_round, problem_description, identification_result,"
    " root_cause, repair_status, cause_of_malfunction, attached_description,"
    " ticket_id, customer_name, warranty_date, engineer, function_test"
)

def _rma(r: tuple[object, ...]) -> Rma:
    return Rma(
        id=_s(r[0]), model=_s(r[1]), material=_s(r[2]), barcode=_s(r[3]), status=_s(r[4]),
        trouble_code=_s(r[5]), accept_date=r[6] if isinstance(r[6], date) else None,
        repair_date=r[7] if isinstance(r[7], date) else None, out_of_warranty=bool(r[8]),
        doa=bool(r[9]), repair_round=int(_s(r[10]) or 1), problem_description=_s(r[11]),
        identification_result=_s(r[12]), root_cause=_s(r[13]), repair_status=_s(r[14]),
        cause_of_malfunction=_s(r[15]), attached_description=_s(r[16]),
        ticket_id=_s(r[17]), customer_name=_s(r[18]),
        warranty_date=r[19] if isinstance(r[19], date) else None, engineer=_s(r[20]),
        function_test=_s(r[21]),
    )

def _attach_parts(conn: object, rmas: list[Rma]) -> list[Rma]:
    if not rmas:
        return rmas
    q = sql.SQL("SELECT rma_id, location, part_no, material_description, qty, action_code"
                " FROM {t} WHERE rma_id = ANY(%s) ORDER BY rma_id, id").format(t=RP)
    by_id: dict[str, list[RmaPart]] = {}
    for row in conn.execute(q, ([x.id for x in rmas],)).fetchall():
        by_id.setdefault(_s(row[0]), []).append(RmaPart(
            location=_s(row[1]), part_no=_s(row[2]), description=_s(row[3]),
            qty=int(_s(row[4]) or 1), action_code=_s(row[5])))
    for x in rmas:
        x.parts = by_id.get(x.id, [])
    return rmas

def get_rma(rma_id: str) -> Rma | None:
    q = sql.SQL("SELECT {c} FROM {t} WHERE rma_id = %s").format(c=_RMA_COLS, t=R)
    with pg_connect() as conn:
        row = conn.execute(q, (rma_id,)).fetchone()
        return _attach_parts(conn, [_rma(row)])[0] if row else None

def rmas_by_model(model: str, limit: int = 40) -> list[Rma]:
    q = sql.SQL("SELECT {c} FROM {t} WHERE model = %s"
                " ORDER BY accept_date DESC NULLS LAST, rma_id LIMIT %s").format(c=_RMA_COLS, t=R)
    with pg_connect() as conn:
        rows = conn.execute(q, (model, limit)).fetchall()
        return _attach_parts(conn, [_rma(r) for r in rows])

def rmas_by_material(material: str, limit: int = 40) -> list[Rma]:
    q = sql.SQL("SELECT {c} FROM {t} WHERE material = %s"
                " ORDER BY accept_date DESC NULLS LAST, rma_id LIMIT %s").format(c=_RMA_COLS, t=R)
    with pg_connect() as conn:
        rows = conn.execute(q, (material, limit)).fetchall()
        return _attach_parts(conn, [_rma(r) for r in rows])

def rmas_by_model_prefix(prefix: str, exclude_model: str, limit: int = 40) -> list[Rma]:
    like = prefix.replace("%", r"\%").replace("_", r"\_") + "%"
    q = sql.SQL("SELECT {c} FROM {t} WHERE model LIKE %s AND model <> %s"
                " ORDER BY accept_date DESC NULLS LAST, rma_id LIMIT %s").format(c=_RMA_COLS, t=R)
    with pg_connect() as conn:
        rows = conn.execute(q, (like, exclude_model, limit)).fetchall()
        return _attach_parts(conn, [_rma(r) for r in rows])

def _count_by(table: sql.Composed | sql.Identifier, col: str, level: str,
              values: list[str]) -> dict[str, int]:
    if not values:
        return {}
    if level == "model":
        q = sql.SQL("SELECT {c}, count(*) FROM {t} WHERE {c} = ANY(%s) GROUP BY 1").format(
            c=sql.Identifier(col), t=table)
        args: tuple[object, ...] = (values,)
    else:
        q = sql.SQL("SELECT split_part({c}, '-', 1) || '-', count(*) FROM {t}"
                    " WHERE split_part({c}, '-', 1) || '-' = ANY(%s) GROUP BY 1").format(
            c=sql.Identifier(col), t=table)
        args = (values,)
    with pg_connect() as conn:
        return {_s(r[0]): int(_s(r[1])) for r in conn.execute(q, args).fetchall()}

def ticket_counts(level: str, values: list[str]) -> dict[str, int]:
    return _count_by(T, "model", level, values)

def rma_counts(level: str, values: list[str]) -> dict[str, int]:
    return _count_by(R, "model", level, values)

PROGRESS_T = demo_table("ticket_progress")

def progress_text(ticket_ids: list[str]) -> dict[str, str]:
    if not ticket_ids:
        return {}
    q = sql.SQL("SELECT ticket_id, happened_on, actor, body FROM {t} "
                "WHERE ticket_id = ANY(%s) ORDER BY ticket_id, happened_on, id").format(t=PROGRESS_T)
    out: dict[str, list[str]] = {}
    with pg_connect() as conn:
        for tid, day, actor, body in conn.execute(q, (list(ticket_ids),)).fetchall():
            out.setdefault(tid, []).append(f"{day:%m/%d} [{actor}] {body}")
    return {k: "\n".join(v) for k, v in out.items()}
