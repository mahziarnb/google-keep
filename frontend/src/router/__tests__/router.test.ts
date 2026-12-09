import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import { useAuthStore } from '../../stores/auth'
import { documentTitle, guardDecision, safeRedirect } from '../guard'
import { routes } from '../routes'

function makeRouter() {
  const router = createRouter({ history: createMemoryHistory(), routes })
  router.beforeEach(async (to) => guardDecision(to, await useAuthStore().ensureChecked()))
  return router
}

beforeEach(() => {
  setActivePinia(createPinia())
  // Skip the GET /api/auth/me check: each test says who is signed in.
  useAuthStore().status = 'authenticated'
})

describe('routes', () => {
  it('has the shell pages with Persian titles', () => {
    const router = makeRouter()
    const titles = Object.fromEntries(
      ['notes', 'archive', 'trash', 'search', 'profile', 'login', 'register', 'recovery'].map(
        (name) => [name, router.resolve({ name }).meta.title],
      ),
    )
    expect(titles).toEqual({
      notes: 'یادداشت‌ها',
      archive: 'آرشیو',
      trash: 'سطل زباله',
      search: 'جست‌وجو',
      profile: 'پروفایل',
      login: 'ورود به حساب',
      register: 'ساخت حساب جدید',
      recovery: 'بازیابی رمز عبور',
    })
    expect(router.resolve('/labels/5').name).toBe('label')
  })

  it('sends unknown paths to the notes page', async () => {
    const router = makeRouter()
    await router.push('/no/such/page')
    expect(router.currentRoute.value.name).toBe('notes')
  })

  it('sets the document title', async () => {
    const router = makeRouter()
    await router.push('/archive')
    expect(documentTitle(router.currentRoute.value)).toBe('آرشیو | برگ')
  })
})

describe('route guard', () => {
  it('lets a signed-in user into app pages and keeps them off sign-in pages', async () => {
    const router = makeRouter()
    useAuthStore().status = 'authenticated'
    await router.push('/archive')
    expect(router.currentRoute.value.name).toBe('archive')
    await router.push('/login')
    expect(router.currentRoute.value.name).toBe('notes')
  })

  it('sends a guest to login and remembers the page', async () => {
    const router = makeRouter()
    useAuthStore().status = 'anonymous'
    await router.push('/trash')
    expect(router.currentRoute.value.name).toBe('login')
    expect(router.currentRoute.value.query.redirect).toBe('/trash')
    await router.push('/register')
    expect(router.currentRoute.value.name).toBe('register')
  })

})

describe('safeRedirect (after login)', () => {
  it('keeps a path inside the app', () => {
    expect(safeRedirect('/archive')).toBe('/archive')
    expect(safeRedirect('/search?q=x')).toBe('/search?q=x')
  })

  it('refuses other sites and anything that is not a path', () => {
    for (const bad of ['//evil.example', '/\\evil.example', 'https://evil.example', '', undefined, ['/x']]) {
      expect(safeRedirect(bad)).toBe('/')
    }
  })
})
