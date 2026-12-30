<script setup lang="ts">
import { stageLabel } from '../../shared/stage'
import { day, isHotStatus, type PastCount, type TicketRow } from './api'

defineProps<{
  rows: TicketRow[]
  loading: boolean
  error: string
  past: Record<string, PastCount>
}>()
defineEmits<{ open: [id: string] }>()
</script>

<template>
  <div class="tl">
    <p v-if="error" class="tl-msg err">{{ $t('list.loadFail', { err: error }) }}</p>
    <p v-else-if="loading" class="tl-msg">{{ $t('list.loading') }}</p>
    <p v-else-if="!rows.length" class="tl-msg">{{ $t('list.empty') }}</p>
    <table v-else>
      <thead>
        <tr>
          <th>{{ $t('list.ticket') }}</th><th>{{ $t('list.model') }}</th><th>{{ $t('list.category') }}</th>
          <th>{{ $t('list.account') }}</th><th>{{ $t('list.past') }}</th>
          <th>{{ $t('list.status') }}</th><th>{{ $t('list.created') }}</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="r in rows" :key="r.id" tabindex="0" @click="$emit('open', r.id)" @keydown.enter="$emit('open', r.id)">
          <td class="mono tl-id">{{ r.id }}</td>
          <td class="tl-model">{{ r.model }}</td>
          <td>{{ r.category_name || r.category }}</td>
          <td class="tl-acct">{{ r.account }}</td>
          <td class="tl-past">
            <template v-if="past[r.id] && (past[r.id].tickets || past[r.id].rmas)">
              <span class="pc">{{ $t('list.pastTickets', past[r.id].tickets) }}</span>
              <span class="pc" :class="{ rma: past[r.id].rmas }">{{ $t('list.pastRmas', past[r.id].rmas) }}</span>
              <span v-if="past[r.id].level === 'series'" class="pc-lv">{{ $t('list.pastSeries') }}</span>
            </template>
            <span v-else-if="past[r.id]" class="pc-none">{{ $t('list.pastNone') }}</span>
          </td>
          <td><span class="st" :class="{ hot: isHotStatus(r.status) }">{{ stageLabel(r.status, $i18n.locale) }}</span></td>
          <td class="mono muted">{{ day(r.reported_on) }}</td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<style scoped>
.tl { background: var(--c-surface); border: 1px solid var(--c-border); border-radius: var(--radius-sm); box-shadow: var(--shadow); }
table { width: 100%; border-collapse: collapse; }
th {
  text-align: left; font-weight: 600; font-size: 12px; color: var(--c-text-muted);
  padding: 10px 14px; border-bottom: 1px solid var(--c-border);
}
td { padding: 11px 14px; border-bottom: 1px solid var(--c-border); }
tbody tr { cursor: pointer; }
tbody tr:hover, tbody tr:focus { background: var(--c-accent-soft); outline: none; }
tbody tr:last-child td { border-bottom: none; }
.tl-id { font-size: 12px; white-space: nowrap; }
.tl-model { font-weight: 600; white-space: nowrap; }
.tl-acc { max-width: 220px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.tl-acct { max-width: 180px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.tl-past { white-space: nowrap; }
.pc { font-size: 12px; color: var(--c-text-muted); font-family: var(--font-mono); }
.pc + .pc { margin-left: 8px; }
.pc.rma { color: var(--c-ai); font-weight: 600; }
.pc-lv { margin-left: 6px; font-size: 11px; color: var(--c-text-muted); }
.pc-none { font-size: 12px; color: var(--c-text-muted); }
.st { font-size: 12px; color: var(--c-text-muted); white-space: nowrap; }
.st.hot { padding: 2px 8px; border-radius: var(--radius-sm); background: var(--c-hot-soft); color: var(--c-hot); font-weight: 600; }
.tl-msg { padding: 24px; margin: 0; color: var(--c-text-muted); }
.tl-msg.err { color: var(--c-error); }
</style>
