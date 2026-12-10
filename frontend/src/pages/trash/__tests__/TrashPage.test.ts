// Trash page (P7-T06): FR-031, FR-032, NFR-008, UC-006.
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { setFetch } from '../../../lib/api'
import type { Note } from '../../../lib/notes'
import { fail, fakeServer, json } from '../../auth/__tests__/fakeServer'
import TrashPage from '../TrashPage.vue'

const hoursAgo = (h: number) => new Date(Date.now() - h * 3600_000).toISOString()
function note(id: string, overrides: Partial<Note> = {}): Note {
  return {
    id,
    note_type: 'TEXT',
    title: id,
    content_html: '<p>متن</p>',
    color_code: 'DEFAULT',
    is_pinned: false,
    status: 'TRASHED',
    version: 5,
    created_at: '2026-12-10T00:00:00Z',
    updated_at: '2026-12-10T00:00:00Z',
    items: [],
    labels: [],
    trashed_at: hoursAgo(30),
    ...overrides,
  }
}

const mounted: VueWrapper[] = []
async function mountPage(): Promise<VueWrapper> {
  const wrapper = mount(TrashPage, { attachTo: document.body })
  mounted.push(wrapper)
  await flushPromises()
  return wrapper
}
const button = (text: string) =>
  [...document.querySelectorAll('button')].find((b) => b.textContent?.trim() === text) as HTMLButtonElement

beforeEach(() => setActivePinia(createPinia()))
afterEach(() => {
  for (const w of mounted.splice(0)) if (w.vm) w.unmount()
  setFetch((...args) => fetch(...args))
  document.body.innerHTML = ''
})

describe('trash page (FR-031)', () => {
  it('test_fr032_trash_cards_show_days_left', async () => {
    fakeServer({ 'GET /api/trash': () => json(200, { notes: [note('الف'), note('ب', { trashed_at: hoursAgo(150) })] }) })
    const wrapper = await mountPage()
    const cards = wrapper.findAll('article')
    expect(cards[0]!.text()).toContain('۶ روز مانده')
    expect(cards[1]!.text()).toContain('امروز حذف می‌شود')
  })

  it('test_nfr008_trash_page_has_a_visible_heading', async () => {
    // UI-T01: on phones no sidebar names the page, so it has a heading like Archive.
    fakeServer({ 'GET /api/trash': () => json(200, { notes: [] }) })
    const wrapper = await mountPage()
    const heading = wrapper.get('h1')
    expect(heading.text()).toBe('سطل زباله')
    expect(heading.classes()).not.toContain('sr-only')
  })

  it('test_nfr008_trash_empty_state', async () => {
    fakeServer({ 'GET /api/trash': () => json(200, { notes: [] }) })
    const wrapper = await mountPage()
    expect(wrapper.text()).toContain('سطل زباله خالی است')
    expect(button('خالی کردن سطل زباله')).toBeUndefined()
  })

  it('test_fr031_restore_from_card', async () => {
    const server = fakeServer({
      'GET /api/trash': () => json(200, { notes: [note('الف')] }),
      'POST /api/notes/الف/restore': () => json(200, note('الف', { status: 'ARCHIVED', version: 6, trashed_at: null })),
    })
    const wrapper = await mountPage()
    await wrapper.find('button[aria-label="بازیابی"]').trigger('click')
    await flushPromises()
    const i = server.calls.findIndex((c) => c.route === 'POST /api/notes/الف/restore')
    expect(server.headers[i]?.['If-Match']).toBe('"5"')
    expect(wrapper.findAll('article')).toHaveLength(0)
    expect(document.body.textContent).toContain('یادداشت بازیابی شد')
  })

  it('test_fr031_expired_note_cannot_be_restored', async () => {
    fakeServer({
      'GET /api/trash': () => json(200, { notes: [note('الف')] }),
      'POST /api/notes/الف/restore': () => fail(410, 'NOTE_EXPIRED'),
    })
    const wrapper = await mountPage()
    await wrapper.find('button[aria-label="بازیابی"]').trigger('click')
    await flushPromises()
    expect(document.querySelector('[role="alert"]')).not.toBeNull()
  })

  it('test_fr031_preview_is_read_only_and_restores', async () => {
    fakeServer({
      'GET /api/trash': () => json(200, { notes: [note('الف', { content_html: '<p>بدنه</p>' })] }),
      'POST /api/notes/الف/restore': () => json(200, note('الف', { status: 'ACTIVE' })),
    })
    const wrapper = await mountPage()
    await wrapper.find('article').trigger('click')
    const dialog = document.querySelector('[aria-label="پیش‌نمایش یادداشت سطل زباله"]')!
    expect(dialog.textContent).toContain('این یادداشت در سطل زباله است و قابل ویرایش نیست.')
    expect(dialog.querySelector('textarea, input, [contenteditable="true"]')).toBeNull()
    button('بازیابی').click()
    await flushPromises()
    expect(document.querySelector('[aria-label="پیش‌نمایش یادداشت سطل زباله"]')).toBeNull()
    expect(wrapper.findAll('article')).toHaveLength(0)
  })

  it('test_fr031_delete_forever_asks_first', async () => {
    const server = fakeServer({
      'GET /api/trash': () => json(200, { notes: [note('الف'), note('ب')] }),
      'DELETE /api/notes/الف': () => new Response(null, { status: 204 }),
    })
    const wrapper = await mountPage()
    await wrapper.find('button[aria-label="حذف برای همیشه"]').trigger('click')
    expect(document.body.textContent).toContain('یادداشت برای همیشه حذف شود؟')
    button('انصراف').click()
    await flushPromises()
    expect(server.calls.some((c) => c.route === 'DELETE /api/notes/الف')).toBe(false)
    await wrapper.find('button[aria-label="حذف برای همیشه"]').trigger('click')
    const confirmButton = [...document.querySelectorAll('[role="dialog"] button')].find(
      (b) => b.textContent?.trim() === 'حذف برای همیشه',
    ) as HTMLButtonElement
    confirmButton.click()
    await flushPromises()
    expect(server.calls.some((c) => c.route === 'DELETE /api/notes/الف')).toBe(true)
    expect(wrapper.findAll('article h3').map((h) => h.text())).toEqual(['ب'])
  })

  it('test_fr031_empty_trash_asks_first', async () => {
    const server = fakeServer({
      'GET /api/trash': () => json(200, { notes: [note('الف'), note('ب')] }),
      'DELETE /api/trash': () => json(200, { deleted: 2 }),
    })
    const wrapper = await mountPage()
    button('خالی کردن سطل زباله').click()
    await flushPromises()
    expect(document.body.textContent).toContain('سطل زباله خالی شود؟')
    const confirmButton = [...document.querySelectorAll('[role="dialog"] button')].find(
      (b) => b.textContent?.trim() === 'خالی کردن سطل زباله',
    ) as HTMLButtonElement
    confirmButton.click()
    await flushPromises()
    expect(server.calls.some((c) => c.route === 'DELETE /api/trash')).toBe(true)
    expect(wrapper.text()).toContain('سطل زباله خالی است')
  })
})
