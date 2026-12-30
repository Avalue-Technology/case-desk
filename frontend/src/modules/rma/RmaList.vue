<script setup lang="ts">
import { day, hitKey, type RmaRow } from './api'

defineProps<{ rows: RmaRow[]; loading: boolean; error: string; q: string; mark: boolean }>()
defineEmits<{ open: [id: string] }>()
</script>

<template>
  <div class="rl">
    <p v-if="error" class="rl-msg err">{{ $t('list.loadFail', { err: error }) }}</p>
    <p v-else-if="loading" class="rl-msg">{{ $t('list.loading') }}</p>
    <p v-else-if="!rows.length" class="rl-msg">{{ $t('rmaList.noMatch') }}</p>
    <table v-else>
      <thead>
        <tr>
          <th>{{ $t('rmaList.id') }}</th><th>{{ $t('rma.barcode') }}</th>
          <th>{{ $t('rma.model') }}</th><th>{{ $t('rma.material') }}</th>
          <th>{{ $t('rmaList.customer') }}</th><th>{{ $t('rmaList.parts') }}</th>
          <th>{{ $t('rmaList.state') }}</th><th>{{ $t('rma.accepted') }}</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="r in rows" :key="r.id" tabindex="0" @click="$emit('open', r.id)" @keydown.enter="$emit('open', r.id)">
          <td class="mono rr-id" :class="{ hit: mark && hitKey(r, q) === 'id' }">{{ r.id }}</td>
          <td class="mono rr-bc" :class="{ hit: mark && hitKey(r, q) === 'barcode' }">{{ r.barcode }}</td>
          <td class="rr-model" :class="{ hit: mark && hitKey(r, q) === 'model' }">{{ r.model }}</td>
          <td class="mono rr-mat" :class="{ hit: mark && hitKey(r, q) === 'material' }">{{ r.material }}</td>
          <td class="rr-cust" :class="{ hit: mark && hitKey(r, q) === 'customer_name' }">{{ r.customer_name }}</td>
          <td class="rr-parts">
            <span v-if="r.parts" class="pc">{{ $t('rmaList.nParts', r.parts) }}</span>
            <span v-else class="pc-none">—</span>
          </td>
          <td class="rr-state">
            <span class="st">{{ $t(`rma.st.${r.status}`) }}</span>
            <span v-if="r.out_of_warranty" class="fl">{{ $t('rma.oow') }}</span>
            <span v-if="r.doa" class="fl hot">{{ $t('rma.doa') }}</span>
            <span v-if="r.repair_round > 1" class="fl hot">{{ $t('rma.round', { n: r.repair_round }) }}</span>
          </td>
          <td class="mono muted">{{ day(r.accept_date) }}</td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<style scoped>
.rl { background: var(--c-surface); border: 1px solid var(--c-border); border-radius: var(--radius-sm); box-shadow: var(--shadow); }
table { width: 100%; border-collapse: collapse; }
th {
  text-align: left; font-weight: 600; font-size: 12px; color: var(--c-text-muted);
  padding: 10px 14px; border-bottom: 1px solid var(--c-border);
}
td { padding: 10px 14px; border-bottom: 1px solid var(--c-border); }
tbody tr { cursor: pointer; }
tbody tr:hover, tbody tr:focus { background: var(--c-accent-soft); outline: none; }
tbody tr:last-child td { border-bottom: none; }
.rr-id { font-size: 12px; white-space: nowrap; }
.rr-bc { font-size: 12px; white-space: nowrap; }
.rr-model { font-weight: 600; white-space: nowrap; }
.rr-mat { font-size: 12px; color: var(--c-text-muted); white-space: nowrap; }
.rr-cust { max-width: 190px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.rr-parts, .rr-state { white-space: nowrap; }
.hit { background: var(--c-hot-soft); border-radius: var(--radius-sm); }
.pc { font-size: 12px; color: var(--c-text-muted); font-family: var(--font-mono); }
.pc-none { color: var(--c-text-muted); }
.st { font-size: 12px; color: var(--c-text-muted); }
.fl {
  margin-left: 6px; font-size: 11px; padding: 2px 7px; border-radius: 999px;
  background: var(--c-bg); color: var(--c-text-muted);
}
.fl.hot { background: var(--c-hot-soft); color: var(--c-hot); font-weight: 600; }
.rl-msg { padding: 24px; margin: 0; color: var(--c-text-muted); }
.rl-msg.err { color: var(--c-error); }
</style>
