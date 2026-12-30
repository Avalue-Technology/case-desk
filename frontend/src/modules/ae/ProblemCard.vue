<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { fetchCard, type CardHow, type CardParagraph, type CardResult, type CardStep } from './api'
import { flyWhile, leave, plane } from '../../shared/plane/plane'
import PaperPlaneIcon from '../../shared/plane/PaperPlaneIcon.vue'
import ModelBadge from '../../shared/ModelBadge.vue'
import { stageLabel } from '../../shared/stage'
import './problem-card.css'

const props = defineProps<{ ticketId: string }>()
const emit = defineEmits<{ source: [id: string] }>()

const { t, locale } = useI18n()
const root = ref<HTMLElement | null>(null)
const res = ref<CardResult | null>(null)
const error = ref('')
const loading = ref(false)
const elapsed = ref(0)
let timer: number | undefined

const BAR_W = 900
const barW = ref(BAR_W)
const bar = ref<SVGSVGElement | null>(null)
let ro: ResizeObserver | null = null

const open = ref<Record<string, boolean>>({})
const toggle = (k: string) => { open.value[k] = !open.value[k] }

async function load(id: string, opt: { generate?: boolean; refresh?: boolean } = {}): Promise<void> {
  const keepOld = Boolean(opt.refresh)
  loading.value = true
  error.value = ''
  if (!keepOld) res.value = null
  open.value = {}
  elapsed.value = 0
  window.clearInterval(timer)
  timer = window.setInterval(() => elapsed.value++, 1000)
  try {
    const run = fetchCard(id, opt)
    const r = opt.generate || opt.refresh ? await flyWhile(() => root.value, run) : await run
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
onMounted(() => {
  ro = new ResizeObserver(([e]) => {
    const w = Math.round(e.contentRect.width)
    if (w > 0) barW.value = w
  })
  watch(bar, (el) => {
    ro?.disconnect()
    if (el) ro?.observe(el)
  }, { immediate: true })
})

onBeforeUnmount(() => {
  window.clearInterval(timer)
  ro?.disconnect()
  if (plane.mode === 'fly') leave()
})

const KEY = /\b([A-Z]{1,4}\d{2,4}(?:\/[A-Z]?\d{2,4})?|\d+(?:\.\d+)?\s?(?:K?Ω|pcs|days?|台|次|天)|[0-9a-f]{4}:[0-9a-f]{4}|J[A-Z]+\d?)\b/g

interface Seg { t: string; k: boolean }

function mark(s: string | null | undefined): Seg[] {
  const text = s ?? ''
  const out: Seg[] = []
  let last = 0
  for (const m of text.matchAll(KEY)) {
    const i = m.index ?? 0
    if (i > last) out.push({ t: text.slice(last, i), k: false })
    out.push({ t: m[0], k: true })
    last = i + m[0].length
  }
  if (last < text.length) out.push({ t: text.slice(last), k: false })
  return out
}

function uniq(ids: string[] | undefined, seen?: Set<string>): string[] {
  const out: string[] = []
  for (const i of ids ?? []) {
    if (i === props.ticketId) continue
    if (seen) {
      if (seen.has(i)) continue
      seen.add(i)
    }
    out.push(i)
  }
  return out
}

interface WhyBody { quotes: string[]; text: string }
function whyBody(text: string, quotes?: string[]): WhyBody | null {
  if (quotes?.length) return { quotes, text: '' }
  if (text) return { quotes: [], text }
  return null
}

function toggleLine(k: string): void {
  if (window.getSelection()?.toString()) return
  toggle(k)
}

function headOf(t: string | null | undefined): Seg[] {
  const text = t ?? ''
  return mark(text.length > 1 ? text.slice(0, -1) : text)
}
function tailOf(t: string | null | undefined): string {
  const text = t ?? ''
  return text.length > 1 ? text.slice(-1) : ''
}

function stepRows(h: CardHow): { s: CardStep; ids: string[] }[] {
  const seen = new Set<string>()
  return (h.steps ?? []).map((s) => ({ s, ids: uniq(s.sources, seen) }))
}

interface Stage { st: string; day: string | null }
const stages = computed<Stage[]>(() => {
  const r = res.value
  if (!r) return []
  const real = r.stages.map(([st, day]): Stage => ({ st, day }))
  if (real.length) return real
  return [{ st: 'Open', day: null }, { st: r.card.current_status || 'Handling on AE', day: null }]
})

interface Dot { x: number; last: boolean; label: string }
const baton = computed(() => {
  const ss = stages.value
  const n = ss.length + 1
  const pad = 40
  const w = (barW.value - pad * 2) / Math.max(1, n - 1)
  const dots: Dot[] = ss.map((s, i) => ({
    x: Math.round(pad + w * i), last: i === ss.length - 1, label: stageLabel(s.st, locale.value),
  }))
  const xe = Math.round(pad + w * (n - 1))
  const xl = Math.round(pad + w * (ss.length - 1))
  const perChar = locale.value === 'en' ? 6.3 : 12.5
  const widest = dots.reduce((m, d) => Math.max(m, d.label.length * perChar), 0)
  const stagger = dots.length > 1 && widest > w
  const lastStage = ss[ss.length - 1]
  let idle: number | null = null
  if (lastStage?.day) {
    const [y, m, d] = lastStage.day.slice(0, 10).split('-').map(Number)
    const now = new Date()
    idle = Math.round((new Date(now.getFullYear(), now.getMonth(), now.getDate()).getTime()
      - new Date(y, m - 1, d).getTime()) / 86400000)
    if (idle < 0) idle = null
  }
  return { dots, xe, xl, idle, stagger, waiting: !!lastStage?.st.startsWith('Pending') }
})

const stamp = computed(() => {
  const r = res.value
  if (!r) return ''
  const d = new Date(r.generated_at)
  const p = (n: number) => String(n).padStart(2, '0')
  return `${r.prompt_version} ・ ${p(d.getMonth() + 1)}/${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`
})

const card = computed(() => res.value?.card ?? {})
const diagram = computed(() => card.value.diagram ?? { lanes: [], join_note: '', join_sources: [], chain: [] })
const how = computed<CardHow[]>(() => card.value.how ?? [])

const dgWhy = (n: { quotes?: string[]; sources?: string[] }) =>
  Boolean(n.quotes?.length || n.sources?.length)

const edgeText = (i: number, edge: string) => edge || (i === 0 ? diagram.value.join_note : '')

const para = (p: CardParagraph | undefined) => p ?? { text: '', sources: [], evidence_text: '', evidence_sources: [] }
const when = computed(() => para(card.value.when))
const what = computed(() => para(card.value.what))
const why = computed(() => para(card.value.why))
const showWhenBlk = computed(() => !!(when.value.text || what.value.text))
</script>

<template>
  <div ref="root" class="pc">
    <p v-if="loading && !res" class="pc-wait">
      <span class="dot" /><span class="dot" /><span class="dot" />
      {{ $t('card.waiting', { n: elapsed }) }}
    </p>
    <p v-else-if="error" class="pc-msg err">{{ $t('list.loadFail', { err: error }) }}</p>
    <div v-else-if="res && res.status === 'empty'" class="pc-empty">
      <PaperPlaneIcon :size="34" />
      <p class="pc-empty-t">{{ $t('card.emptyTitle') }}</p>
      <p class="pc-empty-d">{{ $t('card.emptyDesc') }}</p>
      <button type="button" class="pc-go" :disabled="loading" @click="load(ticketId, { generate: true })">
        {{ $t('card.go') }}
      </button>
    </div>
    <p v-else-if="res && res.status !== 'ok'" class="pc-msg" :class="{ err: res.status === 'error' }">
      {{ $t(`card.${res.reason}`, res.reason_args) }}
    </p>
    <article v-else-if="res" class="card" :class="{ fade: loading }">
      <div class="ai-id">
        <PaperPlaneIcon :size="26" />
        <span class="ai-name">{{ $t('card.title') }}</span>
        <ModelBadge :model="res?.model" />
        <span class="ai-stamp">{{ stamp }}</span>
        <button type="button" class="pc-redo" :disabled="loading" @click="load(ticketId, { refresh: true })">{{ $t('card.redo') }}</button>
      </div>

      <div v-if="!stages.length" class="baton"><div class="baton-line">{{ card.baton_note }}</div></div>
      <div v-else class="baton">
        <div class="baton-cap">{{ $t('card.batonCap') }}</div>
        <svg
          ref="bar" :viewBox="`0 0 ${barW} ${baton.stagger ? 71 : 58}`"
          :class="{ 'two-row': baton.stagger }" preserveAspectRatio="none"
        >
          <line x1="40" y1="22" :x2="baton.xe" y2="22" stroke="#e4d8c3" stroke-width="2" />
          <line x1="40" y1="22" :x2="baton.xl" y2="22" stroke="#8a6d3b" stroke-width="2" />
          <template v-for="(d, i) in baton.dots" :key="i">
            <template v-if="d.last">
              <circle :cx="d.x" cy="22" r="9" fill="#fff" stroke="#e8590c" stroke-width="3" />
              <circle :cx="d.x" cy="22" r="3.5" fill="#e8590c" />
            </template>
            <circle v-else :cx="d.x" cy="22" r="5" fill="#8a6d3b" />
          </template>
          <circle :cx="baton.xe" cy="22" r="5" fill="#fff" stroke="#c9d0d7" stroke-width="2" />
          <text
            v-for="(d, i) in baton.dots" :key="'t' + i" :x="d.x"
            :y="baton.stagger && i % 2 ? 60 : 47" font-size="12.5"
            :fill="d.last ? '#e8590c' : '#6a737d'" :font-weight="d.last ? '700' : '400'"
            :text-anchor="i === 0 ? 'start' : 'middle'" font-family="inherit"
          >{{ d.label }}</text>
          <text
            :x="baton.xe" :y="baton.stagger && baton.dots.length % 2 ? 60 : 47"
            font-size="12.5" fill="#9aa4af" text-anchor="end" font-family="inherit">{{ $t('card.batonEnd') }}</text>
        </svg>
        <div class="baton-line">
          <template v-if="baton.idle !== null">
            <i18n-t :keypath="baton.waiting ? 'card.stalled' : 'card.inLeg'" scope="global" tag="span">
              <template #days><b>{{ t('card.days', baton.idle) }}</b></template>
            </i18n-t>
          </template>{{ card.baton_note }}
        </div>
      </div>

      <div v-if="diagram.lanes.length && diagram.chain.length" class="blk">
        <h3>{{ $t('card.whereTitle') }}</h3>
        <div class="dg">
          <div class="dg-grid">
            <template v-for="(ln, i) in diagram.lanes" :key="'l' + i">
              <div class="dg-l">{{ ln.from }}</div>
              <div class="dg-a" />
              <div class="dg-r">
                <span class="dg-box" :class="{ hot: ln.hot }">{{ ln.node }}</span>
                <span v-if="ln.note" class="dg-note" :class="{ hot: ln.hot }">
                  <template v-for="(s, j) in mark(ln.note)" :key="j"><span v-if="s.k" class="k mono">{{ s.t }}</span><template v-else>{{ s.t }}</template></template>
                </span>
                <template v-if="dgWhy(ln)">
                  <span
                    class="why" :class="{ on: open['dl' + i] }" role="button" tabindex="0"
                    :title="$t('card.basisNodeTip')" @click.stop="toggle('dl' + i)" @keydown.enter="toggle('dl' + i)"
                  >{{ $t('card.basis') }}</span>
                  <div v-if="open['dl' + i]" class="whybody" style="display: block">
                    <p v-for="(q, qi) in ln.quotes" :key="qi" class="q">{{ q }}</p>
                    <span
                      v-for="id in uniq(ln.sources)" :key="id" class="src" role="button" tabindex="0"
                      @click="emit('source', id)" @keydown.enter="emit('source', id)"
                    >{{ id }}</span>
                  </div>
                </template>
              </div>
            </template>
            <template v-for="(ch, i) in diagram.chain" :key="'c' + i">
              <div class="dg-down">{{ edgeText(i, ch.edge_note) }}</div>
              <div class="dg-l" />
              <div class="dg-a none" />
              <div class="dg-r">
                <span v-if="ch.is_outcome" class="dg-out">
                  <template v-for="(s, j) in mark(ch.node)" :key="j"><span v-if="s.k" class="k mono">{{ s.t }}</span><template v-else>{{ s.t }}</template></template>
                </span>
                <span v-else class="dg-box txt" :class="{ hot: ch.hot }">
                  <template v-for="(s, j) in mark(ch.node)" :key="j"><span v-if="s.k" class="k mono">{{ s.t }}</span><template v-else>{{ s.t }}</template></template>
                </span>
                <span v-if="ch.note" class="dg-note" :class="{ hot: ch.hot }">
                  <template v-for="(s, j) in mark(ch.note)" :key="j"><span v-if="s.k" class="k mono">{{ s.t }}</span><template v-else>{{ s.t }}</template></template>
                </span>
                <template v-if="dgWhy(ch)">
                  <span
                    class="why" :class="{ on: open['dc' + i] }" role="button" tabindex="0"
                    :title="$t('card.basisNodeTip')" @click.stop="toggle('dc' + i)" @keydown.enter="toggle('dc' + i)"
                  >{{ $t('card.basis') }}</span>
                  <div v-if="open['dc' + i]" class="whybody" style="display: block">
                    <p v-for="(q, qi) in ch.quotes" :key="qi" class="q">{{ q }}</p>
                    <span
                      v-for="id in uniq(ch.sources)" :key="id" class="src" role="button" tabindex="0"
                      @click="emit('source', id)" @keydown.enter="emit('source', id)"
                    >{{ id }}</span>
                  </div>
                </template>
              </div>
            </template>
          </div>
        </div>
      </div>

      <div v-if="showWhenBlk" class="blk">
        <h3>{{ $t('card.whenTitle') }}</h3>
        <p v-if="when.text" @click="toggleLine('when')">
          <span class="w">{{ $t('card.whenLabel') }}</span>　<template v-for="(s, j) in headOf(when.text)" :key="j"><span v-if="s.k" class="k mono">{{ s.t }}</span><template v-else>{{ s.t }}</template></template><span class="nb">{{ tailOf(when.text) }}
          <span v-for="id in uniq(when.sources)" :key="id" class="src" role="button" tabindex="0" @click="emit('source', id)" @keydown.enter="emit('source', id)">{{ id }}</span>
          <template v-if="whyBody(when.evidence_text, when.quotes)">
            <span class="why" :class="{ on: open['when'] }" role="button" tabindex="0" :title="$t('card.basisLineTip')" @click.stop="toggle('when')" @keydown.enter="toggle('when')">{{ $t('card.basis') }}</span>
            <div v-if="open.when" class="whybody" style="display: block">
              <template v-if="whyBody(when.evidence_text, when.quotes)?.quotes.length">
                <p v-for="(q, qi) in when.quotes" :key="qi" class="q">{{ q }}</p>
              </template>
              <template v-else>
                <template v-for="(s, j) in mark(when.evidence_text)" :key="j"><span v-if="s.k" class="k mono">{{ s.t }}</span><template v-else>{{ s.t }}</template></template>
              </template>
              <span v-for="id in uniq(when.sources)" :key="id" class="src" role="button" tabindex="0" @click="emit('source', id)" @keydown.enter="emit('source', id)">{{ id }}</span>
            </div>
          </template></span>
        </p>
        <p v-if="what.text" @click="toggleLine('what')">
          <span class="w">{{ $t('card.whatLabel') }}</span>　<template v-for="(s, j) in headOf(what.text)" :key="j"><span v-if="s.k" class="k mono">{{ s.t }}</span><template v-else>{{ s.t }}</template></template><span class="nb">{{ tailOf(what.text) }}
          <span v-for="id in uniq(what.sources)" :key="id" class="src" role="button" tabindex="0" @click="emit('source', id)" @keydown.enter="emit('source', id)">{{ id }}</span>
          <template v-if="whyBody(what.evidence_text, what.quotes)">
            <span class="why" :class="{ on: open['what'] }" role="button" tabindex="0" :title="$t('card.basisLineTip')" @click.stop="toggle('what')" @keydown.enter="toggle('what')">{{ $t('card.basis') }}</span>
            <div v-if="open.what" class="whybody" style="display: block">
              <template v-if="whyBody(what.evidence_text, what.quotes)?.quotes.length">
                <p v-for="(q, qi) in what.quotes" :key="qi" class="q">{{ q }}</p>
              </template>
              <template v-else>
                <template v-for="(s, j) in mark(what.evidence_text)" :key="j"><span v-if="s.k" class="k mono">{{ s.t }}</span><template v-else>{{ s.t }}</template></template>
              </template>
              <span v-for="id in uniq(what.sources)" :key="id" class="src" role="button" tabindex="0" @click="emit('source', id)" @keydown.enter="emit('source', id)">{{ id }}</span>
            </div>
          </template></span>
        </p>
      </div>

      <div v-if="why.text" class="blk">
        <h3>{{ $t('card.whyTitle') }}</h3>
        <p @click="toggleLine('why')">
          <template v-for="(s, j) in headOf(why.text)" :key="j"><span v-if="s.k" class="k mono">{{ s.t }}</span><template v-else>{{ s.t }}</template></template><span class="nb">{{ tailOf(why.text) }}
          <span v-for="id in uniq(why.sources)" :key="id" class="src" role="button" tabindex="0" @click="emit('source', id)" @keydown.enter="emit('source', id)">{{ id }}</span>
          <template v-if="whyBody(why.evidence_text)">
            <span class="why" :class="{ on: open['why'] }" role="button" tabindex="0" :title="$t('card.basisLineTip')" @click.stop="toggle('why')" @keydown.enter="toggle('why')">{{ $t('card.basis') }}</span>
            <div v-if="open.why" class="whybody" style="display: block">
              <template v-for="(s, j) in mark(why.evidence_text)" :key="j"><span v-if="s.k" class="k mono">{{ s.t }}</span><template v-else>{{ s.t }}</template></template>
              <span v-for="id in uniq(why.evidence_sources)" :key="id" class="src" role="button" tabindex="0" @click="emit('source', id)" @keydown.enter="emit('source', id)">{{ id }}</span>
            </div>
          </template></span>
        </p>
      </div>

      <div v-for="(h, hj) in how" :key="'h' + hj" class="blk">
        <h3>{{ h.title }}</h3>
        <div v-if="h.kind === 'pick'" class="pick">
          <div v-for="(o, oi) in h.options" :key="oi">
            <b><template v-for="(s, j) in mark(o.title)" :key="j"><span v-if="s.k" class="k mono">{{ s.t }}</span><template v-else>{{ s.t }}</template></template></b>
            <span><template v-for="(s, j) in mark(o.detail)" :key="j"><span v-if="s.k" class="k mono">{{ s.t }}</span><template v-else>{{ s.t }}</template></template></span>
          </div>
        </div>
        <template v-else-if="h.kind === 'steps'">
          <template v-for="(st, si) in stepRows(h)" :key="si">
            <p @click="toggleLine(`h${hj}s${si}`)">
              <span class="w">{{ st.s.label }}</span>　<template v-for="(seg, j) in headOf(st.s.text)" :key="j"><span v-if="seg.k" class="k mono">{{ seg.t }}</span><template v-else>{{ seg.t }}</template></template><span class="nb">{{ tailOf(st.s.text) }}
              <span v-for="id in st.ids" :key="id" class="src" role="button" tabindex="0" @click="emit('source', id)" @keydown.enter="emit('source', id)">{{ id }}</span>
              <template v-if="whyBody('', st.s.quotes)">
                <span class="why" :class="{ on: open[`h${hj}s${si}`] }" role="button" tabindex="0" :title="$t('card.basisLineTip')" @click.stop="toggle(`h${hj}s${si}`)" @keydown.enter="toggle(`h${hj}s${si}`)">{{ $t('card.basis') }}</span>
                <div v-if="open[`h${hj}s${si}`]" class="whybody" style="display: block">
                  <p v-for="(q, qi) in st.s.quotes" :key="qi" class="q">{{ q }}</p>
                  <span v-for="id in uniq(st.s.sources)" :key="id" class="src" role="button" tabindex="0" @click="emit('source', id)" @keydown.enter="emit('source', id)">{{ id }}</span>
                </div>
              </template></span>
            </p>
          </template>
        </template>
        <div v-else-if="h.kind === 'parallel'" class="para">
          <div v-for="(t, ti) in h.tracks" :key="ti">
            <b>{{ t.owner }}</b>　<template v-for="(s, j) in mark(t.text)" :key="j"><span v-if="s.k" class="k mono">{{ s.t }}</span><template v-else>{{ s.t }}</template></template>
          </div>
        </div>
      </div>
    </article>
  </div>
</template>

<style scoped>
.nb { white-space: nowrap; }
.card.fade { opacity: 0.45; transition: opacity 0.2s; }
.pc-redo {
  margin-left: 10px; padding: 3px 9px; font-size: 12px; cursor: pointer;
  border: 1px solid var(--c-ai-border); border-radius: var(--radius-sm); background: var(--c-surface); color: var(--c-ai);
}
.pc-redo:disabled { opacity: 0.5; cursor: default; }
.pc-empty { text-align: center; padding: 34px 20px 38px; }
.pc-empty-t { margin: 10px 0 4px; font-size: 15px; font-weight: 700; color: var(--c-ai); }
.pc-empty-d { margin: 0 auto 18px; max-width: 46ch; font-size: 13px; line-height: 1.8; color: var(--c-text-muted); }
.pc-go {
  padding: 8px 22px; font-size: 14px; font-weight: 600; cursor: pointer;
  border: 1px solid var(--c-ai); border-radius: var(--radius-sm);
  background: var(--c-ai); color: #fff;
}
.pc-go:hover { background: var(--c-ai-2); border-color: var(--c-ai-2); }
.pc-go:disabled { opacity: 0.5; cursor: default; }
.pc-wait { display: flex; align-items: center; gap: 6px; margin: 16px 0 12px; color: var(--c-text-muted); }
.dot { width: 6px; height: 6px; border-radius: 50%; background: var(--c-ai); animation: blink 1.2s infinite; }
.dot:nth-child(2) { animation-delay: 0.2s; background: var(--c-ai-2); }
.dot:nth-child(3) { animation-delay: 0.4s; }
.dot:last-of-type { margin-right: 6px; }
@keyframes blink { 0%, 80%, 100% { opacity: 0.25; } 40% { opacity: 1; } }
.pc-msg { margin: 14px 0 10px; color: var(--c-text-muted); }
.err { color: var(--c-error); }
</style>
