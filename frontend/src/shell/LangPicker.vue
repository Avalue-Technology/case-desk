<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { LANGS, setLang, type Lang } from '../shared/i18n'

const { locale } = useI18n()
</script>

<template>
  <div class="lp" role="group" :aria-label="$t('lang.label')">
    <button
      v-for="l in LANGS"
      :key="l"
      type="button"
      class="lp-b"
      :class="{ on: locale === l }"
      :aria-pressed="locale === l"
      @click="setLang(l as Lang)"
    >
      {{ $t(`lang.${l}`) }}
    </button>
  </div>
</template>

<style scoped>
.lp {
  display: flex;
  border: 1px solid var(--c-frame-line);
  border-radius: var(--radius-sm);
  overflow: hidden;
}
.lp-b {
  padding: 4px 11px;
  border: none;
  background: none;
  cursor: pointer;
  font-size: 12.5px;
  font-family: inherit;
  color: var(--c-on-frame-muted);
}
.lp-b:hover:not(.on) { background: var(--c-frame-2); color: var(--c-on-frame); }
.lp-b.on { background: var(--c-frame-2); color: var(--c-on-frame-active); font-weight: 600; }
</style>
