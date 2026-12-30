import { createRouter, createWebHashHistory, type RouteRecordRaw } from 'vue-router'
import { ROLES } from './shared/roles'
import HomePage from './shell/HomePage.vue'
import HealthPage from './shell/HealthPage.vue'
import AboutPage from './shell/AboutPage.vue'
import PlaceholderPage from './shell/PlaceholderPage.vue'
import ReviewPage from './modules/ae/ReviewPage.vue'
import RmaSearchPage from './modules/rma/SearchPage.vue'

const PAGES: Record<string, RouteRecordRaw['component']> = {
  '/ae/review': ReviewPage,
  '/rma/search': RmaSearchPage,
}

const featureRoutes: RouteRecordRaw[] = ROLES.flatMap((role) =>
  role.features.map((f) => ({ path: f.path, component: PAGES[f.path] ?? PlaceholderPage })),
)

export const router = createRouter({
  history: createWebHashHistory(),
  routes: [
    { path: '/', component: HomePage },
    { path: '/health', component: HealthPage },
    { path: '/about', component: AboutPage },
    { path: '/ae', redirect: '/ae/review' },
    { path: '/rma', redirect: '/rma/search' },
    ...featureRoutes,
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
})
