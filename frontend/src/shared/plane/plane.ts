import { shallowReactive } from 'vue'

export type PlaneMode = 'hidden' | 'rest' | 'fly' | 'leave'

export const plane = shallowReactive<{ mode: PlaneMode; anchor: HTMLElement | null }>({
  mode: 'hidden',
  anchor: null,
})

export const reduceMotion = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches

export function rest(el: HTMLElement): void {
  plane.anchor = el
  plane.mode = 'rest'
}

export function fly(el: HTMLElement): void {
  if (reduceMotion()) return
  plane.anchor = el
  plane.mode = 'fly'
}

export function leave(): void {
  if (plane.mode === 'hidden') return
  plane.mode = reduceMotion() ? 'hidden' : 'leave'
  plane.anchor = null
}

let owner = 0

export async function flyWhile<T>(el: () => HTMLElement | null, work: Promise<T>, delay = 300, minFly = 1400): Promise<T> {
  let started = 0
  let mine = 0
  const timer = window.setTimeout(() => {
    const target = el()
    if (!target) return
    fly(target)
    mine = ++owner
    started = performance.now()
  }, delay)
  try {
    return await work
  } finally {
    window.clearTimeout(timer)
    if (started) {
      const left = minFly - (performance.now() - started)
      if (left > 0) await new Promise((r) => window.setTimeout(r, left))
      if (plane.mode === 'fly' && mine === owner) leave()
    }
  }
}
