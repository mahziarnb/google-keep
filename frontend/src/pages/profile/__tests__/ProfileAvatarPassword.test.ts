// Profile picture and password change on the profile page (P4-T07).
// The cropper draws on a canvas, which the test DOM does not have, so it is
// replaced by a stub; squareBlob (canvas to file) is replaced too. The file
// checks (type from the first bytes, size, dimensions) run for real.
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { setFetch } from '../../../lib/api'
import { checkAvatarFile } from '../../../lib/avatarImage'
import type { Profile } from '../../../lib/profile'
import { useAuthStore } from '../../../stores/auth'
import { fail, fakeServer, json } from '../../auth/__tests__/fakeServer'
import ProfilePage from '../ProfilePage.vue'

vi.mock('vue-advanced-cropper', async () => {
  const { defineComponent: define, h: render } = await import('vue')
  return {
    Cropper: define({
      setup(_props, { expose }) {
        expose({ getResult: () => ({ canvas: document.createElement('canvas') }), zoom: () => undefined })
        return () => render('div', { 'data-cropper': '' })
      },
    }),
  }
})

vi.mock('../../../lib/avatarImage', async (importOriginal) => ({
  ...(await importOriginal<typeof import('../../../lib/avatarImage')>()),
  squareBlob: vi.fn(async (_canvas: HTMLCanvasElement, type: string) => new Blob(['square'], { type })),
}))

const Blank = defineComponent({ render: () => h('div') })

const JPEG = [0xff, 0xd8, 0xff, 0xe0, 0, 0x10, 0x4a, 0x46]
const PNG = [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]
const GIF = [0x47, 0x49, 0x46, 0x38, 0x39, 0x61, 1, 0]
const WEBP = [0x52, 0x49, 0x46, 0x46, 0, 0, 0, 0, 0x57, 0x45, 0x42, 0x50]

function file(bytes: number[], name = 'photo.jpg', type = 'image/jpeg', size = 0): File {
  const padding = size > bytes.length ? new Uint8Array(size - bytes.length) : new Uint8Array(0)
  return new File([new Uint8Array(bytes), padding], name, { type })
}

function profile(overrides: Partial<Profile> = {}): Profile {
  return {
    name: 'سارا محمدی',
    email: 'sara@example.com',
    phone: null,
    avatar_url: null,
    pending_email: null,
    pending_phone: null,
    ...overrides,
  }
}

/** Size of the picture the stubbed Image "loads"; null makes it fail. */
let imageSize: { width: number; height: number } | null = { width: 800, height: 800 }

class FakeImage {
  onload: (() => void) | null = null
  onerror: (() => void) | null = null
  naturalWidth = 0
  naturalHeight = 0
  set src(_value: string) {
    setTimeout(() => {
      if (imageSize) {
        this.naturalWidth = imageSize.width
        this.naturalHeight = imageSize.height
        this.onload?.()
      } else {
        this.onerror?.()
      }
    })
  }
}

async function mountPage(): Promise<VueWrapper> {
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
  return wrapper
}

async function choose(wrapper: VueWrapper, chosen: File): Promise<void> {
  const input = wrapper.find<HTMLInputElement>('[data-avatar-input]').element
  Object.defineProperty(input, 'files', { value: [chosen], configurable: true })
  input.dispatchEvent(new Event('change'))
  await flushPromises()
  await new Promise((resolve) => setTimeout(resolve))
  await flushPromises()
}

function button(text: string, within: ParentNode = document): HTMLButtonElement {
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

async function type(input: HTMLInputElement, value: string): Promise<void> {
  input.value = value
  input.dispatchEvent(new Event('input'))
  await flushPromises()
}

let wrapper: VueWrapper | null = null

beforeEach(() => {
  setActivePinia(createPinia())
  const auth = useAuthStore()
  auth.status = 'authenticated'
  auth.user = { id: 'u1', name: 'سارا محمدی', email: 'sara@example.com', phone: null }
  imageSize = { width: 800, height: 800 }
  vi.stubGlobal('Image', FakeImage)
  URL.createObjectURL = vi.fn(() => 'blob:chosen')
  URL.revokeObjectURL = vi.fn()
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = null
  document.body.innerHTML = ''
  vi.unstubAllGlobals()
  setFetch((...args) => fetch(...args))
})

describe('profile picture', () => {
  it('test_fr014_choose, crop and save a square picture', async () => {
    const server = fakeServer({
      'GET /api/profile': () => json(200, profile()),
      'POST /api/profile/avatar': () => json(200, profile({ avatar_url: '/api/profile/avatar?v=abc' })),
    })
    wrapper = await mountPage()
    expect(wrapper.find('img').exists()).toBe(false)
    await choose(wrapper, file(JPEG))
    expect(dialog()!.textContent).toContain('برش تصویر پروفایل')
    expect(dialog()!.querySelector('[data-cropper]')).not.toBeNull()

    await click(button('ذخیره تصویر', dialog()!))
    const sent = server.calls[1]!
    expect(sent.route).toBe('POST /api/profile/avatar')
    const form = sent.body as FormData
    const upload = form.get('file') as File
    expect(upload.type).toBe('image/jpeg')
    expect(dialog()).toBeNull()
    expect(wrapper.find('img').attributes('src')).toBe('/api/profile/avatar?v=abc')
    expect(document.body.textContent).toContain('تصویر پروفایل ذخیره شد.')
    expect(URL.revokeObjectURL).toHaveBeenCalledWith('blob:chosen')
  })

  it('test_fr014_png stays png', async () => {
    const server = fakeServer({
      'GET /api/profile': () => json(200, profile()),
      'POST /api/profile/avatar': () => json(200, profile({ avatar_url: '/api/profile/avatar?v=p' })),
    })
    wrapper = await mountPage()
    // The name and Content-Type say JPEG; the bytes say PNG.
    await choose(wrapper, file(PNG, 'photo.jpg', 'image/jpeg'))
    await click(button('ذخیره تصویر', dialog()!))
    const upload = (server.calls[1]!.body as FormData).get('file') as File
    expect(upload.type).toBe('image/png')
  })

  it.each([
    ['gif', file(GIF, 'a.gif', 'image/gif'), 'این نوع فایل پشتیبانی نمی‌شود.'],
    ['webp', file(WEBP, 'a.webp', 'image/webp'), 'این نوع فایل پشتیبانی نمی‌شود.'],
    ['svg', file([...new TextEncoder().encode('<svg xmlns')], 'a.svg', 'image/svg+xml'), 'این نوع فایل پشتیبانی نمی‌شود.'],
    ['fake jpeg name', file([0x25, 0x50, 0x44, 0x46], 'a.jpg', 'image/jpeg'), 'این نوع فایل پشتیبانی نمی‌شود.'],
    ['over 5 MB', file(JPEG, 'big.jpg', 'image/jpeg', 5 * 1024 * 1024 + 1), 'حجم فایل بیش از ۵ مگابایت است.'],
  ])('test_br010_%s is refused before upload', async (_name, chosen, message) => {
    const server = fakeServer({ 'GET /api/profile': () => json(200, profile()) })
    wrapper = await mountPage()
    await choose(wrapper, chosen)
    expect(dialog()).toBeNull()
    expect(wrapper.text()).toContain(message)
    expect(server.calls).toHaveLength(1)
  })

  it('test_br010_dimensions over 4096 are refused before upload', async () => {
    imageSize = { width: 5000, height: 5000 }
    fakeServer({ 'GET /api/profile': () => json(200, profile()) })
    wrapper = await mountPage()
    await choose(wrapper, file(PNG, 'big.png', 'image/png'))
    expect(dialog()).toBeNull()
    expect(wrapper.text()).toContain('ابعاد تصویر حداکثر ۴۰۹۶ در ۴۰۹۶ پیکسل است.')
  })

  it('test_nfr005_a file the browser cannot open is refused', async () => {
    imageSize = null
    fakeServer({ 'GET /api/profile': () => json(200, profile()) })
    wrapper = await mountPage()
    await choose(wrapper, file(JPEG))
    expect(dialog()).toBeNull()
    expect(wrapper.text()).toContain('فایل تصویر معتبر نیست.')
  })

  it('test_fr014_server refusal is shown in the crop dialog', async () => {
    fakeServer({
      'GET /api/profile': () => json(200, profile()),
      'POST /api/profile/avatar': () => fail(422, 'INVALID_IMAGE'),
    })
    wrapper = await mountPage()
    await choose(wrapper, file(JPEG))
    await click(button('ذخیره تصویر', dialog()!))
    expect(dialog()!.textContent).toContain('فایل تصویر معتبر نیست.')
  })

  it('test_fr014_remove the picture', async () => {
    const server = fakeServer({
      'GET /api/profile': () => json(200, profile({ avatar_url: '/api/profile/avatar?v=abc' })),
      'DELETE /api/profile/avatar': () => new Response(null, { status: 204 }),
    })
    wrapper = await mountPage()
    expect(wrapper.find('img').exists()).toBe(true)
    await click(button('حذف تصویر'))
    expect(server.calls[1]!.route).toBe('DELETE /api/profile/avatar')
    expect(wrapper.find('img').exists()).toBe(false)
    expect(wrapper.text()).not.toContain('حذف تصویر')
    expect(document.body.textContent).toContain('تصویر پروفایل حذف شد.')
  })
})

describe('checkAvatarFile', () => {
  it('test_nfr005_reads the type from the first bytes', async () => {
    expect(await checkAvatarFile(file(JPEG, 'x.png', 'image/png'))).toEqual({ ok: true, type: 'image/jpeg' })
    expect(await checkAvatarFile(file(PNG, 'x.jpg', 'image/jpeg'))).toEqual({ ok: true, type: 'image/png' })
    expect(await checkAvatarFile(file([]))).toEqual({ ok: false, code: 'INVALID_IMAGE' })
  })
})

describe('password change', () => {
  function card(): HTMLElement {
    return document.querySelector('[aria-labelledby="password-heading"]')!
  }

  it('test_fr007_change password from the profile card', async () => {
    const server = fakeServer({
      'GET /api/profile': () => json(200, profile()),
      'POST /api/auth/password': () => new Response(null, { status: 204 }),
    })
    wrapper = await mountPage()
    const [current, next] = card().querySelectorAll<HTMLInputElement>('input[type="password"]')
    await type(current!, 'oldpass12')
    await type(next!, 'newpass34')
    card().querySelector('form')!.dispatchEvent(new Event('submit'))
    await flushPromises()
    expect(server.calls[1]!.body).toEqual({ current_password: 'oldpass12', new_password: 'newpass34' })
    expect(current!.value).toBe('')
    expect(next!.value).toBe('')
    expect(document.body.textContent).toContain('رمز عبور تغییر کرد. از سایر دستگاه‌ها خارج شدید.')
  })

  it('test_fr007_wrong current password and weak new password', async () => {
    const server = fakeServer({
      'GET /api/profile': () => json(200, profile()),
      'POST /api/auth/password': () => json(422, { code: 'WRONG_PASSWORD', detail: { field: 'current_password' } }),
    })
    wrapper = await mountPage()
    const [current, next] = card().querySelectorAll<HTMLInputElement>('input[type="password"]')
    await type(current!, 'oldpass12')
    await type(next!, 'short')
    card().querySelector('form')!.dispatchEvent(new Event('submit'))
    await flushPromises()
    expect(server.calls).toHaveLength(1)
    expect(card().textContent).toContain('رمز عبور باید ۸ تا ۶۴ کاراکتر باشد')

    await type(next!, 'newpass34')
    card().querySelector('form')!.dispatchEvent(new Event('submit'))
    await flushPromises()
    expect(card().textContent).toContain('رمز عبور فعلی اشتباه است.')
    expect(current!.value).toBe('')
  })

  it('test_fr007_mobile dialog', async () => {
    const server = fakeServer({
      'GET /api/profile': () => json(200, profile()),
      'POST /api/auth/password': () => new Response(null, { status: 204 }),
    })
    wrapper = await mountPage()
    // The mobile button (the desktop card has a submit button with the same text).
    const open = document.querySelector<HTMLButtonElement>('main > button')!
    expect(open.textContent?.trim()).toBe('تغییر رمز عبور')
    await click(open)
    expect(dialog()!.textContent).toContain('تغییر رمز عبور')
    const [current, next] = dialog()!.querySelectorAll<HTMLInputElement>('input[type="password"]')
    await type(current!, 'oldpass12')
    await type(next!, 'newpass34')
    dialog()!.querySelector('form')!.dispatchEvent(new Event('submit'))
    await flushPromises()
    expect(server.calls[1]!.route).toBe('POST /api/auth/password')
    expect(dialog()).toBeNull()
  })
})
