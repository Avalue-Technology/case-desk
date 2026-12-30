<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { fetchReplay, fetchStage, type ReplayPart, type ReplayResult, type ReplayStage, type ReplayStep, type Rma } from './api'
import { ReplayPlayer, type Caption } from './replayPlayer'
import RepairChain from './RepairChain.vue'
import { flyWhile, leave, plane, reduceMotion } from '../../shared/plane/plane'
import PaperPlaneIcon from '../../shared/plane/PaperPlaneIcon.vue'
import ModelBadge from '../../shared/ModelBadge.vue'

const props = defineProps<{ r: Rma }>()
const { t, locale } = useI18n()

const stage = ref<ReplayStage | null>(null)
const res = ref<ReplayResult | null>(null)
const error = ref('')
const loading = ref(false)
const now = ref(-1)
const cap = ref<Caption | null>(null)

const root = ref<HTMLElement | null>(null)
const box = ref<HTMLElement | null>(null)
const svg = ref<SVGSVGElement | null>(null)
const fx = ref<SVGGElement | null>(null)
let player: ReplayPlayer | null = null
let seq = 0
let seen = false
let waiting = false
let watcher: IntersectionObserver | undefined

const steps = computed(() => (res.value?.status === 'ok' ? res.value.steps : []))
const art = computed(() => (stage.value?.svg ?? '').trim().replace(/^<svg[^>]*>|<\/svg>$/g, ''))

function partName(p: ReplayPart): string {
  return [p.location, t(`replay.part.${p.kind}`)].filter(Boolean).join(' ')
}
function partList(ps: ReplayPart[]): string {
  const n = new Map<string, number>()
  for (const p of ps) n.set(partName(p), (n.get(partName(p)) ?? 0) + 1)
  return [...n].map(([k, v]) => (v > 1 ? `${k} ×${v}` : k)).join(t('replay.sep'))
}
function swapLine(ps: ReplayPart[]): string {
  return t('replay.swap', { x: partList(ps) }).replace(/([\u4e00-\u9fff]) (?=[\u4e00-\u9fff])/g, '$1')
}
function line(s: ReplayStep): string {
  if (s.kind === 'swap') return swapLine(s.parts)
  return s.text || s.raws.map((x) => x.text).join(' ')
}

const result = computed(() => {
  const r = res.value
  if (!r || !steps.value.length) return ''
  return t(!r.fixed ? 'replay.unfixed' : r.tested ? 'replay.passed' : 'replay.closed')
})
const headline = computed(() => {
  const did = steps.value.filter((s) => !['said', 'found', 'inspect', 'test', 'giveup'].includes(s.kind))
  const parts = did.flatMap((s) => s.parts)
  const first = did.findIndex((s) => s.kind === 'swap')
  const all = did.flatMap((s, i) => (s.kind !== 'swap' ? [line(s)] : i === first ? [swapLine(parts)] : []))
  const acts = all.slice(0, 3).join(t('replay.headSep'))
  return acts ? t(all.length > 3 ? 'replay.headMore' : 'replay.head', { acts, n: all.length, result: result.value }) : result.value
})
const ending = computed(() => {
  const d = res.value?.days
  return d === null || d === undefined ? result.value : t('replay.days', { result: result.value, n: d })
})

function start(): void {
  if (!player) return
  if (seen) void player.play()
  else waiting = true
}

async function load(refresh = false): Promise<void> {
  const mine = ++seq
  const id = props.r.id
  player?.stop()
  player = null
  waiting = false
  loading.value = true
  error.value = ''
  res.value = null
  now.value = -1
  try {
    const work = fetchReplay(id, refresh)
    work.catch(() => undefined)
    if (!stage.value) stage.value = await fetchStage(id)
    const got = await flyWhile(() => box.value, work)
    if (mine !== seq) return
    res.value = got
  } catch (e) {
    if (mine === seq) error.value = e instanceof Error ? e.message : String(e)
  } finally {
    if (mine === seq) loading.value = false
  }
  if (mine !== seq || !steps.value.length) return
  await nextTick()
  if (!svg.value || !fx.value || !stage.value || !res.value) return
  player = new ReplayPlayer(svg.value, fx.value, {
    steps: steps.value, stage: stage.value, fixed: res.value.fixed, line, partName,
    words: {
      out: t('replay.out'), into: t('replay.into'), swapped: t('replay.swapped'),
      ending: ending.value, endingSub: res.value.test_raw,
    },
  }, { at: (i) => { now.value = i }, caption: (c) => { cap.value = c } })
  start()
}

function onResize(): void {
  player?.finish()
}

onMounted(() => {
  watcher = new IntersectionObserver(([e]) => {
    seen = !!e?.isIntersecting
    if (seen && waiting) {
      waiting = false
      void player?.play()
    }
  }, { threshold: 0.4 })
  if (box.value) watcher.observe(box.value)
  if (!reduceMotion()) root.value?.scrollIntoView({ block: 'start', behavior: 'smooth' })
  window.addEventListener('resize', onResize)
  void load()
})
watch(() => props.r.id, () => {
  stage.value = null
  void load()
})
watch(locale, () => load())
onBeforeUnmount(() => {
  seq++
  player?.stop()
  watcher?.disconnect()
  window.removeEventListener('resize', onResize)
  if (plane.mode === 'fly') leave()
})
</script>

<template>
  <section ref="root" class="rp">
    <header class="rp-head">
      <PaperPlaneIcon />
      <b class="rp-title">{{ $t('replay.title') }}</b>
      <ModelBadge v-if="res" :model="res.model" />
      <button v-if="res && res.status !== 'skipped'" type="button" class="rp-redo" :disabled="loading" @click="load(true)">
        {{ $t('digest.redo') }}
      </button>
    </header>
    <h2 class="rp-h">{{ headline }}</h2>

    <div class="rp-card">
      <div class="rp-story">
        <p v-if="loading" class="rp-wait">{{ $t('replay.waiting') }}</p>
        <template v-else-if="steps.length">
          <ol>
            <li v-for="(s, i) in steps" :key="i" :class="{ now: now === i, past: now > i }">
              <span class="rp-dot">{{ i + 1 }}</span>
              <button type="button" class="rp-step" :aria-current="now === i ? 'step' : undefined" @click="player?.show(i)">
                <small>{{ $t(`replay.k.${s.kind}`) }}</small>
                <strong>{{ line(s) }}</strong>
              </button>
              <details class="rp-raw" :open="s.kind === 'found'">
                <summary>{{ $t('replay.raw') }}</summary>
                <p v-for="(x, j) in s.raws" :key="j"><span>{{ $t(x.field) }}</span>{{ x.text }}</p>
              </details>
            </li>
            <li :class="[res?.fixed ? 'ok' : 'bad', { now: now === steps.length }]">
              <span class="rp-dot">{{ res?.fixed ? '✓' : '✕' }}</span>
              <button type="button" class="rp-step" @click="player?.finish()"><strong>{{ ending }}</strong></button>
            </li>
          </ol>
          <div class="rp-bar">
            <button type="button" @click="player?.play()">{{ $t('replay.again') }}</button>
            <button type="button" @click="player?.finish()">{{ $t('replay.skip') }}</button>
          </div>
        </template>
        <template v-else>
          <p class="rp-wait err">
            {{ error ? $t('list.loadFail', { err: error }) : $t(`replay.${res?.reason || 'llmDown'}`, res?.reason_args ?? {}) }}
          </p>
          <RepairChain :r="r" />
        </template>
      </div>
      <div class="rp-side">
        <div ref="box" class="rp-stage">
          <svg ref="svg" role="img" :aria-label="$t('replay.title')"
               :viewBox="stage?.width ? `0 0 ${stage.width} ${stage.height}` : '0 0 772 560'">
            <g id="rp-art" v-html="art" />
            <g ref="fx" />
          </svg>
          <p v-if="cap" :key="cap.text" class="rp-cap" :class="[cap.kind, cap.tone, { up: cap.up }]">
            {{ cap.text }}<small v-if="cap.sub">{{ cap.sub }}</small>
          </p>
          <p v-if="stage?.shape" class="rp-shape">{{ $t(`replay.shape.${stage.shape}`) }}</p>
        </div>
      </div>
    </div>
  </section>
</template>

<style scoped>
.rp { scroll-margin-top: 12px; }
.rp-head { display: flex; align-items: center; flex-wrap: wrap; gap: 8px 10px; }
.rp-title { font-size: 15px; color: var(--c-primary); }
.rp-redo {
  margin-left: auto; padding: 4px 10px; font-size: 12px; cursor: pointer;
  border: 1px solid var(--c-ai-border); border-radius: var(--radius-sm);
  background: var(--c-surface); color: var(--c-ai);
}
.rp-redo:hover:not(:disabled) { border-color: var(--c-ai); }
.rp-redo:disabled { opacity: .5; cursor: default; }
.rp-h { min-height: 1.4em; margin: 6px 0 12px; font-size: 22px; line-height: 1.4; color: var(--c-primary); text-wrap: balance; }
.rp-card {
  display: grid; grid-template-columns: minmax(340px, 440px) minmax(0, 1fr); overflow: clip;
  border: 1px solid var(--c-ai-border); border-radius: var(--radius-sm); background: var(--c-ai-soft);
}
.rp-story { display: flex; flex-direction: column; padding: 14px 14px 16px; }
ol { list-style: none; margin: 0; padding: 0; }
li { position: relative; padding: 0 0 4px 36px; }
li:not(:last-child)::before {
  content: ""; position: absolute; left: 12px; top: 28px; bottom: -6px; width: 2px; background: var(--c-ai-border);
}
.rp-dot {
  position: absolute; left: 0; top: 7px; width: 26px; height: 26px; border-radius: 50%;
  display: grid; place-items: center; font: 700 12px var(--font-mono);
  color: var(--c-ai); background: var(--c-ai-soft); border: 2px solid var(--c-ai-border);
}
.past .rp-dot { background: var(--c-ai); border-color: var(--c-ai); color: #fff; }
.now .rp-dot { background: var(--c-hot); border-color: var(--c-hot); color: #fff; }
.ok .rp-dot { background: var(--c-ok); border-color: var(--c-ok); color: #fff; }
.bad .rp-dot { background: var(--c-error); border-color: var(--c-error); color: #fff; }
.rp-step {
  display: block; width: 100%; padding: 5px 10px; text-align: left; cursor: pointer;
  border: 0; border-radius: var(--radius-sm); background: none; color: var(--c-ai);
}
.rp-step:hover, .now .rp-step { background: var(--c-surface); }
.rp-step small { display: block; font-size: 12px; opacity: .75; }
.rp-step strong { font-size: 16px; font-weight: 600; line-height: 1.5; }
li:last-child .rp-step { padding-top: 8px; }
.rp-raw { margin: 0 10px 2px; font-size: 12px; color: var(--c-text-muted); }
.rp-raw summary { width: max-content; cursor: pointer; list-style: none; border-bottom: 1px dotted var(--c-border-strong); }
.rp-raw summary::-webkit-details-marker { display: none; }
.rp-raw p { margin: 4px 0; font: 12px/1.55 var(--font-mono); overflow-wrap: anywhere; }
.rp-raw p span { margin-right: 6px; font-family: var(--font-sans); }
.rp-bar { display: flex; gap: 8px; margin-top: auto; padding-top: 14px; }
.rp-bar button {
  padding: 6px 16px; cursor: pointer; font-weight: 600; color: var(--c-accent);
  border: 1px solid var(--c-accent); border-radius: var(--radius-sm); background: transparent;
}
.rp-bar button:first-child { background: var(--c-accent); color: #fff; }
.rp-wait { margin: 10px 4px; color: var(--c-text-muted); }
.rp-wait.err { color: var(--c-error); }
.rp-side { background: var(--c-frame); }
.rp-stage { position: sticky; top: 0; height: min(680px, calc(100vh - 170px)); min-height: 420px; overflow: hidden; }
.rp-stage svg { display: block; width: 100%; height: 100%; font-family: var(--font-sans); }
.rp-cap { position: absolute; margin: 0; animation: rp-in .3s ease-out; }
.rp-cap.say {
  left: 50%; top: 50%; translate: -50% -50%; width: min(560px, 84%); padding: 20px 24px;
  border-radius: 12px; background: var(--c-surface); color: var(--c-text);
  font-size: 21px; line-height: 1.55; box-shadow: 0 12px 40px #0008;
}
.rp-cap.say::after {
  content: ""; position: absolute; left: 48px; bottom: -15px; border: 8px solid transparent;
  border-top-color: var(--c-surface); border-left-color: var(--c-surface);
}
.rp-cap.up { top: auto; bottom: 69%; translate: -50% 0; padding: 14px 20px; font-size: 19px; }
.rp-cap.up::after { left: 50%; }
.rp-shape { position: absolute; right: 14px; bottom: 10px; margin: 0; font-size: 12px; color: var(--c-on-frame); opacity: .7; }
.rp-cap.tag {
  left: 18px; bottom: 16px; max-width: calc(100% - 36px); padding: 9px 15px; border-radius: 8px;
  background: #0d1117e8; color: var(--c-on-frame); font-size: 18px; font-weight: 600;
}
.rp-cap small { display: block; font: 400 12.5px/1.5 var(--font-mono); opacity: .8; overflow-wrap: anywhere; }
.rp-cap.ok { background: var(--c-ok); color: #fff; }
.rp-cap.bad { background: var(--c-error); color: #fff; }
.rp-cap.ok small, .rp-cap.bad small { opacity: 1; }
@keyframes rp-in { from { opacity: 0; } }
@media (prefers-reduced-motion: reduce) { .rp-cap { animation: none; } }
@media (max-width: 1000px) {
  .rp-card { grid-template-columns: minmax(0, 1fr); }
  .rp-side { order: -1; }
  .rp-stage { position: relative; height: 56vw; min-height: 320px; }
}
</style>
