<script setup lang="ts">
import PaperPlaneIcon from '../shared/plane/PaperPlaneIcon.vue'
import LangPicker from './LangPicker.vue'
import { icons } from '../shared/icons'
import type { Feature, Role } from '../shared/roles'

defineProps<{ ctx: { role: Role; feature: Feature } | null }>()
</script>

<template>
  <header class="tb">
    <router-link to="/" class="tb-brand">
      <PaperPlaneIcon class="tb-logo" :size="24" tone="dark" />
      <span class="tb-name">{{ $t('app.name') }}</span>
      <span class="tb-sub">{{ $t('app.sub') }}</span>
    </router-link>
    <span v-if="ctx" class="tb-crumb">{{ $t(`roles.${ctx.role.key}.name`) }} / {{ $t(`features.${ctx.feature.id}.title`) }}</span>
    <router-link
      class="tb-about"
      :to="{ path: '/about', query: ctx ? { t: ctx.role.key } : {} }"
      active-class="on"
    >
      <span class="tb-ico" v-html="icons.book" />
      <span>{{ $t('nav.about') }}</span>
    </router-link>
    <LangPicker />
  </header>
</template>

<style scoped>
.tb {
  display: flex; align-items: center; gap: 16px;
  height: 52px; padding: 0 20px;
  background: var(--c-frame); color: var(--c-on-frame);
}
.tb-brand { display: flex; align-items: center; gap: 8px; text-decoration: none; color: var(--c-on-frame); }
.tb-logo { flex: none; }
.tb-name { font-weight: 700; font-size: 16px; }
.tb-sub { color: var(--c-on-frame-muted); font-size: 13px; }
.tb-crumb { color: var(--c-on-frame-muted); padding-left: 16px; border-left: 1px solid var(--c-frame-line); }
.tb-about {
  margin-left: auto; display: inline-flex; align-items: center; gap: 6px;
  padding: 5px 11px; border-radius: 999px; font-size: 13px; text-decoration: none;
  color: var(--c-on-frame-muted); border: 1px solid var(--c-frame-line);
}
.tb-about:hover { color: var(--c-on-frame); background: var(--c-frame-2); }
.tb-about.on { color: var(--c-on-frame-active); background: var(--c-frame-2); }
.tb-ico { width: 16px; height: 16px; display: inline-flex; }
.tb-ico :deep(svg) { width: 100%; height: 100%; }
</style>
