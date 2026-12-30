<script setup lang="ts">
import { computed } from 'vue'
import type { Evidence } from './api'

const props = defineProps<{ ev: Evidence; r?: number }>()

const R = computed(() => props.r ?? 58)
const PAD_X = 74
const PAD_Y = 24
const CX = computed(() => R.value + PAD_X)
const CY = computed(() => R.value + PAD_Y)
const W = computed(() => CX.value * 2)
const H = computed(() => CY.value * 2)

const AXES = [
  { key: 'ticketVol', deg: -90 },
  { key: 'ticketRef', deg: 0 },
  { key: 'rmaVol', deg: 90 },
  { key: 'rmaRef', deg: 180 },
] as const

const value = (k: string) =>
  ({ ticketVol: props.ev.ticket_vol, ticketRef: props.ev.ticket_ref,
     rmaVol: props.ev.rma_vol, rmaRef: props.ev.rma_ref })[k] ?? 0

const at = (deg: number, dist: number) => {
  const a = (deg * Math.PI) / 180
  return { x: CX.value + dist * Math.cos(a), y: CY.value + dist * Math.sin(a) }
}

const points = computed(() => AXES.map((ax) => at(ax.deg, R.value * value(ax.key))))
const poly = computed(() => points.value.map((p) => `${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(' '))
const rings = [0.25, 0.5, 0.75, 1]
const labels = computed(() =>
  AXES.map((ax) => {
    const p = at(ax.deg, R.value + (ax.deg % 180 === 0 ? 8 : 13))
    const anchor = ax.deg === 0 ? 'start' : ax.deg === 180 ? 'end' : 'middle'
    const dy = ax.deg === -90 ? -3 : ax.deg === 90 ? 9 : 4
    return { ...ax, x: p.x, y: p.y + dy, anchor }
  }),
)
</script>

<template>
  <svg :viewBox="`0 0 ${W} ${H}`" :width="W" :height="H" role="img"
       :aria-label="$t('digest.ev.alt')">
    <circle v-for="k in rings" :key="k" :cx="CX" :cy="CY" :r="R * k"
            fill="none" stroke="var(--c-ai-border)" />
    <line v-for="ax in AXES" :key="ax.key" :x1="CX" :y1="CY"
          :x2="at(ax.deg, R).x" :y2="at(ax.deg, R).y" stroke="var(--c-ai-border)" />
    <polygon :points="poly" fill="var(--c-ai-2)" fill-opacity="0.22"
             stroke="var(--c-ai-2)" stroke-width="1.6" />
    <circle v-for="(p, i) in points" :key="i" :cx="p.x" :cy="p.y" r="2.6" fill="var(--c-ai-2)" />
    <text v-for="l in labels" :key="l.key" :x="l.x" :y="l.y" :text-anchor="l.anchor"
          font-size="9.5" fill="var(--c-text-muted)">{{ $t(`digest.ev.${l.key}`) }}</text>
  </svg>
</template>
