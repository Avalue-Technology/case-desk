<script setup lang="ts">
import { computed } from 'vue'
import { day, type Rma } from './api'

const props = withDefaults(
  defineProps<{ r: Rma; compact?: boolean; brief?: boolean; story?: boolean }>(),
  { compact: false, brief: false, story: true },
)

const FIELDS = [
  ['problem_description', 'rma.problem'],
  ['identification_result', 'rma.ident'],
  ['root_cause', 'rma.cause'],
  ['repair_status', 'rma.fix'],
  ['cause_of_malfunction', 'rma.malfunction'],
  ['function_test', 'rma.test'],
] as const

const fields = computed(() => {
  if (!props.brief) return FIELDS
  return props.story ? FIELDS.slice(0, 1) : []
})
const showParts = computed(() => !props.brief || props.story)
</script>

<template>
  <div class="rl">
    <dl class="rl-meta">
      <div v-if="!compact"><dt>{{ $t('rma.model') }}</dt><dd><b>{{ r.model }}</b></dd></div>
      <div><dt>{{ $t('rma.material') }}</dt><dd class="mono">{{ r.material }}</dd></div>
      <div v-if="!compact"><dt>{{ $t('rma.barcode') }}</dt><dd class="mono">{{ r.barcode }}</dd></div>
      <div><dt>{{ $t('rma.code') }}</dt><dd class="mono">{{ r.trouble_code }}</dd></div>
      <div><dt>{{ $t('rma.accepted') }}</dt><dd class="mono">{{ day(r.accept_date) }}</dd></div>
      <div v-if="r.repair_date"><dt>{{ $t('rma.repaired') }}</dt><dd class="mono">{{ day(r.repair_date) }}</dd></div>
      <div v-if="r.attached_description" class="rl-wide">
        <dt>{{ $t('rma.attached') }}</dt><dd>{{ r.attached_description }}</dd>
      </div>
    </dl>
    <p class="rl-flags">
      <span class="rl-st">{{ $t(`rma.st.${r.status}`) }}</span>
      <span v-if="r.out_of_warranty" class="rl-flag">{{ $t('rma.oow') }}</span>
      <span v-if="r.doa" class="rl-flag warn">{{ $t('rma.doa') }}</span>
      <span v-if="r.repair_round > 1" class="rl-flag warn">{{ $t('rma.round', { n: r.repair_round }) }}</span>
    </p>

    <section v-for="[key, label] in fields" :key="key">
      <template v-if="r[key]">
        <h4>{{ $t(label) }}</h4>
        <p class="rl-text">{{ r[key] }}</p>
      </template>
    </section>

    <h4 v-if="showParts">{{ $t('rma.parts') }}</h4>
    <table v-if="showParts && r.parts.length" class="rl-parts">
      <tr v-for="(p, i) in r.parts" :key="i">
        <td class="mono rl-loc">{{ p.location }}</td>
        <td class="mono">{{ p.part_no }}</td>
        <td class="rl-desc">{{ p.description }}</td>
      </tr>
    </table>
    <p v-else-if="showParts" class="muted rl-nopart">{{ $t('rma.noParts') }}</p>
  </div>
</template>

<style scoped>
.rl-meta {
  display: grid; grid-template-columns: repeat(auto-fill, minmax(170px, 1fr));
  gap: 8px 14px; margin: 0 0 10px;
}
.rl-meta dt { font-size: 11px; color: var(--c-text-muted); margin-bottom: 1px; }
.rl-meta dd { margin: 0; font-size: 13px; }
.rl-wide { grid-column: 1 / -1; }
.rl-flags { display: flex; flex-wrap: wrap; gap: 6px; margin: 0 0 12px; }
.rl-st {
  font-size: 11px; padding: 2px 8px; border-radius: 999px;
  background: var(--c-bg); color: var(--c-text-muted);
}
.rl-flag {
  font-size: 11px; padding: 2px 8px; border-radius: 999px;
  background: var(--c-bg); color: var(--c-text-muted);
}
.rl-flag.warn { background: var(--c-hot-soft); color: var(--c-hot); font-weight: 600; }
h4 { margin: 12px 0 3px; font-size: 12px; color: var(--c-text-muted); font-weight: 600; }
.rl-text { margin: 0; font-size: 13px; line-height: 1.65; white-space: pre-line; }
.rl-parts { width: 100%; border-collapse: collapse; font-size: 12px; }
.rl-parts td { padding: 3px 8px 3px 0; vertical-align: top; border-bottom: 1px solid var(--c-border); }
.rl-loc { color: var(--c-text-muted); width: 46px; }
.rl-desc { color: var(--c-text-muted); }
.rl-nopart { margin: 0; font-size: 13px; }
</style>
