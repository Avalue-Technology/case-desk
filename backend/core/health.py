import time
from collections.abc import Callable
from typing import Literal

from fastapi import APIRouter
from psycopg import sql
from pydantic import BaseModel

from backend.core.db import demo_schema, demo_table, own_schema, pg_connect
from backend.core.llm import available_models, model_name

router = APIRouter()

Level = Literal["ok", "warn", "error"]

class Check(BaseModel):
    key: str
    level: Level
    ms: int
    detail: str
    args: dict[str, str | int] = {}

class HealthResp(BaseModel):
    checks: list[Check]

Detail = tuple[Level, str, dict[str, str | int]]

def _demo_data() -> Detail:
    with pg_connect() as conn:
        row = conn.execute(sql.SQL("SELECT COUNT(*) FROM {t}").format(t=demo_table("service_ticket"))).fetchone()
    n = row[0] if row else 0
    return "ok", "rows", {"schema": demo_schema(), "n": n}

def _own_schema() -> Detail:
    with pg_connect() as conn:
        row = conn.execute("SELECT 1 FROM information_schema.schemata WHERE schema_name = %s", (own_schema(),)).fetchone()
    if row is None:
        return "warn", "ownMissing", {"schema": own_schema()}
    return "ok", "ownReady", {"schema": own_schema()}

def _llm() -> Detail:
    ids = available_models()
    if model_name() not in ids:
        return "error", "modelMissing", {"model": model_name()}
    return "ok", "modelReady", {"model": model_name()}

CHECKS: list[tuple[str, Callable[[], Detail]]] = [
    ("demo", _demo_data),
    ("own", _own_schema),
    ("llm", _llm),
]

@router.get("/api/health")
def health() -> HealthResp:
    out: list[Check] = []
    for key, fn in CHECKS:
        t0 = time.perf_counter()
        args: dict[str, str | int] = {}
        try:
            level, detail, args = fn()
        except Exception as e:
            level, detail, args = "error", "raw", {"text": f"{type(e).__name__}: {str(e)[:160]}"}
        out.append(
            Check(key=key, level=level, ms=int((time.perf_counter() - t0) * 1000), detail=detail, args=args)
        )
    return HealthResp(checks=out)
