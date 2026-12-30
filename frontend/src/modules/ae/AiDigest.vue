<script setup lang="ts">
import { onBeforeUnmount, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { fetchSummary, type SummaryResult } from './api'
import EvidenceRadar from './EvidenceRadar.vue'
import { flyWhile, leave, plane } from '../../shared/plane/plane'
import PaperPlaneIcon from '../../shared/plane/PaperPlaneIcon.vue'
import ModelBadge from '../../shared/ModelBadge.vue'

const props = defineProps<{ ticketId: string }>()
const emit = defineEmits<{ source: [id: string] }>()

const { locale } = useI18n()
const root = ref<HTMLElement | null>(null)
const res = ref<SummaryResult | null>(null)
const error = ref('')
const loading = ref(false)
const elapsed = ref(0)
let timer: number | undefined

async function load(id: string, refresh = false): Promise<void> {
  loading.value = true
  error.value = ''
  if (!refresh) res.value = null
  elapsed.value = 0
  window.clearInterval(timer)
  timer = window.setInterval(() => elapsed.value++, 1000)
  try {
    const r = await flyWhile(() => root.value, fetchSummary(id, refresh))
    if (props.ticketId === id) res.value = r
  } catch (e) {
    error.value = e instanceof Error ? e.message : String(e)
  } finally {
    loading.value = false
    window.clearInterval(timer)
  }
}

watch(() => props.ticketId, (id) => load(id), { immediate: true })
watch(locale, () => load(props.ticketId))
onBeforeUnmount(() => {
  window.clearInterval(timer)
  if (plane.mode === 'fly') leave()
})
</script>

<template>
  <div ref="root" class="ai">
    <header class="ai-head">
      <PaperPlaneIcon />
      <b class="ai-title">{{ $t('digest.title') }}</b>
      <ModelBadge :model="res?.model" />
      <span v-if="res?.status === 'ok' && !loading" class="ai-stamp">
        {{ $t('digest.stamp', { n: res.ref_ids.length, r: res.rma_ids.length, s: res.seconds }) }}
      </span>
      <button
        v-if="res && res.status !== 'skipped'"
        type="button"
        class="ai-redo"
        :disabled="loading"
        @click="load(ticketId, true)"
      >
        {{ $t('digest.redo') }}
      </button>
    </header>

    <section v-if="res?.evidence && res.status === 'ok' && !loading" class="ai-ev">
      <EvidenceRadar :ev="res.evidence" />
      <div class="ai-ev-txt">
        <h3>{{ $t('digest.ev.title') }}</h3>
        <p>{{ $t('digest.ev.tickets', res.evidence) }}</p>
        <p>{{ $t(res.evidence.rma_n ? 'digest.ev.rmas' : 'digest.ev.noRma', res.evidence) }}</p>
      </div>
    </section>

    <p v-if="loading && !res" class="ai-wait">
      <span class="dot" /><span class="dot" /><span class="dot" />
      {{ $t('digest.waiting', { n: elapsed }) }}
    </p>
    <p v-else-if="error" class="ai-msg err">{{ $t('list.loadFail', { err: error }) }}</p>
    <p v-else-if="res && res.status !== 'ok'" class="ai-msg" :class="{ err: res.status === 'error' }">
        {{ $t(`digest.${res.reason}`, res.reason_args) }}
      </p>
    <template v-else-if="res">
      <section v-for="s in res.sections" :key="s.key" class="ai-sec" :class="{ fade: loading }">
        <h3>{{ $t(`digest.sec.${s.key}`) }}</h3>
        <ul v-if="s.points.length">
          <li v-for="(p, i) in s.points" :key="i">
            <span :class="{ lead: p.lead }">{{ p.text }}</span>
            <span class="srcs">
              <template v-for="id in p.sources" :key="id">
                <button v-if="id === ticketId" type="button" class="src own"
                        @click="emit('source', id)">{{ $t('digest.own') }}</button>
                <button v-else type="button" class="src mono" @click="emit('source', id)">{{ id }}</button>
              </template>
            </span>
          </li>
        </ul>
        <p v-else class="ai-none">{{ $t(`digest.none.${s.key}`) }}</p>
      </section>
      <p v-if="res.dropped" class="ai-foot">{{ $t('digest.footDropped', res.dropped) }}</p>
    </template>
  </div>
</template>

<style scoped>
.ai {
  border: 1px solid var(--c-ai-border); border-radius: var(--radius-sm);
  background: linear-gradient(180deg, var(--c-ai-soft) 0%, var(--c-surface) 140px);
  padding: 14px 18px 12px;
}
.ai-head { display: flex; align-items: center; flex-wrap: wrap; gap: 8px 10px; margin-bottom: 6px; }
.ai-title { font-size: 15px; color: var(--c-primary); }
.ai-stamp { font-size: 12px; color: var(--c-text-muted); }
.ai-redo {
  margin-left: auto; padding: 4px 10px; font-size: 12px; cursor: pointer;
  border: 1px solid var(--c-ai-border); border-radius: var(--radius-sm); background: var(--c-surface); color: var(--c-ai);
}
.ai-redo:hover:not(:disabled) { border-color: var(--c-ai); }
.ai-redo:disabled { opacity: 0.5; cursor: default; }

.ai-ev {
  display: flex; align-items: center; gap: 16px; flex-wrap: wrap;
  padding: 10px 0 12px; border-bottom: 1px dashed var(--c-ai-border);
}
.ai-ev-txt { flex: 1; min-width: 210px; }
.ai-ev-txt h3 { margin: 0 0 5px; font-size: 13px; color: var(--c-ai); }
.ai-ev-txt p { margin: 0 0 2px; font-size: 12px; color: var(--c-text-muted); line-height: 1.6; }

.ai-sec { padding: 12px 0 4px; border-top: 1px dashed var(--c-ai-border); margin-top: 10px; transition: opacity 0.2s; }
.ai-sec:first-of-type { border-top: none; margin-top: 4px; }
.ai-ev + .ai-sec { border-top: none; }
.ai-sec.fade { opacity: 0.45; }
.ai-sec h3 { margin: 0 0 8px; font-size: 13px; color: var(--c-ai); }
.ai-sec ul { margin: 0; padding-left: 18px; }
.ai-sec li { line-height: 1.7; margin-bottom: 6px; }
.ai-sec li::marker { color: var(--c-ai-border); }
.lead {
  text-decoration: underline var(--c-hot) 2px;
  text-underline-offset: 4px;
}
.srcs { display: inline-flex; flex-wrap: wrap; gap: 4px; margin-left: 8px; vertical-align: 1px; }
.src {
  padding: 0 2px; font-size: 11px; line-height: 18px;
  color: var(--c-text-muted); border-bottom: 1px dotted var(--c-border-strong);
}
button.src { cursor: pointer; background: none; border-top: none; border-left: none; border-right: none; }
button.src:hover { color: var(--c-accent); border-bottom-color: var(--c-accent); }
.src.own { border-bottom-style: dotted; }
.ai-none { margin: 0; font-size: 13px; color: var(--c-text-muted); }
.ai-foot { margin: 10px 0 0; font-size: 12px; color: var(--c-text-muted); }

.ai-wait { display: flex; align-items: center; gap: 6px; margin: 16px 0 12px; color: var(--c-text-muted); }
.dot { width: 6px; height: 6px; border-radius: 50%; background: var(--c-ai); animation: blink 1.2s infinite; }
.dot:nth-child(2) { animation-delay: 0.2s; background: var(--c-ai-2); }
.dot:nth-child(3) { animation-delay: 0.4s; }
.dot:last-of-type { margin-right: 6px; }
@keyframes blink { 0%, 80%, 100% { opacity: 0.25; } 40% { opacity: 1; } }
.ai-msg { margin: 14px 0 10px; color: var(--c-text-muted); }
.err { color: var(--c-error); }
</style>
