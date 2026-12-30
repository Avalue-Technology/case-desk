import type { BoardSpot } from './api'

export function partLine(s: BoardSpot, t: (k: string, v?: object) => string): string {
  const n = s.part_nos.length
  if (!n) return ''
  if (n === 1) return t('board.partOne', { pn: s.part_nos[0] })
  if (s.action === 'M03') return t('board.partConfig', { n })
  if ((s.part_ns[0] ?? 0) >= 2) return t('board.partTop', { pn: s.part_nos[0], n: n - 1 })
  if (n === 2) return t('board.partTwo', { a: s.part_nos[0], b: s.part_nos[1] })
  return t('board.partMany', { n })
}
