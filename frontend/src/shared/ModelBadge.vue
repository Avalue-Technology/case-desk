<script setup lang="ts">
defineProps<{ model?: string }>()
</script>

<template>
  <span class="mb">{{ model || 'LLM' }}</span>
</template>

<style scoped>
.mb {
  padding: 2px 9px; border-radius: 999px;
  font-size: 11px; font-weight: 600; letter-spacing: 0.01em;
  background: var(--c-ai); color: #fff; white-space: nowrap;
}
</style>
