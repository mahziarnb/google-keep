// Label view (P6-T10): FR-028, NFR-008.
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { defineComponent, h } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { setFetch } from '../../../lib/api'
import type { Note } from '../../../lib/notes'
import { fakeServer, json } from '../../auth/__tests__/fakeServer'
import LabelPage from '../LabelPage.vue'

const Blank = defineComponent({ render: () => h('div') })
const labels = [{ id: 'l1', name: 'کار', created_at: '', updated_at: '' }]
function note(id: string, overrides: Partial<Note> = {}): Note {
  return {
    id,
    note_type: 'TEXT',
    title: id,
    content_html: '<p>متن</p>',
    color_code: 'DEFAULT',
    is_pinned: false,
    status: 'ACTIVE',
    version: 1,
    created_at: '2026-12-10T00:00:00Z',
    updated_at: '2026-12-10T00:00:00Z',
    items: [],
    labels: [{ id: 'l1', name: 'کار' }],
    ...overrides,
  }
}

let router: Router
const mounted: VueWrapper[] = []

async function mountAt(path: string): Promise<VueWrapper> {
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', name: 'notes', component: Blank },
      { path: '/labels/:labelId', name: 'label', component: LabelPage },
    ],
  })
  await router.push(path)
  const wrapper = mount(LabelPage, { attachTo: document.body, global: { plugins: [router] } })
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

describe('label view (FR-028)', () => {
  it('test_fr028_label_view_shows_active_and_archived', async () => {
    fakeServer({
      'GET /api/labels': () => json(200, labels),
      'GET /api/labels/l1/notes': () =>
        json(200, {
          pinned: [note('پین', { is_pinned: true })],
          others: [note('فعال')],
          archived: [note('آرشیوی', { status: 'ARCHIVED' })],
        }),
    })
    const wrapper = await mountAt('/labels/l1')
    expect(wrapper.find('h1').text()).toBe('کار')
    expect(wrapper.findAll('article h3').map((h) => h.text())).toEqual(['پین', 'فعال', 'آرشیوی'])
    const archived = wrapper.findAll('article')[2]!
    expect(archived.text()).toContain('آرشیو')
    // An archived note has no pin button here.
    expect(archived.find('button[aria-label="پین کردن"]').exists()).toBe(false)
  })

  it('test_nfr008_label_view_empty_state', async () => {
    fakeServer({
      'GET /api/labels': () => json(200, labels),
      'GET /api/labels/l1/notes': () => json(200, { pinned: [], others: [], archived: [] }),
    })
    const wrapper = await mountAt('/labels/l1')
    expect(wrapper.text()).toContain('یادداشتی با این برچسب وجود ندارد')
  })

  it('test_fr028_unlinking_label_removes_note_from_view', async () => {
    let linked = true
    fakeServer({
      'GET /api/labels': () => json(200, labels),
      'GET /api/labels/l1/notes': () => json(200, { pinned: [], others: linked ? [note('الف')] : [], archived: [] }),
      'DELETE /api/notes/الف/labels/l1': () => {
        linked = false
        return json(200, note('الف', { labels: [] }))
      },
    })
    const wrapper = await mountAt('/labels/l1')
    await wrapper.find('button[aria-label="برچسب‌ها"]').trigger('click')
    await flushPromises()
    const box = document.querySelector('[role="dialog"] input[type="checkbox"]') as HTMLInputElement
    box.checked = false
    box.dispatchEvent(new Event('change'))
    await flushPromises()
    expect(wrapper.findAll('article')).toHaveLength(0)
    expect(document.querySelector('[role="dialog"]')).toBeNull()
  })

  it('test_fr027_deleted_label_leaves_view', async () => {
    fakeServer({
      'GET /api/labels': () => json(200, []),
      'GET /api/labels/l1/notes': () => json(404, { code: 'LABEL_NOT_FOUND', detail: null }),
    })
    await mountAt('/labels/l1')
    expect(router.currentRoute.value.name).toBe('notes')
  })
})
