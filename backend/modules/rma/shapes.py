import functools
import json
from pathlib import Path
from typing import Literal, get_args

Shape = Literal["server", "box", "panel", "board", "module", "device"]
SHAPES_PATH = Path(__file__).resolve().parents[3] / "config" / "product_shapes.json"
WIDTH, HEIGHT = 800, 520

DARK, BODY, STEEL, LIGHT, GOLD, PCB = "#20262e", "#2f3843", "#8e9aa8", "#aab4bf", "#d9b45a", "#1d4a7c"
_EDGE = f'stroke="{STEEL}" stroke-width="3"'

def _r(x: float, y: float, w: float, h: float, fill: str, more: str = "") -> str:
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" {more}/>'

def _c(x: float, y: float, r: float, fill: str, more: str = "") -> str:
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" {more}/>'

def _led(x: float, y: float) -> str:
    return _c(x, y, 10, "#c83d45", 'class="rp-led"')

def _server() -> str:
    o = ""
    for k in range(2):
        y = 150 + k * 140
        o += _r(110, y, 580, 120, BODY, f'rx="6" {_EDGE}')
        for x, hole in ((82, 97), (688, 703)):
            o += _r(x, y + 8, 30, 104, LIGHT, 'rx="4"') + _c(hole, y + 60, 6, DARK)
        for i in range(8):
            x, dy = 130 + i % 4 * 92, i // 4 * 46
            o += _r(x, y + 16 + dy, 84, 40, DARK, f'rx="3" stroke="{STEEL}" stroke-width="2"')
            o += _r(x + 10, y + 30 + dy, 50, 12, BODY)
        o += "".join(_c(520 + j * 18, y + 30 + i * 28, 6, DARK) for i in range(3) for j in range(6))
        o += _c(660, y + 84, 11, "none", f'stroke="{LIGHT}" stroke-width="4"') + _led(660, y + 34)
    return o

def _box() -> str:
    o = "".join(_r(150 + i * 34, 140, 20, 64, BODY, f'rx="4" {_EDGE}') for i in range(15))
    o += _r(130, 196, 540, 190, BODY, f'rx="10" {_EDGE}') + _r(150, 216, 500, 150, DARK, 'rx="6"')
    o += _c(190, 262, 17, "none", f'stroke="{LIGHT}" stroke-width="4"')
    o += f'<path d="M190 250v12" stroke="{LIGHT}" stroke-width="4"/>' + _led(190, 316)
    for i in range(2):
        o += _r(236 + i * 66, 246, 54, 46, LIGHT, 'rx="3"') + _r(246 + i * 66, 258, 34, 26, DARK)
        o += "".join(_r(250 + i * 66 + j * 6, 258, 3, 12, GOLD) for j in range(5))
        o += _r(504 + i * 68, 246, 56, 32, LIGHT, 'rx="8"')
        o += "".join(_c(514 + i * 68 + j * 9, 257, 2.6, DARK) for j in range(5))
        o += "".join(_c(518 + i * 68 + j * 9, 267, 2.6, DARK) for j in range(4))
    for i in range(4):
        x, y = 380 + i % 2 * 56, 246 + i // 2 * 28
        o += _r(x, y, 44, 18, LIGHT, 'rx="2"') + _r(x + 6, y + 6, 32, 6, "#2f6fc9")
    o += _r(236, 318, 120, 26, LIGHT, 'rx="4"') + _r(242, 324, 108, 14, DARK)
    o += "".join(_r(380 + i * 28, 316, 20, 28, "#278052", 'rx="2"') + _c(390 + i * 28, 330, 5, LIGHT) for i in range(6))
    return o + "".join(_r(x, 340, 34, 46, BODY, f'rx="4" {_EDGE}') for x in (96, 670))

def _panel() -> str:
    o = _r(150, 110, 500, 330, BODY, f'rx="16" {_EDGE}') + _r(176, 136, 448, 264, "#0d2438", 'rx="4"')
    o += _r(176, 136, 448, 34, PCB) + "".join(_r(196 + i * 100, 190, 86, 60, PCB, 'rx="5"') for i in range(3))
    o += '<path d="M200 372l60-44 50 26 70-60 60 34 60-46" fill="none" stroke="#3fd0c9" stroke-width="5"/>'
    o += _r(516, 190, 88, 190, PCB, 'rx="5"')
    o += "".join(_r(530, 210 + i * 32, 60, 10, LIGHT, 'rx="5" opacity=".6"') for i in range(5))
    return o + _led(400, 420)

def _holes(xs: tuple[int, int], ys: tuple[int, int]) -> str:
    return "".join(_c(x, y, 8, "#c9d4e2") for x in xs for y in ys)

def _board() -> str:
    o = _r(150, 100, 500, 350, PCB, 'rx="8"') + _holes((168, 632), (118, 432))
    o += "".join(_r(200 + i * 70, 100, 56, 60, LIGHT, 'rx="3"') + _r(210 + i * 70, 114, 36, 32, DARK) for i in range(2))
    for i in range(3):
        x = 350 + i * 62
        o += _r(x, 100, 50, 50, LIGHT, 'rx="3"') + _r(x + 8, 110, 34, 12, "#2f6fc9") + _r(x + 8, 128, 34, 12, "#2f6fc9")
    o += _r(210, 200, 130, 130, "#8fa3bd", 'rx="6"') + _r(235, 225, 80, 80, DARK, 'rx="3"')
    o += "".join(_r(400 + i * 28, 180, 14, 190, GOLD, 'stroke="#c9d4e2" stroke-width="2"') for i in range(2))
    o += _r(490, 190, 46, 46, DARK, f'stroke="{LIGHT}" stroke-width="3"') + _c(570, 290, 28, LIGHT) + _c(570, 290, 20, "#c9d4e2")
    for i in range(4):
        o += _r(200 + i * 92, 400, 74, 24, DARK, f'stroke="{LIGHT}" stroke-width="2"')
        o += "".join(_c(210 + i * 92 + j * 11, 412, 3.2, GOLD) for j in range(6))
    return o + _led(610, 390)

def _module() -> str:
    o = _r(210, 130, 380, 280, PCB, 'rx="8"') + _holes((230, 570), (150, 390))
    o += _r(330, 190, 140, 140, "#8fa3bd", 'rx="6"') + _r(355, 215, 90, 90, DARK, 'rx="3"')
    o += "".join(_r(250 + i % 2 * 250, 190 + i // 2 * 80, 50, 62, DARK, 'rx="3"') for i in range(4))
    return o + "".join(_r(262 + i * 10.8, 386, 6, 24, GOLD) for i in range(26)) + _led(400, 160)

def _device() -> str:
    o = _r(305, 120, 190, 300, BODY, f'rx="30" {_EDGE}') + _r(370, 142, 60, 12, DARK, 'rx="6"')
    o += _c(400, 320, 38, DARK, f'stroke="{LIGHT}" stroke-width="5"') + _led(400, 210)
    for d, w in ((30, 40), (62, 70)):
        o += (f'<path d="M{305 - d} {270 - w}q-{w * .6} {w} 0 {w * 2}M{495 + d} {270 - w}q{w * .6} {w} 0 {w * 2}" '
              f'fill="none" stroke="{STEEL}" stroke-width="8" stroke-linecap="round"/>')
    return o

_DRAW = {"server": _server, "box": _box, "panel": _panel, "board": _board, "module": _module, "device": _device}

@functools.lru_cache(maxsize=1)
def _table() -> dict[str, Shape]:
    raw = json.loads(SHAPES_PATH.read_text(encoding="utf-8"))
    return {m: k for k in get_args(Shape) for m in raw.get(k, [])}

def shape_of(model: str) -> Shape | None:
    return _table().get(model)

def draw(shape: Shape) -> str:
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}">{_DRAW[shape]()}</svg>'
