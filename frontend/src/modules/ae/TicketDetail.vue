<script setup lang="ts">
import { stageLabel } from '../../shared/stage'
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import {
  day, fetchRelated, fetchRelatedRma, fetchRma, fetchTicket, isHotStatus, isRmaId,
  type RelatedResult, type RelatedRmaResult, type Rma, type Ticket,
} from './api'
import AiDigest from './AiDigest.vue'
import ProblemCard from './ProblemCard.vue'
import SourceDrawer from './SourceDrawer.vue'

const props = defineProps<{ id: string; pos: number; total: number; scope: string }>()
const { t } = useI18n()
defineEmits<{ back: []; prev: []; next: [] }>()

const ticket = ref<Ticket | null>(null)
const related = ref<RelatedResult | null>(null)
const saidOpen = ref(false)
const saidLong = computed(() => (ticket.value?.work_description ?? '').length > 220)

const relatedRma = ref<RelatedRmaResult | null>(null)
const error = ref('')
const relError = ref('')
const tab = ref<'digest' | 'card'>('digest')
const sourceId = ref<string | null>(null)
const fetchedRma = ref<Rma | null>(null)

const source = computed(() =>
  sourceId.value && sourceId.value === ticket.value?.id
    ? ticket.value
    : related.value?.items.find((i) => i.ticket.id === sourceId.value)?.ticket ?? null,
)
const rmaSource = computed<Rma | null>(() => {
  const id = sourceId.value
  if (!id || !isRmaId(id)) return null
  const r = relatedRma.value
  return r?.items.find((i) => i.rma.id === id)?.rma ?? (r?.own_rma?.id === id ? r.own_rma : null)
    ?? (fetchedRma.value?.id === id ? fetchedRma.value : null)
})

watch(sourceId, async (id) => {
  if (!id || !isRmaId(id) || rmaSource.value) return
  try {
    const r = await fetchRma(id)
    if (sourceId.value === id) fetchedRma.value = r
  } catch {
    fetchedRma.value = null
  }
})

async function load(id: string): Promise<void> {
  ticket.value = null
  related.value = null
  relatedRma.value = null
  fetchedRma.value = null
  error.value = ''
  relError.value = ''
  sourceId.value = null
  try {
    ticket.value = await fetchTicket(id)
  } catch (e) {
    error.value = e instanceof Error ? e.message : String(e)
    return
  }
  try {
    const [rel, rma] = await Promise.all([fetchRelated(id), fetchRelatedRma(id)])
    if (props.id === id) {
      related.value = rel
      relatedRma.value = rma
    }
  } catch (e) {
    relError.value = e instanceof Error ? e.message : String(e)
  }
}

const dueLeft = computed<number | null>(() => {
  const due = ticket.value?.completion_due
  if (!due) return null
  const [y, m, d] = due.split('-').map(Number)
  const end = new Date(y, m - 1, d).getTime()
  const now = new Date()
  const today = new Date(now.getFullYear(), now.getMonth(), now.getDate()).getTime()
  return Math.round((end - today) / 86400000)
})

const scopeText = computed(() => {
  const r = related.value
  if (!r) return ''
  const model = ticket.value?.model ?? ''
  return r.scope === 'model'
    ? t('detail.scopeModel', { model })
    : t('detail.scopeSeries', { model, prefix: r.series_prefix })
})
const rmaScopeText = computed(() => {
  const r = relatedRma.value
  if (!r) return ''
  const model = ticket.value?.model ?? ''
  return r.scope === 'model'
    ? t('detail.scopeModel', { model })
    : t('detail.scopeSeries', { model, prefix: r.series_prefix })
})

const partsBrief = (r: Rma) =>
  r.parts.length
    ? r.parts.map((p) => p.part_no).join(t('rma.sep'))
    : r.repair_status
      ? t('detail.rmaNoPart')
      : ''

watch(() => props.id, load, { immediate: true })
</script>

<template>
  <section class="td">
    <div class="td-nav">
      <button type="button" class="btn-ghost" @click="$emit('back')">{{ $t('detail.back') }}</button>
      <span v-if="pos" class="td-pos muted">{{ scope }} · {{ pos }} / {{ total }}</span>
      <button type="button" class="btn-ghost" :disabled="pos <= 1" :aria-label="$t('detail.prevLabel')" @click="$emit('prev')">{{ $t('detail.prev') }}</button>
      <button type="button" class="btn-ghost" :disabled="!pos || pos >= total" :aria-label="$t('detail.nextLabel')" @click="$emit('next')">{{ $t('detail.next') }}</button>
    </div>

    <p v-if="error" class="err">{{ $t('list.loadFail', { err: error }) }}</p>
    <template v-else-if="ticket">
      <article class="panel td-ticket">
        <div class="td-idrow">
          <span class="mono td-id">{{ ticket.id }}</span>
          <span class="st" :class="{ hot: isHotStatus(ticket.status) }">{{ stageLabel(ticket.status, $i18n.locale) }}</span>
        </div>
        <h1>{{ ticket.model }}<span v-if="ticket.subject" class="td-cat">{{ ticket.subject }}</span></h1>
        <dl class="td-meta">
          <div><dt>{{ $t('detail.account') }}</dt><dd>{{ ticket.account }}<span v-if="ticket.contact" class="muted">・{{ ticket.contact }}</span></dd></div>
          <div v-if="ticket.erp_material"><dt>{{ $t('detail.material') }}</dt><dd class="mono">{{ ticket.erp_material }}</dd></div>
          <div><dt>{{ $t('detail.created') }}</dt><dd class="mono">{{ day(ticket.reported_on) }}</dd></div>
          <div v-if="ticket.cfqr_id"><dt>{{ $t('detail.cfqr') }}</dt><dd class="mono">{{ ticket.cfqr_id }}</dd></div>
        </dl>
        <section v-if="ticket.work_description" class="td-said" :class="{ open: saidOpen }">
          <h2>{{ $t('log.said') }}</h2>
          <p>{{ ticket.work_description }}</p>
          <button v-if="saidLong" type="button" class="td-more" @click="saidOpen = !saidOpen">
            {{ saidOpen ? $t('detail.less') : $t('detail.more') }}
          </button>
        </section>

        <dl class="td-meta td-type">
          <div><dt>{{ $t('detail.serviceCategory') }}</dt><dd>{{ ticket.category || '—' }}</dd></div>
          <div><dt>{{ $t('detail.categoryName') }}</dt><dd>{{ ticket.category_name || '—' }}</dd></div>
          <div>
            <dt>{{ $t('detail.rating') }}</dt>
            <dd class="mono">{{ ticket.case_type ? ticket.case_type.rating : '—' }}</dd>
          </div>
          <div>
            <dt>{{ $t('detail.due') }}</dt>
            <dd class="mono">
              {{ ticket.completion_due ?? '—' }}
              <span v-if="dueLeft !== null" :class="dueLeft < 0 ? 'due-over' : 'muted'">
                （{{ dueLeft < 0 ? $t('detail.overdue', -dueLeft) : $t('detail.left', dueLeft) }}）
              </span>
            </dd>
          </div>
          <div>
            <dt>{{ $t('detail.rma') }}</dt>
            <dd class="mono">
              <RouterLink
                v-if="relatedRma?.own_rma"
                class="src mono"
                :to="{ path: '/rma', query: { r: ticket.rma_id } }"
              >{{ ticket.rma_id }}</RouterLink>
              <template v-else>{{ ticket.rma_id || '—' }}</template>
            </dd>
          </div>
        </dl>
        <p v-if="ticket.case_type?.match === 'guess'" class="td-guess muted">
          {{ $t('detail.guess', { catName: ticket.category_name, name: ticket.case_type.name }) }}
        </p>
      </article>

      <div class="td-grid">
        <div class="panel td-ai">
          <div class="tabs" role="tablist">
            <button type="button" role="tab" :aria-selected="tab === 'digest'" :class="{ on: tab === 'digest' }" @click="tab = 'digest'">{{ $t('digest.title') }}</button>
            <button type="button" role="tab" :aria-selected="tab === 'card'" :class="{ on: tab === 'card' }" @click="tab = 'card'">{{ $t('card.title') }}</button>
          </div>
          <AiDigest v-if="tab === 'digest'" :ticket-id="ticket.id" @source="(id) => (sourceId = id)" />
          <ProblemCard v-else :ticket-id="ticket.id" @source="(id) => (sourceId = id)" />
        </div>

        <aside class="panel td-side">
          <div class="side-head">
            <h2>{{ $t('detail.related') }}</h2>
            <span v-if="related" class="muted">{{ $t('detail.relatedCount', related.items.length) }}</span>
          </div>
          <p v-if="related" class="side-scope muted">{{ scopeText }}</p>
          <p v-if="relError" class="err">{{ $t('list.loadFail', { err: relError }) }}</p>
          <p v-else-if="!related" class="muted">{{ $t('detail.searching') }}</p>
          <p v-else-if="!related.items.length" class="muted">{{ $t('detail.relatedNone') }}</p>
          <ul v-else class="rel">
            <li v-for="i in related.items" :key="i.ticket.id" :class="{ on: i.ticket.id === sourceId }">
              <button type="button" class="rel-id mono" @click="sourceId = i.ticket.id">{{ i.ticket.id }}</button>
              <span class="st" :class="{ hot: isHotStatus(i.ticket.status) }">{{ stageLabel(i.ticket.status, $i18n.locale) }}</span>
              <span class="rel-sub"><b>{{ i.ticket.model }}</b> · {{ i.ticket.category_name || i.ticket.category }}</span>
            </li>
          </ul>

          <div class="side-head side-rma">
            <h2>{{ $t('detail.relatedRma') }}</h2>
            <span v-if="relatedRma" class="muted">{{ $t('detail.relatedRmaCount', relatedRma.items.length) }}</span>
          </div>
          <p v-if="relatedRma" class="side-scope muted">{{ rmaScopeText }}</p>
          <p v-if="!relatedRma && !relError" class="muted">{{ $t('detail.searching') }}</p>
          <p v-else-if="!relatedRma?.items.length" class="muted">{{ $t('detail.rmaNone') }}</p>
          <ul v-else class="rel">
            <li v-for="i in relatedRma.items" :key="i.rma.id" :class="{ on: i.rma.id === sourceId }">
              <button type="button" class="rel-id mono" @click="sourceId = i.rma.id">{{ i.rma.id }}</button>
              <span class="st">{{ $t(`rma.st.${i.rma.status}`) }}</span>
              <span class="rel-sub"><b>{{ i.rma.model }}</b> · <span class="mono">{{ i.rma.trouble_code }}</span></span>
              <span v-if="partsBrief(i.rma)" class="rel-parts mono">{{ partsBrief(i.rma) }}</span>
            </li>
          </ul>
        </aside>
      </div>

      <SourceDrawer v-if="source" :t="source" @close="sourceId = null" />
      <SourceDrawer v-else-if="rmaSource" :r="rmaSource" @close="sourceId = null" />
    </template>
    <p v-else class="muted">{{ $t('list.loading') }}</p>
  </section>
</template>

<style scoped>
.td-said { margin: 14px 0 0; padding: 2px 0 2px 12px;
           border-left: 3px solid var(--c-border-strong); }
.td-said h2 { margin: 0 0 4px; font-size: 12px; font-weight: 600; color: var(--c-text-muted); }
.td-said p { margin: 0; white-space: pre-line; line-height: 1.7;
             display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }
.td-said.open p { -webkit-line-clamp: unset; }
.td-more { margin-top: 4px; padding: 0; font-size: 12px; color: var(--c-accent);
           background: none; border: none; cursor: pointer; }
.td-nav { display: flex; align-items: center; gap: 8px; margin-bottom: 14px; }
.td-pos { margin: 0 6px 0 8px; font-size: 13px; }
.btn-ghost {
  padding: 5px 10px; border: 1px solid var(--c-border); border-radius: var(--radius-sm);
  background: var(--c-surface); cursor: pointer;
}
.btn-ghost:hover:not(:disabled) { border-color: var(--c-accent); color: var(--c-accent); }
.btn-ghost:disabled { opacity: 0.45; cursor: default; }

.panel { background: var(--c-surface); border: 1px solid var(--c-border); border-radius: var(--radius-sm); box-shadow: var(--shadow); padding: 18px 20px; }

.td-ticket { margin-bottom: 18px; }
.td-idrow { display: flex; align-items: baseline; gap: 10px; }
.td-id { font-size: 13px; color: var(--c-text-muted); }
.td-ticket h1 { margin: 6px 0 12px; font-size: 22px; color: var(--c-primary); }
.td-cat { margin-left: 12px; font-size: 15px; font-weight: 500; color: var(--c-text-muted); }
.td-meta { display: flex; flex-wrap: wrap; gap: 8px 28px; margin: 0 0 18px; }
.td-type { margin: 0; padding-top: 14px; border-top: 1px solid var(--c-border); }
.due-over { color: var(--c-hot); font-weight: 600; }
.td-guess { margin: 10px 0 0; font-size: 12.5px; max-width: 62ch; }
.td-meta div { display: flex; align-items: baseline; gap: 8px; }
.td-meta dt { font-size: 12px; color: var(--c-text-muted); }
.td-meta dd { margin: 0; }
.td-text { margin: 0 0 14px; line-height: 1.7; white-space: pre-line; }
.td-text:last-child { margin-bottom: 0; }
.td-sub { margin: 0 0 6px; font-size: 13px; font-weight: 600; color: var(--c-text-muted); }

.td-grid { display: grid; grid-template-columns: minmax(0, 1fr) 340px; gap: 18px; align-items: start; }
.tabs { display: flex; gap: 4px; margin: -6px 0 16px; border-bottom: 1px solid var(--c-border); }
.tabs button {
  padding: 8px 12px; border: none; background: none; cursor: pointer; color: var(--c-text-muted);
  border-bottom: 2px solid transparent; margin-bottom: -1px; font-weight: 600;
}
.tabs button.on { color: var(--c-accent); border-bottom-color: var(--c-accent); }
.td-empty { padding: 28px 8px 32px; text-align: center; }
.td-empty p { margin: 0 0 6px; }

.side-head { display: flex; align-items: baseline; gap: 10px; }
.side-head h2 { margin: 0; font-size: 14px; color: var(--c-primary); }
.side-scope { margin: 4px 0 8px; font-size: 12px; }
.side-rma { margin-top: 18px; padding-top: 14px; border-top: 1px solid var(--c-border); }
.side-rma ~ p { margin: 6px 0 0; font-size: 13px; }
.rel { list-style: none; margin: 0; padding: 0; }
.rel li {
  display: flex; flex-wrap: wrap; align-items: baseline; gap: 2px 10px;
  padding: 8px 6px; border-bottom: 1px solid var(--c-border); border-radius: var(--radius-sm);
}
.rel li:last-child { border-bottom: none; }
.rel li.on { background: var(--c-accent-soft); }
.rel-id { border: none; background: none; padding: 0; cursor: pointer; color: var(--c-accent); font-size: 12px; text-decoration: underline dotted; }
.rel-sub { flex-basis: 100%; font-size: 12px; color: var(--c-text-muted); }
.rel-sub b { color: var(--c-text); font-weight: 600; }
.rel-parts { flex-basis: 100%; font-size: 11px; color: var(--c-ai); }

.src {
  border: 1px solid var(--c-border); background: var(--c-surface); color: var(--c-accent);
  padding: 0 6px; border-radius: 4px; font-size: 12px; line-height: 20px; cursor: pointer;
}
.src:hover { border-color: var(--c-accent); background: var(--c-accent-soft); }

.st { font-size: 12px; color: var(--c-text-muted); }
.st.hot { padding: 2px 8px; border-radius: var(--radius-sm); background: var(--c-hot-soft); color: var(--c-hot); font-weight: 600; }
.err { color: var(--c-error); }
</style>
