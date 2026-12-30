<script setup lang="ts">
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute } from 'vue-router'
import AboutFilm from './AboutFilm.vue'

const TOPICS = {
  ae: { shots: ['digest', 'source', 'card'], faq: ['radar', 'line', 'pick'] },
  rma: { shots: ['open', 'done'], faq: ['spots', 'motion', 'fixed'] },
} as const
type Key = keyof typeof TOPICS
const KEYS = Object.keys(TOPICS) as Key[]

const { locale } = useI18n()
const route = useRoute()
const tab = ref<Key>(KEYS.find((k) => k === route.query.t) ?? 'ae')
const topic = computed(() => TOPICS[tab.value])

const images = import.meta.glob<string>('../assets/about/*/*.{png,webm}', { eager: true, query: '?url', import: 'default' })
const src = (id: string, ext = 'png') => images[`../assets/about/${locale.value}/${tab.value}-${id}.${ext}`] ?? ''
</script>

<template>
  <section class="ab">
    <div class="ab-tabs" role="tablist">
      <button
        v-for="k in KEYS" :key="k" type="button" role="tab"
        :aria-selected="tab === k" :class="{ on: tab === k }" @click="tab = k"
      >{{ $t(`about.${k}.tab`) }}</button>
    </div>

    <h1>{{ $t(`about.${tab}.title`) }}</h1>
    <p class="ab-lead">{{ $t(`about.${tab}.lead`) }}</p>

    <figure v-for="id in topic.shots" :key="tab + id" :class="{ side: id === 'source' }">
      <figcaption v-if="id !== 'digest'">
        <h2>{{ $t(`about.${tab}.${id}.t`) }}</h2>
        <p>{{ $t(`about.${tab}.${id}.d`) }}</p>
      </figcaption>
      <AboutFilm v-if="id === 'done'" :key="locale" :src="src(id, 'webm')" :poster="src(id)" :label="$t(`about.${tab}.${id}.alt`)" />
      <img v-else :src="src(id)" :alt="$t(`about.${tab}.${id}.alt`)">
    </figure>

    <section class="ab-who">
      <h2>{{ $t('about.who.t') }}</h2>
      <p>{{ $t('about.who.d') }}</p>
      <div class="who">
        <div class="box"><b>{{ $t('about.who.data.t') }}</b><span>{{ $t('about.who.data.d') }}</span></div>
        <i aria-hidden="true">→</i>
        <div class="mid">
          <div class="box ai"><b>{{ $t('about.who.ai.t') }}</b><span>{{ $t('about.who.ai.d') }}</span></div>
          <div class="box code"><b>{{ $t('about.who.code.t') }}</b><span>{{ $t('about.who.code.d') }}</span></div>
        </div>
        <i aria-hidden="true">→</i>
        <div class="box"><b>{{ $t('about.who.out.t') }}</b><span>{{ $t('about.who.out.d') }}</span></div>
      </div>
    </section>

    <section class="ab-faq">
      <h2>{{ $t('about.faq') }}</h2>
      <details v-for="q in topic.faq" :key="tab + q">
        <summary>{{ $t(`about.${tab}.q.${q}.t`) }}</summary>
        <p>{{ $t(`about.${tab}.q.${q}.d`) }}</p>
      </details>
      <details :key="tab">
        <summary>{{ $t('about.wrong.t') }}</summary>
        <p>{{ $t('about.wrong.d') }}</p>
      </details>
    </section>
    <p class="ab-data">{{ $t('about.data') }}</p>
  </section>
</template>

<style scoped>
.ab { max-width: 1080px; margin: 0 auto; padding: 8px 0 32px; }
.ab-tabs {
  display: inline-flex; padding: 4px; border: 1px solid var(--c-border);
  border-radius: 8px; background: var(--c-surface);
}
.ab-tabs button {
  padding: 9px 26px; border: 0; border-radius: 6px; background: none;
  color: var(--c-text-muted); font-size: 15px; font-weight: 600; cursor: pointer;
}
.ab-tabs button:hover { color: var(--c-text); }
.ab-tabs button.on { background: var(--c-frame); color: var(--c-on-frame); }
h1 { margin: 26px 0 8px; font-size: 36px; line-height: 1.3; color: var(--c-primary); text-wrap: balance; }
.ab-lead { margin: 0 0 28px; font-size: 18px; line-height: 1.7; color: var(--c-text-muted); }
h2 { margin: 0 0 6px; font-size: 24px; line-height: 1.4; color: var(--c-primary); text-wrap: balance; }
figcaption p, .ab-who p { margin: 0; font-size: 16px; line-height: 1.7; color: var(--c-text-muted); }

figure { margin: 0 0 68px; }
figcaption { margin-bottom: 18px; }
figure img {
  display: block; width: 100%; border: 1px solid var(--c-border);
  border-radius: 10px; box-shadow: 0 10px 34px #161b2218;
}
.side { display: grid; grid-template-columns: 4fr 7fr; gap: 48px; align-items: center; }
.side figcaption { margin: 0; }
.side img { max-width: 460px; justify-self: center; }

.who { display: grid; grid-template-columns: 1fr 34px 1.5fr 34px 1fr; margin-top: 20px; }
.who > i { display: grid; place-items: center; font-style: normal; font-size: 22px; color: var(--c-text-muted); }
.mid { display: grid; gap: 10px; }
.box {
  display: grid; align-content: center; padding: 16px 20px;
  border: 1px solid var(--c-border); border-radius: 10px; background: var(--c-surface);
}
.box b { font-size: 17px; }
.box span { font-size: 15px; line-height: 1.6; color: var(--c-text-muted); }
.box.ai { background: var(--c-ai-soft); border-color: var(--c-ai-border); }
.box.code { border-color: var(--c-accent); }

.ab-faq { margin-top: 60px; }
details { border-top: 1px solid var(--c-border); }
details:last-of-type { border-bottom: 1px solid var(--c-border); }
summary {
  display: flex; justify-content: space-between; gap: 16px; padding: 13px 2px;
  font-size: 16px; font-weight: 600; cursor: pointer; list-style: none;
}
summary::-webkit-details-marker { display: none; }
summary::after { content: '+'; color: var(--c-accent); font-size: 20px; line-height: 1.2; }
details[open] summary::after { content: '−'; }
details p { margin: 0; padding: 0 2px 16px; max-width: 74ch; font-size: 15px; line-height: 1.75; color: var(--c-text-muted); }
.ab-data { margin: 24px 0 0; font-size: 13px; color: var(--c-text-muted); }

@media (max-width: 900px) {
  .side, .who { grid-template-columns: minmax(0, 1fr); gap: 16px; }
  .who > i { transform: rotate(90deg); }
  h1 { font-size: 28px; }
}
</style>
