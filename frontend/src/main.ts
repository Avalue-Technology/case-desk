import { createApp } from 'vue'
import App from './shell/App.vue'
import { router } from './router'
import { i18n } from './shared/i18n'
import './shared/styles.css'

createApp(App).use(router).use(i18n).mount('#app')
