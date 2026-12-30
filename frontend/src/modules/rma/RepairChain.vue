<script setup lang="ts">
import { computed } from 'vue'
import { day, type Rma } from '../ae/api'
import { hover } from './boardStore'
import '../ae/problem-card.css'

const props = defineProps<{ r: Rma }>()

const locs = computed(() => props.r.parts.map((p) => p.location).filter(Boolean))
const kinds = computed(() => new Set(props.r.parts.map((p) => p.part_no)).size)
const days = computed(() => {
  const { accept_date: a, repair_date: b } = props.r
  if (!a || !b) return 0
  return Math.round((new Date(b).getTime() - new Date(a).getTime()) / 86400000)
})
</script>

<template>
  <section class="rc">
    <h3 class="rc-h">{{ $t('chain.title') }}</h3>
    <div class="dg">
      <div class="dg-grid">
        <div class="dg-l">{{ $t('chain.said') }}</div>
        <div class="dg-a" />
        <div class="dg-r">
          <span class="dg-box txt">{{ r.problem_description }}</span>
          <span class="dg-note">{{ $t('chain.code', { c: r.trouble_code }) }}</span>
        </div>

        <div class="dg-down">{{ $t('chain.got', { d: day(r.accept_date) }) }}</div>
        <template v-if="r.identification_result">
          <div class="dg-l">{{ $t('rma.ident') }}</div>
          <div class="dg-a none" />
          <div class="dg-r"><span class="dg-box txt">{{ r.identification_result }}</span></div>
          <div class="dg-down">{{ $t('chain.toCause') }}</div>
        </template>
        <template v-if="r.root_cause">
          <div class="dg-l">{{ $t('rma.cause') }}</div>
          <div class="dg-a none" />
          <div class="dg-r"><span class="dg-box txt">{{ r.root_cause }}</span></div>
          <div class="dg-down">{{ $t('chain.toFix') }}</div>
        </template>

        <div class="dg-l">{{ $t('rma.parts') }}</div>
        <div class="dg-a none" />
        <div class="dg-r">
          <span
            v-for="(p, i) in r.parts"
            :key="i"
            class="dg-box hot rc-spot"
            @mouseenter="hover = p.location"
            @mouseleave="hover = ''"
          >{{ p.location || p.part_no }}</span>
          <span class="dg-note hot">
            <template v-if="!r.parts.length">{{ $t('rma.noParts') }}</template>
            <template v-else-if="locs.length">{{ $t('chain.parts', { n: locs.length, k: kinds }) }}</template>
            <template v-else>{{ $t('chain.partsOnly', { k: kinds }) }}</template>
          </span>
        </div>

        <div class="dg-down">{{ $t('chain.tested', { x: r.function_test || '—' }) }}</div>
        <div class="dg-l" />
        <div class="dg-a none" />
        <div class="dg-r">
          <span class="dg-out">
            {{ $t(`rma.st.${r.status}`) }}<template v-if="days">{{ $t('chain.days', { n: days }) }}</template>
          </span>
        </div>
      </div>
    </div>
  </section>
</template>

<style scoped>
.rc { margin: 10px 0 0; }
.rc-h { margin: 0 0 6px; font-size: 13.5px; font-weight: 700; color: var(--c-ai); }
.rc-spot { cursor: default; }
</style>
