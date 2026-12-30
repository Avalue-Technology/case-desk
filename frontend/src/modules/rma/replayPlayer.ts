import { reduceMotion } from '../../shared/plane/plane'
import type { ReplayPart, ReplayStage, ReplayStep } from './api'

export interface Caption {
  kind: 'say' | 'tag'
  up?: boolean
  text: string
  sub?: string
  tone?: 'ok' | 'bad'
}

export interface Script {
  steps: ReplayStep[]
  stage: ReplayStage
  fixed: boolean
  line: (s: ReplayStep) => string
  partName: (p: ReplayPart) => string
  words: { out: string; into: string; swapped: string; ending: string; endingSub: string }
}

export interface Hooks {
  at: (i: number) => void
  caption: (c: Caption | null) => void
}

type Box = [number, number, number, number]
type Attrs = Record<string, string | number>

const NS = 'http://www.w3.org/2000/svg'
const HOT = '#e8590c'
const LIT = '#4cc38a'
const OK = '#278052'
const BAD = '#c83d45'
const STEEL = '#8e9aa8'

export class ReplayPlayer {
  private run = 0
  private vb: Box = [0, 0, 772, 772]
  private readonly still = reduceMotion()
  private readonly W: number
  private readonly H: number

  constructor(
    private readonly svg: SVGSVGElement,
    private readonly fx: SVGGElement,
    private readonly s: Script,
    private readonly hooks: Hooks,
  ) {
    this.W = s.stage.width || 772
    this.H = s.stage.height || 560
    this.setView(this.frame())
  }

  async play(): Promise<void> {
    const t = ++this.run
    if (this.still) return this.finish()
    for (let i = 0; i < this.s.steps.length; i++) {
      await this.scene(i, t)
      if (t !== this.run) return
    }
    this.clear()
    this.markSwapped(this.s.steps.length)
    await this.camera(this.frame(), t, 800)
    if (t === this.run) this.ending()
  }

  show(i: number): void {
    void this.scene(i, ++this.run)
  }

  finish(): void {
    this.run++
    this.ending()
  }

  stop(): void {
    this.run++
    this.clear()
  }

  private async scene(i: number, t: number): Promise<void> {
    const step = this.s.steps[i]
    if (!step) return
    const line = this.s.line(step)
    this.clear()
    this.hooks.at(i)
    this.markSwapped(i)
    switch (step.kind) {
      case 'said':
        await this.camera(this.lowered(), t, 500)
        if (t !== this.run) return
        this.hooks.caption({ kind: 'say', text: line, up: !!this.s.stage.shape })
        return this.wait(2600)
      case 'found':
        await this.camera(this.frame(step.refs, 300), t)
        if (t !== this.run) return
        for (const r of step.refs) {
          this.ring(r, HOT, true)
          this.label(r, HOT, r)
        }
        if (!step.refs.length) this.magnifier(!this.board)
        this.tag(line)
        return this.wait(2600)
      case 'swap':
        for (const p of step.parts) {
          if (step.refs.includes(p.location)) await this.swapOnBoard(p, t)
          else await this.swapOff(p, t)
          if (t !== this.run) return
        }
        return
      case 'bios':
      case 'firmware':
      case 'os': {
        const b = step.kind === 'bios' ? this.s.stage.spots[this.s.stage.bios] : undefined
        if (b) {
          await this.camera(this.frame([this.s.stage.bios], 190), t)
          if (t !== this.run) return
          this.tag(line)
          const [x, y, w, h] = b as Box
          await this.progress(x + w / 2, y + h / 2, Math.max(w, h) * 1.15, 1300)
        } else {
          await this.table(t)
          if (t !== this.run) return
          this.chip({ bios: 'BIOS', firmware: 'FW', os: 'OS' }[step.kind])
          this.tag(line)
          await this.progress(this.W / 2, this.H / 2, 190, 1300)
        }
        return this.wait(700)
      }
      case 'clean':
        await this.table(t)
        if (t !== this.run) return
        this.tag(line)
        await this.wipe()
        return this.wait(700)
      case 'calibrate':
        await this.table(t)
        if (t !== this.run) return
        this.tag(line)
        await this.crosshair()
        return this.wait(800)
      case 'inspect':
        await this.table(t)
        if (t !== this.run) return
        this.tag(line)
        this.contacts('#d9b45a')
        await this.magnifier(false)
        return this.wait(500)
      case 'test':
        await this.camera(this.frame(), t, 700)
        if (t !== this.run) return
        this.tag(line)
        await this.scan(this.s.fixed || i !== this.s.steps.length - 1, t)
        return this.wait(1100)
      case 'giveup':
        await this.table(t)
        if (t !== this.run) return
        this.cross(this.W / 2, this.H / 2, 110)
        this.tag(line)
        return this.wait(2000)
      default:
        await this.table(t)
        if (t !== this.run) return
        this.note()
        this.tag(line)
        return this.wait(1900)
    }
  }

  private ending(): void {
    this.clear()
    this.setView(this.frame())
    this.hooks.at(this.s.steps.length)
    const refs = [...this.swapped(this.s.steps.length)]
    if (refs.length) {
      for (const r of refs) {
        this.ring(r, LIT)
        this.label(r, OK, `${this.s.words.swapped} ${r}`)
      }
    } else {
      if (!this.board) this.note()
      this.verdict(this.s.fixed)
    }
    this.hooks.caption({
      kind: 'tag', text: this.s.words.ending, sub: this.s.words.endingSub,
      tone: this.s.fixed ? 'ok' : 'bad',
    })
  }

  private async swapOnBoard(p: ReplayPart, t: number): Promise<void> {
    const ref = p.location
    const [x, y, w, h] = this.spot(ref)
    this.fx.replaceChildren()
    this.hooks.caption(null)
    await this.camera(this.frame([ref], 230), t, 750)
    if (t !== this.run) return
    const hot = this.ring(ref, HOT)
    await this.wait(300)
    if (t !== this.run) return
    this.hole(ref)
    const old = this.piece(ref)
    this.tag(this.s.words.out, this.s.partName(p))
    const lift = h + 70
    await this.move(old, [
      { transform: 'translate(0,0)', opacity: 1 },
      { transform: `translate(26px,${y + lift > this.H ? -lift : lift}px)`, opacity: 0 },
    ], 900)
    if (t !== this.run) return
    old.remove()
    await this.wait(250)
    if (t !== this.run) return
    const fresh = this.piece(ref)
    this.tag(this.s.words.into, `${p.part_no}  ${p.description}`)
    await this.move(fresh, [
      { transform: `translate(0,${-lift}px)`, opacity: 0 },
      { transform: 'translate(0,0)', opacity: 1 },
    ], 850)
    if (t !== this.run) return
    hot.remove()
    this.el('rect', { x: x - 5, y: y - 5, width: w + 10, height: h + 10, rx: 5, fill: 'none', stroke: LIT, 'stroke-width': 4 })
    this.label(ref, OK, ref)
    await this.wait(1300)
  }

  private async swapOff(p: ReplayPart, t: number): Promise<void> {
    this.fx.replaceChildren()
    this.hooks.caption(null)
    await this.table(t)
    if (t !== this.run) return
    const old = this.picture(p)
    this.tag(this.s.words.out, this.s.partName(p))
    await this.wait(400)
    if (t !== this.run) return
    await this.move(old, [
      { transform: 'translate(0,0)', opacity: 1 },
      { transform: 'translate(-320px,0)', opacity: 0 },
    ], 800)
    if (t !== this.run) return
    old.remove()
    const fresh = this.picture(p)
    this.tag(this.s.words.into, `${p.part_no}  ${p.description}`)
    await this.move(fresh, [
      { transform: 'translate(320px,0)', opacity: 0 },
      { transform: 'translate(0,0)', opacity: 1 },
    ], 850)
    if (t !== this.run) return
    this.el('rect', { x: this.W / 2 - 215, y: this.H / 2 - 150, width: 430, height: 300, rx: 14, fill: 'none', stroke: LIT, 'stroke-width': 4 })
    await this.wait(1200)
  }

  private piece(ref: string): SVGElement {
    const [x, y, w, h] = this.spot(ref)
    const g = this.el('g', {})
    const id = `cp-${ref}-${this.fx.childNodes.length}`
    const cp = this.el('clipPath', { id }, g)
    this.el('rect', { x: x - 1, y: y - 1, width: w + 2, height: h + 2, rx: 2 }, cp)
    this.el('use', { href: '#rp-art' }, this.el('g', { 'clip-path': `url(#${id})` }, g))
    return g
  }

  private hole(ref: string): void {
    const [x, y, w, h] = this.spot(ref)
    this.el('rect', { x: x - 1, y: y - 1, width: w + 2, height: h + 2, fill: '#12345c' })
    const n = Math.max(2, Math.floor(w / 13))
    const m = Math.max(1, Math.min(3, Math.floor(h / 13)))
    for (let i = 0; i < n; i++) {
      for (let j = 0; j < m; j++) {
        this.el('circle', { cx: x + (w * (i + 0.5)) / n, cy: y + (h * (j + 0.5)) / m, r: 2.4, fill: 'none', stroke: '#d9b45a', 'stroke-width': 1.4 })
      }
    }
  }

  private picture(p: ReplayPart): SVGElement {
    const g = this.el('g', {})
    const cx = this.W / 2
    const cy = this.H / 2
    if (p.kind === 'pcb') {
      this.el('rect', { x: cx - 170, y: cy - 115, width: 340, height: 230, rx: 8, fill: '#1d4a7c' }, g)
      this.el('rect', { x: cx - 50, y: cy - 50, width: 100, height: 100, rx: 5, fill: '#20262e', stroke: STEEL, 'stroke-width': 3 }, g)
      for (let i = 0; i < 4; i++) this.el('rect', { x: cx - 150 + i * 80, y: cy - 108, width: 52, height: 34, rx: 3, fill: '#aab4bf' }, g)
      for (let i = 0; i < 14; i++) this.el('rect', { x: cx - 140 + i * 20, y: cy + 82, width: 9, height: 18, fill: '#d9b45a' }, g)
      for (const dx of [-155, 155]) for (const dy of [-100, 100]) this.el('circle', { cx: cx + dx, cy: cy + dy, r: 6, fill: '#161b22', stroke: '#c9d4e2', 'stroke-width': 2 }, g)
    } else if (p.kind === 'memory') {
      this.el('rect', { x: cx - 180, y: cy - 70, width: 360, height: 140, rx: 5, fill: '#1f6b4a' }, g)
      for (let i = 0; i < 4; i++) this.el('rect', { x: cx - 164 + i * 85, y: cy - 48, width: 70, height: 60, rx: 3, fill: '#20262e' }, g)
      for (let i = 0; i < 28; i++) this.el('rect', { x: cx - 172 + i * 12.4, y: cy + 46, width: 7, height: 24, fill: '#d9b45a' }, g)
    } else if (p.kind === 'power') {
      this.el('rect', { x: cx - 120, y: cy - 75, width: 240, height: 150, rx: 12, fill: '#2f3843', stroke: STEEL, 'stroke-width': 3 }, g)
      this.el('path', { d: `M${cx + 12} ${cy - 52} l-46 62 h32 l-10 44 l46 -62 h-32 z`, fill: '#d9b45a' }, g)
    } else {
      this.el('rect', { x: cx - 130, y: cy - 50, width: 260, height: 100, rx: 8, fill: '#20262e', stroke: STEEL, 'stroke-width': 3 }, g)
      for (let i = 0; i < 6; i++) this.el('rect', { x: cx - 108 + i * 39, y: cy - 16, width: 20, height: 32, rx: 3, fill: '#d9b45a' }, g)
    }
    return g
  }

  private chip(name: string): void {
    const cx = this.W / 2
    const cy = this.H / 2
    const s = 110
    for (let i = -2; i <= 2; i++) {
      for (const d of [-1, 1]) {
        this.el('rect', { x: cx + i * 33 - 6, y: cy + d * 106 - 16, width: 12, height: 32, fill: '#aab4bf' })
        this.el('rect', { x: cx + d * 106 - 16, y: cy + i * 33 - 6, width: 32, height: 12, fill: '#aab4bf' })
      }
    }
    this.el('rect', { x: cx - s * 0.85, y: cy - s * 0.85, width: s * 1.7, height: s * 1.7, rx: 10, fill: '#20262e', stroke: STEEL, 'stroke-width': 3 })
    this.el('text', { x: cx, y: cy + 16, 'font-size': 46, 'font-weight': 700, 'text-anchor': 'middle', fill: '#e6edf3' }).textContent = name
  }

  private note(): void {
    const x = this.W / 2 - 100
    const y = this.H / 2 - 130
    this.el('rect', { x, y, width: 200, height: 260, rx: 10, fill: '#e6edf3' })
    for (let i = 0; i < 5; i++) this.el('rect', { x: x + 28, y: y + 44 + i * 40, width: i === 4 ? 80 : 144, height: 12, rx: 6, fill: STEEL })
  }

  private contacts(color: string, parent: Element = this.fx): void {
    const cx = this.W / 2
    const cy = this.H / 2
    this.el('rect', { x: cx - 210, y: cy - 60, width: 420, height: 120, rx: 10, fill: '#20262e', stroke: STEEL, 'stroke-width': 3 }, parent)
    for (let i = 0; i < 9; i++) this.el('rect', { x: cx - 188 + i * 43, y: cy - 36, width: 26, height: 72, rx: 4, fill: color }, parent)
  }

  private async wipe(): Promise<void> {
    const cx = this.W / 2
    const cy = this.H / 2
    this.contacts('#6f6240')
    const g = this.el('g', {})
    const cp = this.el('clipPath', { id: 'cp-wipe' }, g)
    const reveal = this.el('rect', { x: cx - 212, y: cy - 62, width: 424, height: 124 }, cp)
    this.contacts('#e8c566', this.el('g', { 'clip-path': 'url(#cp-wipe)' }, g))
    const cloth = this.el('rect', { x: cx - 240, y: cy - 82, width: 60, height: 164, rx: 14, fill: '#e6edf3', opacity: 0.92 })
    await Promise.all([
      this.move(reveal, [{ transform: 'translate(-424px,0)' }, { transform: 'translate(0,0)' }], 1500),
      this.move(cloth, [{ transform: 'translate(0,0)' }, { transform: 'translate(424px,0)' }], 1500),
    ])
  }

  private async scan(pass: boolean, t: number): Promise<void> {
    if (!this.board) this.note()
    const color = pass ? LIT : BAD
    const w = this.W * 0.12
    const g = this.el('g', {})
    this.el('rect', { x: 0, y: 0, width: w, height: this.H, fill: color, opacity: 0.24 }, g)
    this.el('rect', { x: w, y: 0, width: 5, height: this.H, fill: color }, g)
    await this.move(g, [{ transform: 'translate(0,0)' }, { transform: `translate(${this.W - w - 5}px,0)` }], 1500)
    if (t !== this.run) return
    g.remove()
    this.verdict(pass)
  }

  private verdict(pass: boolean): void {
    this.led(pass)
    const r = this.H * 0.12
    const [x, y] = [this.W * 0.82, this.H * 0.21]
    this.el('circle', { cx: x, cy: y, r: r * 1.12, fill: '#161b22' })
    if (pass) this.check(x, y, r)
    else this.cross(x, y, r)
  }

  private led(on: boolean): void {
    for (const e of this.svg.querySelectorAll('.rp-led')) e.setAttribute('fill', on ? LIT : BAD)
  }

  private async crosshair(): Promise<void> {
    const cx = this.W / 2
    const cy = this.H / 2
    this.el('rect', { x: cx - 230, y: cy - 145, width: 460, height: 290, rx: 12, fill: '#20262e', stroke: STEEL, 'stroke-width': 4 })
    this.el('circle', { cx, cy, r: 26, fill: 'none', stroke: LIT, 'stroke-width': 4 })
    const c = this.el('path', { d: `M${cx - 44} ${cy} h88 M${cx} ${cy - 44} v88`, stroke: '#fff', 'stroke-width': 4 })
    await this.move(c, [{ transform: 'translate(110px,-70px)' }, { transform: 'translate(0,0)' }], 1400)
  }

  private async magnifier(alone: boolean): Promise<void> {
    const cx = this.W / 2
    const cy = this.H / 2
    const g = this.el('g', {})
    this.el('circle', { cx, cy, r: 78, fill: '#ffffff1f', stroke: '#e6edf3', 'stroke-width': 12 }, g)
    this.el('path', { d: `M${cx + 58} ${cy + 58} l72 72`, stroke: '#e6edf3', 'stroke-width': 20, 'stroke-linecap': 'round' }, g)
    const d = alone ? 40 : 150
    await this.move(g, [{ transform: `translate(${-d}px,0)` }, { transform: `translate(${d}px,0)` }, { transform: 'translate(0,0)' }], 1900)
  }

  private progress(cx: number, cy: number, r: number, ms: number, color = LIT): Promise<void> {
    const len = 2 * Math.PI * r
    this.el('circle', { cx, cy, r, fill: 'none', stroke: '#ffffff30', 'stroke-width': r * 0.14 })
    const c = this.el('circle', { cx, cy, r, fill: 'none', stroke: color, 'stroke-width': r * 0.14, 'stroke-dasharray': len, 'stroke-dashoffset': 0, transform: `rotate(-90 ${cx} ${cy})` })
    return this.move(c, [{ strokeDashoffset: len }, { strokeDashoffset: 0 }], ms)
  }

  private check(cx: number, cy: number, r: number): void {
    this.el('circle', { cx, cy, r, fill: OK })
    this.el('path', { d: `M${cx - r * 0.45} ${cy} l${r * 0.32} ${r * 0.34} l${r * 0.6} ${-r * 0.68}`, fill: 'none', stroke: '#fff', 'stroke-width': r * 0.17, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' })
  }

  private cross(cx: number, cy: number, r: number): void {
    const a = r * 0.36
    this.el('circle', { cx, cy, r, fill: BAD })
    this.el('path', { d: `M${cx - a} ${cy - a} l${a * 2} ${a * 2} M${cx + a} ${cy - a} l${-a * 2} ${a * 2}`, stroke: '#fff', 'stroke-width': r * 0.17, 'stroke-linecap': 'round' })
  }

  private ring(ref: string, color: string, pulse = false): SVGElement {
    const [x, y, w, h] = this.spot(ref)
    const e = this.el('rect', { x: x - 5, y: y - 5, width: w + 10, height: h + 10, rx: 5, fill: 'none', stroke: color, 'stroke-width': 4 })
    if (pulse && !this.still) e.animate([{ strokeOpacity: 0.35 }, { strokeOpacity: 1 }], { duration: 700, iterations: Infinity, direction: 'alternate' })
    return e
  }

  private label(ref: string, color: string, text: string): void {
    const [x, y, w, h] = this.spot(ref)
    const fs = this.vb[3] * 0.032
    const tw = [...text].reduce((n, c) => n + (c.charCodeAt(0) > 255 ? 1 : 0.64), 1) * fs
    const below = y - fs * 2.6 < this.vb[1] + 4
    const ty = below ? y + h + fs * 0.5 : y - 5 - fs * 1.5
    const cx = Math.min(Math.max(x + w / 2, this.vb[0] + tw / 2 + 4), this.vb[0] + this.vb[2] - tw / 2 - 4)
    this.el('rect', { x: cx - tw / 2, y: ty, width: tw, height: fs * 1.5, rx: fs * 0.3, fill: color })
    this.el('text', { x: cx, y: ty + fs * 1.08, 'font-size': fs, 'font-weight': 700, 'text-anchor': 'middle', fill: '#fff' }).textContent = text
  }

  private get board(): boolean {
    return !!this.s.stage.svg
  }

  private spot(ref: string): Box {
    return (this.s.stage.spots[ref] ?? [0, 0, 0, 0]) as Box
  }

  private swapped(until: number): Set<string> {
    return new Set(this.s.steps.slice(0, until).filter((x) => x.kind === 'swap').flatMap((x) => x.refs))
  }

  private markSwapped(until: number): void {
    for (const r of this.swapped(until)) this.ring(r, LIT)
  }

  private tag(text: string, sub = ''): void {
    this.hooks.caption({ kind: 'tag', text, sub })
  }

  private clear(): void {
    this.fx.replaceChildren()
    this.led(false)
    this.hooks.caption(null)
  }

  private async table(t: number): Promise<void> {
    await this.camera(this.frame(), t, 500)
    if (t === this.run && this.board) this.veil(0.86)
  }

  private veil(opacity: number): void {
    const [x, y, w, h] = this.vb
    this.el('rect', { x, y, width: w, height: h, fill: '#161b22', opacity })
  }

  private frame(refs: string[] = [], min = this.H): Box {
    const ar = (this.svg.clientWidth || 16) / (this.svg.clientHeight || 10)
    let [x, y, X, Y] = [0, 0, this.W, this.H]
    if (refs.length) {
      const b = refs.map((r) => this.spot(r))
      x = Math.min(...b.map((a) => a[0]))
      y = Math.min(...b.map((a) => a[1]))
      X = Math.max(...b.map((a) => a[0] + a[2]))
      Y = Math.max(...b.map((a) => a[1] + a[3]))
    }
    const full = Math.max(this.H, this.W / ar)
    const h = refs.length ? Math.min(full, Math.max(min, (Y - y) * 2, ((X - x) * 1.7) / ar)) : full
    return [(x + X) / 2 - (h * ar) / 2, (y + Y) / 2 - h / 2, h * ar, h]
  }

  private lowered(): Box {
    const [x, y, w, h] = this.frame()
    return this.s.stage.shape ? [x, y - h * 0.13, w, h] : [x, y, w, h]
  }

  private setView(b: Box): void {
    this.vb = b
    this.svg.setAttribute('viewBox', b.join(' '))
  }

  private camera(to: Box, t: number, ms = 850): Promise<void> {
    const from = this.vb
    if (this.still || from.every((v, i) => Math.abs(v - (to[i] ?? 0)) < 1)) {
      this.setView(to)
      return Promise.resolve()
    }
    const t0 = performance.now()
    return new Promise((done) => {
      const step = (now: number): void => {
        if (t !== this.run) return done()
        const p = Math.min(1, Math.max(0, (now - t0) / ms))
        const e = p < 0.5 ? 4 * p ** 3 : 1 - (-2 * p + 2) ** 3 / 2
        this.setView(from.map((v, i) => v + ((to[i] ?? 0) - v) * e) as Box)
        if (p < 1) requestAnimationFrame(step)
        else done()
      }
      requestAnimationFrame(step)
    })
  }

  private el(name: string, attrs: Attrs, parent: Element = this.fx): SVGElement {
    const e = document.createElementNS(NS, name)
    for (const k in attrs) e.setAttribute(k, String(attrs[k]))
    parent.append(e)
    return e
  }

  private async move(e: SVGElement, frames: Keyframe[], duration: number): Promise<void> {
    if (this.still) return
    await e.animate(frames, { duration, fill: 'forwards', easing: 'ease-in-out' }).finished.catch(() => undefined)
  }

  private wait(ms: number): Promise<void> {
    return this.still ? Promise.resolve() : new Promise((r) => window.setTimeout(r, ms))
  }
}
