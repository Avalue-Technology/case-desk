<script setup lang="ts">
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { fetchOpenTickets, fetchPastCounts, type PastCount, type TicketRow } from './api'
import { stageGroup, type StageGroup } from '../../shared/stage'

const GROUPS: StageGroup[] = ['open', 'handling', 'pending']
import TicketList from './TicketList.vue'
import TicketDetail from './TicketDetail.vue'

const route = useRoute()
const router = useRouter()
const { t } = useI18n()

const all = ref<TicketRow[]>([])
const past = ref<Record<string, PastCount>>({})
const loading = ref(false)
const error = ref('')
let listScroll = 0

const q = (k: string) => (typeof route.query[k] === 'string' ? (route.query[k] as string) : null)
const status = computed(() => {
  const s = q('s')
  return s && (GROUPS as string[]).includes(s) ? (s as StageGroup) : null
})
const openId = computed(() => q('t'))

const rows = computed(() =>
  status.value ? all.value.filter((r) => stageGroup(r.status) === status.value) : all.value,
)
const counts = computed(() => {
  const c: Record<string, number> = {}
  for (const r of all.value) {
    const g = stageGroup(r.status)
    c[g] = (c[g] ?? 0) + 1
  }
  return c
})
const pos = computed(() => rows.value.findIndex((r) => r.id === openId.value) + 1)

onMounted(async () => {
  loading.value = true
  try {
    all.value = await fetchOpenTickets()
  } catch (e) {
    error.value = e instanceof Error ? e.message : String(e)
    return
  } finally {
    loading.value = false
  }
  try {
    past.value = await fetchPastCounts(all.value.map((r) => r.id))
  } catch {
    past.value = {}
  }
})

const keepS = () => (status.value ? { s: status.value } : {})
const scroller = () => document.querySelector('.cd-main')

function setStatus(s: string | null): void {
  router.replace({ query: s ? { s } : {} })
}

function open(id: string): void {
  listScroll = scroller()?.scrollTop ?? 0
  router.push({ query: { ...keepS(), t: id } })
}

function go(delta: number): void {
  const r = rows.value[pos.value - 1 + delta]
  if (r) router.replace({ query: { ...keepS(), t: r.id } })
}

watch(openId, async (id, old) => {
  const el = scroller()
  if (!el) return
  if (!id && old) {
    await nextTick()
    el.scrollTop = listScroll
  } else if (id) {
    el.scrollTop = 0
  }
})
</script>

<template>
  <TicketDetail
    v-if="openId"
    :id="openId"
    :pos="pos"
    :total="rows.length"
    :scope="status ?? t('review.allOpen')"
    @back="router.push({ query: keepS() })"
    @prev="go(-1)"
    @next="go(1)"
  />
  <section v-else class="rv">
    <div class="rv-head">
      <h1>{{ $t('features.aeReview.title') }}</h1>
      <span class="muted">{{ $t('review.sub') }}</span>
    </div>
    <div class="rv-filter" role="tablist" :aria-label="$t('review.filterLabel')">
      <button type="button" role="tab" :aria-selected="!status" :class="{ on: !status }" @click="setStatus(null)">
        {{ $t('review.allOpen') }}<span class="n">{{ all.length }}</span>
      </button>
      <button
        v-for="s in GROUPS"
        :key="s"
        type="button"
        role="tab"
        :aria-selected="status === s"
        :class="{ on: status === s }"
        @click="setStatus(s)"
      >
        {{ $t(`review.g.${s}`) }}<span class="n">{{ counts[s] ?? 0 }}</span>
      </button>
    </div>
    <TicketList :rows="rows" :loading="loading" :error="error" :past="past" @open="open" />
  </section>
</template>

<style scoped>
.rv-head { display: flex; align-items: baseline; gap: 14px; margin-bottom: 16px; }
h1 { margin: 0; font-size: 22px; color: var(--c-primary); }
.rv-filter { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 12px; }
.rv-filter button {
  display: inline-flex; align-items: baseline; gap: 8px;
  padding: 6px 14px; border: 1px solid var(--c-border); border-radius: 999px;
  background: var(--c-surface); cursor: pointer;
}
.rv-filter button:hover { border-color: var(--c-accent); }
.rv-filter button.on { border-color: var(--c-accent); background: var(--c-accent-soft); color: var(--c-accent); font-weight: 600; }
.n { font-size: 12px; color: var(--c-text-muted); font-family: var(--font-mono); }
.rv-filter button.on .n { color: var(--c-accent); }
</style>
