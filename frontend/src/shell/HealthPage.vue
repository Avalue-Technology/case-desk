<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { getJson } from '../shared/http'

interface Check {
  key: string
  level: 'ok' | 'warn' | 'error'
  ms: number
  detail: string
  args: Record<string, string | number>
}

const checks = ref<Check[]>([])
const loading = ref(false)
const error = ref('')

async function run(): Promise<void> {
  loading.value = true
  error.value = ''
  try {
    checks.value = (await getJson<{ checks: Check[] }>('/api/health')).checks
  } catch (e) {
    error.value = e instanceof Error ? e.message : String(e)
  } finally {
    loading.value = false
  }
}

onMounted(run)
</script>

<template>
  <section class="hp">
    <div class="hp-head">
      <h1>{{ $t('health.title') }}</h1>
      <button class="hp-btn" :disabled="loading" @click="run">{{ loading ? $t('health.checking') : $t('health.recheck') }}</button>
    </div>
    <p v-if="error" class="hp-err">{{ $t('health.backendDown', { err: error }) }}</p>
    <table v-else class="hp-table">
      <tbody>
        <tr v-for="c in checks" :key="c.key">
          <td class="hp-label">{{ $t(`health.check.${c.key}`) }}</td>
          <td><span class="hp-level" :class="c.level">{{ $t(`health.${c.level}`) }}</span></td>
          <td>{{ $t(`health.detail.${c.detail}`, c.args) }}</td>
          <td class="muted mono hp-ms">{{ c.ms }} ms</td>
        </tr>
      </tbody>
    </table>
  </section>
</template>

<style scoped>
.hp { max-width: 760px; }
.hp-head { display: flex; align-items: center; gap: 16px; margin-bottom: 16px; }
h1 { color: var(--c-primary); font-size: 22px; margin: 0; }
.hp-btn {
  padding: 6px 14px; border: none; border-radius: var(--radius-sm);
  background: var(--c-accent); color: #fff; cursor: pointer;
}
.hp-btn:disabled { opacity: 0.6; cursor: default; }
.hp-table {
  width: 100%; border-collapse: collapse;
  background: var(--c-surface); border: 1px solid var(--c-border); box-shadow: var(--shadow);
}
.hp-table td { padding: 12px 14px; border-bottom: 1px solid var(--c-border); }
.hp-label { font-weight: 600; white-space: nowrap; }
.hp-ms { text-align: right; white-space: nowrap; }
.hp-level { display: inline-block; padding: 2px 8px; border-radius: var(--radius-sm); font-size: 12px; }
.hp-level.ok { background: var(--c-ok-soft); color: var(--c-ok); }
.hp-level.warn { background: var(--c-warn-soft); color: var(--c-warn); }
.hp-level.error { background: var(--c-error-soft); color: var(--c-error); }
.hp-err { color: var(--c-error); }
</style>
