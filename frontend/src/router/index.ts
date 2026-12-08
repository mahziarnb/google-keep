import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router'

import { useAuthStore } from '../stores/auth'
import { documentTitle, guardDecision } from './guard'
import { routes as appRoutes } from './routes'

const routes: RouteRecordRaw[] = [...appRoutes]

// Development only: visual review page for the shared components (P1-T10).
// import.meta.env.DEV is false in production builds, so Vite drops this
// route and its chunk entirely.
if (import.meta.env.DEV) {
  routes.unshift({
    path: '/_dev/components',
    name: 'dev-components',
    component: () => import('../pages/dev/ComponentShowcase.vue'),
  })
}

export const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach(async (to) => {
  const status = await useAuthStore().ensureChecked()
  return guardDecision(to, status)
})

router.afterEach((to) => {
  document.title = documentTitle(to)
})
