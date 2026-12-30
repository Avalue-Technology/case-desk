<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import BoardSpotDetail from './BoardSpotDetail.vue'
import { partLine } from './partLine'
import { TOP_N, all, capped, cold, hover, open, rest, shown, toggle, view } from './boardStore'

const { t } = useI18n()
defineProps<{ rmaId: string }>()
const emit = defineEmits<{ open: [id: string] }>()
</script>

<template>
  <section v-if="view && !view.thin && rest.length" class="br">
    <h3 class="br-h">{{ $t('board.restHead', { n: rest.length }) }}</h3>
    <table>
      <tbody>
        <tr
          v-for="s in shown"
          :key="s.ref"
          :class="{ 'is-mine': s.mine, 'is-open': open === s.ref }"
          @mouseenter="hover = s.ref"
          @mouseleave="hover = ''"
          @click="toggle(s.ref)"
        >
          <td class="mono br-ref">{{ s.ref }}</td>
          <td>
            {{ s.name }}
            <span v-if="s.mine" class="br-tag">{{ $t('board.tagMine') }}</span>
            <span class="br-part">
              <span v-if="s.spec" class="br-spec">{{ s.spec }}</span>
              <span class="mono">{{ partLine(s, t) }}</span>
            </span>
          </td>
          <td class="br-n">{{ $t('board.times', { n: s.count }) }}</td>
        </tr>
      </tbody>
    </table>
    <BoardSpotDetail
      v-for="s in rest.filter((x) => x.ref === open)"
      :key="s.ref"
      :s="s"
      :rma-id="rmaId"
      @open="emit('open', $event)"
    />
    <button v-if="capped" type="button" class="br-more" @click="all = true">
      {{ $t('board.more', { n: rest.length - TOP_N }) }}
    </button>
    <button
      v-else-if="view.scope === 'model' && rest.length > TOP_N"
      type="button"
      class="br-more"
      @click="all = false"
    >
      {{ $t('board.less') }}
    </button>
    <p v-if="cold" class="br-cold">
      {{ view.scope_label ? $t('board.coldScoped', { n: cold }) : $t('board.cold', { n: cold }) }}
    </p>
  </section>
</template>

<style scoped>
.br { margin-top: 16px; border-top: 1px dashed var(--c-ai-border); padding-top: 12px; }
.br-h { margin: 0 0 6px; font-size: 12.5px; font-weight: 400; color: var(--c-text-muted); }
.br table { width: 100%; border-collapse: collapse; font-size: 12.5px; }
.br tr { cursor: pointer; }
.br tr:hover, .br tr.is-open { background: var(--c-bg); }
.br td { padding: 4px 8px 4px 0; border-bottom: 1px solid var(--c-border); }
.br tr.is-mine .br-ref { color: var(--c-hot); font-weight: 700; }
.br-ref { width: 54px; }
.br-n { text-align: right; white-space: nowrap; color: var(--c-text-muted); font-size: 11.5px; }
.br-tag {
  margin-left: 6px; font-size: 10.5px; border: 1px solid var(--c-hot); color: var(--c-hot);
  border-radius: 3px; padding: 0 5px;
}
.br-part { display: block; margin-top: 1px; font-size: 11px; color: var(--c-text-muted); }
.br-spec {
  margin-right: 5px; border: 1px solid var(--c-border); border-radius: 3px; padding: 0 4px;
}
.br-more {
  margin-top: 8px; font-size: 12px; padding: 3px 10px; cursor: pointer;
  border: 1px solid var(--c-border); border-radius: 3px; background: var(--c-surface);
  color: var(--c-accent);
}
.br-more:hover { border-color: var(--c-accent); }
.br-cold { margin: 8px 0 0; font-size: 11.5px; color: var(--c-text-muted); }
</style>
