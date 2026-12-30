<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { findFeature } from '../shared/roles'

const route = useRoute()
const feature = computed(() => findFeature(route.path)?.feature)
</script>

<template>
  <section v-if="feature" class="ph">
    <h1>{{ $t(`features.${feature.id}.title`) }}</h1>
    <p class="ph-sum">{{ $t(`features.${feature.id}.summary`) }}</p>
    <div class="ph-note">{{ $t('placeholder.note') }}</div>
  </section>
</template>

<style scoped>
.ph { max-width: 760px; }
h1 { color: var(--c-primary); font-size: 22px; margin: 0 0 12px; }
.ph-sum { font-size: 15px; line-height: 1.7; margin: 0 0 8px; }
.ph-note {
  margin-top: 20px; padding: 14px 16px;
  border: 1px dashed var(--c-border-strong); border-radius: var(--radius-sm);
  color: var(--c-text-muted); background: var(--c-surface);
}
</style>
