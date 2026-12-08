import { defineStore } from 'pinia'
import { ref } from 'vue'

// Auth state for the route guard (skeleton, P1-T11). Phase P3 (P3-T11)
// replaces `ensureChecked` with a real GET /api/auth/me through the API
// client; until the auth API exists, the app treats the visitor as signed
// in so the shell can be reviewed.
export type AuthStatus = 'unknown' | 'authenticated' | 'anonymous'

export const useAuthStore = defineStore('auth', () => {
  const status = ref<AuthStatus>('unknown')

  async function ensureChecked(): Promise<AuthStatus> {
    if (status.value === 'unknown') {
      status.value = 'authenticated' // TODO(P3-T11): ask the server
    }
    return status.value
  }

  return { status, ensureChecked }
})
