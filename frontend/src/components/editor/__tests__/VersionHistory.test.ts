// Version history (P5-T08): FR-022, UC-006 step 4.
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { setFetch } from '../../../lib/api'
import { formatDateTime } from '../../../lib/date'
import type { Note } from '../../../lib/notes'
import { fakeServer, json } from '../../../pages/auth/__tests__/fakeServer'
import VersionHistory from '../VersionHistory.vue'

const NOTE: Note = {
  id: 'n1',
  note_type: 'TEXT',
  title: 'عنوان',
  content_html: '<p>متن</p>',
  color_code: 'DEFAULT',
  is_pinned: false,
  status: 'ACTIVE',
  version: 5,
  created_at: '2026-12-01T00:00:00Z',
  updated_at: '2026-12-09T10:24:00Z',
  items: [],
}

const VERSIONS = [
  { id: 'v2', note_type: 'TEXT', title: 'عنوان', created_at: '2026-12-09T10:05:00Z' },
  { id: 'v1', note_type: 'TEXT', title: 'عنوان', created_at: '2026-12-08T18:40:00Z' },
]

const mounted: VueWrapper[] = []
async function mountHistory(): Promise<VueWrapper> {
  const wrapper = mount(VersionHistory, { props: { note: NOTE }, attachTo: document.body })
  mounted.push(wrapper)
  await flushPromises()
  return wrapper
}

afterEach(() => {
  for (const w of mounted.splice(0)) w.unmount()
  setFetch((...args) => fetch(...args))
  vi.restoreAllMocks()
})

describe('version history', () => {
  it('test_fr022_lists_current_then_versions_newest_first', async () => {
    fakeServer({ 'GET /api/notes/n1/versions': () => json(200, VERSIONS) })
    const wrapper = await mountHistory()
    const rows = wrapper.findAll('li')
    const dates = rows.map((r) => r.find('span.flex-1').text().replace(/\s+/g, ' '))
    expect(dates).toEqual([
      `${formatDateTime(NOTE.updated_at)} نسخه فعلی`,
      formatDateTime(VERSIONS[0]!.created_at),
      formatDateTime(VERSIONS[1]!.created_at),
    ])
    expect(rows.slice(1).map((r) => r.find('button').text())).toEqual(['دانلود .txt', 'دانلود .txt'])
    // The current version has nothing to download, and nothing can be restored.
    expect(rows[0]!.find('button').exists()).toBe(false)
    expect(wrapper.text()).not.toContain('بازیابی')
    expect(wrapper.text()).toContain('حداکثر ۳۰ نسخه')
  })

  it('test_fr022_download_saves_txt_without_changing_the_note', async () => {
    const server = fakeServer({
      'GET /api/notes/n1/versions': () => json(200, VERSIONS),
      'GET /api/notes/n1/versions/v2': () =>
        new Response('عنوان\r\n\r\nمتن قدیمی', {
          status: 200,
          headers: {
            'Content-Type': 'text/plain; charset=utf-8',
            'Content-Disposition': 'attachment; filename="note-version-20261209-100500.txt"',
          },
        }),
    })
    let saved: Blob | null = null
    let name = ''
    URL.createObjectURL = vi.fn((b: Blob) => {
      saved = b
      return 'blob:v2'
    })
    URL.revokeObjectURL = vi.fn()
    vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(function (this: HTMLAnchorElement) {
      name = this.download
    })
    const wrapper = await mountHistory()
    await wrapper.findAll('li')[1]!.find('button').trigger('click')
    await flushPromises()
    expect(name).toBe('note-version-20261209-100500.txt')
    expect(await (saved as unknown as Blob).text()).toBe('عنوان\r\n\r\nمتن قدیمی')
    expect(server.calls.map((c) => c.route)).toEqual(['GET /api/notes/n1/versions', 'GET /api/notes/n1/versions/v2'])
  })

  it('test_fr022_failed_download_shows_error', async () => {
    fakeServer({
      'GET /api/notes/n1/versions': () => json(200, VERSIONS),
      'GET /api/notes/n1/versions/v2': () => json(404, { code: 'VERSION_NOT_FOUND', detail: null }),
    })
    const wrapper = await mountHistory()
    await wrapper.findAll('li')[1]!.find('button').trigger('click')
    await flushPromises()
    expect(wrapper.find('[role="alert"]').text()).toBe('دانلود انجام نشد. این نسخه پیدا نشد.')
  })

  it('test_fr022_empty_history', async () => {
    fakeServer({ 'GET /api/notes/n1/versions': () => json(200, []) })
    const wrapper = await mountHistory()
    expect(wrapper.findAll('li')).toHaveLength(1)
    expect(wrapper.text()).toContain('هنوز نسخه قبلی‌ای ذخیره نشده است.')
  })

  it('test_fr022_load_error_and_retry', async () => {
    let up = false
    fakeServer({
      'GET /api/notes/n1/versions': () =>
        up ? json(200, VERSIONS) : json(503, { code: 'SERVICE_UNAVAILABLE', detail: null }),
    })
    const wrapper = await mountHistory()
    expect(wrapper.find('[role="alert"]').exists()).toBe(true)
    up = true
    await wrapper.findAll('button').find((b) => b.text().includes('تلاش دوباره'))!.trigger('click')
    await flushPromises()
    expect(wrapper.findAll('li')).toHaveLength(3)
  })

  it('test_fr022_loading_state', async () => {
    fakeServer({ 'GET /api/notes/n1/versions': () => new Promise<Response>(() => {}) as never })
    const wrapper = await mountHistory()
    expect(wrapper.find('[aria-busy="true"]').exists()).toBe(true)
  })

  it('test_fr022_escape_and_close_button_close_the_dialog', async () => {
    fakeServer({ 'GET /api/notes/n1/versions': () => json(200, []) })
    const wrapper = await mountHistory()
    const outer = { escaped: false }
    document.body.addEventListener('keydown', () => (outer.escaped = true))
    await wrapper.find('[role="dialog"]').trigger('keydown', { key: 'Escape' })
    expect(wrapper.emitted('close')).toHaveLength(1)
    // Escape does not reach the editor behind (which would close it too).
    expect(outer.escaped).toBe(false)
    await wrapper.findAll('button').find((b) => b.text() === 'بستن')!.trigger('click')
    expect(wrapper.emitted('close')).toHaveLength(2)
  })
})
