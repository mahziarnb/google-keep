import { createRouter, createWebHistory } from 'vue-router'

// Real pages and the app shell arrive with P1-T11.
export const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      name: 'home',
      component: () => import('../pages/PlaceholderPage.vue'),
    },
  ],
})
