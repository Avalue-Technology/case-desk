<script setup lang="ts">
import { computed } from 'vue'
import { stageLabel } from '../../shared/stage'
import { day, isHotStatus, type Ticket } from './api'

const props = defineProps<{ t: Ticket }>()

const isComplaint = computed(() => props.t.status !== 'Closed')
</script>

<template>
  <div class="lg">
    <dl class="lg-meta">
      <dt>{{ $t('list.model') }}</dt><dd>{{ t.model }}</dd>
      <dt>{{ $t('list.category') }}</dt><dd>{{ t.category_name || t.category }}</dd>
      <dt>{{ $t('list.status') }}</dt><dd><span class="st" :class="{ hot: isHotStatus(t.status) }">{{ stageLabel(t.status, $i18n.locale) }}</span></dd>
      <dt>{{ $t('list.created') }}</dt><dd class="mono">{{ day(t.reported_on) }}</dd>
      <dt>{{ $t('list.account') }}</dt><dd>{{ t.account }}<span v-if="t.contact" class="muted">・{{ t.contact }}</span></dd>
      <template v-if="t.erp_material"><dt>{{ $t('detail.material') }}</dt><dd class="mono">{{ t.erp_material }}</dd></template>
      <template v-if="t.rma_id"><dt>{{ $t('log.rma') }}</dt><dd class="mono">{{ t.rma_id }}</dd></template>
      <template v-if="t.cfqr_id"><dt>{{ $t('detail.cfqr') }}</dt><dd class="mono">{{ t.cfqr_id }}</dd></template>
    </dl>
    <template v-if="t.work_description">
      <h4>{{ isComplaint ? $t('log.said') : $t('log.content') }}</h4>
      <p class="lg-text" :class="{ 'lg-said': isComplaint }">{{ t.work_description }}</p>
    </template>
    <template v-if="t.progress?.length">
      <h4>{{ $t('log.done') }}</h4>
      <ol class="lg-prog">
        <li v-for="(p, i) in t.progress" :key="i">
          <span class="mono muted">{{ day(p.happened_on) }}</span>
          <b>{{ p.actor }}</b>
          <span>{{ p.body }}</span>
        </li>
      </ol>
    </template>
    <p v-if="!t.work_description && !t.progress?.length" class="lg-text">{{ $t('log.none') }}</p>
    <template v-if="t.notes">
      <h4>{{ $t('log.notes') }}</h4>
      <p class="lg-text">{{ t.notes }}</p>
    </template>
  </div>
</template>

<style scoped>
.lg-said { white-space: pre-line; padding-left: 10px; border-left: 2px solid var(--c-border-strong); }
.lg-prog { margin: 0; padding-left: 18px; }
.lg-prog li { margin-bottom: 6px; line-height: 1.6; }
.lg-prog b { margin: 0 6px; font-weight: 600; }
.lg-meta { display: grid; grid-template-columns: 72px 1fr; gap: 6px 10px; margin: 0 0 16px; }
.lg-meta dt { color: var(--c-text-muted); font-size: 12px; padding-top: 1px; }
.lg-meta dd { margin: 0; word-break: break-word; }
.lg-text { margin: 0 0 14px; line-height: 1.7; white-space: pre-line; }
h4 { margin: 0 0 6px; font-size: 13px; color: var(--c-text-muted); font-weight: 600; }
.st { font-size: 12px; color: var(--c-text-muted); }
.st.hot { padding: 2px 8px; border-radius: var(--radius-sm); background: var(--c-hot-soft); color: var(--c-hot); font-weight: 600; }
</style>
