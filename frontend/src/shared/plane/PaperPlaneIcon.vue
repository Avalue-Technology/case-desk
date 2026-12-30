<script setup lang="ts">
import { useId } from 'vue'

withDefaults(defineProps<{ size?: number; tone?: 'light' | 'dark' }>(), { size: 30, tone: 'light' })
const gid = `pp-${useId()}`
</script>

<template>
  <svg :width="size" :height="size" viewBox="0 0 32 32" aria-hidden="true">
    <defs>
      <linearGradient :id="gid" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0" :stop-color="tone === 'dark' ? 'var(--c-ai-2)' : 'var(--c-ai)'" />
        <stop offset="1" :stop-color="tone === 'dark' ? 'var(--c-ai-border)' : 'var(--c-ai-2)'" />
      </linearGradient>
    </defs>
    <path d="M12.5 18.5 L30 5 L16.5 28 Z" :fill="`url(#${gid})`" />
    <path
      d="M2 13.5 L30 5 L12.5 18.5 Z"
      :fill="tone === 'dark' ? 'var(--c-ai-soft)' : '#fff'"
      :stroke="tone === 'dark' ? 'var(--c-ai-soft)' : 'var(--c-ai)'"
      stroke-width="1.3"
      stroke-linejoin="round"
    />
    <path
      d="M12.5 18.5 L11 24.5 L16.5 28"
      fill="none"
      :stroke="tone === 'dark' ? 'var(--c-ai-border)' : 'var(--c-ai-2)'"
      stroke-width="1.3"
      stroke-linejoin="round"
      stroke-linecap="round"
    />
  </svg>
</template>
