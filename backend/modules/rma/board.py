import functools
import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel

from backend.modules.rma.related import CLASS_OF
from backend.scripts.render_board import hotspots, render

MIN_ROWS = 4

Scope = Literal["small", "big", "model"]

DEF_DIR = Path(__file__).resolve().parents[3] / "backend" / "data" / "boards"

class BoardSpot(BaseModel):

    ref: str
    name: str
    spec: str
    action: str
    action_label: str
    count: int
    part_nos: list[str]
    descs: list[str]
    part_ns: list[int]
    rma_ids: list[str]
    mine: bool

class BoardView(BaseModel):
    model: str
    form_factor: str
    size_mm: list[float]
    svg: str
    spots: list[BoardSpot]
    total: int
    cases: int
    top: str
    scope: Scope = "model"
    scope_label: str = ""
    symptom: str = ""
    model_total: int = 0
    thin: bool = False
    pending: bool = False

@functools.lru_cache(maxsize=8)
def load_def(model: str) -> dict | None:
    f = DEF_DIR / f"{model}.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else None

def codes_in(big: str, small: str = "") -> list[str]:
    return [c for c, (b, s) in CLASS_OF.items() if b == big and (not small or s == small)]

def pick(model: str, trouble_code: str, widen: bool) -> tuple[Scope, str, dict[str, dict]]:
    big, small = CLASS_OF.get(trouble_code, ("", ""))
    if not widen and big:
        for scope, label, codes in (("small", f"{big} / {small}", codes_in(big, small)),
                                    ("big", big, codes_in(big))):
            if not codes:
                continue
            hot = hotspots(model, codes)
            if sum(h["n"] for h in hot.values()) >= MIN_ROWS:
                return scope, label, hot
    return "model", "", hotspots(model)

def board_view(model: str, mine: set[str] | None = None, trouble_code: str = "",
               widen: bool = False, pending: bool = False) -> BoardView | None:
    board = load_def(model)
    if board is None:
        return None
    mine = mine or set()
    scope, label, hot = pick(model, trouble_code, widen)
    acts = board["action_by_kind"]

    spots = []
    for pt in board["parts"]:
        if pt.get("fixed") or not pt["ref"]:
            continue
        h = hot.get(pt["ref"])
        a = acts[pt["kind"]]
        spots.append(BoardSpot(
            ref=pt["ref"], name=pt["name"], spec=pt.get("spec") or "",
            action=a["code"], action_label=a["label"],
            count=h["n"] if h else 0,
            part_nos=h["parts"] if h else [],
            descs=h["descs"] if h else [],
            part_ns=h["part_ns"] if h else [],
            rma_ids=h["rmas"] if h else [],
            mine=pt["ref"] in mine,
        ))
    spots.sort(key=lambda s: (-s.count, s.ref))

    model_total = sum(h["n"] for h in hotspots(model).values())
    return BoardView(
        model=model, form_factor=board["form_factor"], size_mm=board["size_mm"],
        svg=render(board, hot, mine), spots=spots,
        total=sum(s.count for s in spots),
        cases=len({r for s in spots for r in s.rma_ids}),
        top=spots[0].ref if spots and spots[0].count else "",
        scope=scope, scope_label=label,
        symptom=" / ".join(c for c in CLASS_OF.get(trouble_code, ("", "")) if c),
        model_total=model_total,
        thin=model_total < MIN_ROWS,
        pending=pending,
    )
