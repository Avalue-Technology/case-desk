<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
import { fetchTicket, isRmaId, type Ticket } from '../ae/api'
import { stageLabel } from '../../shared/stage'
import { fetchRma, type DigestQuote, type Rma } from './api'

const props = defineProps<{ id: string; quotes: DigestQuote[]; tier?: string; ids: string[] }>()
defineEmits<{ open: [id: string] }>()

type Doc = { r?: Rma; t?: Ticket }
const docs = ref<Record<string, Doc | null>>({})
const body = ref<HTMLElement | null>(null)

watch(() => props.ids, (ids) => {
  for (const id of ids) {
    if (docs.value[id]) continue
    const got: Promise<Doc> = isRmaId(id) ? fetchRma(id).then((r) => ({ r })) : fetchTicket(id).then((t) => ({ t }))
    got.then((d) => { docs.value[id] = d }, () => { docs.value[id] = null })
  }
}, { immediate: true })

const doc = computed(() => docs.value[props.id])

const RMA_FIELDS = [
  ['problem_description', 'rma.problem'],
  ['identification_result', 'rma.ident'],
  ['root_cause', 'rma.cause'],
  ['repair_status', 'rma.fix'],
  ['cause_of_malfunction', 'rma.malfunction'],
] as const

interface Seg { text: string; hit: boolean }
function segs(field: string, text: string): Seg[] {
  const spans = props.quotes
    .filter((q) => q.field === field)
    .map((q) => ({ a: text.indexOf(q.text), n: q.text.length }))
    .filter((x) => x.a >= 0)
    .sort((x, y) => x.a - y.a)
  const out: Seg[] = []
  let at = 0
  for (const { a, n } of spans) {
    if (a + n <= at) continue
    if (a > at) out.push({ text: text.slice(at, a), hit: false })
    out.push({ text: text.slice(Math.max(a, at), a + n), hit: true })
    at = a + n
  }
  if (at < text.length) out.push({ text: text.slice(at), hit: false })
  return out
}

const fields = computed(() => {
  const { r, t } = doc.value ?? {}
  const list: [string, string, string][] = r
    ? [
        ...RMA_FIELDS.map(([k, label]): [string, string, string] => [k, label, r[k]]),
        ['parts', 'rma.parts',
          r.parts.map((p) => [p.location, p.part_no, p.description].filter(Boolean).join(' ')).join('\n')],
      ]
    : t
      ? [
          ['subject', 'rmaDigest.pane.subject', t.subject],
          ['work_description', t.status === 'Closed' ? 'log.content' : 'log.said', t.work_description],
        ]
      : []
  return list.filter((f) => f[2]).map(([key, label, text]) => ({ key, label, segs: segs(key, text) }))
})

watch([fields, () => props.quotes], async () => {
  await nextTick()
  const box = body.value
  if (!box) return
  const hit = box.querySelector('mark')
  const top = hit ? hit.getBoundingClientRect().top - box.getBoundingClientRect().top + box.scrollTop : 0
  box.scrollTop = top > box.clientHeight - 60 ? top - box.clientHeight / 3 : 0
}, { immediate: true })
</script>

<template>
  <aside class="sp" :aria-label="id">
    <header class="sp-head">
      <b class="mono">{{ id }}</b>
      <span v-if="tier">{{ $t(`rmaDigest.pane.tier.${tier}`) }}</span>
      <span v-else-if="doc?.t">{{ stageLabel(doc.t.status, $i18n.locale) }}</span>
      <button type="button" @click="$emit('open', id)">{{ $t('rmaDigest.pane.full') }}</button>
    </header>
    <div ref="body" class="sp-body">
      <p v-if="doc === null" class="muted">{{ $t('drawer.missing') }}</p>
      <p v-else-if="!doc" class="muted">{{ $t('list.loading') }}</p>
      <section v-for="f in fields" :key="f.key">
        <h4>{{ $t(f.label) }}</h4>
        <p><template v-for="(s, i) in f.segs" :key="i"><mark v-if="s.hit">{{ s.text }}</mark><template v-else>{{ s.text }}</template></template></p>
      </section>
    </div>
  </aside>
</template>

<style scoped>
.sp {
  display: flex; flex-direction: column; height: min(560px, calc(100vh - 90px));
  background: var(--c-surface); border: 1px solid var(--c-border);
  border-radius: var(--radius-sm); box-shadow: var(--shadow);
}
.sp-head {
  display: flex; align-items: baseline; gap: 10px; padding: 12px 18px;
  border-bottom: 1px solid var(--c-border);
}
.sp-head span { font-size: 12px; color: var(--c-text-muted); }
.sp-head button {
  margin-left: auto; padding: 3px 10px; font-size: 12px; cursor: pointer; white-space: nowrap;
  border: 1px solid var(--c-border); border-radius: 3px; background: var(--c-surface); color: var(--c-accent);
}
.sp-head button:hover { border-color: var(--c-accent); }
.sp-body { padding: 14px 18px 4px; overflow-y: auto; }
.sp-body section { margin-bottom: 14px; }
h4 { margin: 0 0 3px; font-size: 12px; font-weight: 600; color: var(--c-text-muted); }
.sp-body p { margin: 0; line-height: 1.75; white-space: pre-line; overflow-wrap: anywhere; }
mark {
  padding: 2px 1px; color: inherit; background: var(--c-ai-mark);
  -webkit-box-decoration-break: clone; box-decoration-break: clone;
}
</style>
