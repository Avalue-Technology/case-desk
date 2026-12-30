import psycopg
from psycopg import sql

from backend.core.env import ENV

def demo_schema() -> str:
    return ENV.get("DEMO_DATA_SCHEMA") or "enterprise"

def own_schema() -> str:
    return ENV.get("CASEDESK_DB_SCHEMA") or "case_desk"

def demo_table(name: str) -> sql.Identifier:
    return sql.Identifier(demo_schema(), name)

def own_table(name: str) -> sql.Identifier:
    return sql.Identifier(own_schema(), name)

def pg_connect(read_only: bool = True, timeout: int = 10) -> psycopg.Connection[tuple[object, ...]]:
    conn = psycopg.connect(
        host=ENV["PG_HOST"],
        port=int(ENV.get("PG_PORT") or "5432"),
        dbname=ENV["PG_DATABASE"],
        user=ENV["PG_USERNAME"],
        password=ENV["PG_PASSWORD"],
        connect_timeout=timeout,
    )
    conn.read_only = read_only
    return conn
