import { defineStore } from 'pinia'
import { ref } from 'vue'

import { ApiError, apiRequest } from '../lib/api'
import { toLatinDigits } from '../lib/digits'
import { clearDrafts } from '../lib/drafts'
import { useBoardStore } from './board'
import { useLabelsStore } from './labels'

// Who is signed in (P3-T12: FR-004, FR-006, NFR-002). The session itself
// lives only in HttpOnly cookies that JavaScript cannot read; this store
// only keeps the answer of GET /api/auth/me. Nothing is written to
// localStorage or sessionStorage.
export type AuthStatus = 'unknown' | 'authenticated' | 'anonymous'

export interface AuthUser {
  /** Keys this user's drafts on the device (P5-T12, design document 4.6). */
  id: string
  name: string
  email: string | null
  phone: string | null
}

interface UserResponse {
  user: AuthUser
}

/** A one-time message for the login page, e.g. after registration (memory only). */
export interface LoginNotice {
  message: string
  contact?: string
}

export const useAuthStore = defineStore('auth', () => {
  const status = ref<AuthStatus>('unknown')
  const user = ref<AuthUser | null>(null)
  const notice = ref<LoginNotice | null>(null)
  let checking: Promise<AuthStatus> | null = null

  function setUser(value: AuthUser | null): void {
    // Labels and the board are kept in memory between pages. When the
    // account changes (sign-out, then sign-in as someone else, without a
    // page reload), the previous account's data must not be shown.
    if (user.value?.id !== value?.id) {
      useLabelsStore().reset()
      useBoardStore().reset()
    }
    user.value = value
    status.value = value ? 'authenticated' : 'anonymous'
  }

  /** Ask the server once whether this browser has a live session. */
  async function check(): Promise<AuthStatus> {
    try {
      // A 401 here makes the API client try one refresh first.
      const body = await apiRequest<UserResponse>('/auth/me')
      setUser(body.user)
    } catch (err) {
      if (!(err instanceof ApiError)) throw err
      // No session, or the server cannot be reached: treat as signed out.
      // The login page shows any real error when the user tries again.
      setUser(null)
    }
    return status.value
  }

  /** For the route guard: check on the first navigation only. */
  function ensureChecked(): Promise<AuthStatus> {
    if (status.value !== 'unknown') return Promise.resolve(status.value)
    checking ??= check().finally(() => {
      checking = null
    })
    return checking
  }

  /** FR-004. Throws ApiError (e.g. INVALID_CREDENTIALS) for the form to show. */
  async function login(contact: string, password: string): Promise<void> {
    const body = await apiRequest<UserResponse>('/auth/login', {
      // Persian digits in a mobile number become Latin before sending (ADR-013).
      json: { contact: toLatinDigits(contact.trim()), password },
    })
    setUser(body.user)
  }

  /** FR-006: end this device's session only; the cookies are cleared by the server. */
  async function logout(): Promise<void> {
    try {
      await apiRequest('/auth/logout', { method: 'POST' })
    } catch (err) {
      // Already signed out (401) is fine; anything else is reported.
      if (!(err instanceof ApiError) || err.status !== 401) throw err
    }
    // Unsaved drafts must not stay on a shared device (design document 4.6).
    if (user.value) await clearDrafts(user.value.id)
    setUser(null)
  }

  /** The profile page changed the name or a contact (P4-T06). */
  function updateUser(value: Omit<AuthUser, 'id'>): void {
    if (status.value === 'authenticated' && user.value) user.value = { ...value, id: user.value.id }
  }

  /** The session ended elsewhere (refresh failed): forget the user. */
  function markSignedOut(): void {
    setUser(null)
  }

  /** Read and forget the login notice. */
  function takeNotice(): LoginNotice | null {
    const value = notice.value
    notice.value = null
    return value
  }

  return { status, user, notice, ensureChecked, check, login, logout, updateUser, markSignedOut, takeNotice }
})
