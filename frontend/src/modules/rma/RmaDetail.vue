<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { day, fetchRma, type Rma } from './api'
import { fetchTicket, isRmaId, type Ticket } from '../ae/api'
import RmaLog from '../ae/RmaLog.vue'
import SourceDrawer from '../ae/SourceDrawer.vue'
import BoardFig from './BoardFig.vue'
import BoardLeads from './BoardLeads.vue'
import BoardRest from './BoardRest.vue'
import { view as board } from './boardStore'
import RmaDigest, { type DigestPick } from './RmaDigest.vue'
import RmaReplay from './RmaReplay.vue'
import SourcePane from './SourcePane.vue'

const props = defineProps<{ id: string; pos: number; total: number }>()
defineEmits<{ back: []; prev: []; next: [] }>()

const rma = ref<Rma | null>(null)
const full = ref(false)
const done = computed(() => !!rma.value?.repair_date)
const loading = ref(false)
const error = ref('')

const sourceId = ref<string | null>(null)
const srcRma = ref<Rma | null>(null)
const srcTicket = ref<Ticket | null>(null)

const pick = ref<DigestPick | null>(null)
const mq = window.matchMedia('(min-width: 1401px)')
const wide = ref(mq.matches)
const onMq = (e: MediaQueryListEvent): void => { wide.value = e.matches }
mq.addEventListener('change', onMq)
onBeforeUnmount(() => mq.removeEventListener('change', onMq))
const paned = computed(() => wide.value && !board.value && !!pick.value)

watch(sourceId, async (id) => {
  srcRma.value = null
  srcTicket.value = null
  if (!id) return
  try {
    if (isRmaId(id)) srcRma.value = id === rma.value?.id ? rma.value : await fetchRma(id)
    else srcTicket.value = await fetchTicket(id)
  } catch {
  }
})

watch(
  () => props.id,
  async (id) => {
    loading.value = true
    error.value = ''
    rma.value = null
    full.value = false
    sourceId.value = null
    pick.value = null
    try {
      rma.value = await fetchRma(id)
    } catch (e) {
      error.value = e instanceof Error ? e.message : String(e)
    } finally {
      loading.value = false
    }
  },
  { immediate: true },
)
</script>

<template>
  <section class="rd">
    <div class="rd-nav">
      <button type="button" class="rd-back" @click="$emit('back')">{{ $t('rmaList.back') }}</button>
      <span class="muted">{{ $t('rmaList.pos', { pos, total }) }}</span>
      <button type="button" :disabled="pos <= 1" @click="$emit('prev')">{{ $t('detail.prev') }}</button>
      <button type="button" :disabled="pos >= total" @click="$emit('next')">{{ $t('detail.next') }}</button>
    </div>

    <p v-if="error" class="rd-msg err">{{ $t('list.loadFail', { err: error }) }}</p>
    <p v-else-if="loading" class="rd-msg">{{ $t('list.loading') }}</p>
    <template v-else-if="rma">
      <header class="rd-head">
        <div class="rd-line">
          <span class="mono rd-id">{{ rma.id }}</span>
          <span class="mono muted">{{ $t('rma.barcode') }} {{ rma.barcode }}</span>
        </div>
        <h1>{{ rma.model }}</h1>
        <dl class="rd-meta">
          <div><dt>{{ $t('rmaList.customer') }}</dt><dd>{{ rma.customer_name }}</dd></div>
          <div><dt>{{ $t('rmaList.warranty') }}</dt><dd class="mono">{{ day(rma.warranty_date) }}</dd></div>
          <div v-if="rma.engineer"><dt>{{ $t('rmaList.engineer') }}</dt><dd>{{ rma.engineer }}</dd></div>
          <div v-if="rma.ticket_id">
            <dt>{{ $t('rmaList.ticket') }}</dt>
            <dd>
              <RouterLink class="mono rd-tk" :to="{ path: '/ae/review', query: { t: rma.ticket_id } }">
                {{ rma.ticket_id }}
              </RouterLink>
            </dd>
          </div>
        </dl>
        <RmaLog :r="rma" compact :brief="!full" :story="!done || full" />
        <button type="button" class="rd-more" @click="full = !full">
          {{ $t(full ? 'rma.lessDetail' : 'rma.moreDetail') }}
        </button>
      </header>
      <RmaReplay v-if="done" :r="rma" />
      <div v-else class="rd-grid" :class="{ 'is-one': !board && !paned }">
        <div class="rd-text">
          <RmaDigest :rma-id="rma.id" :linked="paned" @source="sourceId = $event" @pick="pick = $event">
            <template #lead>
              <BoardLeads :rma-id="rma.id" @open="sourceId = $event" />
            </template>
            <template #tail>
              <BoardRest :rma-id="rma.id" @open="sourceId = $event" />
            </template>
          </RmaDigest>
        </div>
        <div v-if="board || paned" class="rd-board">
          <BoardFig v-if="board" />
          <SourcePane v-else-if="pick" v-bind="pick" @open="sourceId = $event" />
        </div>
      </div>

      <SourceDrawer
        v-if="sourceId"
        :t="srcTicket ?? undefined"
        :r="srcRma ?? undefined"
        :id="sourceId"
        @close="sourceId = null"
      />
    </template>
  </section>
</template>

<style scoped>
.rd-nav { display: flex; align-items: center; gap: 10px; margin-bottom: 14px; }
.rd-nav button {
  padding: 5px 12px; border: 1px solid var(--c-border); border-radius: var(--radius-sm);
  background: var(--c-surface); cursor: pointer; font-size: 13px;
}
.rd-nav button:hover:not(:disabled) { border-color: var(--c-accent); }
.rd-nav button:disabled { opacity: .4; cursor: default; }
.rd-back { font-weight: 600; }
.rd-head {
  background: var(--c-surface); border: 1px solid var(--c-border);
  border-radius: var(--radius-sm); box-shadow: var(--shadow); padding: 16px 18px; margin-bottom: 12px;
}
.rd-line { display: flex; align-items: baseline; gap: 14px; font-size: 12px; }
.rd-id { color: var(--c-text-muted); }
h1 { margin: 4px 0 10px; font-size: 22px; color: var(--c-primary); }
.rd-meta { display: flex; flex-wrap: wrap; gap: 8px 28px; margin: 0; }
.rd-meta dt { font-size: 11px; color: var(--c-text-muted); margin-bottom: 1px; }
.rd-meta dd { margin: 0; font-size: 13px; }
.rd-tk { color: var(--c-accent); }
.rd-head :deep(.rl) { margin-top: 12px; border-top: 1px solid var(--c-border); padding-top: 12px; }
.rd-grid {
  display: grid; grid-template-columns: minmax(520px, 1fr) minmax(0, 640px);
  gap: 18px; align-items: start;
}
.rd-grid.is-one { grid-template-columns: minmax(0, 1fr); }
@media (max-width: 1400px) { .rd-grid { grid-template-columns: minmax(0, 1fr); } }
.rd-board { position: sticky; top: 12px; }
@media (max-width: 1400px) { .rd-board { position: static; } }

.rd-more {
  margin-top: 10px; font-size: 12px; padding: 3px 10px; cursor: pointer;
  border: 1px solid var(--c-border); border-radius: 3px; background: var(--c-surface);
  color: var(--c-accent);
}
.rd-more:hover { border-color: var(--c-accent); }
.rd-msg { padding: 24px; margin: 0; color: var(--c-text-muted); }
.rd-msg.err { color: var(--c-error); }
</style>
