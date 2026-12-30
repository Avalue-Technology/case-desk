<script setup lang="ts">
import { ref, watch } from 'vue'
import { hover, leadRefs, open, view } from './boardStore'

const fig = ref<HTMLElement | null>(null)
watch([hover, open, view, leadRefs], () => {
  const want = hover.value || open.value
  for (const el of fig.value?.querySelectorAll<SVGElement>('.bd-spot') ?? []) {
    el.classList.toggle('is-dim', !!want && el.dataset.ref !== want)
    el.classList.toggle('is-hot', el.dataset.ref === want)
    el.classList.toggle('is-lead', leadRefs.value.has(el.dataset.ref ?? ''))
  }
})
</script>

<template>
  <figure v-if="view" ref="fig" class="bf" v-html="view.svg" />
</template>

<style scoped>
.bf { margin: 0; }
.bf :deep(svg) { width: 100%; height: auto; display: block; border-radius: 6px; }
.bf :deep(.bd-spot) { transition: opacity .12s; }
.bf :deep(.bd-spot.is-dim) { opacity: .2; }
.bf :deep(.bd-spot.is-lead > rect:first-child) { stroke: var(--c-accent); stroke-width: 2.5; }
.bf :deep(.bd-spot.is-hot > rect:first-child) { stroke: #fff; stroke-width: 4; animation: bd-blink .36s ease-in-out 3; }
@keyframes bd-blink { 50% { stroke-opacity: 0; fill-opacity: .9; } }
@media (prefers-reduced-motion: reduce) { .bf :deep(.bd-spot.is-hot > rect:first-child) { animation: none; } }
</style>
