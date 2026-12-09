import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { defineComponent, h } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { setFetch } from '../../../lib/api'
import type { Profile } from '../../../lib/profile'
import { useAuthStore } from '../../../stores/auth'
import { fail, fakeServer, json } from '../../auth/__tests__/fakeServer'
import ProfilePage from '../ProfilePage.vue'

const Blank = defineComponent({ render: () => h('div') })

const IN_23H = () => new Date(Date.now() + 23.5 * 3_600_000).toISOString()

function profile(overrides: Partial<Profile> = {}): Profile {
  return {
    name: 'سارا محمدی',
    email: 'sara@example.com',
    phone: '+989123456789',
    avatar_url: null,
    pending_email: null,
    pending_phone: null,
    ...overrides,
  }
}

function withDetail(status: number, code: string, detail: unknown): Response {
  return json(status, { code, detail })
}

async function mountPage(): Promise<{ wrapper: VueWrapper; router: Router }> {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/profile', name: 'profile', component: ProfilePage },
      { path: '/', name: 'notes', component: Blank },
      { path: '/login', name: 'login', component: Blank },
    ],
  })
  await router.push('/profile')
  const wrapper = mount(ProfilePage, { global: { plugins: [router] }, attachTo: document.body })
  await flushPromises()
  return { wrapper, router }
}

function button(wrapper: VueWrapper, text: string, within = wrapper.element as Element): HTMLButtonElement {
  const found = [...within.querySelectorAll('button')].find((b) => b.textContent?.trim() === text)
  if (!found) throw new Error(`no button "${text}"`)
  return found
}

async function click(el: HTMLElement): Promise<void> {
  el.click()
  await flushPromises()
}

function dialog(): HTMLElement | null {
  return document.querySelector('[role="dialog"]')
}

async function type(selector: string, value: string, root: ParentNode = document): Promise<void> {
  const input = root.querySelector<HTMLInputElement>(selector)
  if (!input) throw new Error(`no input ${selector}`)
  input.value = value
  input.dispatchEvent(new Event('input'))
  await flushPromises()
}

/** Type the code box by box, as a person would. */
async function enterCode(code: string): Promise<void> {
  const boxes = dialog()!.querySelectorAll<HTMLInputElement>('input')
  for (let i = 0; i < code.length; i++) {
    boxes[i]!.value = code[i]!
    boxes[i]!.dispatchEvent(new Event('input'))
    await flushPromises()
  }
}

async function submitDialog(): Promise<void> {
  dialog()!.querySelector('form')!.dispatchEvent(new Event('submit'))
  await flushPromises()
}

let wrapper: VueWrapper | null = null

beforeEach(() => {
  setActivePinia(createPinia())
  const auth = useAuthStore()
  auth.status = 'authenticated'
  auth.user = { id: 'u1', name: 'سارا محمدی', email: 'sara@example.com', phone: '+989123456789' }
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = null
  document.body.innerHTML = ''
  setFetch((...args) => fetch(...args))
})

describe('ProfilePage', () => {
  it('test_fr009_shows name, contacts and a pending request apart', async () => {
    fakeServer({
      'GET /api/profile': () =>
        json(200, profile({ pending_email: { value: 'sara.m@example.com', expires_at: IN_23H() } })),
    })
    wrapper = (await mountPage()).wrapper
    expect(wrapper.find<HTMLInputElement>('input[autocomplete="name"]').element.value).toBe('سارا محمدی')
    expect(wrapper.find('[data-contact="EMAIL"]').text()).toContain('sara@example.com')
    expect(wrapper.find('[data-contact="PHONE"]').text()).toContain('۰۹۱۲ ۳۴۵ ۶۷۸۹')
    const pending = wrapper.find('[data-pending="EMAIL"]')
    expect(pending.text()).toContain('sara.m@example.com')
    expect(pending.text()).toContain('۲۳ ساعت')
    expect(wrapper.find('[data-pending="PHONE"]').exists()).toBe(false)
  })

  it('test_fr009_load error offers a retry', async () => {
    let calls = 0
    fakeServer({
      'GET /api/profile': () => (++calls === 1 ? fail(503, 'SERVICE_UNAVAILABLE') : json(200, profile())),
    })
    wrapper = (await mountPage()).wrapper
    expect(wrapper.find('[role="alert"]').text()).toContain('موقتاً در دسترس نیست')
    await click(button(wrapper, 'تلاش دوباره'))
    expect(wrapper.find('[data-contact="EMAIL"]').exists()).toBe(true)
  })

  it('test_fr009_rename saves the trimmed name and updates the signed-in user', async () => {
    const server = fakeServer({
      'GET /api/profile': () => json(200, profile()),
      'PATCH /api/profile': () => json(200, profile({ name: 'سارا احمدی' })),
    })
    wrapper = (await mountPage()).wrapper
    expect(button(wrapper, 'ذخیره نام').disabled).toBe(true)
    await wrapper.find<HTMLInputElement>('input[autocomplete="name"]').setValue('  سارا احمدی ')
    await wrapper.find('form').trigger('submit')
    await flushPromises()
    expect(server.calls[1]!.body).toEqual({ name: 'سارا احمدی' })
    expect(useAuthStore().user?.name).toBe('سارا احمدی')
    expect(document.body.textContent).toContain('نام ذخیره شد.')
  })

  it('test_br001_invalid name is refused before sending', async () => {
    const server = fakeServer({ 'GET /api/profile': () => json(200, profile()) })
    wrapper = (await mountPage()).wrapper
    await wrapper.find<HTMLInputElement>('input[autocomplete="name"]').setValue('S')
    await wrapper.find('form').trigger('submit')
    await flushPromises()
    expect(server.calls).toHaveLength(1)
    expect(wrapper.text()).toContain('نام باید ۲ تا ۵۰ حرف باشد')
  })

  it('test_uc002_change email: request, then code; the old email stays until verified', async () => {
    const pending = { value: 'sara.m@example.com', expires_at: IN_23H() }
    const server = fakeServer({
      'GET /api/profile': () => json(200, profile()),
      'POST /api/profile/contacts/email': () => json(201, profile({ pending_email: pending })),
      'POST /api/profile/contacts/email/verify': () => json(200, profile({ email: 'sara.m@example.com' })),
    })
    wrapper = (await mountPage()).wrapper
    await click(button(wrapper, 'تغییر', wrapper.find('[data-contact="EMAIL"]').element))
    expect(dialog()!.textContent).toContain('تغییر ایمیل')

    await type('input[type="email"]', ' Sara.M@Example.com ', dialog()!)
    await type('input[type="password"]', 'secret12', dialog()!)
    await submitDialog()
    expect(server.calls[1]!.body).toEqual({ value: 'sara.m@example.com', current_password: 'secret12' })

    // The code dialog opens; the page still shows the current email.
    expect(dialog()!.textContent).toContain('تأیید ایمیل جدید')
    expect(dialog()!.textContent).toContain('ایمیل فعلی شما معتبر می‌ماند')
    expect(wrapper.find('[data-contact="EMAIL"]').text()).toContain('sara@example.com')
    expect(wrapper.find('[data-pending="EMAIL"]').exists()).toBe(true)

    await enterCode('۱۲۳۴۵۶')
    await submitDialog()
    expect(server.calls[2]!.body).toEqual({ code: '123456' })
    expect(dialog()).toBeNull()
    expect(wrapper.find('[data-contact="EMAIL"]').text()).toContain('sara.m@example.com')
    expect(wrapper.find('[data-pending="EMAIL"]').exists()).toBe(false)
    expect(useAuthStore().user?.email).toBe('sara.m@example.com')
    expect(document.body.textContent).toContain('ایمیل جدید تأیید شد.')
  })

  it('test_fr011_add phone when none is set, with Persian digits', async () => {
    const server = fakeServer({
      'GET /api/profile': () => json(200, profile({ phone: null })),
      'POST /api/profile/contacts/phone': () =>
        json(201, profile({ phone: null, pending_phone: { value: '+989121112233', expires_at: IN_23H() } })),
    })
    wrapper = (await mountPage()).wrapper
    const row = wrapper.find('[data-contact="PHONE"]')
    expect(row.text()).toContain('ثبت نشده')
    await click(button(wrapper, 'افزودن', row.element))
    expect(dialog()!.textContent).toContain('افزودن شماره موبایل')
    await type('input[type="tel"]', '۰۹۱۲۱۱۱۲۲۳۳', dialog()!)
    await type('input[type="password"]', 'secret12', dialog()!)
    await submitDialog()
    expect(server.calls[1]!.body).toEqual({ value: '+989121112233', current_password: 'secret12' })
    expect(dialog()!.textContent).toContain('تأیید شماره موبایل جدید')
    expect(dialog()!.textContent).not.toContain('فعلی شما معتبر می‌ماند')
  })

  it('test_fr010_wrong password and taken email show under their fields', async () => {
    let attempt = 0
    fakeServer({
      'GET /api/profile': () => json(200, profile()),
      'POST /api/profile/contacts/email': () =>
        ++attempt === 1
          ? withDetail(422, 'WRONG_PASSWORD', { field: 'current_password' })
          : withDetail(409, 'CONTACT_TAKEN', { field: 'value' }),
    })
    wrapper = (await mountPage()).wrapper
    await click(button(wrapper, 'تغییر', wrapper.find('[data-contact="EMAIL"]').element))
    await type('input[type="email"]', 'other@example.com', dialog()!)
    await type('input[type="password"]', 'wrongpass1', dialog()!)
    await submitDialog()
    expect(dialog()!.textContent).toContain('رمز عبور فعلی اشتباه است.')
    expect(dialog()!.querySelector<HTMLInputElement>('input[type="password"]')!.value).toBe('')

    await type('input[type="password"]', 'secret12', dialog()!)
    await submitDialog()
    expect(dialog()!.textContent).toContain('این ایمیل یا شماره موبایل قبلاً ثبت شده است.')
  })

  it('test_fr010_invalid email is refused before sending', async () => {
    const server = fakeServer({ 'GET /api/profile': () => json(200, profile()) })
    wrapper = (await mountPage()).wrapper
    await click(button(wrapper, 'تغییر', wrapper.find('[data-contact="EMAIL"]').element))
    await type('input[type="email"]', 'not-an-email', dialog()!)
    await submitDialog()
    expect(server.calls).toHaveLength(1)
    expect(dialog()!.textContent).toContain('ایمیل معتبر نیست.')
    expect(dialog()!.textContent).toContain('رمز عبور فعلی را وارد کنید.')
  })

  it('test_uc002_taken at verify time: dialog closes and the profile reloads', async () => {
    const pending = { value: 'sara.m@example.com', expires_at: IN_23H() }
    let gets = 0
    fakeServer({
      'GET /api/profile': () => json(200, ++gets === 1 ? profile({ pending_email: pending }) : profile()),
      'POST /api/profile/contacts/email/verify': () => withDetail(409, 'CONTACT_TAKEN', { field: 'value' }),
    })
    wrapper = (await mountPage()).wrapper
    await click(button(wrapper, 'وارد کردن کد'))
    await enterCode('123456')
    await submitDialog()
    expect(dialog()).toBeNull()
    expect(gets).toBe(2)
    expect(wrapper.find('[data-pending="EMAIL"]').exists()).toBe(false)
    expect(wrapper.find('[data-contact="EMAIL"]').text()).toContain('sara@example.com')
    expect(document.body.textContent).toContain('این ایمیل یا شماره موبایل قبلاً ثبت شده است.')
  })

  it('test_fr010_short code is refused before sending', async () => {
    const server = fakeServer({
      'GET /api/profile': () =>
        json(200, profile({ pending_email: { value: 'sara.m@example.com', expires_at: IN_23H() } })),
    })
    wrapper = (await mountPage()).wrapper
    await click(button(wrapper, 'وارد کردن کد'))
    await submitDialog()
    expect(server.calls).toHaveLength(1)
    expect(dialog()!.textContent).toContain('کد تأیید باید ۶ رقم باشد.')
  })

  it('test_fr013_cancel request removes only the request', async () => {
    const server = fakeServer({
      'GET /api/profile': () =>
        json(200, profile({ pending_phone: { value: '+989121112233', expires_at: IN_23H() } })),
      'DELETE /api/profile/contacts/phone/request': () => json(200, profile()),
    })
    wrapper = (await mountPage()).wrapper
    await click(button(wrapper, 'لغو درخواست', wrapper.find('[data-pending="PHONE"]').element))
    expect(server.calls[1]!.route).toBe('DELETE /api/profile/contacts/phone/request')
    expect(wrapper.find('[data-pending="PHONE"]').exists()).toBe(false)
    expect(wrapper.find('[data-contact="PHONE"]').text()).toContain('۰۹۱۲ ۳۴۵ ۶۷۸۹')
    expect(document.body.textContent).toContain('درخواست لغو شد.')
  })

  it('test_fr012_remove email with the current password', async () => {
    const server = fakeServer({
      'GET /api/profile': () => json(200, profile()),
      'POST /api/profile/contacts/email/remove': () => json(200, profile({ email: null })),
    })
    wrapper = (await mountPage()).wrapper
    await click(button(wrapper, 'حذف', wrapper.find('[data-contact="EMAIL"]').element))
    expect(dialog()!.textContent).toContain('حذف ایمیل از حساب')
    await type('input[type="password"]', 'secret12', dialog()!)
    await submitDialog()
    expect(server.calls[1]!.body).toEqual({ current_password: 'secret12' })
    expect(dialog()).toBeNull()
    expect(wrapper.find('[data-contact="EMAIL"]').text()).toContain('ثبت نشده')
    expect(useAuthStore().user?.email).toBeNull()
  })

  it('test_br009_only contact cannot be removed, even with a pending request', async () => {
    const server = fakeServer({
      'GET /api/profile': () =>
        json(200, profile({ email: null, pending_email: { value: 'a@example.com', expires_at: IN_23H() } })),
    })
    wrapper = (await mountPage()).wrapper
    await click(button(wrapper, 'حذف', wrapper.find('[data-contact="PHONE"]').element))
    expect(dialog()!.textContent).toContain('حذف شماره موبایل ممکن نیست')
    expect(dialog()!.querySelector('input')).toBeNull()
    await click(button(wrapper, 'متوجه شدم', dialog()!))
    expect(dialog()).toBeNull()
    expect(server.calls).toHaveLength(1)
  })

  it('test_br009_server LAST_CONTACT switches to the same message', async () => {
    fakeServer({
      'GET /api/profile': () => json(200, profile()),
      'POST /api/profile/contacts/phone/remove': () => withDetail(409, 'LAST_CONTACT', null),
    })
    wrapper = (await mountPage()).wrapper
    await click(button(wrapper, 'حذف', wrapper.find('[data-contact="PHONE"]').element))
    await type('input[type="password"]', 'secret12', dialog()!)
    await submitDialog()
    expect(dialog()!.textContent).toContain('حذف شماره موبایل ممکن نیست')
  })

  it('test_fr006_logout from the profile page', async () => {
    fakeServer({
      'GET /api/profile': () => json(200, profile()),
      'POST /api/auth/logout': () => new Response(null, { status: 204 }),
    })
    const page = await mountPage()
    wrapper = page.wrapper
    await click(button(wrapper, 'خروج از حساب'))
    expect(page.router.currentRoute.value.name).toBe('login')
    expect(useAuthStore().status).toBe('anonymous')
  })

  it('dialog closes with Escape and returns focus to its button', async () => {
    fakeServer({ 'GET /api/profile': () => json(200, profile()) })
    wrapper = (await mountPage()).wrapper
    const opener = button(wrapper, 'تغییر', wrapper.find('[data-contact="EMAIL"]').element)
    opener.focus()
    await click(opener)
    expect(dialog()!.contains(document.activeElement)).toBe(true)
    dialog()!.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }))
    await flushPromises()
    expect(dialog()).toBeNull()
    expect(document.activeElement).toBe(opener)
  })
})
