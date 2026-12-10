// Archive page (P7-T06): FR-030, NFR-008, UC-006.
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { setFetch } from '../../../lib/api'
import type { Note } from '../../../lib/notes'
import { fakeServer, json } from '../../auth/__tests__/fakeServer'
import ArchivePage from '../ArchivePage.vue'

function note(id: string, overrides: Partial<Note> = {}): Note {
  return {
    id,
    note_type: 'TEXT',
    title: id,
    content_html: '<p>متن</p>',
    color_code: 'DEFAULT',
    is_pinned: false,
    status: 'ARCHIVED',
    version: 3,
    created_at: '2026-12-10T00:00:00Z',
    updated_at: '2026-12-10T00:00:00Z',
    items: [],
    labels: [],
    ...overrides,
  }
}

let router: Router
const mounted: VueWrapper[] = []

async function mountPage(): Promise<VueWrapper> {
  router = createRouter({ history: createMemoryHistory(), routes: [{ path: '/archive', name: 'archive', component: ArchivePage }] })
  await router.push('/archive')
  const wrapper = mount(ArchivePage, { attachTo: document.body, global: { plugins: [router] } })
  mounted.push(wrapper)
  await flushPromises()
  return wrapper
}

beforeEach(() => setActivePinia(createPinia()))
afterEach(() => {
  for (const w of mounted.splice(0)) if (w.vm) w.unmount()
  setFetch((...args) => fetch(...args))
  document.body.innerHTML = ''
})

describe('archive page (FR-030)', () => {
  it('test_nfr008_archive_empty_state', async () => {
    fakeServer({ 'GET /api/notes/archived': () => json(200, { notes: [] }) })
    const wrapper = await mountPage()
    expect(wrapper.text()).toContain('یادداشت‌های آرشیوشده اینجا نمایش داده می‌شوند')
  })

  it('test_fr030_unarchive_leaves_archive_with_toast', async () => {
    let archived = [note('الف'), note('ب')]
    const server = fakeServer({
      'GET /api/notes/archived': () => json(200, { notes: archived }),
      'POST /api/notes/الف/unarchive': () => {
        archived = archived.slice(1)
        return json(200, note('الف', { status: 'ACTIVE', version: 4 }))
      },
    })
    const wrapper = await mountPage()
    expect(wrapper.findAll('article h3').map((h) => h.text())).toEqual(['الف', 'ب'])
    await wrapper.find('button[aria-label="خروج از آرشیو"]').trigger('click')
    await flushPromises()
    const i = server.calls.findIndex((c) => c.route === 'POST /api/notes/الف/unarchive')
    expect(server.headers[i]?.['If-Match']).toBe('"3"')
    expect(wrapper.findAll('article h3').map((h) => h.text())).toEqual(['ب'])
    expect(document.body.textContent).toContain('یادداشت از آرشیو خارج شد')
  })

  it('test_fr030_pin_takes_note_out_of_archive', async () => {
    let archived = [note('الف')]
    fakeServer({
      'GET /api/notes/archived': () => json(200, { notes: archived }),
      'POST /api/notes/الف/pin': () => {
        archived = []
        return json(200, note('الف', { status: 'ACTIVE', is_pinned: true, version: 4 }))
      },
    })
    const wrapper = await mountPage()
    await wrapper.find('button[aria-label="پین کردن"]').trigger('click')
    await flushPromises()
    expect(wrapper.findAll('article')).toHaveLength(0)
  })

  it('test_fr031_trash_from_archive', async () => {
    let archived = [note('الف')]
    fakeServer({
      'GET /api/notes/archived': () => json(200, { notes: archived }),
      'POST /api/notes/الف/trash': () => {
        archived = []
        return json(200, note('الف', { status: 'TRASHED', version: 4 }))
      },
    })
    const wrapper = await mountPage()
    await wrapper.find('button[aria-label="گزینه‌های بیشتر"]').trigger('click')
    const item = wrapper.findAll('[role="menuitem"]').find((b) => b.text() === 'انتقال به سطل زباله')!
    await item.trigger('click')
    await flushPromises()
    expect(wrapper.findAll('article')).toHaveLength(0)
    expect(document.body.textContent).toContain('یادداشت به سطل زباله منتقل شد')
  })
})
