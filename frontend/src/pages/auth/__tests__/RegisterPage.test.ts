import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { defineComponent, h } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { setFetch } from '../../../lib/api'
import { useAuthStore } from '../../../stores/auth'
import RegisterPage from '../RegisterPage.vue'
import { fail, fakeServer, json } from './fakeServer'

const Blank = defineComponent({ render: () => h('div') })
const ID = '11111111-1111-4111-8111-111111111111'

function registration(next: 'otp' | 'password', extra: Record<string, unknown> = {}) {
  return {
    registration_id: ID,
    name: 'علی رضایی',
    contact_type: 'PHONE',
    contact_value: '+989123456789',
    status: next === 'otp' ? 'PENDING_OTP' : 'OTP_VERIFIED',
    expires_at: '2026-12-10T00:00:00Z',
    next,
    ...extra,
  }
}

function makeRouter(): Router {
  return createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/register', name: 'register', component: RegisterPage },
      { path: '/login', name: 'login', component: Blank },
      { path: '/recovery', name: 'recovery', component: Blank },
    ],
  })
}

async function mountPage(): Promise<{ wrapper: VueWrapper; router: Router }> {
  const router = makeRouter()
  await router.push('/register')
  const wrapper = mount(RegisterPage, { global: { plugins: [router] }, attachTo: document.body })
  await flushPromises()
  return { wrapper, router }
}

async function fillForm(wrapper: VueWrapper, name: string, phone: string): Promise<void> {
  const inputs = wrapper.findAll('input')
  await inputs[0]!.setValue(name)
  await inputs[1]!.setValue(phone)
  await wrapper.find('form').trigger('submit')
  await flushPromises()
}

async function typeCode(wrapper: VueWrapper, code: string): Promise<void> {
  const boxes = wrapper.findAll('input')
  for (let i = 0; i < code.length; i++) await boxes[i]!.setValue(code[i]!)
  await wrapper.find('form').trigger('submit')
  await flushPromises()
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

describe('RegisterPage', () => {
  it('test_uc001_full flow: form, code, password, then login', async () => {
    const server = fakeServer({
      'GET /api/auth/register/current': () => fail(401, 'REGISTRATION_TOKEN_INVALID'),
      'POST /api/auth/register': () => json(201, registration('otp')),
      [`POST /api/auth/register/${ID}/otp`]: () => json(200, registration('password')),
      'POST /api/auth/register/password': () =>
        json(201, { name: 'علی رضایی', contact_type: 'PHONE', contact_value: '+989123456789', next: 'login' }),
    })
    const page = await mountPage()
    wrapper = page.wrapper

    expect(wrapper.find('h1').text()).toBe('ساخت حساب جدید')
    await fillForm(wrapper, 'علی رضایی', '۰۹۱۲۳۴۵۶۷۸۹')
    expect(server.calls[1]).toEqual({
      route: 'POST /api/auth/register',
      body: { name: 'علی رضایی', contact: '+989123456789' },
    })

    expect(wrapper.find('h1').text()).toBe('کد تأیید را وارد کنید')
    expect(wrapper.text()).toContain('۰۹۱۲ ۳۴۵ ۶۷۸۹')
    expect(wrapper.text()).not.toContain('ارسال دوباره')
    await typeCode(wrapper, '۱۲۳۴۵۶')
    expect(server.calls[2]!.body).toEqual({ code: '123456' })

    expect(wrapper.find('h1').text()).toBe('رمز عبور را تعیین کنید')
    await wrapper.find('input[type="password"]').setValue('secret123')
    expect(wrapper.text()).toContain('۸ تا ۶۴ کاراکتر(رعایت شده)')
    await wrapper.find('form').trigger('submit')
    await flushPromises()
    expect(server.calls[3]).toEqual({ route: 'POST /api/auth/register/password', body: { password: 'secret123' } })
    expect(page.router.currentRoute.value.name).toBe('login')
    expect(useAuthStore().notice).toEqual({
      message: 'حساب شما ساخته شد. اکنون وارد شوید.',
      contact: '09123456789',
    })
  })

  it('test_uc001_a valid continuation cookie opens the password step directly', async () => {
    fakeServer({ 'GET /api/auth/register/current': () => json(200, registration('password')) })
    wrapper = (await mountPage()).wrapper
    expect(wrapper.find('h1').text()).toBe('رمز عبور را تعیین کنید')
    expect(wrapper.text()).toContain('شماره شما تأیید شد')
  })

  it('test_fr001_checks name and mobile before calling the server', async () => {
    const server = fakeServer({ 'GET /api/auth/register/current': () => fail(401, 'REGISTRATION_TOKEN_INVALID') })
    wrapper = (await mountPage()).wrapper
    await fillForm(wrapper, 'ع', '0812')
    expect(wrapper.text()).toContain('نام باید ۲ تا ۵۰ حرف باشد')
    expect(wrapper.text()).toContain('شماره موبایل معتبر نیست')
    expect(server.calls).toHaveLength(1)
  })

  it('test_fr001_sends an email when the email tab is chosen', async () => {
    const server = fakeServer({
      'GET /api/auth/register/current': () => fail(401, 'REGISTRATION_TOKEN_INVALID'),
      'POST /api/auth/register': () =>
        json(201, registration('otp', { contact_type: 'EMAIL', contact_value: 'ali@example.com' })),
    })
    wrapper = (await mountPage()).wrapper
    await wrapper.find('[role="radio"][data-value="EMAIL"]').trigger('click')
    expect(wrapper.find('input[type="email"]').exists()).toBe(true)
    await fillForm(wrapper, 'علی', ' Ali@Example.com ')
    expect(server.calls[1]!.body).toEqual({ name: 'علی', contact: 'ali@example.com' })
    expect(wrapper.text()).toContain('ali@example.com')
  })

  it('test_fr001_an existing account points to login and recovery', async () => {
    fakeServer({
      'GET /api/auth/register/current': () => fail(401, 'REGISTRATION_TOKEN_INVALID'),
      'POST /api/auth/register': () => fail(409, 'ACCOUNT_EXISTS'),
    })
    wrapper = (await mountPage()).wrapper
    await fillForm(wrapper, 'علی رضایی', '09123456789')
    expect(wrapper.text()).toContain('قبلاً حساب ساخته شده است')
    expect(wrapper.find('[role="alert"] a[href="/login"]').exists()).toBe(true)
    expect(wrapper.find('[role="alert"] a[href="/recovery"]').exists()).toBe(true)
  })

  it('test_fr002_edit from the code page sends only what changed', async () => {
    const server = fakeServer({
      'GET /api/auth/register/current': () => fail(401, 'REGISTRATION_TOKEN_INVALID'),
      'POST /api/auth/register': () => json(201, registration('otp')),
      [`PATCH /api/auth/register/${ID}`]: () => json(200, registration('otp', { name: 'علی محمدی' })),
    })
    wrapper = (await mountPage()).wrapper
    await fillForm(wrapper, 'علی رضایی', '09123456789')
    await wrapper.findAll('button').find((b) => b.text() === 'ویرایش نام یا شماره')!.trigger('click')
    const inputs = wrapper.findAll('input')
    expect((inputs[0]!.element as HTMLInputElement).value).toBe('علی رضایی')
    expect((inputs[1]!.element as HTMLInputElement).value).toBe('09123456789')
    await fillForm(wrapper, 'علی محمدی', '09123456789')
    expect(server.calls[2]).toEqual({ route: `PATCH /api/auth/register/${ID}`, body: { name: 'علی محمدی' } })
    expect(wrapper.find('h1').text()).toBe('کد تأیید را وارد کنید')
  })

  it('test_fr003_asks for six digits before sending the code', async () => {
    const server = fakeServer({
      'GET /api/auth/register/current': () => fail(401, 'REGISTRATION_TOKEN_INVALID'),
      'POST /api/auth/register': () => json(201, registration('otp')),
    })
    wrapper = (await mountPage()).wrapper
    await fillForm(wrapper, 'علی رضایی', '09123456789')
    await typeCode(wrapper, '123')
    expect(wrapper.text()).toContain('کد تأیید باید ۶ رقم باشد.')
    expect(server.calls).toHaveLength(2)
  })

  it('test_fr003_a lost cookie at the password step asks for the code again', async () => {
    fakeServer({
      'GET /api/auth/register/current': () => json(200, registration('password')),
      'POST /api/auth/register/password': () => fail(401, 'REGISTRATION_TOKEN_INVALID'),
    })
    wrapper = (await mountPage()).wrapper
    await wrapper.find('input[type="password"]').setValue('secret123')
    await wrapper.find('form').trigger('submit')
    await flushPromises()
    expect(wrapper.find('h1').text()).toBe('کد تأیید را وارد کنید')
    expect(wrapper.text()).toContain('برای ادامه ثبت‌نام، کد تأیید را دوباره وارد کنید.')
  })

  it('test_br002_refuses a weak password without calling the server', async () => {
    const server = fakeServer({ 'GET /api/auth/register/current': () => json(200, registration('password')) })
    wrapper = (await mountPage()).wrapper
    await wrapper.find('input[type="password"]').setValue('12345678')
    await wrapper.find('form').trigger('submit')
    await flushPromises()
    expect(wrapper.text()).toContain('حداقل یک حرف انگلیسی داشته باشد')
    expect(server.calls).toHaveLength(1)
  })
})
