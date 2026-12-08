import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router'

// Real pages and the app shell arrive with P1-T11.
const routes: RouteRecordRaw[] = [
  {
    path: '/',
    name: 'home',
    component: () => import('../pages/PlaceholderPage.vue'),
  },
]

// Development only: visual review page for the shared components (P1-T10).
// import.meta.env.DEV is false in production builds, so Vite drops this
// route and its chunk entirely.
if (import.meta.env.DEV) {
  routes.push({
    path: '/_dev/components',
    name: 'dev-components',
    component: () => import('../pages/dev/ComponentShowcase.vue'),
  })
}

export const router = createRouter({
  history: createWebHistory(),
  routes,
})
