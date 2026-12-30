import { createI18n } from 'vue-i18n'
import zhTW from '../locales/zh-TW'
import en from '../locales/en'

export const LANGS = ['zh-TW', 'en'] as const
export type Lang = (typeof LANGS)[number]

const STORE_KEY = 'cd.lang'

export type Schema = typeof zhTW

declare module 'vue-i18n' {
  export interface DefineLocaleMessage extends Schema {}
}

function saved(): Lang {
  const v = localStorage.getItem(STORE_KEY)
  return (LANGS as readonly string[]).includes(v ?? '') ? (v as Lang) : 'zh-TW'
}

export const i18n = createI18n({
  legacy: false,
  locale: saved(),
  fallbackLocale: 'zh-TW' satisfies Lang,
  messages: { 'zh-TW': zhTW, en },
})

export function currentLang(): Lang {
  return i18n.global.locale.value as Lang
}

export function setLang(l: Lang): void {
  i18n.global.locale.value = l
  localStorage.setItem(STORE_KEY, l)
  document.documentElement.lang = l
}

document.documentElement.lang = saved()
