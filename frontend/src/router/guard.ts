import type { RouteLocationNormalized, RouteLocationRaw } from 'vue-router'

import type { AuthStatus } from '../stores/auth'

/**
 * Route guard decision (skeleton). Guests are sent to /login with the page
 * they wanted; signed-in users are kept away from the sign-in pages.
 * Returns true to continue, or where to go instead.
 */
export function guardDecision(
  to: RouteLocationNormalized,
  status: AuthStatus,
): true | RouteLocationRaw {
  const requiresAuth = to.matched.some((r) => r.meta.requiresAuth)
  const guestOnly = to.matched.some((r) => r.meta.guestOnly)
  if (requiresAuth && status !== 'authenticated') {
    return { name: 'login', query: to.fullPath === '/' ? {} : { redirect: to.fullPath } }
  }
  if (guestOnly && status === 'authenticated') {
    return { name: 'notes' }
  }
  return true
}

export const APP_NAME = 'برگ'

export function documentTitle(to: RouteLocationNormalized): string {
  return to.meta.title ? `${to.meta.title} | ${APP_NAME}` : APP_NAME
}

/**
 * Where to go after login: the remembered page if it is a path inside this
 * app, otherwise the notes page. Never another site ("//evil.example").
 */
export function safeRedirect(value: unknown): string {
  if (typeof value !== 'string' || !value.startsWith('/')) return '/'
  if (value.startsWith('//') || value.startsWith('/\\')) return '/'
  return value
}
