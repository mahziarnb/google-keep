import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { defineComponent, h } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { setFetch } from '../../../lib/api'
import { useAuthStore } from '../../../stores/auth'
import RecoveryPage from '../RecoveryPage.vue'
import { fail, fakeServer, json } from './fakeServer'

const Blank = defineComponent({ render: () => h('div') })
const STEP = { contact_type: 'EMAIL', contact_value: 'sara@example.com' }

async function mountPage(): Promise<{ wrapper: VueWrapper; router: Router }> {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/recovery', name: 'recovery', component: RecoveryPage },
      { path: '/login', name: 'login', component: Blank },
    ],
  })
  await router.push('/recovery')
  const wrapper = mount(RecoveryPage, { global: { plugins: [router] }, attachTo: document.body })
  return { wrapper, router }
}

async function submit(wrapper: VueWrapper): Promise<void> {
  await wrapper.find('form').trigger('submit')
  await flushPromises()
}

async function throughCode(wrapper: VueWrapper): Promise<void> {
  await wrapper.find('input').setValue('Sara@Example.com')
  await submit(wrapper)
  const boxes = wrapper.findAll('input')
  for (let i = 0; i < 6; i++) await boxes[i]!.setValue(String(i + 1))
  await submit(wrapper)
}

let wrapper: VueWrapper | null = null

beforeEach(() => {
  setActivePinia(createPinia())
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = null
  setFetch((...args) => fetch(...args))
})

describe('RecoveryPage', () => {
  it('test_fr008_three steps, then login with every device signed out', async () => {
    const server = fakeServer({
      'POST /api/auth/password-reset': () => json(200, { ...STEP, next: 'otp' }),
      'POST /api/auth/password-reset/otp': () => json(200, { ...STEP, next: 'password' }),
      'POST /api/auth/password-reset/password': () => json(200, { next: 'login' }),
    })
    const page = await mountPage()
    wrapper = page.wrapper
    expect(wrapper.find('[aria-current="step"]').text()).toContain('شناسه')

    await throughCode(wrapper)
    expect(server.calls[0]!.body).toEqual({ contact: 'sara@example.com' })
    expect(server.calls[1]!.body).toEqual({ contact: 'sara@example.com', code: '123456' })
    expect(wrapper.find('[aria-current="step"]').text()).toContain('رمز جدید')

    await wrapper.find('input[type="password"]').setValue('newpass12')
    await submit(wrapper)
    expect(server.calls[2]!.body).toEqual({ password: 'newpass12' })
    expect(page.router.currentRoute.value.name).toBe('login')
    const auth = useAuthStore()
    expect(auth.status).toBe('anonymous')
    expect(auth.notice?.message).toContain('از همه دستگاه‌ها خارج شدید')
    expect(auth.notice?.contact).toBe('sara@example.com')
  })

  it('test_fr008_a refused reset starts again without saying whether the account exists', async () => {
    fakeServer({
      'POST /api/auth/password-reset': () => json(200, { ...STEP, next: 'otp' }),
      'POST /api/auth/password-reset/otp': () => json(200, { ...STEP, next: 'password' }),
      'POST /api/auth/password-reset/password': () => fail(401, 'RESET_TOKEN_INVALID'),
    })
    wrapper = (await mountPage()).wrapper
    await throughCode(wrapper)
    await wrapper.find('input[type="password"]').setValue('newpass12')
    await submit(wrapper)
    expect(wrapper.find('[aria-current="step"]').text()).toContain('شناسه')
    expect(wrapper.text()).toContain('مهلت بازیابی رمز به پایان رسیده است')
    expect(wrapper.text()).not.toMatch(/وجود ندارد|پیدا نشد/)
  })

  it('test_fr008_checks the contact before calling the server', async () => {
    const server = fakeServer({})
    wrapper = (await mountPage()).wrapper
    await submit(wrapper)
    expect(wrapper.text()).toContain('ایمیل یا شماره موبایل را وارد کنید.')
    await wrapper.find('input').setValue('0812')
    await submit(wrapper)
    expect(wrapper.text()).toContain('شماره موبایل معتبر نیست')
    expect(server.calls).toHaveLength(0)
  })

  it('test_nfr011_shows the rate limit message', async () => {
    fakeServer({ 'POST /api/auth/password-reset': () => fail(429, 'RATE_LIMITED') })
    wrapper = (await mountPage()).wrapper
    await wrapper.find('input').setValue('sara@example.com')
    await submit(wrapper)
    expect(wrapper.find('[role="alert"]').text()).toContain('تعداد تلاش‌ها بیش از حد مجاز است')
  })
})
