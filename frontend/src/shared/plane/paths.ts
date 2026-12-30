export type Path = {
  name: string
  dir: 1 | -1
  phase: number
  speed: number
  at: (u: number) => [number, number]
}

const rot = (x: number, y: number, a: number): [number, number] =>
  [x * Math.cos(a) - y * Math.sin(a), x * Math.sin(a) + y * Math.cos(a)]

export const PATHS: Path[] = [
  { name: '寬橢圓', dir: 1, phase: Math.PI, speed: 0.62, at: (u) => [Math.cos(u), 0.72 * Math.sin(u)] },

  { name: '窄高橢圓', dir: -1, phase: 0, speed: 0.70, at: (u) => [0.6 * Math.cos(u), Math.sin(u)] },

  { name: '斜橢圓', dir: 1, phase: Math.PI, speed: 0.58, at: (u) => rot(Math.cos(u), 0.78 * Math.sin(u), 0.3) },

  { name: '圓角三角', dir: 1, phase: Math.PI * 0.5, speed: 0.66,
    at: (u) => [Math.cos(u) + 0.1 * Math.cos(3 * u), 0.85 * (Math.sin(u) - 0.1 * Math.sin(3 * u))] },
]

export const pickPath = (): Path => PATHS[Math.floor(Math.random() * PATHS.length)]
