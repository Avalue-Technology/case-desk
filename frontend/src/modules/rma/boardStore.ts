import { computed, ref } from 'vue'
import { fetchBoard, fetchRmaLeads, type BoardSpot, type BoardView, type RmaLeadsResult } from './api'

export const view = ref<BoardView | null>(null)
export const leads = ref<RmaLeadsResult | null>(null)
export const loading = ref(false)
export const leadsBusy = ref(false)
export const hover = ref('')
export const open = ref('')
export const widen = ref(false)
export const all = ref(false)

let seq = 0

export async function loadBoard(id: string): Promise<void> {
  const mine = ++seq
  view.value = null
  leads.value = null
  open.value = ''
  hover.value = ''
  all.value = false
  loading.value = true
  try {
    const v = await fetchBoard(id, widen.value)
    if (mine !== seq) return
    view.value = v
  } catch {
    if (mine === seq) view.value = null
  } finally {
    if (mine === seq) loading.value = false
  }
  if (!view.value) return
  leadsBusy.value = true
  try {
    const l = await fetchRmaLeads(id, widen.value)
    if (mine !== seq) return
    leads.value = l
  } catch {
    if (mine === seq) leads.value = null
  } finally {
    if (mine === seq) leadsBusy.value = false
  }
}

export const rows = computed<BoardSpot[]>(() => {
  const s = view.value?.spots ?? []
  return [...s]
    .filter((x) => x.count > 0)
    .sort((a, b) => Number(b.mine) - Number(a.mine) || b.count - a.count)
})
export const cold = computed(() => (view.value?.spots ?? []).filter((x) => x.count === 0).length)

export const leadRows = computed(() =>
  (leads.value?.status === 'ok' ? leads.value.items : [])
    .map((lead) => ({ lead, spot: rows.value.find((r) => r.ref === lead.ref) }))
    .filter((x): x is { lead: (typeof x)['lead']; spot: BoardSpot } => !!x.spot),
)
export const leadRefs = computed(() => new Set(leadRows.value.map((x) => x.lead.ref)))
export const rest = computed(() => rows.value.filter((r) => !leadRefs.value.has(r.ref)))

export const TOP_N = 5
export const capped = computed(
  () => view.value?.scope === 'model' && rest.value.length > TOP_N && !all.value,
)
export const shown = computed(() => (capped.value ? rest.value.slice(0, TOP_N) : rest.value))

export function toggle(ref_: string): void {
  open.value = open.value === ref_ ? '' : ref_
}
