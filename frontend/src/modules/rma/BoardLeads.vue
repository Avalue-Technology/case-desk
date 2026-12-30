<script setup lang="ts">
import { watch } from 'vue'
import { useI18n } from 'vue-i18n'
import BoardSpotDetail from './BoardSpotDetail.vue'
import { partLine } from './partLine'
import { hover, leadRows, leadsBusy, loadBoard, open, toggle, view, widen } from './boardStore'

const { t, locale } = useI18n()
const props = defineProps<{ rmaId: string }>()
const emit = defineEmits<{ open: [id: string] }>()

watch([() => props.rmaId, widen, locale], ([id]) => void loadBoard(id as string), { immediate: true })

const SRC_N = 3

</script>

<template>
  <section v-if="view?.thin" class="bm">
    <p class="bm-fallback">{{ $t('board.thin', { n: view.model_total }) }}</p>
  </section>
  <section v-else-if="view" class="bm">
    <p class="bm-sub">
      {{ $t('board.scope', {
        sc: view.scope_label || $t('board.scopeAll'),
        n: view.total,
        cases: view.cases,
      }) }}
      <span class="bm-src">{{ $t('board.bySql') }}</span>
      <button
        v-if="widen || view.scope !== 'model'"
        type="button"
        class="bm-widen"
        @click="widen = !widen"
      >
        {{ $t(widen ? 'board.narrow' : 'board.widen', { n: view.model_total }) }}
      </button>
    </p>
    <p v-if="!widen && view.scope === 'model' && view.symptom" class="bm-fallback">
      {{ $t('board.noSymptom', { sc: view.symptom }) }}
    </p>

    <template v-if="leadRows.length">
      <h3 class="bm-lh">
        {{ $t('board.leadsHead') }}
      </h3>
      <ol class="bm-leads">
        <li
          v-for="x in leadRows"
          :key="x.lead.ref"
          :class="{ 'is-mine': x.lead.mine, 'is-open': open === x.lead.ref }"
          @mouseenter="hover = x.lead.ref"
          @mouseleave="hover = ''"
          @click="toggle(x.lead.ref)"
        >
          <p class="bm-ltop">
            <span class="mono bm-ref">{{ x.lead.ref }}</span>
            <span class="bm-lname">{{ x.spot.name }}</span>
            <span v-if="x.lead.mine" class="bm-tag">{{ $t('board.tagMine') }}</span>
            <span class="bm-n">{{ $t('board.times', { n: x.lead.count }) }}</span>
          </p>
          <p class="bm-part">
            <span v-if="x.spot.spec" class="bm-spec">{{ x.spot.spec }}</span>
            <span class="mono">{{ partLine(x.spot, t) }}</span>
          </p>
          <p v-if="x.lead.why" class="bm-why">{{ x.lead.why }}</p>
          <p v-else-if="leadsBusy" class="bm-why is-wait">{{ $t('board.leadsWait') }}</p>
          <p v-if="x.lead.rma_ids.length" class="bm-ids">
            <button
              v-for="id in x.lead.rma_ids.slice(0, SRC_N)"
              :key="id"
              type="button"
              class="mono bm-id"
              @click.stop="emit('open', id)"
            >
              {{ id }}
            </button>
            <span v-if="x.lead.rma_ids.length > SRC_N" class="bm-more-src">
              {{ $t('board.moreSrc', { n: x.lead.rma_ids.length - SRC_N }) }}
            </span>
          </p>
          <BoardSpotDetail
            v-if="open === x.lead.ref"
            :s="x.spot"
            :rma-id="rmaId"
            @open="emit('open', $event)"
          />
        </li>
      </ol>
    </template>
  </section>
</template>

<style scoped>
.bm { margin: 10px 0 0; }
.bm-sub { margin: 0 0 4px; font-size: 12px; color: var(--c-text-muted); }
.bm-src {
  margin-left: 6px; font-size: 11px; background: var(--c-surface);
  border: 1px solid var(--c-border); border-radius: 3px; padding: 1px 6px;
}
.bm-lh { margin: 12px 0 6px; font-size: 13.5px; font-weight: 700; color: var(--c-ai); }
.bm-leads { margin: 0; padding: 0; list-style: none; counter-reset: lead; }
.bm-leads li {
  position: relative; counter-increment: lead; cursor: pointer;
  padding: 7px 8px 7px 26px; border-bottom: 1px solid var(--c-ai-border);
}
.bm-leads li::before {
  content: counter(lead); position: absolute; left: 0; top: 7px;
  width: 18px; text-align: center; font-size: 11.5px; font-weight: 700;
  color: var(--c-text-muted);
}
.bm-leads li:hover, .bm-leads li.is-open { background: var(--c-surface); }
.bm-leads li.is-mine::before { color: var(--c-hot); }
.bm-ltop { margin: 0; display: flex; align-items: baseline; gap: 6px; font-size: 12.5px; }
.bm-lname { flex: 1 1 auto; }
.bm-ref { color: var(--c-text); }
.bm-leads .is-mine .bm-ref { color: var(--c-hot); font-weight: 700; }
.bm-n { text-align: right; white-space: nowrap; color: var(--c-text-muted); font-size: 11.5px; }
.bm-tag {
  font-size: 10.5px; border: 1px solid var(--c-hot); color: var(--c-hot);
  border-radius: 3px; padding: 0 5px;
}
.bm-part { display: block; margin: 1px 0 0; font-size: 11px; color: var(--c-text-muted); }
.bm-spec {
  margin-right: 5px; border: 1px solid var(--c-border); border-radius: 3px; padding: 0 4px;
}
.bm-why {
  margin: 4px 0 0; padding: 4px 8px; font-size: 12px; line-height: 1.6;
  background: var(--c-surface); border-left: 2px solid var(--c-ai-border);
  border-radius: 0 var(--radius-sm) var(--radius-sm) 0;
}
.bm-why.is-wait { color: var(--c-text-muted); font-style: italic; }
.bm-ids { margin: 4px 0 0; display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
.bm-id {
  padding: 0 2px; font-size: 11px; line-height: 18px; cursor: pointer;
  color: var(--c-text-muted); background: none;
  border: none; border-bottom: 1px dotted var(--c-border-strong);
}
.bm-id:hover { color: var(--c-accent); border-bottom-color: var(--c-accent); }
.bm-more-src { font-size: 11px; color: var(--c-text-muted); }
.bm-fallback { margin: 0 0 4px; font-size: 12px; color: var(--c-text-muted); }
.bm-widen {
  margin-left: 8px; font-size: 11px; padding: 1px 7px; cursor: pointer;
  border: 1px solid var(--c-border); border-radius: 3px; background: var(--c-surface);
  color: var(--c-accent);
}
.bm-widen:hover { border-color: var(--c-accent); }
</style>
