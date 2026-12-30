<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { fetchRmaDigest, type DigestQuote, type RmaDigestPoint, type RmaDigestResult } from './api'
import { flyWhile, leave, plane } from '../../shared/plane/plane'
import PaperPlaneIcon from '../../shared/plane/PaperPlaneIcon.vue'
import ModelBadge from '../../shared/ModelBadge.vue'

export interface DigestPick { id: string; quotes: DigestQuote[]; tier?: string; ids: string[] }
const props = defineProps<{ rmaId: string; linked?: boolean }>()
const emit = defineEmits<{ source: [id: string]; pick: [p: DigestPick | null] }>()

const { locale } = useI18n()
const root = ref<HTMLElement | null>(null)
const res = ref<RmaDigestResult | null>(null)
const error = ref('')
const loading = ref(false)
const elapsed = ref(0)
let timer: number | undefined

const on = ref<{ p: RmaDigestPoint; id: string } | null>(null)
const ids = computed(() => [
  ...new Set((res.value?.sections ?? []).flatMap((s) => s.points.flatMap((p) => p.sources))),
])
function pick(p: RmaDigestPoint, id = p.sources[0]): void {
  if (!id || (on.value?.p === p && on.value.id === id)) return
  on.value = { p, id }
  emit('pick', { id, quotes: p.quotes[id] ?? [], tier: res.value?.tiers[id], ids: ids.value })
}
let mx = -1
let my = -1
function hoverPick(e: MouseEvent, p: RmaDigestPoint, id?: string): void {
  if (e.clientX === mx && e.clientY === my) return
  mx = e.clientX
  my = e.clientY
  pick(p, id)
}
watch(res, (r) => {
  on.value = null
  const all = r?.sections.flatMap((s) => s.points) ?? []
  const first = all.find((p) => p.lead) ?? all[0]
  if (first) pick(first)
  else emit('pick', null)
})

async function load(id: string, refresh = false): Promise<void> {
  loading.value = true
  error.value = ''
  if (!refresh) res.value = null
  elapsed.value = 0
  window.clearInterval(timer)
  timer = window.setInterval(() => elapsed.value++, 1000)
  try {
    const r = await flyWhile(() => root.value, fetchRmaDigest(id, refresh))
    if (props.rmaId === id) res.value = r
  } catch (e) {
    error.value = e instanceof Error ? e.message : String(e)
  } finally {
    loading.value = false
    window.clearInterval(timer)
  }
}

watch(() => props.rmaId, (id) => load(id), { immediate: true })
watch(locale, () => load(props.rmaId))
onBeforeUnmount(() => {
  window.clearInterval(timer)
  if (plane.mode === 'fly') leave()
})
</script>

<template>
  <div ref="root" class="rg">
    <header class="rg-head">
      <PaperPlaneIcon />
      <b class="rg-title">{{ $t('rmaDigest.title') }}</b>
      <ModelBadge :model="res?.model" />
      <span v-if="res?.status === 'ok' && !loading" class="rg-stamp">
        {{ $t(`rmaDigest.scope.${res.scope}`, { x: res.scope_label, pool: res.pool_count }) }}
        {{ $t('rmaDigest.stamp', { n: res.rma_ids.length, t: res.ticket_ids.length, s: res.seconds }) }}
      </span>
      <button
        v-if="res && res.status !== 'skipped'"
        type="button"
        class="rg-redo"
        :disabled="loading"
        @click="load(rmaId, true)"
      >
        {{ $t('digest.redo') }}
      </button>
    </header>

    <slot name="lead" />

    <p v-if="loading && !res" class="rg-wait">
      <span class="dot" /><span class="dot" /><span class="dot" />
      {{ $t('rmaDigest.waiting', { n: elapsed }) }}
    </p>
    <p v-else-if="error" class="rg-msg err">{{ $t('list.loadFail', { err: error }) }}</p>
    <p v-else-if="res && res.status !== 'ok'" class="rg-msg" :class="{ err: res.status === 'error' }">
      {{ $t(`rmaDigest.${res.reason}`, res.reason_args) }}
    </p>
    <template v-else-if="res">
      <section v-for="s in res.sections" :key="s.key" class="rg-sec" :class="{ fade: loading }">
        <h3>{{ $t(`rmaDigest.sec.${s.key}`) }}</h3>
        <ul v-if="s.points.length">
          <li
            v-for="(p, i) in s.points"
            :key="i"
            :class="{ 'is-on': linked && on?.p === p }"
            @mousemove="hoverPick($event, p)"
            @click="pick(p)"
          >
            <span :class="{ lead: p.lead }">{{ p.text }}</span>
            <span class="srcs">
              <button v-for="id in p.sources" :key="id" type="button" class="src mono"
                      :class="{ 'is-on': linked && on?.p === p && on.id === id }"
                      @mousemove.stop="hoverPick($event, p, id)" @focus="pick(p, id)"
                      @click.stop="emit('source', id)">{{ id }}</button>
            </span>
          </li>
        </ul>
        <p v-else class="rg-none">{{ $t(`rmaDigest.none.${s.key}`) }}</p>
      </section>
      <p v-if="res.dropped" class="rg-foot">{{ $t('digest.footDropped', res.dropped) }}</p>
    </template>
    <slot name="tail" />
  </div>
</template>

<style scoped>
.rg {
  border: 1px solid var(--c-ai-border); border-radius: var(--radius-sm);
  background: linear-gradient(180deg, var(--c-ai-soft) 0%, var(--c-surface) 140px);
  padding: 14px 18px 12px;
}
.rg-head { display: flex; align-items: center; flex-wrap: wrap; gap: 8px 10px; margin-bottom: 6px; }
.rg-title { font-size: 15px; color: var(--c-primary); }
.rg-stamp { font-size: 12px; color: var(--c-text-muted); }
.rg-redo {
  margin-left: auto; padding: 4px 10px; font-size: 12px; cursor: pointer;
  border: 1px solid var(--c-ai-border); border-radius: var(--radius-sm);
  background: var(--c-surface); color: var(--c-ai);
}
.rg-redo:hover:not(:disabled) { border-color: var(--c-ai); }
.rg-redo:disabled { opacity: 0.5; cursor: default; }
.rg-sec {
  padding: 12px 0 4px; border-top: 1px dashed var(--c-ai-border); margin-top: 10px;
  transition: opacity 0.2s;
}
.rg-sec:first-of-type { border-top: none; margin-top: 4px; }
.rg-sec.fade { opacity: 0.45; }
.rg-sec h3 { margin: 0 0 8px; font-size: 13px; color: var(--c-ai); }
.rg-sec ul { margin: 0; padding-left: 18px; }
.rg-sec li { line-height: 1.7; margin-bottom: 6px; }
.rg-sec li.is-on { background: var(--c-ai-soft); box-shadow: -22px 0 0 var(--c-ai-soft), 6px 0 0 var(--c-ai-soft); }
.src.is-on { color: var(--c-accent); border-bottom-color: var(--c-accent); }
.rg-sec li::marker { color: var(--c-ai-border); }
.lead { text-decoration: underline var(--c-hot) 2px; text-underline-offset: 4px; }
.srcs { display: inline-flex; flex-wrap: wrap; gap: 4px; margin-left: 8px; vertical-align: 1px; }
.src {
  padding: 0 2px; font-size: 11px; line-height: 18px; text-decoration: none;
  color: var(--c-text-muted); border-bottom: 1px dotted var(--c-border-strong);
}
button.src { cursor: pointer; background: none; border-top: none; border-left: none; border-right: none; }
.src:hover { color: var(--c-accent); border-bottom-color: var(--c-accent); }
.rg-none { margin: 0; font-size: 13px; color: var(--c-text-muted); }
.rg-foot { margin: 10px 0 0; font-size: 12px; color: var(--c-text-muted); }
.rg-wait { display: flex; align-items: center; gap: 6px; margin: 16px 0 12px; color: var(--c-text-muted); }
.dot { width: 6px; height: 6px; border-radius: 50%; background: var(--c-ai); animation: blink 1.2s infinite; }
.dot:nth-child(2) { animation-delay: 0.2s; background: var(--c-ai-2); }
.dot:nth-child(3) { animation-delay: 0.4s; }
.dot:last-of-type { margin-right: 6px; }
@keyframes blink { 0%, 80%, 100% { opacity: 0.25; } 40% { opacity: 1; } }
.rg-msg { margin: 14px 0 10px; color: var(--c-text-muted); }
.err { color: var(--c-error); }
</style>
