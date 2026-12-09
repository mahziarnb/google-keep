import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { setFetch } from '../../../lib/api'
import { useAuthStore } from '../../../stores/auth'
import LoginPage from '../LoginPage.vue'

const Blank = defineComponent({ render: () => h('div') })
const USER = { id: 'u1', name: 'سارا', email: 'sara@example.com', phone: null }

function json(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

function makeRouter(): Router {
  return createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', name: 'notes', component: Blank },
      { path: '/archive', name: 'archive', component: Blank },
      { path: '/login', name: 'login', component: LoginPage },
      { path: '/register', name: 'register', component: Blank },
      { path: '/recovery', name: 'recovery', component: Blank },
    ],
  })
}

async function mountAt(path: string) {
  const router = makeRouter()
  await router.push(path)
  const wrapper = mount(LoginPage, { global: { plugins: [router] } })
  return { wrapper, router }
}

async function fill(wrapper: Awaited<ReturnType<typeof mountAt>>['wrapper'], contact: string, password: string) {
  const inputs = wrapper.findAll('input')
  await inputs[0]!.setValue(contact)
  await inputs[1]!.setValue(password)
  await wrapper.find('form').trigger('submit')
  await flushPromises()
}

beforeEach(() => {
  setActivePinia(createPinia())
})

afterEach(() => {
  setFetch((...args) => fetch(...args))
})

describe('LoginPage', () => {
  it('test_fr003_shows the note left by registration and fills the contact', async () => {
    useAuthStore().notice = { message: 'حساب شما ساخته شد. اکنون وارد شوید.', contact: '09123456789' }
    const { wrapper } = await mountAt('/login')
    expect(wrapper.find('[role="status"]').text()).toBe('حساب شما ساخته شد. اکنون وارد شوید.')
    expect((wrapper.findAll('input')[0]!.element as HTMLInputElement).value).toBe('09123456789')
    expect(useAuthStore().notice).toBeNull()
  })

  it('test_fr004_shows the mockup texts and links', async () => {
    const { wrapper } = await mountAt('/login')
    expect(wrapper.find('h1').text()).toBe('ورود به حساب')
    expect(wrapper.text()).toContain('رمز عبور را فراموش کرده‌اید؟')
    expect(wrapper.find('a[href="/recovery"]').exists()).toBe(true)
    expect(wrapper.find('a[href="/register"]').exists()).toBe(true)
    expect(wrapper.find('input[autocomplete="current-password"]').attributes('type')).toBe('password')
  })

  it('test_fr004_asks for empty fields without calling the server', async () => {
    const fetchMock = vi.fn()
    setFetch(fetchMock)
    const { wrapper } = await mountAt('/login')
    await fill(wrapper, '  ', '')
    expect(wrapper.text()).toContain('ایمیل یا شماره موبایل را وارد کنید.')
    expect(wrapper.text()).toContain('رمز عبور را وارد کنید.')
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('test_fr004_shows one message for a wrong contact or password and clears the password', async () => {
    setFetch(async () => json(401, { code: 'INVALID_CREDENTIALS', detail: null }))
    const { wrapper, router } = await mountAt('/login')
    await fill(wrapper, 'sara@example.com', 'wrongpass1')
    expect(wrapper.text()).toContain('ایمیل، شماره موبایل یا رمز عبور اشتباه است.')
    expect((wrapper.findAll('input')[1]!.element as HTMLInputElement).value).toBe('')
    expect(router.currentRoute.value.name).toBe('login')
  })

  it('test_nfr011_shows the rate limit message as a banner', async () => {
    setFetch(async () => json(429, { code: 'RATE_LIMITED', detail: null }))
    const { wrapper } = await mountAt('/login')
    await fill(wrapper, 'sara@example.com', 'secret123')
    expect(wrapper.find('[role="alert"]').text()).toContain('تعداد تلاش‌ها بیش از حد مجاز است')
  })

  it('test_fr004_goes back to the remembered page after login', async () => {
    setFetch(async () => json(200, { user: USER }))
    const { wrapper, router } = await mountAt('/login?redirect=/archive')
    await fill(wrapper, 'sara@example.com', 'secret123')
    expect(router.currentRoute.value.name).toBe('archive')
    expect(useAuthStore().user).toEqual(USER)
  })

  it('test_fr004_ignores a redirect to another site', async () => {
    setFetch(async () => json(200, { user: USER }))
    const { wrapper, router } = await mountAt('/login?redirect=//evil.example')
    await fill(wrapper, 'sara@example.com', 'secret123')
    expect(router.currentRoute.value.name).toBe('notes')
  })

  it('test_fr004_blocks a second submit while loading', async () => {
    let release!: () => void
    const fetchMock = vi.fn(
      () => new Promise<Response>((resolve) => (release = () => resolve(json(200, { user: USER })))),
    )
    setFetch(fetchMock)
    const { wrapper } = await mountAt('/login')
    const inputs = wrapper.findAll('input')
    await inputs[0]!.setValue('sara@example.com')
    await inputs[1]!.setValue('secret123')
    await wrapper.find('form').trigger('submit')
    await wrapper.find('form').trigger('submit')
    expect(wrapper.find('button[type="submit"]').attributes('aria-busy')).toBe('true')
    release()
    await flushPromises()
    expect(fetchMock).toHaveBeenCalledTimes(1)
  })
})
