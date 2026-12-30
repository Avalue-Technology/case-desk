#!/usr/bin/env python3
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEF_DIR = ROOT / "backend" / "data" / "boards"
OUT_DIR = ROOT / "reference" / "boards"

GOLD, SILK, BODY, DARK = "#d9b45a", "#eaf1f8", "#15181d", "#07090c"
METAL, PCB, MARK = "#8e9aa8", "#17406f", "#ffd486"

class Pen:

    def __init__(self, scale: int, margin: int):
        self.s, self.m = scale, margin
        self.out: list[str] = []

    def x(self, mm: float) -> float:
        return round(self.m + mm * self.s, 2)

    def u(self, mm: float) -> float:
        return round(mm * self.s, 2)

    def add(self, svg: str) -> None:
        self.out.append(svg)

def _pins_grid(p: Pen, x, y, w, h, cols, rows):
    sx, sy = p.x(x), p.x(y)
    cw, ch = p.u(w), p.u(h)
    p.add(f'<rect x="{sx}" y="{sy}" width="{cw}" height="{ch}" rx="1.5" fill="{BODY}" stroke="#aebccd" stroke-width="1.2"/>')
    if cols < 1 or rows < 1:
        return
    dx = cw / cols
    dy = ch / rows if rows > 1 else ch
    r = min(dx, dy) * 0.26
    for c in range(cols):
        for rr in range(rows):
            cx = sx + dx * (c + 0.5)
            cy = sy + (dy * (rr + 0.5) if rows > 1 else ch / 2)
            if c == 0 and rr == 0:
                p.add(f'<rect x="{cx - r:.2f}" y="{cy - r:.2f}" width="{r * 2:.2f}" height="{r * 2:.2f}" fill="{GOLD}"/>')
            else:
                p.add(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" fill="{GOLD}"/>')

def sym_hdr2x5(p, pt, x, y, w, h):
    _pins_grid(p, x, y, w, h, 5, 2)

def sym_hdr2x4(p, pt, x, y, w, h):
    _pins_grid(p, x, y, w, h, 4, 2)

def sym_hdr2x3(p, pt, x, y, w, h):
    _pins_grid(p, x, y, w, h, 3, 2)

def sym_hdr1x16(p, pt, x, y, w, h):
    _pins_grid(p, x, y, w, h, 16, 1)

def sym_hdr1x5(p, pt, x, y, w, h):
    _pins_grid(p, x, y, w, h, 5, 1)

def sym_touch(p, pt, x, y, w, h):
    _pins_grid(p, x, y, w, h, 6, 1)

def sym_fanhdr(p, pt, x, y, w, h):
    _pins_grid(p, x, y, w, h, 4, 1)
    p.add(f'<rect x="{p.x(x + w * 0.25)}" y="{p.x(y - 0.8)}" width="{p.u(w * 0.5)}" height="{p.u(0.8)}" fill="#aebccd"/>')

def sym_batconn(p, pt, x, y, w, h):
    sx, sy = p.x(x), p.x(y)
    p.add(f'<rect x="{sx}" y="{sy}" width="{p.u(w)}" height="{p.u(h)}" rx="1.5" fill="#2a1f14" stroke="#c9a46a" stroke-width="1.2"/>')
    _n = 3
    dx = p.u(w) / _n
    for i in range(_n):
        cx = sx + dx * (i + 0.5)
        cy = sy + p.u(h) / 2
        r = dx * 0.24
        if i == 0:
            p.add(f'<rect x="{cx - r:.2f}" y="{cy - r:.2f}" width="{r * 2:.2f}" height="{r * 2:.2f}" fill="{GOLD}"/>')
        else:
            p.add(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" fill="{GOLD}"/>')

def sym_lvds(p, pt, x, y, w, h):
    sx, sy = p.x(x), p.x(y)
    cw, ch = p.u(w), p.u(h)
    key = cw * 0.1
    p.add(f'<rect x="{sx}" y="{sy}" width="{cw}" height="{ch}" rx="1.5" fill="#2a1f14" stroke="#c9a46a" stroke-width="1.2"/>')
    p.add(f'<rect x="{sx + cw - key:.2f}" y="{sy + ch * 0.2:.2f}" width="{key:.2f}" height="{ch * 0.6:.2f}" fill="{PCB}" stroke="#c9a46a" stroke-width="0.8"/>')
    dx = (cw - key - 2) / 20
    for c in range(20):
        for rr in range(2):
            cx = sx + 1 + dx * (c + 0.5)
            cy = sy + ch * (0.3 if rr == 0 else 0.7)
            r = min(dx * 0.3, ch * 0.14)
            if c == 0 and rr == 0:
                p.add(f'<rect x="{cx - r:.2f}" y="{cy - r:.2f}" width="{r * 2:.2f}" height="{r * 2:.2f}" fill="{GOLD}"/>')
            else:
                p.add(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" fill="{GOLD}"/>')

def _slot(p, x, y, w, h, notch_at, latches="none", short_frac=0.0):
    sx, sy = p.x(x), p.x(y)
    cw, ch = p.u(w), p.u(h)
    p.add(f'<rect x="{sx}" y="{sy}" width="{cw}" height="{ch}" rx="1" fill="{BODY}" stroke="#aebccd" stroke-width="1.2"/>')
    inset = ch * 0.22
    p.add(f'<rect x="{sx + 2:.2f}" y="{sy + inset:.2f}" width="{cw - 4:.2f}" height="{ch - inset * 2:.2f}" fill="{DARK}"/>')
    nx = sx + cw * notch_at
    nwid = max(cw * 0.022, 2.5)
    p.add(f'<rect x="{sx + 3:.2f}" y="{sy + inset + 1:.2f}" width="{nx - sx - 4:.2f}" height="{ch - inset * 2 - 2:.2f}" fill="{GOLD}" opacity=".8"/>')
    p.add(f'<rect x="{nx + nwid:.2f}" y="{sy + inset + 1:.2f}" width="{sx + cw - 3 - nx - nwid:.2f}" height="{ch - inset * 2 - 2:.2f}" fill="{GOLD}" opacity=".8"/>')
    if latches == "both":
        for ex in (sx, sx + cw):
            d = -1 if ex == sx else 1
            p.add(f'<path d="M{ex:.2f} {sy:.2f} l{d * ch * 0.45:.2f} {-ch * 0.4:.2f}" stroke="#aebccd" stroke-width="2" fill="none"/>')
    elif latches == "end":
        p.add(f'<rect x="{sx + cw:.2f}" y="{sy:.2f}" width="{ch * 0.5:.2f}" height="{ch:.2f}" fill="{BODY}" stroke="#aebccd" stroke-width="1"/>')
    elif latches == "side":
        for ey in (sy, sy + ch):
            d = -1 if ey == sy else 1
            p.add(f'<path d="M{sx + cw * 0.15:.2f} {ey:.2f} v{d * ch * 0.5:.2f} h{cw * 0.12:.2f}" stroke="#aebccd" stroke-width="1.6" fill="none"/>')
            p.add(f'<path d="M{sx + cw * 0.85:.2f} {ey:.2f} v{d * ch * 0.5:.2f} h{-cw * 0.12:.2f}" stroke="#aebccd" stroke-width="1.6" fill="none"/>')

def sym_sodimm(p, pt, x, y, w, h):
    _slot(p, x, y, w, h, 0.42, "both")

def sym_pcie(p, pt, x, y, w, h):
    _slot(p, x, y, w, h, 0.22, "end")

def sym_mpcie(p, pt, x, y, w, h):
    _slot(p, x, y, w, h, 0.38, "side")

def sym_m2(p, pt, x, y, w, h):
    _slot(p, x, y, w, h, 0.72, "none")
    off = pt.get("standoff_mm")
    if off:
        cx, cy = p.x(x + off), p.x(y + h / 2)
        p.add(f'<circle cx="{cx}" cy="{cy}" r="{p.u(2.5)}" fill="none" stroke="#c7d3e0" stroke-width="1.6"/>')
        p.add(f'<path d="M{cx - p.u(2.5)} {cy} h{p.u(5)} M{cx} {cy - p.u(2.5)} v{p.u(5)}" stroke="#c7d3e0" stroke-width="1.2"/>')

def _sata(p, x, y, w, h, n):
    sx, sy = p.x(x), p.x(y)
    cw, ch = p.u(w), p.u(h)
    p.add(f'<rect x="{sx}" y="{sy}" width="{cw}" height="{ch}" rx="1" fill="{BODY}" stroke="#aebccd" stroke-width="1.2"/>')
    oy, oh = sy + ch * 0.30, ch * 0.52
    fy = sy + ch * 0.14
    fw = cw * 0.16
    p.add(f'<path d="M{sx + 3:.2f} {fy:.2f} h{fw:.2f} v{oy - fy:.2f} h{cw - 6 - fw:.2f} v{oh:.2f} h{-(cw - 6):.2f} z" fill="{DARK}"/>')
    ty, th = oy + oh * 0.15, oh * 0.69
    tx0, tw = sx + 3 + fw + 2, cw - 8 - fw - 2
    p.add(f'<rect x="{tx0:.2f}" y="{ty:.2f}" width="{tw:.2f}" height="{th:.2f}" rx="0.5" fill="#2a2f38"/>')
    pitch = tw / n
    for i in range(n):
        p.add(f'<rect x="{tx0 + pitch * i + pitch * 0.25:.2f}" y="{ty + th * 0.15:.2f}" '
              f'width="{pitch * 0.5:.2f}" height="{th * 0.7:.2f}" fill="{GOLD}"/>')

def sym_sata(p, pt, x, y, w, h):
    _sata(p, x, y, w, h, 7)

def sym_satapwr(p, pt, x, y, w, h):
    _sata(p, x, y, w, h, 15)

def sym_qfp(p, pt, x, y, w, h):
    sx, sy = p.x(x), p.x(y)
    cw, ch = p.u(w), p.u(h)
    p.add(f'<rect x="{sx}" y="{sy}" width="{cw}" height="{ch}" rx="1" fill="#13171f" stroke="#7d8ea6" stroke-width="1.2"/>')
    leg, n = min(cw, ch) * 0.17, 5
    for i in range(n):
        fx = sx + cw * (i + 0.5) / n
        fy = sy + ch * (i + 0.5) / n
        p.add(f'<rect x="{fx - 1:.2f}" y="{sy - leg:.2f}" width="2" height="{leg:.2f}" fill="#c7d3e0"/>')
        p.add(f'<rect x="{fx - 1:.2f}" y="{sy + ch:.2f}" width="2" height="{leg:.2f}" fill="#c7d3e0"/>')
        p.add(f'<rect x="{sx - leg:.2f}" y="{fy - 1:.2f}" width="{leg:.2f}" height="2" fill="#c7d3e0"/>')
        p.add(f'<rect x="{sx + cw:.2f}" y="{fy - 1:.2f}" width="{leg:.2f}" height="2" fill="#c7d3e0"/>')
    p.add(f'<circle cx="{sx + cw * 0.18:.2f}" cy="{sy + ch * 0.18:.2f}" r="{min(cw, ch) * 0.1:.2f}" fill="#5e6b7d"/>')

def sym_soic8(p, pt, x, y, w, h):
    sx, sy = p.x(x), p.x(y)
    cw, ch = p.u(w), p.u(h)
    p.add(f'<rect x="{sx}" y="{sy}" width="{cw}" height="{ch}" rx="0.8" fill="#13171f" stroke="#7d8ea6" stroke-width="1.1"/>')
    leg = cw * 0.22
    for i in range(4):
        fy = sy + ch * (i + 0.5) / 4
        p.add(f'<rect x="{sx - leg:.2f}" y="{fy - 1:.2f}" width="{leg:.2f}" height="2" fill="#c7d3e0"/>')
        p.add(f'<rect x="{sx + cw:.2f}" y="{fy - 1:.2f}" width="{leg:.2f}" height="2" fill="#c7d3e0"/>')
    p.add(f'<circle cx="{sx + cw * 0.22:.2f}" cy="{sy + ch * 0.2:.2f}" r="2" fill="#5e6b7d"/>')

def sym_mosfet(p, pt, x, y, w, h):
    sx, sy = p.x(x), p.x(y)
    cw, ch = p.u(w), p.u(h)
    p.add(f'<rect x="{sx}" y="{sy + ch * 0.3:.2f}" width="{cw}" height="{ch * 0.7:.2f}" rx="0.8" fill="#13171f" stroke="#7d8ea6" stroke-width="1"/>')
    p.add(f'<rect x="{sx + cw * 0.08:.2f}" y="{sy}" width="{cw * 0.84:.2f}" height="{ch * 0.3:.2f}" fill="{METAL}"/>')
    for i in range(3):
        p.add(f'<rect x="{sx + cw * (0.15 + i * 0.3):.2f}" y="{sy + ch:.2f}" width="{cw * 0.14:.2f}" height="{ch * 0.3:.2f}" fill="#c7d3e0"/>')

def sym_inductor(p, pt, x, y, w, h):
    sx, sy = p.x(x), p.x(y)
    cw, ch = p.u(w), p.u(h)
    p.add(f'<rect x="{sx}" y="{sy}" width="{cw}" height="{ch}" rx="{cw * 0.18:.2f}" fill="#2b2f36" stroke="#9aa6b5" stroke-width="1.2"/>')
    for i in range(3):
        yy = sy + ch * (0.3 + i * 0.2)
        p.add(f'<path d="M{sx + cw * 0.15:.2f} {yy:.2f} q{cw * 0.35:.2f} {-ch * 0.18:.2f} {cw * 0.7:.2f} 0" fill="none" stroke="#5e6b7d" stroke-width="1.4"/>')

def sym_ecap(p, pt, x, y, w, h):
    r = p.u(w) / 2
    cx, cy = p.x(x) + r, p.x(y) + r
    p.add(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" fill="#1d2a38" stroke="#9aa6b5" stroke-width="1.4"/>')
    p.add(f'<path d="M{cx:.2f} {cy - r:.2f} a{r:.2f} {r:.2f} 0 0 0 0 {r * 2:.2f} z" fill="#2f3f52"/>')
    p.add(f'<path d="M{cx - r * 0.7:.2f} {cy - r * 0.7:.2f} l{r * 1.4:.2f} {r * 1.4:.2f}" stroke="#5e6b7d" stroke-width="1.1"/>')

def sym_battery(p, pt, x, y, w, h):
    r = p.u(w) / 2
    cx, cy = p.x(x) + r, p.x(y) + r
    p.add(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r * 0.82:.2f}" fill="#c6ccd4" stroke="#8a929c" stroke-width="1.6"/>')
    p.add(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r * 0.56:.2f}" fill="none" stroke="#a7afb9" stroke-width="1"/>')
    p.add(f'<text x="{cx:.2f}" y="{cy + 4:.2f}" fill="#6a727c" font-size="11" text-anchor="middle">+</text>')
    for d in (-1, 1):
        p.add(f'<path d="M{cx + d * r:.2f} {cy - r * 0.45:.2f} a{r:.2f} {r:.2f} 0 0 {1 if d > 0 else 0} 0 {r * 0.9:.2f}" '
              f'fill="none" stroke="#8e9aa8" stroke-width="2.4"/>')

def sym_soc(p, pt, x, y, w, h):
    sx, sy = p.x(x), p.x(y)
    cw, ch = p.u(w), p.u(h)
    p.add(f'<rect x="{sx}" y="{sy}" width="{cw}" height="{ch}" rx="2" fill="#15213a" stroke="#9fb0c4" stroke-width="2"/>')
    p.add(f'<rect x="{sx + cw * 0.1:.2f}" y="{sy + ch * 0.1:.2f}" width="{cw * 0.8:.2f}" height="{ch * 0.8:.2f}" fill="#0c1526"/>')
    for i in range(7):
        yy = sy + ch * (0.16 + i * 0.11)
        p.add(f'<rect x="{sx + cw * 0.15:.2f}" y="{yy:.2f}" width="{cw * 0.7:.2f}" height="2" fill="#3a4a63" opacity=".9"/>')
    p.add(f'<circle cx="{sx + cw * 0.14:.2f}" cy="{sy + ch * 0.86:.2f}" r="3" fill="{GOLD}"/>')

def sym_heatsink(p, pt, x, y, w, h):
    sx, sy = p.x(x), p.x(y)
    cw, ch = p.u(w), p.u(h)
    p.add(f'<g opacity=".82"><rect x="{sx}" y="{sy}" width="{cw}" height="{ch}" rx="3" fill="#9aa6b5" stroke="#6c7684" stroke-width="2"/>')
    n = 9
    for i in range(1, n):
        fx = sx + cw * i / n
        p.add(f'<path d="M{fx:.2f} {sy + 4:.2f} v{ch - 8:.2f}" stroke="#7d8794" stroke-width="2"/>')
    p.add("</g>")

def sym_mlcc(p, pt, x, y, w, h):
    p.add(f'<rect x="{p.x(x)}" y="{p.x(y)}" width="{p.u(w)}" height="{p.u(h)}" rx="0.5" fill="#6b5e46" stroke="#9c8d6e" stroke-width="0.6"/>')

def sym_vga(p, pt, x, y, w, h):
    sx, sy = p.x(x), p.x(y)
    cw, ch = p.u(w), p.u(h)
    p.add(f'<path d="M{sx + cw * 0.08:.2f} {sy} h{cw * 0.84:.2f} l{-cw * 0.08:.2f} {ch:.2f} h{-cw * 0.68:.2f} z" fill="{METAL}" stroke="#5d6975" stroke-width="1.4"/>')
    p.add(f'<path d="M{sx + cw * 0.17:.2f} {sy + ch * 0.22:.2f} h{cw * 0.66:.2f} l{-cw * 0.05:.2f} {ch * 0.56:.2f} h{-cw * 0.56:.2f} z" fill="#20262e"/>')
    for row, cnt in ((0.36, 5), (0.56, 5), (0.74, 5)):
        for i in range(cnt):
            p.add(f'<circle cx="{sx + cw * (0.26 + i * 0.12):.2f}" cy="{sy + ch * row:.2f}" r="1.8" fill="{GOLD}"/>')
    for d in (0.03, 0.97):
        p.add(f'<circle cx="{sx + cw * d:.2f}" cy="{sy + ch * 0.45:.2f}" r="2.4" fill="none" stroke="#5d6975" stroke-width="1.4"/>')

def sym_rj45(p, pt, x, y, w, h):
    sx, sy = p.x(x), p.x(y)
    cw, ch = p.u(w), p.u(h)
    p.add(f'<rect x="{sx}" y="{sy}" width="{cw}" height="{ch}" rx="1.5" fill="{METAL}" stroke="#5d6975" stroke-width="1.3"/>')
    p.add(f'<rect x="{sx + cw * 0.14:.2f}" y="{sy + ch * 0.18:.2f}" width="{cw * 0.72:.2f}" height="{ch * 0.52:.2f}" rx="1" fill="#20262e"/>')
    p.add(f'<path d="M{sx + cw * 0.36:.2f} {sy + ch * 0.18:.2f} h{cw * 0.28:.2f} v{ch * 0.16:.2f} h{-cw * 0.28:.2f} z" fill="{METAL}"/>')
    for i in range(8):
        p.add(f'<rect x="{sx + cw * (0.19 + i * 0.085):.2f}" y="{sy + ch * 0.4:.2f}" width="2" height="{ch * 0.24:.2f}" fill="{GOLD}"/>')
    p.add(f'<circle cx="{sx + cw * 0.2:.2f}" cy="{sy + ch * 0.85:.2f}" r="2.6" fill="#4ad07a"/>')
    p.add(f'<circle cx="{sx + cw * 0.8:.2f}" cy="{sy + ch * 0.85:.2f}" r="2.6" fill="#e8b84a"/>')

def _usb_stack(p, x, y, w, h, cols):
    sx, sy = p.x(x), p.x(y)
    cw, ch = p.u(w), p.u(h)
    p.add(f'<rect x="{sx}" y="{sy}" width="{cw}" height="{ch}" rx="1.5" fill="{METAL}" stroke="#5d6975" stroke-width="1.3"/>')
    pw = cw / cols
    for c in range(cols):
        ox = sx + pw * c
        if c:
            p.add(f'<path d="M{ox:.2f} {sy + 2:.2f} v{ch - 4:.2f}" stroke="#5d6975" stroke-width="1"/>')
        for k in (0.1, 0.55):
            p.add(f'<rect x="{ox + pw * 0.14:.2f}" y="{sy + ch * k:.2f}" width="{pw * 0.72:.2f}" height="{ch * 0.33:.2f}" fill="#20262e"/>')
            p.add(f'<rect x="{ox + pw * 0.22:.2f}" y="{sy + ch * (k + 0.11):.2f}" width="{pw * 0.5:.2f}" height="{ch * 0.11:.2f}" fill="#2f6fc4"/>')

def sym_usba(p, pt, x, y, w, h):
    _usb_stack(p, x, y, w, h, 1)

def sym_usba4(p, pt, x, y, w, h):
    _usb_stack(p, x, y, w, h, 2)

def sym_jack(p, pt, x, y, w, h):
    sx, sy = p.x(x), p.x(y)
    cw, ch = p.u(w), p.u(h)
    p.add(f'<rect x="{sx}" y="{sy}" width="{cw}" height="{ch}" rx="2" fill="#20262e" stroke="#5d6975" stroke-width="1.3"/>')
    for i, col in enumerate(("#3b7d4a", "#c46a8a")):
        cx = sx + cw * (0.28 + i * 0.44)
        cy = sy + ch * 0.5
        p.add(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{ch * 0.3:.2f}" fill="#0b0d11" stroke="{METAL}" stroke-width="1.6"/>')
        p.add(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{ch * 0.12:.2f}" fill="{col}"/>')

def sym_dcin(p, pt, x, y, w, h):
    sx, sy = p.x(x), p.x(y)
    cw, ch = p.u(w), p.u(h)
    p.add(f'<rect x="{sx}" y="{sy}" width="{cw}" height="{ch}" rx="1.5" fill="#1f5a2a" stroke="#8fd3a0" stroke-width="1.3"/>')
    for i in range(4):
        bx = sx + cw * (0.07 + i * 0.235)
        p.add(f'<rect x="{bx:.2f}" y="{sy + ch * 0.18:.2f}" width="{cw * 0.17:.2f}" height="{ch * 0.64:.2f}" rx="1" fill="{BODY}"/>')
        p.add(f'<circle cx="{bx + cw * 0.085:.2f}" cy="{sy + ch * 0.36:.2f}" r="2.4" fill="#c7d3e0"/>')

def _rj45_port(p, sx, sy, cw, ch, lit=True):
    p.add(f'<rect x="{sx + cw * 0.14:.2f}" y="{sy + ch * 0.18:.2f}" width="{cw * 0.72:.2f}" height="{ch * 0.52:.2f}" rx="1" fill="#20262e"/>')
    p.add(f'<path d="M{sx + cw * 0.36:.2f} {sy + ch * 0.18:.2f} h{cw * 0.28:.2f} v{ch * 0.16:.2f} h{-cw * 0.28:.2f} z" fill="{METAL}"/>')
    for i in range(8):
        p.add(f'<rect x="{sx + cw * (0.19 + i * 0.085):.2f}" y="{sy + ch * 0.4:.2f}" width="2" height="{ch * 0.24:.2f}" fill="{GOLD}"/>')
    if lit:
        p.add(f'<circle cx="{sx + cw * 0.2:.2f}" cy="{sy + ch * 0.85:.2f}" r="2.6" fill="#4ad07a"/>')
        p.add(f'<circle cx="{sx + cw * 0.8:.2f}" cy="{sy + ch * 0.85:.2f}" r="2.6" fill="#e8b84a"/>')

def sym_rj45x2(p, pt, x, y, w, h):
    sx, sy = p.x(x), p.x(y)
    cw, ch = p.u(w), p.u(h)
    p.add(f'<rect x="{sx}" y="{sy}" width="{cw}" height="{ch}" rx="1.5" fill="{METAL}" stroke="#5d6975" stroke-width="1.3"/>')
    p.add(f'<path d="M{sx + 2:.2f} {sy + ch / 2:.2f} h{cw - 4:.2f}" stroke="#5d6975" stroke-width="1.1"/>')
    for k in (0, 0.5):
        _rj45_port(p, sx, sy + ch * k, cw, ch * 0.5)

def sym_dvi(p, pt, x, y, w, h):
    sx, sy = p.x(x), p.x(y)
    cw, ch = p.u(w), p.u(h)
    bx, bw = sx + cw * 0.07, cw * 0.86
    ch2 = ch * 0.86
    p.add(f'<path d="M{bx:.2f} {sy:.2f} h{bw:.2f} v{ch2 * 0.66:.2f} l{-cw * 0.045:.2f} {ch2 * 0.34:.2f} '
          f'h{-(bw - cw * 0.09):.2f} l{-cw * 0.045:.2f} {-ch2 * 0.34:.2f} z" '
          f'fill="{METAL}" stroke="#5d6975" stroke-width="1.4"/>')
    p.add(f'<rect x="{bx + bw * 0.07:.2f}" y="{sy + ch2 * 0.17:.2f}" width="{bw * 0.63:.2f}" height="{ch2 * 0.6:.2f}" rx="1" fill="#20262e"/>')
    for r in range(3):
        for i in range(8):
            p.add(f'<circle cx="{bx + bw * (0.115 + i * 0.075):.2f}" cy="{sy + ch2 * (0.28 + r * 0.17):.2f}" r="1.5" fill="{GOLD}"/>')
    ax = bx + bw * 0.76
    p.add(f'<rect x="{ax:.2f}" y="{sy + ch2 * 0.17:.2f}" width="{bw * 0.17:.2f}" height="{ch2 * 0.6:.2f}" rx="1" fill="#20262e"/>')
    p.add(f'<rect x="{ax + bw * 0.078:.2f}" y="{sy + ch2 * 0.23:.2f}" width="{bw * 0.025:.2f}" height="{ch2 * 0.48:.2f}" fill="{GOLD}"/>')
    for dx in (0.035, 0.125):
        for dy in (0.3, 0.64):
            p.add(f'<circle cx="{ax + bw * dx:.2f}" cy="{sy + ch2 * dy:.2f}" r="1.5" fill="{GOLD}"/>')
    for d in (0.025, 0.975):
        p.add(f'<circle cx="{sx + cw * d:.2f}" cy="{sy + ch * 0.42:.2f}" r="{ch * 0.17:.2f}" fill="none" stroke="#5d6975" stroke-width="1.5"/>')

def sym_ps2(p, pt, x, y, w, h):
    sx, sy = p.x(x), p.x(y)
    cw, ch = p.u(w), p.u(h)
    cx, cy, r = sx + cw / 2, sy + ch / 2, min(cw, ch) / 2
    p.add(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" fill="{METAL}" stroke="#5d6975" stroke-width="1.4"/>')
    p.add(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r * 0.72:.2f}" fill="#20262e"/>')
    import math
    for a in (210, 270, 330, 160, 20, 90):
        rad = math.radians(a)
        p.add(f'<circle cx="{cx + math.cos(rad) * r * 0.42:.2f}" cy="{cy + math.sin(rad) * r * 0.42:.2f}" r="{r * 0.1:.2f}" fill="{GOLD}"/>')
    p.add(f'<rect x="{cx - r * 0.12:.2f}" y="{cy - r * 0.68:.2f}" width="{r * 0.24:.2f}" height="{r * 0.26:.2f}" fill="{METAL}"/>')

def sym_db9(p, pt, x, y, w, h):
    sx, sy = p.x(x), p.x(y)
    cw, ch = p.u(w), p.u(h)
    p.add(f'<path d="M{sx + cw * 0.08:.2f} {sy} h{cw * 0.84:.2f} l{-cw * 0.08:.2f} {ch:.2f} h{-cw * 0.68:.2f} z" fill="{METAL}" stroke="#5d6975" stroke-width="1.4"/>')
    p.add(f'<path d="M{sx + cw * 0.17:.2f} {sy + ch * 0.24:.2f} h{cw * 0.66:.2f} l{-cw * 0.05:.2f} {ch * 0.52:.2f} h{-cw * 0.56:.2f} z" fill="#20262e"/>')
    for i in range(5):
        p.add(f'<circle cx="{sx + cw * (0.25 + i * 0.125):.2f}" cy="{sy + ch * 0.4:.2f}" r="1.9" fill="{GOLD}"/>')
    for i in range(4):
        p.add(f'<circle cx="{sx + cw * (0.31 + i * 0.125):.2f}" cy="{sy + ch * 0.65:.2f}" r="1.9" fill="{GOLD}"/>')
    for d in (0.03, 0.97):
        p.add(f'<circle cx="{sx + cw * d:.2f}" cy="{sy + ch * 0.45:.2f}" r="2.4" fill="none" stroke="#5d6975" stroke-width="1.4"/>')

def _m12(p, x, y, w, h, n):
    import math
    cx, cy, r = p.x(x + w / 2), p.x(y + h / 2), min(p.u(w), p.u(h)) / 2
    p.add(f'<rect x="{p.x(x)}" y="{p.x(y)}" width="{p.u(w)}" height="{p.u(h)}" rx="3" fill="#39424e" stroke="#5d6975" stroke-width="1.3"/>')
    p.add(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r * 0.84:.2f}" fill="{METAL}" stroke="#c7d3e0" stroke-width="2.4" stroke-dasharray="2.4 1.8"/>')
    p.add(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r * 0.62:.2f}" fill="#20262e" stroke="#5d6975" stroke-width="1"/>')
    for i in range(n):
        a = math.radians(-90 + 360 / n * (i + 0.5))
        p.add(f'<circle cx="{cx + math.cos(a) * r * 0.38:.2f}" cy="{cy + math.sin(a) * r * 0.38:.2f}" r="{r * 0.075:.2f}" fill="{GOLD}"/>')
    return cx, cy, r

def sym_m12x(p, pt, x, y, w, h):
    cx, cy, r = _m12(p, x, y, w, h, 8)
    p.add(f'<path d="M{cx:.2f} {cy - r * 0.6:.2f} v{r * 1.2:.2f} M{cx - r * 0.6:.2f} {cy:.2f} h{r * 1.2:.2f}" '
          f'stroke="{METAL}" stroke-width="2"/>')

def sym_m12b(p, pt, x, y, w, h):
    cx, cy, r = _m12(p, x, y, w, h, 4)
    p.add(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r * 0.075:.2f}" fill="{GOLD}"/>')
    p.add(f'<rect x="{cx - r * 0.08:.2f}" y="{cy + r * 0.48:.2f}" width="{r * 0.16:.2f}" height="{r * 0.16:.2f}" fill="{METAL}"/>')

def sym_hdr2x13(p, pt, x, y, w, h):
    _pins_grid(p, x, y, w, h, 13, 2)

def sym_dcdc(p, pt, x, y, w, h):
    sx, sy, cw, ch = p.x(x), p.x(y), p.u(w), p.u(h)
    p.add(f'<rect x="{sx}" y="{sy}" width="{cw}" height="{ch}" rx="2" fill="#1b1f26" stroke="#8e9aa8" stroke-width="1.4"/>')
    p.add(f'<rect x="{sx + cw * 0.08:.2f}" y="{sy + ch * 0.08:.2f}" width="{cw * 0.84:.2f}" height="{ch * 0.84:.2f}" rx="1.5" fill="#262c35"/>')
    p.add(f'<text x="{sx + cw / 2:.2f}" y="{sy + ch / 2 + 4:.2f}" fill="#8e9aa8" font-size="11" text-anchor="middle">DC-DC</text>')
    for fx in (0.05, 0.95):
        for fy in (0.12, 0.88):
            p.add(f'<circle cx="{sx + cw * fx:.2f}" cy="{sy + ch * fy:.2f}" r="2.2" fill="{GOLD}"/>')

def sym_ram(p, pt, x, y, w, h):
    sx, sy, cw, ch = p.x(x), p.x(y), p.u(w), p.u(h)
    p.add(f'<rect x="{sx}" y="{sy}" width="{cw}" height="{ch}" rx="1" fill="#13171f" stroke="#7d8ea6" stroke-width="1.1"/>')
    p.add(f'<circle cx="{sx + cw * 0.2:.2f}" cy="{sy + ch * 0.14:.2f}" r="1.8" fill="#5e6b7d"/>')
    for k in (0.42, 0.56, 0.7):
        p.add(f'<rect x="{sx + cw * 0.22:.2f}" y="{sy + ch * k:.2f}" width="{cw * 0.56:.2f}" height="1.6" fill="#3a4a63"/>')

def sym_etx(p, pt, x, y, w, h):
    sx, sy, cw, ch = p.x(x), p.x(y), p.u(w), p.u(h)
    p.add(f'<rect x="{sx + 4}" y="{sy + 5}" width="{cw}" height="{ch}" rx="4" fill="#07162a" opacity=".55"/>')
    p.add(f'<rect x="{sx}" y="{sy}" width="{cw}" height="{ch}" rx="4" fill="#1b5e57" stroke="#6fb3a8" stroke-width="1.4"/>')
    cl, cd = cw * 0.42, p.u(5)
    for fx in (0.06, 0.52):
        for yy in (sy + p.u(1.2), sy + ch - p.u(1.2) - cd):
            p.add(f'<rect x="{sx + cw * fx:.2f}" y="{yy:.2f}" width="{cl:.2f}" height="{cd:.2f}" rx="1" fill="none" stroke="#6fb3a8" stroke-width="1" stroke-dasharray="4 3" opacity=".8"/>')
    for ex in (sx + p.u(3), sx + cw - p.u(3)):
        for ey in (sy + p.u(3), sy + ch - p.u(3)):
            p.add(f'<circle cx="{ex:.2f}" cy="{ey:.2f}" r="{p.u(1.7):.2f}" fill="#c9d4e2" stroke="#5d6975" stroke-width="1.2"/>')
    p.add(f'<text x="{sx + p.u(8):.2f}" y="{sy + ch - p.u(12):.2f}" fill="{SILK}" font-size="13" font-weight="bold" opacity=".85">ETX MODULE</text>')

SYMBOLS = {k[4:]: v for k, v in list(globals().items()) if k.startswith("sym_")}

def check(board) -> list[str]:
    bw, bh = board["size_mm"]
    probs, boxes = [], []
    for pt in board["parts"]:
        x, y = pt["mm"]
        w, h = pt["size_mm"]
        ref = pt["ref"] or f'({pt["sym"]})'
        if x < 0 or y < 0 or x + w > bw or y + h > bh:
            probs.append(f"{ref} 超出板子：({x},{y}) {w}×{h}mm")
        boxes.append((ref, x, y, x + w, y + h, pt))
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a, b = boxes[i], boxes[j]
            ox = min(a[3], b[3]) - max(a[1], b[1])
            oy = min(a[4], b[4]) - max(a[2], b[2])
            if ox > 0.01 and oy > 0.01:
                pair = {a[0], b[0]}
                if pair == {"HS1", "U1"}:
                    continue
                if any(m[5].get("on") == n[0] and n[1] <= m[1] and n[2] <= m[2]
                       and m[3] <= n[3] and m[4] <= n[4] for m, n in ((a, b), (b, a))):
                    continue
                probs.append(f"{a[0]} 和 {b[0]} 重疊 {ox:.1f}×{oy:.1f}mm")
    for ref, x, y, x2, y2, pt in boxes:
        for hx, hy in board["holes_mm"]:
            if x - 3 < hx < x2 + 3 and y - 3 < hy < y2 + 3:
                probs.append(f"{ref} 壓到鎖點 ({hx},{hy})")
    for ko in board.get("keepouts_mm", []):
        kx, ky, kw, kh = ko["box"]
        for ref, x, y, x2, y2, pt in boxes:
            if ref in ko["owner"]:
                continue
            ox = min(x2, kx + kw) - max(x, kx)
            oy = min(y2, ky + kh) - max(y, ky)
            if ox > 0.01 and oy > 0.01:
                probs.append(f"{ref} 侵入 {'／'.join(ko['owner'])} 的讓位區 {ox:.1f}×{oy:.1f}mm：{ko['why']}")
    return probs

def hotspots(model: str, codes: list[str] | None = None) -> dict[str, dict]:
    from psycopg import sql

    from backend.core.db import demo_table, pg_connect

    where = sql.SQL("WHERE r.model = %s AND p.location IS NOT NULL")
    args: list[object] = [model]
    if codes is not None:
        where = sql.SQL("WHERE r.model = %s AND p.location IS NOT NULL AND r.trouble_code = ANY(%s)")
        args = [model, list(codes)]
    with pg_connect() as conn, conn.cursor() as cur:
        cur.execute(sql.SQL(
            "SELECT p.location, p.part_no, p.material_description, count(*), "
            "       array_agg(DISTINCT p.rma_id) "
            "FROM {p} p JOIN {r} r ON r.rma_id = p.rma_id {w} GROUP BY 1, 2, 3"
        ).format(p=demo_table("rma_part"), r=demo_table("rma"), w=where), args)
        agg: dict[str, list[tuple]] = {}
        ids: dict[str, set[str]] = {}
        for loc, pn, desc, n, rmas in cur.fetchall():
            agg.setdefault(loc, []).append((n, pn, desc))
            ids.setdefault(loc, set()).update(rmas)
        out = {}
        for loc, rows in agg.items():
            rows.sort(key=lambda t: (-t[0], t[1]))
            out[loc] = {"n": sum(n for n, _, _ in rows),
                        "parts": [pn for _, pn, _ in rows],
                        "descs": [d for _, _, d in rows],
                        "part_ns": [n for n, _, _ in rows],
                        "kinds": len(rows), "rmas": sorted(ids[loc])}
        return out

COLD = "#7f93ab"
WARM = "#d6e4f5"
MINE = "#e8590c"

def heat(n: int, top: int) -> tuple[str, float, float]:
    if not n:
        return COLD, 0.08, 1.4
    t = 0 if top <= 1 else (n - 1) / (top - 1)
    return WARM, 0.14 + 0.41 * t, 1.8 + 1.4 * t

def render(board, hot: dict[str, dict] | None = None, mine: set[str] | None = None,
           spots: bool = True) -> str:
    hot = hot or {}
    mine = mine or set()
    top = max((v["n"] for v in hot.values()), default=1)
    p = Pen(board["scale"], board["margin"])
    bw, bh = board["size_mm"]
    vb_w = board["margin"] * 2 + bw * board["scale"]
    vb_h = board["margin"] * 2 + bh * board["scale"]

    p.add(f'<rect x="{p.m}" y="{p.m}" width="{p.u(bw)}" height="{p.u(bh)}" rx="8" fill="url(#pcb)"/>')
    for hx, hy in board["holes_mm"]:
        p.add(f'<circle cx="{p.x(hx)}" cy="{p.x(hy)}" r="{p.u(1.7)}" fill="#c9d4e2"/>')
        p.add(f'<circle cx="{p.x(hx)}" cy="{p.x(hy)}" r="{p.u(3.2)}" fill="none" stroke="#7f93ab" stroke-width="1"/>')

    labels, marks = [], []
    for pt in board["parts"]:
        x, y = pt["mm"]
        w, h = pt["size_mm"]
        fn = SYMBOLS.get(pt["sym"])
        if not fn:
            raise SystemExit(f"沒有這個元件畫法：{pt['sym']}")
        if pt.get("rot") == 90:
            cx, cy = p.x(x + w / 2), p.x(y + h / 2)
            p.add(f'<g transform="rotate(90 {cx} {cy})">')
            fn(p, pt, x + w / 2 - h / 2, y + h / 2 - w / 2, h, w)
            p.add("</g>")
        else:
            fn(p, pt, x, y, w, h)
        if pt.get("fixed") or not pt["ref"]:
            continue
        pad = 1.2
        n = hot.get(pt["ref"], {}).get("n", 0)
        col, op, sw = heat(n, top)
        is_mine = pt["ref"] in mine
        marks.append(
            f'<g class="bd-spot{" is-mine" if is_mine else ""}" data-ref="{pt["ref"]}">'
            f'<rect x="{p.x(x - pad)}" y="{p.x(y - pad)}" width="{p.u(w + pad * 2)}" '
            f'height="{p.u(h + pad * 2)}" rx="2" fill="{col}" fill-opacity="{op:.2f}" '
            f'stroke="{col}" stroke-width="{1.4 if not n else 2.2}"/>')
        if is_mine:
            m = pad + 2.2
            marks.append(
                f'<rect x="{p.x(x - m)}" y="{p.x(y - m)}" width="{p.u(w + m * 2)}" '
                f'height="{p.u(h + m * 2)}" rx="3" fill="none" stroke="{MINE}" stroke-width="2.4"/>')
        if n:
            if h > w * 2:
                bx, by = p.x(x + w / 2), p.x(y + h + pad) + 9
            else:
                bx, by = p.x(x + w + pad), max(p.x(y - pad), 11)
            marks.append(f'<circle cx="{bx:.2f}" cy="{by:.2f}" r="8.5" fill="{col}"/>'
                         f'<text x="{bx:.2f}" y="{by + 3.5:.2f}" font-size="10.5" font-weight="bold" '
                         f'fill="#15181d" text-anchor="middle">{n}</text>')
        marks.append("</g>")
        above = y > 14
        ly = p.x(y - pad) - 4 if above else p.x(y + h + pad) + 12
        labels.append([p.x(x + w / 2), ly, above, pt["ref"]])

    p.add('<g id="annotations">' + ("".join(marks) if spots else "") + "</g>")
    placed: list[tuple[float, float, float]] = []
    for lx, ly, above, ref in labels:
        half = len(ref) * 3.4 + 2
        for _ in range(6):
            if not any(abs(ly - py) < 11 and lx - half < px2 and lx + half > px1
                       for px1, px2, py in placed):
                break
            ly += -13 if above else 13
        placed.append((lx - half, lx + half, ly))
        p.add(f'<text x="{lx}" y="{ly:.2f}" fill="{MARK}" font-size="11" '
              f'font-weight="bold" text-anchor="middle">{ref}</text>')
    p.add(f'<text x="{vb_w - p.m}" y="{vb_h - 10}" fill="#7f93ab" font-size="11" text-anchor="end">'
          f'{board["model"]}　{board["form_factor"]} {bw}×{bh}mm　虛構機種示意圖</text>')

    return (f'<svg viewBox="0 0 {vb_w} {vb_h}" width="100%" xmlns="http://www.w3.org/2000/svg" '
            f'font-family="ui-monospace,Menlo,monospace">'
            f'<defs><linearGradient id="pcb" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="#1d4e8f"/><stop offset="1" stop-color="#17406f"/>'
            f'</linearGradient></defs>' + "".join(p.out) + "</svg>")

def table(board, hot: dict[str, dict]) -> str:
    acts = board["action_by_kind"]
    rows = []
    parts = sorted(board["parts"], key=lambda pt: -hot.get(pt["ref"] or "", {}).get("n", 0))
    for pt in parts:
        if pt.get("fixed") or not pt["ref"]:
            continue
        a = acts[pt["kind"]]
        h = hot.get(pt["ref"])
        n = f'<b>{h["n"]}</b> 次／{h["kinds"]} 種料號' if h else '<span class="dim">沒換過</span>'
        src = f'<span class="mono dim">{h["rmas"][0]}{"…" if len(h["rmas"]) > 1 else ""}</span>' if h else ""
        rows.append(f'<tr><td class="mono">{pt["ref"]}</td><td>{pt["name"]}</td>'
                    f'<td><span class="ac">{a["code"]} {a["label"]}</span></td>'
                    f'<td>{n}</td><td>{src}</td></tr>')
    notes = "".join(f'<p class="sub">{a["code"]} {a["label"]}：沒有板位 —— {a["why"]}。</p>'
                    for a in board.get("no_location_actions", []))
    return (f'<table><tr><th>板位</th><th>是什麼</th><th>動作碼</th>'
            f'<th>過去換過</th><th>來源單號</th></tr>'
            + "".join(rows) + "</table>" + notes)

def main() -> None:
    args = [v for v in sys.argv[1:] if not v.startswith("-")]
    use_hot = "--hot" in sys.argv
    model = args[0] if args else "YMT-VC12N"
    board = json.loads((DEF_DIR / f"{model}.json").read_text(encoding="utf-8"))
    hot = hotspots(model) if use_hot else {}

    probs = check(board)
    for s in probs:
        print("  ⚠", s)
    print(f"自檢：{len(probs)} 個問題")

    repl = [p for p in board["parts"] if not p.get("fixed") and p["ref"]]
    hot_line = (f'顏色是這個機種過去換過的次數（{sum(v["n"] for v in hot.values())} 列換料紀錄，'
                f'散在 {len(hot)} 個板位）：框越實換得越多，暗灰框是沒換過的，橘環是這張單換的。'
                f'次數與料號走 SQL 算，不是模型數出來的。'
                if hot else '目前沒疊換料紀錄，加 --hot 可以把這個機種的板位熱點疊上去。')
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUT_DIR / f"{model}.html"
    out.write_text(f'''<!doctype html><meta charset="utf-8"><title>{model} 板子示意圖</title>
<style>
 body{{margin:0;padding:22px;background:#f7f8fa;font:14px/1.6 system-ui,"Noto Sans TC",sans-serif;color:#1c2430}}
 h1{{font-size:19px;margin:0 0 2px}}
 .sub{{color:#6b7684;font-size:13px;margin:0 0 4px;max-width:880px}}
 .warn{{display:inline-block;background:#fff4e5;color:#9a5b00;border-radius:4px;padding:2px 9px;font-size:12px;font-weight:600;margin-left:8px}}
 .wrap{{background:#fff;border:1px solid #e3e7ec;border-radius:8px;padding:16px;max-width:1060px;margin-top:14px}}
 table{{border-collapse:collapse;font-size:12.5px;margin-top:14px;width:100%}}
 th{{text-align:left;color:#6b7684;font-weight:600;border-bottom:1px solid #e3e7ec;padding:7px 10px}}
 td{{padding:5px 10px;border-bottom:1px solid #f0f2f5}}
 .mono{{font-family:ui-monospace,Menlo,monospace}} .dim{{color:#9aa4b0}}
 .ac{{font-size:11px;background:#eef1f5;border-radius:3px;padding:1px 6px;color:#4a5566}}
 h2{{font-size:14px;margin:22px 0 0}}
</style>
<h1>{model} 板子示意圖<span class="warn">虛構機種・{board["form_factor"]} {board["size_mm"][0]}×{board["size_mm"][1]}mm</span></h1>
<p class="sub">框起來的是可更換、會寫進維修紀錄的位置，共 {len(repl)} 個。座標照實際零件尺寸換算（1mm = {board["scale"]} 單位），不是憑手感擺的。</p>
<p class="sub">{hot_line}</p>
<p class="sub">定義檔 <span class="mono">backend/data/boards/{model}.json</span> 是唯一來源：這張圖、換料資料的板位、板位熱點都從它長出來。</p>
<div class="wrap">{render(board, hot)}
<h2>可更換的位置</h2>{table(board, hot)}</div>
''', encoding="utf-8")
    print(f"→ {out}（可更換位置 {len(repl)} 個）")

if __name__ == "__main__":
    main()
