import { getJson } from '../../shared/http'
import { currentLang } from '../../shared/i18n'

export type { Rma, RmaPart } from '../ae/api'
export { day } from '../ae/api'

export interface RmaRow {
  id: string
  model: string
  material: string
  barcode: string
  customer_name: string
  status: string
  trouble_code: string
  accept_date: string | null
  out_of_warranty: boolean
  doa: boolean
  repair_round: number
  ticket_id: string
  parts: number
}

export const PIPELINE = ['received', 'accepted', 'dispatched', 'repaired', 'shipped'] as const

const KEYS = ['barcode', 'id', 'ticket_id', 'material', 'model', 'customer_name'] as const

export function match(r: RmaRow, q: string): boolean {
  const s = q.trim().toLowerCase()
  if (!s) return true
  return KEYS.some((k) => String(r[k] ?? '').toLowerCase().includes(s))
}

export function hitKey(r: RmaRow, q: string): string {
  const s = q.trim().toLowerCase()
  if (!s) return ''
  return KEYS.find((k) => String(r[k] ?? '').toLowerCase().includes(s)) ?? ''
}

export const fetchRmas = () => getJson<RmaRow[]>('/api/rma/rmas')
export const fetchRma = (id: string) =>
  getJson<import('../ae/api').Rma>(`/api/rma/rmas/${encodeURIComponent(id)}`)

export interface BoardSpot {
  ref: string
  name: string
  spec: string
  action: string
  action_label: string
  count: number
  part_nos: string[]
  descs: string[]
  part_ns: number[]
  rma_ids: string[]
  mine: boolean
}

export interface BoardView {
  model: string
  form_factor: string
  size_mm: number[]
  svg: string
  spots: BoardSpot[]
  total: number
  cases: number
  top: string
  scope: 'small' | 'big' | 'model'
  scope_label: string
  symptom: string
  model_total: number
  thin: boolean
  pending: boolean
}

export const fetchBoard = (id: string, widen = false) =>
  getJson<BoardView | null>(
    `/api/rma/rmas/${encodeURIComponent(id)}/board${widen ? '?widen=true' : ''}`,
  )

export interface RmaLead {
  rank: number
  ref: string
  name: string
  spec: string
  part_no: string
  part_kinds: number
  count: number
  tier: 'top' | 'high' | 'some'
  mine: boolean
  rma_ids: string[]
  why: string
}

export interface RmaLeadsResult {
  status: 'ok' | 'skipped' | 'error'
  reason: string
  reason_args: Record<string, string>
  items: RmaLead[]
  rest: number
  scope: 'small' | 'big' | 'model'
  scope_label: string
  model: string
  prompt_version: string
  seconds: number
}

export const fetchRmaLeads = (id: string, widen = false) =>
  getJson<RmaLeadsResult>(
    `/api/rma/rmas/${encodeURIComponent(id)}/leads?lang=${currentLang()}` +
      (widen ? '&widen=true' : ''),
  )

export interface DigestQuote {
  field: string
  text: string
}

export interface RmaDigestPoint {
  text: string
  sources: string[]
  quotes: Record<string, DigestQuote[]>
  score: number
  lead: boolean
}

export interface RmaDigestSection {
  key: 'handling' | 'background' | 'check'
  points: RmaDigestPoint[]
}

export interface RmaDigestResult {
  status: 'ok' | 'skipped' | 'error'
  reason: string
  reason_args: Record<string, string>
  sections: RmaDigestSection[]
  scope: 'material' | 'model'
  scope_label: string
  pool_count: number
  rma_ids: string[]
  ticket_ids: string[]
  tiers: Record<string, string>
  dropped: number
  model: string
  prompt_version: string
  seconds: number
  generated_at: string | null
}

export const fetchRmaDigest = (id: string, refresh = false) =>
  getJson<RmaDigestResult>(
    `/api/rma/rmas/${encodeURIComponent(id)}/digest?lang=${currentLang()}`
      + (refresh ? '&refresh=true' : ''),
  )

export type ReplayKind =
  | 'said' | 'found' | 'swap' | 'bios' | 'firmware' | 'os' | 'clean'
  | 'calibrate' | 'inspect' | 'test' | 'giveup' | 'other'

export interface ReplayPart {
  location: string
  part_no: string
  description: string
  kind: 'pcb' | 'memory' | 'lan' | 'usb' | 'power' | 'connector' | 'part'
}

export interface ReplayStep {
  kind: ReplayKind
  text: string
  refs: string[]
  parts: ReplayPart[]
  raws: { field: string; text: string }[]
}

export interface ReplayResult {
  status: 'ok' | 'skipped' | 'error'
  reason: string
  reason_args: Record<string, string>
  steps: ReplayStep[]
  fixed: boolean
  tested: boolean
  test_raw: string
  days: number | null
  model: string
  prompt_version: string
  seconds: number
}

export interface ReplayStage {
  svg: string
  width: number
  height: number
  spots: Record<string, number[]>
  bios: string
  shape: 'server' | 'box' | 'panel' | 'board' | 'module' | 'device' | null
}

export const fetchStage = (id: string) =>
  getJson<ReplayStage>(`/api/rma/rmas/${encodeURIComponent(id)}/stage`)

export const fetchReplay = (id: string, refresh = false) =>
  getJson<ReplayResult>(
    `/api/rma/rmas/${encodeURIComponent(id)}/replay?lang=${currentLang()}` +
      (refresh ? '&refresh=true' : ''),
  )
