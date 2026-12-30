import { getJson, postJson } from '../../shared/http'
import { currentLang } from '../../shared/i18n'

export interface TicketRow {
  id: string
  model: string
  category: string
  category_name: string
  status: string
  reported_on: string | null
  account: string
}

export interface CaseType {
  category: string
  name: string
  desc: string
  default_days: number
  rating: number
  match: string
}

export interface Ticket extends TicketRow {
  case_type: CaseType | null
  completion_due: string | null
  subject: string
  contact: string
  erp_material: string
  rma_id: string
  cfqr_id: string
  processor: string
  work_description: string
  notes: string
  progress: Progress[]
}

export interface RelatedItem {
  ticket: Ticket
  score: number
  matched: string[]
  same_category_name: boolean
  scope: 'model' | 'series'
}

export interface RelatedResult {
  scope: 'model' | 'series'
  series_prefix: string
  same_model_count: number
  series_count: number
  items: RelatedItem[]
}

export interface RmaPart {
  location: string
  part_no: string
  description: string
  qty: number
  action_code: string
}

export interface Rma {
  id: string
  model: string
  material: string
  barcode: string
  status: string
  trouble_code: string
  accept_date: string | null
  repair_date: string | null
  out_of_warranty: boolean
  doa: boolean
  repair_round: number
  problem_description: string
  identification_result: string
  root_cause: string
  repair_status: string
  cause_of_malfunction: string
  attached_description: string
  ticket_id: string
  customer_name: string
  warranty_date: string | null
  engineer: string
  function_test: string
  parts: RmaPart[]
}

export interface RelatedRmaItem {
  rma: Rma
  score: number
  matched: string[]
  scope: 'model' | 'series'
}

export interface RelatedRmaResult {
  scope: 'model' | 'series'
  series_prefix: string
  same_model_count: number
  series_count: number
  items: RelatedRmaItem[]
  own_rma: Rma | null
}

export interface PastCount {
  level: 'model' | 'series' | 'none' | 'empty'
  value: string
  tickets: number
  rmas: number
}

const enc = encodeURIComponent

export const fetchOpenTickets = () => getJson<TicketRow[]>('/api/ae/tickets')
export const fetchTicket = (id: string) => getJson<Ticket>(`/api/ae/tickets/${enc(id)}`)
export const fetchRelated = (id: string) =>
  getJson<RelatedResult>(`/api/ae/tickets/${enc(id)}/related?lang=${currentLang()}`)
export const fetchRelatedRma = (id: string) =>
  getJson<RelatedRmaResult>(`/api/ae/tickets/${enc(id)}/related-rma`)
export const fetchRma = (id: string) => getJson<Rma>(`/api/ae/rmas/${enc(id)}`)

export const fetchPastCounts = (ids: string[]) =>
  postJson<Record<string, PastCount>>('/api/ae/past-counts', ids)

export const isRmaId = (id: string) => id.startsWith('RMA-')

export const day = (iso: string | null) => (iso ? iso.slice(0, 10) : '—')

export const isHotStatus = (status: string) => status === 'Open'

export interface Progress {
  happened_on: string
  actor: string
  status_after: string
  body: string
}

export interface SummaryPoint {
  text: string
  sources: string[]
  score: number
  lead: boolean
}

export interface SummarySection {
  key: 'handle' | 'similar' | 'repair' | 'ask'
  points: SummaryPoint[]
}

export interface Evidence {
  ticket_vol: number
  ticket_ref: number
  rma_vol: number
  rma_ref: number
  ticket_n: number
  ticket_closed: number
  rma_n: number
  rma_parts: number
}

export interface SummaryResult {
  status: 'ok' | 'empty' | 'skipped' | 'error'
  reason: string
  reason_args: Record<string, string>
  sections: SummarySection[]
  ref_ids: string[]
  rma_ids: string[]
  evidence: Evidence | null
  dropped: number
  model: string
  prompt_version: string
  seconds: number
  generated_at: string
}

export const fetchSummary = (id: string, refresh = false) =>
  getJson<SummaryResult>(
    `/api/ae/tickets/${enc(id)}/summary?lang=${currentLang()}` + (refresh ? '&refresh=true' : ''),
  )

export interface CardParagraph {
  text: string
  sources: string[]
  evidence_text: string
  evidence_sources: string[]
  quotes?: string[]
}

export interface CardLane {
  from: string
  node: string
  note: string
  hot: boolean
  sources: string[]
  quotes: string[]
}

export interface CardChainNode {
  node: string
  note: string
  hot: boolean
  edge_note: string
  is_outcome: boolean
  sources: string[]
  quotes: string[]
}

export interface CardStep {
  label: string
  text: string
  quotes: string[]
  sources: string[]
}

export interface CardHow {
  kind: 'pick' | 'steps' | 'parallel'
  title: string
  options: { title: string; detail: string }[]
  steps: CardStep[]
  tracks: { owner: string; text: string }[]
}

export interface ProblemCardData {
  current_status: string
  baton_note: string
  diagram: { lanes: CardLane[]; join_note: string; join_sources: string[]; chain: CardChainNode[] } | null
  when: CardParagraph
  what: CardParagraph
  why: CardParagraph
  how: CardHow[]
  participants: { name: string; role: string; side: 'us' | 'agent' | 'end_customer' | 'factory' }[]
}

export interface CardResult {
  status: 'ok' | 'empty' | 'skipped' | 'error'
  reason: string
  reason_args: Record<string, string>
  card: Partial<ProblemCardData>
  stages: [string, string][]
  dropped: string[]
  fixed: string[]
  cached: boolean
  model: string
  prompt_version: string
  seconds: number
  generated_at: string
}

export const fetchCard = (id: string, opt: { generate?: boolean; refresh?: boolean } = {}) =>
  getJson<CardResult>(
    `/api/ae/tickets/${enc(id)}/card?lang=${currentLang()}` +
      (opt.refresh ? '&refresh=true' : opt.generate ? '&generate=true' : ''),
  )
