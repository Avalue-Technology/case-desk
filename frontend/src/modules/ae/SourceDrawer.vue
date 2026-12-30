<script setup lang="ts">
import { onBeforeUnmount, onMounted } from 'vue'
import type { Rma, Ticket } from './api'
import TicketLog from './TicketLog.vue'
import RmaLog from './RmaLog.vue'

const props = defineProps<{ t?: Ticket; r?: Rma; id?: string }>()
const emit = defineEmits<{ close: [] }>()

const onKey = (e: KeyboardEvent) => {
  if (e.key === 'Escape') emit('close')
}
onMounted(() => window.addEventListener('keydown', onKey))
onBeforeUnmount(() => window.removeEventListener('keydown', onKey))
</script>

<template>
  <div class="sd-mask" @click="emit('close')" />
  <aside class="sd" role="dialog" aria-modal="true" :aria-label="`${$t('drawer.source')} ${props.t?.id ?? props.r?.id ?? props.id}`">
    <header class="sd-head">
      <span class="sd-label">{{ $t(props.r ? 'drawer.sourceRma' : 'drawer.source') }}</span>
      <span class="mono sd-id">{{ props.t?.id ?? props.r?.id ?? props.id }}</span>
      <button type="button" class="sd-x" :aria-label="$t('drawer.close')" @click="emit('close')">✕</button>
    </header>
    <div class="sd-body">
      <TicketLog v-if="props.t" :t="props.t" />
      <RmaLog v-else-if="props.r" :r="props.r" />
      <p v-else class="muted">{{ $t('drawer.missing') }}</p>
    </div>
  </aside>
</template>

<style scoped>
.sd-mask { position: fixed; inset: 0; background: rgba(15, 23, 42, 0.28); z-index: 40; }
.sd {
  position: fixed; top: 0; right: 0; bottom: 0; width: min(440px, 92vw); z-index: 41;
  background: var(--c-surface); box-shadow: -8px 0 24px rgba(15, 23, 42, 0.18);
  display: flex; flex-direction: column;
}
.sd-head {
  display: flex; align-items: center; gap: 10px; padding: 14px 18px;
  border-bottom: 1px solid var(--c-border);
}
.sd-label { font-size: 12px; color: var(--c-text-muted); }
.sd-id { font-weight: 600; }
.sd-x {
  margin-left: auto; border: none; background: none; cursor: pointer; font-size: 16px;
  color: var(--c-text-muted); padding: 4px 6px; border-radius: var(--radius-sm);
}
.sd-x:hover { background: var(--c-bg); color: var(--c-text); }
.sd-body { padding: 16px 18px; overflow-y: auto; }
</style>
