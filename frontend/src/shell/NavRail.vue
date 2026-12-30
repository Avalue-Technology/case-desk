<script setup lang="ts">
import { icons } from '../shared/icons'
import type { Role } from '../shared/roles'

defineProps<{ role: Role }>()
</script>

<template>
  <nav class="rail" :aria-label="$t(`roles.${role.key}.name`)">
    <router-link v-for="f in role.features" :key="f.path" :to="f.path" class="rail-item" active-class="on">
      <span class="rail-icon" v-html="icons[f.icon]" />
      <span>{{ $t(`features.${f.id}.label`) }}</span>
    </router-link>
    <span class="rail-spacer" />
    <router-link to="/" class="rail-item">
      <span class="rail-icon" v-html="icons.users" />
      <span>{{ $t('nav.roles') }}</span>
    </router-link>
    <router-link to="/health" class="rail-item">
      <span class="rail-icon" v-html="icons.pulse" />
      <span>{{ $t('nav.health') }}</span>
    </router-link>
  </nav>
</template>

<style scoped>
.rail {
  display: flex; flex-direction: column; align-items: center; gap: 4px;
  width: 68px; padding: 12px 0;
  background: var(--c-frame); border-top: 1px solid var(--c-frame-line);
}
.rail-item {
  display: flex; flex-direction: column; align-items: center; gap: 3px;
  width: 54px; padding: 8px 0; border-radius: var(--radius-sm);
  font-size: 12px; text-decoration: none; color: var(--c-on-frame-muted);
}
.rail-item:hover { color: var(--c-on-frame); background: var(--c-frame-2); }
.rail-item.on { color: var(--c-on-frame-active); background: var(--c-frame-2); font-weight: 600; }
.rail-icon { width: 20px; height: 20px; display: inline-flex; }
.rail-spacer { flex: 1; }
</style>
