<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { reduceMotion } from '../shared/plane/plane'

defineProps<{ src: string; poster: string; label: string }>()

const PLAY = 20
const film = ref<HTMLVideoElement | null>(null)
const playing = ref(false)
let paused = reduceMotion()
let wanted = false
let watcher: IntersectionObserver | undefined

function rewind(): void {
  const v = film.value
  if (v) v.currentTime = Math.max(0, v.duration - PLAY)
}
function play(): void {
  const v = film.value
  if (!v) return
  wanted = v.readyState < 1
  if (wanted) return
  if (v.ended || v.currentTime < v.duration - PLAY - 0.1) rewind()
  void v.play().catch(() => undefined)
}
function toggle(): void {
  paused = playing.value
  if (paused) film.value?.pause()
  else play()
}

onMounted(() => {
  watcher = new IntersectionObserver(([e]) => {
    if (!e?.isIntersecting) {
      wanted = false
      film.value?.pause()
    } else if (!paused) play()
  }, { threshold: 0.4 })
  if (film.value) watcher.observe(film.value)
})
onBeforeUnmount(() => watcher?.disconnect())
</script>

<template>
  <div class="film">
    <video
      ref="film" :src="src" :poster="poster" :aria-label="label" width="1320" height="680"
      muted playsinline preload="auto"
      @loadedmetadata="wanted && play()" @play="playing = true" @pause="playing = false" @ended="play"
    />
    <button type="button" @click="toggle">{{ $t(playing ? 'about.pause' : 'about.play') }}</button>
  </div>
</template>

<style scoped>
.film { position: relative; overflow: hidden; border: 1px solid var(--c-border); border-radius: 10px; box-shadow: 0 10px 34px #161b2218; }
video { display: block; width: 100%; height: auto; }
button {
  position: absolute; left: 12px; bottom: 12px; padding: 5px 14px; cursor: pointer; font-weight: 600;
  color: var(--c-accent); border: 1px solid var(--c-accent); border-radius: var(--radius-sm); background: var(--c-ai-soft);
}
</style>
