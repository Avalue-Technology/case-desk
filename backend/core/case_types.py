import json
from datetime import date, timedelta
from pathlib import Path

from pydantic import BaseModel

_FILE = Path(__file__).resolve().parents[2] / "config" / "case_types.json"

class CaseType(BaseModel):
    category: str
    name: str
    desc: str
    default_days: int
    rating: int
    match: str

def _load() -> dict[str, CaseType]:
    raw = json.loads(_FILE.read_text(encoding="utf-8"))
    out: dict[str, CaseType] = {}
    for t in raw.get("types") or []:
        ct = CaseType(category=t["category"], name=t["name"], desc=t.get("desc") or "",
                      default_days=int(t["default_days"]), rating=int(t["rating"]),
                      match=t.get("match") or "")
        for n in t.get("ticket_names") or []:
            if n:
                out.setdefault(n, ct)
    return out

_BY_NAME: dict[str, CaseType] | None = None

def lookup(category_name: str) -> CaseType | None:
    global _BY_NAME
    if _BY_NAME is None:
        _BY_NAME = _load()
    return _BY_NAME.get(category_name or "")

def completion_due(reported_on: date | None, ct: CaseType | None) -> date | None:
    if reported_on is None or ct is None:
        return None
    return reported_on + timedelta(days=ct.default_days)
