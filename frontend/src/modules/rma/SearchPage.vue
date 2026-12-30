<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { fetchRmas, match, PIPELINE, type RmaRow } from './api'
import RmaList from './RmaList.vue'
import RmaDetail from './RmaDetail.vue'

const route = useRoute()
const router = useRouter()

const all = ref<RmaRow[]>([])
const loading = ref(false)
const error = ref('')
let listScroll = 0

const CUSTOMERS = [
  { key: 'yamato', label: 'Yamato', name: '大和精機工業株式会社' },
  { key: 'ktc', label: 'KTC Rail', name: 'KTC Rail Solutions GmbH' },
] as const

const str = (k: string) => (typeof route.query[k] === 'string' ? (route.query[k] as string) : '')
const q = computed(() => str('q'))
const status = computed(() => (PIPELINE as readonly string[]).includes(str('s')) ? str('s') : '')
const cust = computed(() => (CUSTOMERS.some((c) => c.key === str('c')) ? str('c') : ''))
const custName = (key: string) => CUSTOMERS.find((c) => c.key === key)?.name ?? ''
const openId = computed(() => str('r') || null)

const searched = computed(() => all.value.filter((r) => match(r, q.value)))
const byCust = computed(() =>
  cust.value ? searched.value.filter((r) => r.customer_name === custName(cust.value)) : searched.value,
)
const rows = computed(() =>
  status.value ? byCust.value.filter((r) => r.status === status.value) : byCust.value,
)
const counts = computed(() => {
  const c: Record<string, number> = {}
  for (const r of byCust.value) c[r.status] = (c[r.status] ?? 0) + 1
  return c
})
const custCounts = computed(() => {
  const inStatus = status.value
    ? searched.value.filter((r) => r.status === status.value)
    : searched.value
  const c: Record<string, number> = { '': inStatus.length }
  for (const x of CUSTOMERS) c[x.key] = inStatus.filter((r) => r.customer_name === x.name).length
  return c
})
const pos = computed(() => rows.value.findIndex((r) => r.id === openId.value) + 1)
const MARK_MAX = 20
const mark = computed(() => !!q.value && searched.value.length <= MARK_MAX)

onMounted(async () => {
  loading.value = true
  try {
    all.value = await fetchRmas()
  } catch (e) {
    error.value = e instanceof Error ? e.message : String(e)
  } finally {
    loading.value = false
  }
})

const keep = () => ({
  ...(q.value ? { q: q.value } : {}),
  ...(cust.value ? { c: cust.value } : {}),
  ...(status.value ? { s: status.value } : {}),
})
const scroller = () => document.querySelector('.cd-main')

function setQuery(v: string): void {
  router.replace({ query: { ...keep(), ...(v ? { q: v } : { q: undefined }), r: undefined } })
}
function setStatus(s: string): void {
  router.replace({ query: { ...keep(), ...(s ? { s } : { s: undefined }), r: undefined } })
}
function setCust(c: string): void {
  router.replace({ query: { ...keep(), ...(c ? { c } : { c: undefined }), r: undefined } })
}
function open(id: string): void {
  listScroll = scroller()?.scrollTop ?? 0
  router.push({ query: { ...keep(), r: id } })
}
function go(delta: number): void {
  const r = rows.value[pos.value - 1 + delta]
  if (r) router.replace({ query: { ...keep(), r: r.id } })
}

watch(openId, async (id, old) => {
  const el = scroller()
  if (!el) return
  if (!id && old) el.scrollTop = listScroll
  else if (id) el.scrollTop = 0
})
</script>

<template>
  <RmaDetail
    v-if="openId"
    :id="openId"
    :pos="pos"
    :total="rows.length"
    @back="router.push({ query: keep() })"
    @prev="go(-1)"
    @next="go(1)"
  />
  <section v-else class="rs">
    <div class="rs-head">
      <h1>{{ $t('features.rmaSearch.title') }}</h1>
      <span class="muted">{{ $t('rmaList.sub', { n: all.length }) }}</span>
    </div>

    <div class="rs-search">
      <input
        :value="q"
        type="search"
        class="rs-input"
        :placeholder="$t('rmaList.placeholder')"
        :aria-label="$t('rmaList.placeholder')"
        @input="setQuery(($event.target as HTMLInputElement).value)"
      />
      <span v-if="q" class="rs-n">{{ $t('rmaList.matched', { n: searched.length }) }}</span>
    </div>

    <div class="rs-filter" role="tablist" :aria-label="$t('rmaList.custFilterLabel')">
      <span class="rs-lab">{{ $t('rmaList.customer') }}</span>
      <button type="button" role="tab" :aria-selected="!cust" :class="{ on: !cust }" @click="setCust('')">
        {{ $t('rmaList.all') }}<span class="n">{{ custCounts[''] }}</span>
      </button>
      <button
        v-for="x in CUSTOMERS"
        :key="x.key"
        type="button"
        role="tab"
        :aria-selected="cust === x.key"
        :class="{ on: cust === x.key }"
        @click="setCust(x.key)"
      >
        {{ x.label }}<span class="n">{{ custCounts[x.key] }}</span>
      </button>
    </div>

    <div class="rs-filter" role="tablist" :aria-label="$t('rmaList.filterLabel')">
      <span class="rs-lab">{{ $t('rmaList.state') }}</span>
      <button type="button" role="tab" :aria-selected="!status" :class="{ on: !status }" @click="setStatus('')">
        {{ $t('rmaList.all') }}<span class="n">{{ byCust.length }}</span>
      </button>
      <button
        v-for="s in PIPELINE"
        :key="s"
        type="button"
        role="tab"
        :aria-selected="status === s"
        :class="{ on: status === s }"
        @click="setStatus(s)"
      >
        {{ $t(`rma.st.${s}`) }}<span class="n">{{ counts[s] ?? 0 }}</span>
      </button>
    </div>

    <RmaList :rows="rows" :loading="loading" :error="error" :q="q" :mark="mark" @open="open" />
  </section>
</template>

<style scoped>
.rs-head { display: flex; align-items: baseline; gap: 14px; margin-bottom: 14px; }
h1 { margin: 0; font-size: 22px; color: var(--c-primary); }
.rs-search { display: flex; align-items: center; gap: 12px; margin-bottom: 12px; }
.rs-input {
  flex: 1; max-width: 480px; padding: 9px 14px; font-size: 13px;
  font-family: var(--font-mono);
  border: 1px solid var(--c-border); border-radius: var(--radius-sm); background: var(--c-surface);
}
.rs-input:focus { outline: none; border-color: var(--c-accent); box-shadow: 0 0 0 3px var(--c-accent-soft); }
.rs-n { font-size: 13px; color: var(--c-text-muted); }
.rs-filter { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin-bottom: 8px; }
.rs-filter + .rs-filter { margin-bottom: 12px; }
.rs-lab { width: 34px; font-size: 12px; color: var(--c-text-muted); }
.rs-filter button {
  display: inline-flex; align-items: baseline; gap: 8px;
  padding: 6px 14px; border: 1px solid var(--c-border); border-radius: 999px;
  background: var(--c-surface); cursor: pointer;
}
.rs-filter button:hover { border-color: var(--c-accent); }
.rs-filter button.on { border-color: var(--c-accent); background: var(--c-accent-soft); color: var(--c-accent); font-weight: 600; }
.n { font-size: 12px; color: var(--c-text-muted); font-family: var(--font-mono); }
.rs-filter button.on .n { color: var(--c-accent); }
</style>
