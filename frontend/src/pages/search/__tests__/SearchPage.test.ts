// Search page (P7-T05): FR-029, NFR-008, UC-005.
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { defineComponent, h } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { setFetch } from '../../../lib/api'
import type { Note } from '../../../lib/notes'
import { fail, fakeServer, json } from '../../auth/__tests__/fakeServer'
import SearchPage from '../SearchPage.vue'

const Blank = defineComponent({ render: () => h('div') })
const labels = [
  { id: 'l1', name: 'کار', created_at: '', updated_at: '' },
  { id: 'l2', name: 'مطالعه', created_at: '', updated_at: '' },
]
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
    labels: [],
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
      { path: '/search', name: 'search', component: SearchPage },
    ],
  })
  await router.push(path)
  const wrapper = mount(SearchPage, { attachTo: document.body, global: { plugins: [router] } })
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

describe('search page (FR-029)', () => {
  it('test_fr029_search_page_shows_highlighted_results', async () => {
    const server = fakeServer({
      'GET /api/labels': () => json(200, labels),
      'GET /api/search?q=%D9%BE%D8%B1%D9%88%DA%98%D9%87': () =>
        json(200, {
          notes: [
            note('n1', { title: 'ایده‌های پروژه' }),
            note('n2', {
              title: 'خرید',
              note_type: 'CHECKLIST',
              content_html: null,
              items: [{ id: 'i1', text: 'کتاب پروژه', is_checked: false, sort_order: 0 }],
              status: 'ARCHIVED',
            }),
          ],
        }),
    })
    const wrapper = await mountAt('/search?q=پروژه')
    expect(server.calls.map((c) => c.route)).toContain('GET /api/search?q=%D9%BE%D8%B1%D9%88%DA%98%D9%87')
    const cards = wrapper.findAll('article')
    expect(cards).toHaveLength(2)
    expect(cards[0]!.find('h3 mark').text()).toBe('پروژه')
    expect(cards[1]!.find('li mark').text()).toBe('پروژه')
    expect(cards[1]!.text()).toContain('آرشیو')
    expect(wrapper.text()).toContain('۲ نتیجه برای «پروژه»')
  })

  it('test_fr029_filter_chips_combine_and_go_into_the_address', async () => {
    const server = fakeServer({
      'GET /api/labels': () => json(200, labels),
      'GET /api/search?q=a': () => json(200, { notes: [note('n1')] }),
      'GET /api/search?q=a&type=LINK': () => json(200, { notes: [note('n1')] }),
      'GET /api/search?q=a&type=LINK&label_id=l1&label_id=l2': () => json(200, { notes: [note('n1')] }),
      'GET /api/search?q=a&type=LINK&label_id=l1&label_id=l2&color=STORM': () => json(200, { notes: [] }),
    })
    const wrapper = await mountAt('/search?q=a')
    const chip = (name: string) => wrapper.findAll('button').find((b) => b.text() === name || b.attributes('aria-label') === name)!
    await chip('لینک').trigger('click')
    await flushPromises()
    await chip('کار').trigger('click')
    await flushPromises()
    await chip('مطالعه').trigger('click')
    await flushPromises()
    await chip('طوفانی').trigger('click')
    await flushPromises()
    expect(server.calls.at(-1)!.route).toBe('GET /api/search?q=a&type=LINK&label_id=l1&label_id=l2&color=STORM')
    expect(router.currentRoute.value.query).toEqual({ q: 'a', type: ['LINK'], label: ['l1', 'l2'], color: ['STORM'] })
    expect(chip('لینک').attributes('aria-pressed')).toBe('true')
    expect(wrapper.text()).toContain('نتیجه‌ای پیدا نشد')
  })

  it('test_fr029_clear_all_removes_filters_and_keeps_text', async () => {
    fakeServer({
      'GET /api/labels': () => json(200, labels),
      'GET /api/search?q=a&type=IMAGE&color=MINT': () => json(200, { notes: [note('n1')] }),
      'GET /api/search?q=a': () => json(200, { notes: [note('n1'), note('n2')] }),
    })
    const wrapper = await mountAt('/search?q=a&type=IMAGE&color=MINT')
    const clear = wrapper.findAll('button').find((b) => b.text() === 'پاک کردن همه')!
    await clear.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({ q: 'a' })
    expect(wrapper.findAll('article')).toHaveLength(2)
  })

  it('test_fr029_filter_without_text_searches', async () => {
    const server = fakeServer({
      'GET /api/labels': () => json(200, labels),
      'GET /api/search?type=CHECKLIST': () => json(200, { notes: [note('n1')] }),
    })
    const wrapper = await mountAt('/search?type=CHECKLIST')
    expect(server.calls.at(-1)!.route).toBe('GET /api/search?type=CHECKLIST')
    expect(wrapper.findAll('article')).toHaveLength(1)
    expect(wrapper.find('mark').exists()).toBe(false)
  })

  it('test_nfr008_search_idle_without_text_or_filter', async () => {
    const server = fakeServer({ 'GET /api/labels': () => json(200, labels) })
    const wrapper = await mountAt('/search')
    expect(server.calls.map((c) => c.route)).toEqual(['GET /api/labels'])
    expect(wrapper.text()).toContain('عبارتی را در کادر جست‌وجو بنویسید')
  })

  it('test_nfr008_search_empty_and_error_states', async () => {
    let broken = true
    fakeServer({
      'GET /api/labels': () => json(200, labels),
      'GET /api/search?q=zz': () => (broken ? fail(500, 'INTERNAL_ERROR') : json(200, { notes: [] })),
    })
    const wrapper = await mountAt('/search?q=zz')
    expect(wrapper.find('[role="alert"]').exists()).toBe(true)
    broken = false
    await wrapper.find('[role="alert"] button').trigger('click')
    await flushPromises()
    expect(wrapper.text()).toContain('نتیجه‌ای پیدا نشد')
  })
})
