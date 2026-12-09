import { createPinia } from 'pinia'
import { createApp } from 'vue'

import App from './App.vue'
import { setOnLoginRequired } from './lib/api'
import { router } from './router'
import { useAuthStore } from './stores/auth'
import './styles/main.css'

const app = createApp(App).use(createPinia()).use(router)

// The session ended (expired, revoked, or logged out on this device in
// another tab): forget the user and, on a protected page, go to login.
setOnLoginRequired(() => {
  useAuthStore().markSignedOut()
  const current = router.currentRoute.value
  if (current.matched.some((r) => r.meta.requiresAuth)) {
    void router.replace({ name: 'login', query: { redirect: current.fullPath } })
  }
})

app.mount('#app')
