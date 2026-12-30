<script setup lang="ts">
import { computed, ref, watchEffect } from 'vue'
import { useRoute } from 'vue-router'
import { findFeature, type Role } from '../shared/roles'
import TopBar from './TopBar.vue'
import NavRail from './NavRail.vue'
import PlaneStage from '../shared/plane/PlaneStage.vue'

const route = useRoute()
const ctx = computed(() => findFeature(route.path))

const KEEP_RAIL = ['/health', '/about']
const lastRole = ref<Role | null>(null)
watchEffect(() => {
  if (ctx.value) lastRole.value = ctx.value.role
  else if (route.path === '/') lastRole.value = null
})
const railRole = computed(() =>
  ctx.value?.role ?? (KEEP_RAIL.includes(route.path) ? lastRole.value : null),
)
</script>

<template>
  <div class="cd-app">
    <TopBar :ctx="ctx" />
    <div class="cd-body">
      <NavRail v-if="railRole" :role="railRole" />
      <main class="cd-main">
        <router-view />
      </main>
    </div>
    <PlaneStage />
  </div>
</template>

<style scoped>
.cd-app { display: flex; flex-direction: column; height: 100%; }
.cd-body { display: flex; flex: 1; min-height: 0; }
.cd-main { flex: 1; min-width: 0; overflow: auto; padding: 24px 28px; }
</style>
