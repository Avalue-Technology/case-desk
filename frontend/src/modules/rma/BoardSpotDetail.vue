<script setup lang="ts">
import type { BoardSpot } from './api'

defineProps<{ s: BoardSpot; rmaId: string }>()
defineEmits<{ open: [id: string] }>()
</script>

<template>
  <div class="bd">
    <div class="bd-col">
      <h5>{{ $t('board.parts', { n: s.part_nos.length }) }}</h5>
      <ul>
        <li v-for="(d, i) in s.descs" :key="s.part_nos[i] ?? d">
          <span class="mono">{{ s.part_nos[i] ?? '' }}</span> {{ d }}
          <span class="bd-n">{{ $t('board.times', { n: s.part_ns[i] ?? 0 }) }}</span>
        </li>
      </ul>
    </div>
    <div class="bd-col">
      <h5>{{ $t('board.from', { n: s.rma_ids.length }) }}</h5>
      <p class="bd-ids">
        <button
          v-for="id in s.rma_ids"
          :key="id"
          type="button"
          class="mono bd-id"
          :class="{ self: id === rmaId }"
          @click.stop="$emit('open', id)"
        >
          {{ id }}
        </button>
      </p>
    </div>
  </div>
</template>

<style scoped>
.bd {
  display: flex; gap: 24px; flex-wrap: wrap; margin: 8px 0 2px; padding: 10px 12px;
  background: var(--c-surface); border: 1px solid var(--c-border); border-radius: var(--radius-sm);
}
.bd-col { flex: 1 1 240px; }
.bd-col h5 { margin: 0 0 4px; font-size: 11.5px; color: var(--c-text-muted); font-weight: 600; }
.bd-col ul { margin: 0; padding-left: 16px; font-size: 12px; }
.bd-col li { margin-bottom: 2px; }
.bd-n { margin-left: 4px; color: var(--c-text-muted); }
.bd-ids { margin: 0; display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
.bd-id {
  padding: 0 2px; font-size: 11px; line-height: 18px; cursor: pointer;
  color: var(--c-text-muted); background: none;
  border: none; border-bottom: 1px dotted var(--c-border-strong);
}
.bd-id:hover { color: var(--c-accent); border-bottom-color: var(--c-accent); }
.bd-id.self { color: var(--c-border-strong); cursor: default; }
</style>
