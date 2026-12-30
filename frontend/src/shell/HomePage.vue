<script setup lang="ts">
import { icons } from '../shared/icons'
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { leave, rest } from '../shared/plane/plane'
import { ROLES } from '../shared/roles'

const spot = ref<HTMLElement | null>(null)
onMounted(() => spot.value && rest(spot.value))
onBeforeUnmount(leave)

const roleIcon = { ae: icons.users, rma: icons.box } as const
</script>

<template>
  <section class="home">
    <div class="hero">
      <div>
        <h1>{{ $t('home.title') }}</h1>
        <p class="muted">{{ $t('home.sub') }}</p>
      </div>
      <div ref="spot" class="plane-spot" aria-hidden="true" />
    </div>
    <div class="roles">
      <router-link v-for="r in ROLES" :key="r.key" :to="r.features[0].path" class="role">
        <span class="role-icon" v-html="roleIcon[r.key]" />
        <h2>{{ $t(`roles.${r.key}.name`) }}</h2>
        <p class="muted">{{ $t(`roles.${r.key}.intro`) }}</p>
        <ul>
          <li v-for="f in r.features" :key="f.path">{{ $t(`features.${f.id}.title`) }}</li>
        </ul>
      </router-link>
    </div>
    <p class="foot-links">
      <router-link to="/about">{{ $t('home.about') }}</router-link>
      <router-link to="/health" class="muted">{{ $t('home.health') }}</router-link>
    </p>
  </section>
</template>

<style scoped>
.home { max-width: 880px; margin: 40px auto 0; }
.hero { display: flex; align-items: center; justify-content: space-between; margin-bottom: 20px; }
.hero p { margin: 6px 0 0; }
h1 { color: var(--c-primary); font-size: 22px; margin: 0; }
.plane-spot { width: 240px; height: 110px; }
.roles { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }
.role {
  display: block; padding: 24px; text-decoration: none;
  background: var(--c-surface); border: 1px solid var(--c-border); border-radius: var(--radius-sm);
  box-shadow: var(--shadow);
}
.role:hover { border-color: var(--c-accent); }
.role-icon { width: 28px; height: 28px; display: inline-flex; color: var(--c-accent); }
.role h2 { margin: 10px 0 6px; font-size: 18px; color: var(--c-primary); }
.role p { margin: 0 0 12px; }
.role ul { margin: 0; padding-left: 18px; line-height: 1.8; }
.foot-links { display: flex; gap: 18px; margin-top: 24px; font-size: 13px; }
</style>
