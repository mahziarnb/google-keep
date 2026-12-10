// Notes board (P5-T09, P5-T11, P5-T12): FR-015, FR-016, FR-017, FR-021,
// FR-030, NFR-006, NFR-008.
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { setFetch } from '../../../lib/api'
import { memoryDraftStorage, setDraftStorage, type NoteDraft } from '../../../lib/drafts'
import { useAuthStore } from '../../../stores/auth'
import { errorMessage } from '../../../lib/errors.fa'
import type { Board, Note } from '../../../lib/notes'
import { safeNoteHtml } from '../../../lib/richText'
import { useUiStore, VIEW_MODE_KEY } from '../../../stores/ui'
import { fail, fakeServer, json } from '../../auth/__tests__/fakeServer'
import BoardPage from '../BoardPage.vue'

let seq = 0
function note(overrides: Partial<Note> = {}): Note {
  seq += 1
  return {
    id: `n${seq}`,
    note_type: 'TEXT',
    title: `یادداشت ${seq}`,
    content_html: '<p>متن</p>',
    color_code: 'DEFAULT',
    is_pinned: false,
    status: 'ACTIVE',
    version: 1,
    created_at: '2026-12-09T00:00:00Z',
    updated_at: '2026-12-09T00:00:00Z',
    items: [],
    ...overrides,
  }
}

let router: Router
const mounted: VueWrapper[] = []

async function mountBoard(path = '/'): Promise<VueWrapper> {
  router = createRouter({ history: createMemoryHistory(), routes: [{ path: '/', name: 'notes', component: BoardPage }] })
  await router.push(path)
  const wrapper = mount(BoardPage, { attachTo: document.body, global: { plugins: [router] } })
  mounted.push(wrapper)
  await flushPromises()
  return wrapper
}

function titles(wrapper: VueWrapper, sectionHeading?: string): string[] {
  let root: Element = wrapper.element
  if (sectionHeading) {
    const h = [...wrapper.element.querySelectorAll('h2')].find((x) => x.textContent?.trim() === sectionHeading)
    if (!h?.parentElement) throw new Error(`no section ${sectionHeading}`)
    root = h.parentElement
  }
  return [...root.querySelectorAll('article h3')].map((x) => x.textContent?.trim() ?? '')
}

beforeEach(() => {
  setActivePinia(createPinia())
  localStorage.clear()
  seq = 0
})
afterEach(() => {
  for (const w of mounted.splice(0)) if (w.vm) w.unmount()
  setFetch((...args) => fetch(...args))
  document.body.innerHTML = ''
})

describe('board', () => {
  it('test_fr021_board_shows_pinned_and_others_in_order', async () => {
    const board: Board = {
      pinned: [note({ title: 'پین ۱', is_pinned: true })],
      others: [note({ title: 'سایر ۱' }), note({ title: 'سایر ۲' })],
    }
    fakeServer({ 'GET /api/notes': () => json(200, board) })
    const wrapper = await mountBoard()
    expect(titles(wrapper, 'پین‌شده')).toEqual(['پین ۱'])
    expect(titles(wrapper, 'سایر یادداشت‌ها')).toEqual(['سایر ۱', 'سایر ۲'])
  })

  it('test_fr021_no_headings_without_pinned_notes', async () => {
    fakeServer({ 'GET /api/notes': () => json(200, { pinned: [], others: [note()] }) })
    const wrapper = await mountBoard()
    expect(wrapper.findAll('h2').map((h) => h.text())).toEqual([])
    expect(titles(wrapper)).toEqual(['یادداشت 1'])
  })

  it('test_nfr008_loading_shows_skeletons', async () => {
    let release: (r: Response) => void = () => {}
    fakeServer({ 'GET /api/notes': () => new Promise<Response>((r) => (release = r)) as never })
    const wrapper = await mountBoard()
    expect(wrapper.find('[aria-busy="true"]').exists()).toBe(true)
    release(json(200, { pinned: [], others: [] }))
    await flushPromises()
    expect(wrapper.find('[aria-busy="true"]').exists()).toBe(false)
  })

  it('test_nfr008_empty_board', async () => {
    fakeServer({ 'GET /api/notes': () => json(200, { pinned: [], others: [] }) })
    const wrapper = await mountBoard()
    expect(wrapper.text()).toContain('یادداشت‌هایی که اضافه می‌کنید اینجا نمایش داده می‌شوند')
  })

  it('test_nfr008_load_error_offers_retry', async () => {
    let calls = 0
    fakeServer({
      'GET /api/notes': () => (++calls === 1 ? fail(503, 'SERVICE_UNAVAILABLE') : json(200, { pinned: [], others: [note()] })),
    })
    const wrapper = await mountBoard()
    expect(wrapper.find('[role="alert"]').text()).toContain('سرویس موقتاً در دسترس نیست')
    const retry = [...wrapper.element.querySelectorAll('button')].find((b) => b.textContent?.includes('تلاش دوباره'))
    retry!.click()
    await flushPromises()
    expect(titles(wrapper)).toEqual(['یادداشت 1'])
  })

  it('test_fr021_checklist_card_shows_open_items_and_done_count', async () => {
    const list = note({
      note_type: 'CHECKLIST',
      content_html: null,
      items: [
        { id: 'a', text: 'نان', is_checked: false, sort_order: 0 },
        { id: 'b', text: 'شیر', is_checked: false, sort_order: 1 },
        { id: 'c', text: 'پنیر', is_checked: true, sort_order: 2 },
        { id: 'd', text: 'تخم‌مرغ', is_checked: true, sort_order: 3 },
      ],
    })
    fakeServer({ 'GET /api/notes': () => json(200, { pinned: [], others: [list] }) })
    const wrapper = await mountBoard()
    expect(wrapper.findAll('li').map((li) => li.text())).toEqual(['نان', 'شیر'])
    expect(wrapper.text()).toContain('+ ۲ مورد انجام‌شده')
  })

  it('test_fr021_note_colour_class', async () => {
    fakeServer({ 'GET /api/notes': () => json(200, { pinned: [], others: [note({ color_code: 'MINT' })] }) })
    const wrapper = await mountBoard()
    expect(wrapper.find('article').classes()).toContain('bg-note-mint')
  })
})

describe('pin and unpin', () => {
  it('test_fr030_pin_moves_card_to_top_of_pinned', async () => {
    const a = note({ title: 'الف' })
    const b = note({ title: 'ب', is_pinned: true })
    const { calls, headers } = fakeServer({
      'GET /api/notes': () => json(200, { pinned: [b], others: [a] }),
      'POST /api/notes/n1/pin': () => json(200, { ...a, is_pinned: true, version: 2 }),
    })
    const wrapper = await mountBoard()
    await wrapper.find('button[aria-label="پین کردن"]').trigger('click')
    await flushPromises()
    expect(titles(wrapper, 'پین‌شده')).toEqual(['الف', 'ب'])
    const pinCall = calls.findIndex((c) => c.route === 'POST /api/notes/n1/pin')
    expect(headers[pinCall]?.['If-Match']).toBe('"1"')
  })

  it('test_fr030_unpin_moves_card_to_top_of_others', async () => {
    const a = note({ title: 'الف', is_pinned: true, version: 4 })
    const b = note({ title: 'ب' })
    fakeServer({
      'GET /api/notes': () => json(200, { pinned: [a], others: [b] }),
      'POST /api/notes/n1/unpin': () => json(200, { ...a, is_pinned: false, version: 5 }),
    })
    const wrapper = await mountBoard()
    await wrapper.find('button[aria-label="برداشتن پین"]').trigger('click')
    await flushPromises()
    expect(wrapper.findAll('h2')).toHaveLength(0)
    expect(titles(wrapper)).toEqual(['الف', 'ب'])
  })

  it('test_fr030_conflict_reloads_board_and_tells_user', async () => {
    const a = note({ title: 'الف' })
    let loads = 0
    fakeServer({
      'GET /api/notes': () => {
        loads += 1
        return json(200, loads === 1 ? { pinned: [], others: [a] } : { pinned: [], others: [{ ...a, title: 'تازه', version: 3 }] })
      },
      'POST /api/notes/n1/pin': () => json(409, { code: 'VERSION_CONFLICT', detail: { current_version: 3 } }),
    })
    const wrapper = await mountBoard()
    await wrapper.find('button[aria-label="پین کردن"]').trigger('click')
    await flushPromises()
    expect(loads).toBe(2)
    expect(titles(wrapper)).toEqual(['تازه'])
    expect(document.body.textContent).toContain('این یادداشت در دستگاه دیگری تغییر کرده است.')
  })

  it('test_fr030_mobile_menu_pins', async () => {
    const a = note({ title: 'الف' })
    fakeServer({
      'GET /api/notes': () => json(200, { pinned: [], others: [a] }),
      'POST /api/notes/n1/pin': () => json(200, { ...a, is_pinned: true, version: 2 }),
    })
    const wrapper = await mountBoard()
    await wrapper.find('button[aria-label="گزینه‌های یادداشت"]').trigger('click')
    await flushPromises()
    const sheet = document.querySelector('[role="dialog"]')!
    expect(sheet.textContent).toContain('الف')
    const pin = [...sheet.querySelectorAll('button')].find((b) => b.textContent?.includes('پین کردن'))!
    // Focus starts on the sheet's first control: the palette (P6-T10).
    expect(document.activeElement?.getAttribute('aria-label')).toBe('پیش‌فرض')
    pin.click()
    await flushPromises()
    expect(document.querySelector('[role="dialog"]')).toBeNull()
    expect(titles(wrapper, 'پین‌شده')).toEqual(['الف'])
  })

  it('test_fr030_mobile_menu_closes_on_escape', async () => {
    fakeServer({ 'GET /api/notes': () => json(200, { pinned: [], others: [note()] }) })
    const wrapper = await mountBoard()
    await wrapper.find('button[aria-label="گزینه‌های یادداشت"]').trigger('click')
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }))
    await flushPromises()
    expect(document.querySelector('[role="dialog"]')).toBeNull()
  })
})

describe('view mode', () => {
  it('test_fr021_view_mode_is_kept_in_local_storage', async () => {
    fakeServer({ 'GET /api/notes': () => json(200, { pinned: [], others: [note()] }) })
    const wrapper = await mountBoard()
    const ui = useUiStore()
    expect(wrapper.find('.grid').exists()).toBe(true)
    ui.viewMode = 'list'
    await flushPromises()
    expect(localStorage.getItem(VIEW_MODE_KEY)).toBe('list')
    expect(wrapper.find('.grid').exists()).toBe(false)
    // A new page load (new store) starts from the saved choice.
    setActivePinia(createPinia())
    expect(useUiStore().viewMode).toBe('list')
  })
})

describe('rich text rendering', () => {
  it('test_nfr006_card_html_keeps_only_allowed_tags', () => {
    expect(safeNoteHtml('<h1>ع</h1><p><b>a</b><i>b</i><u>c</u></p>')).toBe('<h1>ع</h1><p><b>a</b><i>b</i><u>c</u></p>')
    expect(safeNoteHtml('<p onclick="x()">a<script>alert(1)</script><img src=x onerror=alert(1)></p>')).toBe('<p>a</p>')
    expect(safeNoteHtml('<p><a href="javascript:x">link</a> &lt;b&gt;</p>')).toBe('<p>link &lt;b&gt;</p>')
    expect(safeNoteHtml(null)).toBe('')
  })
})

describe('drag and drop', () => {
  /** Stand in for SortableJS: the list reports a finished move. */
  async function drag(wrapper: VueWrapper, list: number, oldIndex: number, newIndex: number): Promise<void> {
    const lists = wrapper.findAllComponents({ name: 'draggable' })
    lists[list]!.vm.$emit('change', { moved: { element: null, oldIndex, newIndex } })
    await flushPromises()
  }

  function three(): Note[] {
    return [note({ title: 'الف' }), note({ title: 'ب' }), note({ title: 'ج' })]
  }

  it('test_fr021_drag_moves_card_after_its_new_neighbour', async () => {
    const notes = three()
    const { calls } = fakeServer({
      'GET /api/notes': () => json(200, { pinned: [], others: notes }),
      'POST /api/notes/n1/move': () => json(200, notes[0]),
    })
    const wrapper = await mountBoard()
    await drag(wrapper, 0, 0, 2)
    expect(titles(wrapper)).toEqual(['ب', 'ج', 'الف'])
    expect(calls.at(-1)).toEqual({ route: 'POST /api/notes/n1/move', body: { previous_id: 'n3' } })
  })

  it('test_fr021_drag_to_first_place_sends_no_previous', async () => {
    const notes = three()
    const { calls } = fakeServer({
      'GET /api/notes': () => json(200, { pinned: [], others: notes }),
      'POST /api/notes/n3/move': () => json(200, notes[2]),
    })
    const wrapper = await mountBoard()
    await drag(wrapper, 0, 2, 0)
    expect(titles(wrapper)).toEqual(['ج', 'الف', 'ب'])
    expect(calls.at(-1)?.body).toEqual({ previous_id: null })
  })

  it('test_fr021_failed_move_puts_cards_back', async () => {
    fakeServer({
      'GET /api/notes': () => json(200, { pinned: [], others: three() }),
      'POST /api/notes/n1/move': () => {
        throw new TypeError('offline')
      },
    })
    const wrapper = await mountBoard()
    await drag(wrapper, 0, 0, 2)
    expect(titles(wrapper)).toEqual(['الف', 'ب', 'ج'])
    expect(document.body.textContent).toContain(errorMessage('NETWORK_ERROR'))
  })

  it('test_fr021_refused_move_reloads_board', async () => {
    let loads = 0
    fakeServer({
      'GET /api/notes': () => {
        loads += 1
        return json(200, { pinned: [], others: loads === 1 ? three() : [note({ title: 'تازه' })] })
      },
      'POST /api/notes/n1/move': () => fail(422, 'MOVE_ACROSS_SECTIONS'),
    })
    const wrapper = await mountBoard()
    await drag(wrapper, 0, 0, 1)
    expect(loads).toBe(2)
    expect(titles(wrapper)).toEqual(['تازه'])
  })

  it('test_fr021_sections_do_not_share_cards_and_touch_needs_long_press', async () => {
    fakeServer({
      'GET /api/notes': () => json(200, { pinned: [note({ is_pinned: true })], others: [note()] }),
    })
    const wrapper = await mountBoard()
    const lists = wrapper.findAllComponents({ name: 'draggable' })
    expect(lists).toHaveLength(2)
    const props = lists.map((l) => ({ ...l.props(), ...l.vm.$attrs }) as Record<string, unknown>)
    expect(props[0]!.group).toBe('pinned')
    expect(props[1]!.group).toBe('others')
    for (const p of props) {
      expect(p.delay).toBe(300)
      expect(p.delayOnTouchOnly).toBe(true)
      // Same pointer handling for mouse and touch; RTL-safe placement;
      // buttons on the card never start a drag.
      expect(p.forceFallback).toBe(true)
      expect(p.rtlGrid).toBe(true)
      expect(p.filter).toBe('button')
    }
  })
})

describe('editor on the board (P5-T11)', () => {
  const dialog = () => document.querySelector('[aria-label="ویرایش یادداشت"]')
  const button = (text: string) =>
    [...document.querySelectorAll('button')].find((b) => b.textContent?.trim() === text) as HTMLButtonElement

  it('test_fr015_composer_creates_note_on_top', async () => {
    const existing = note({ title: 'قدیمی' })
    const server = fakeServer({
      'GET /api/notes': () => json(200, { pinned: [], others: [existing] }),
      'POST /api/notes': (b) => json(201, note({ id: 'fresh', ...(b as object) })),
      'POST /api/notes/fresh/versions/flush': () => json(200, { created: true }),
    })
    const wrapper = await mountBoard()
    button('یادداشت بنویسید…').click()
    await flushPromises()
    expect(dialog()).not.toBeNull()
    expect(router.currentRoute.value.query.note).toBe('new')
    const title = document.querySelector('textarea[aria-label="عنوان یادداشت"]') as HTMLTextAreaElement
    title.value = 'خرید'
    title.dispatchEvent(new Event('input'))
    button('بستن').click()
    await flushPromises()
    expect(server.calls.find((c) => c.route === 'POST /api/notes')?.body).toMatchObject({
      note_type: 'TEXT',
      title: 'خرید',
    })
    expect(dialog()).toBeNull()
    expect(titles(wrapper)).toEqual(['خرید', 'قدیمی'])
  })

  it('test_fr025_card_shows_one_image_edge_to_edge', async () => {
    const withImage = note({ images: [{ id: 'm1', mime_type: 'image/jpeg', size_bytes: 1 }] })
    fakeServer({ 'GET /api/notes': () => json(200, { pinned: [], others: [withImage] }) })
    await mountBoard()
    const imgs = [...document.querySelectorAll('article img')]
    expect(imgs.map((i) => i.getAttribute('src'))).toEqual([`/api/notes/${withImage.id}/images/m1`])
  })

  it('test_fr025_card_shows_all_images_in_tidy_rows', async () => {
    const image = (k: number) => ({ id: `m${k}`, mime_type: 'image/jpeg', size_bytes: 1 })
    const notes = [2, 3, 4, 5].map((count) => note({ title: `${count}`, images: Array.from({ length: count }, (_, k) => image(k + 1)) }))
    fakeServer({ 'GET /api/notes': () => json(200, { pinned: [], others: notes }) })
    await mountBoard()
    // Images per row: 2 → 2, 3 → 3, 4 → 2 + 2, 5 → 2 + 3; all in order.
    const layout = [...document.querySelectorAll('[data-testid="card-images"]')].map((grid) =>
      [...grid.children].map((row) => row.querySelectorAll('img').length),
    )
    expect(layout).toEqual([[2], [3], [2, 2], [2, 3]])
    const last = [...document.querySelectorAll('[data-testid="card-images"]')][3]!
    expect([...last.querySelectorAll('img')].map((i) => i.getAttribute('src')?.split('/').pop())).toEqual(['m1', 'm2', 'm3', 'm4', 'm5'])
  })

  it('test_fr025_note_with_image_button_creates_note', async () => {
    const server = fakeServer({
      'GET /api/notes': () => json(200, { pinned: [], others: [] }),
      'POST /api/notes': () =>
        json(201, note({ id: 'fresh', title: '', images: [{ id: 'm1', mime_type: 'image/png', size_bytes: 1 }] })),
    })
    await mountBoard()
    expect(document.querySelector('button[aria-label="یادداشت با تصویر"]')).not.toBeNull()
    const input = document.querySelector('[data-testid="board-image-input"]') as HTMLInputElement
    const file = new File(['x'], 'photo.png', { type: 'image/png' })
    Object.defineProperty(input, 'files', { value: [file], configurable: true })
    input.dispatchEvent(new Event('change'))
    await flushPromises()
    expect(dialog()).not.toBeNull()
    const post = server.calls.find((c) => c.route === 'POST /api/notes')
    expect((post?.body as FormData).get('file')).toMatchObject({ name: 'photo.png' })
  })

  it('test_fr023_new_checklist_button_creates_checklist', async () => {
    const server = fakeServer({
      'GET /api/notes': () => json(200, { pinned: [], others: [] }),
      'POST /api/notes': (b) =>
        json(201, note({ id: 'fresh', note_type: 'CHECKLIST', content_html: null, title: (b as { title: string }).title })),
      'POST /api/notes/fresh/versions/flush': () => json(200, { created: true }),
    })
    await mountBoard()
    ;(document.querySelector('button[aria-label="چک‌لیست جدید"]') as HTMLButtonElement).click()
    await flushPromises()
    expect(dialog()).not.toBeNull()
    const add = document.querySelector('input[aria-label="مورد جدید"]') as HTMLInputElement
    add.value = 'نان'
    add.dispatchEvent(new Event('input'))
    await flushPromises()
    button('بستن').click()
    await flushPromises()
    expect(server.calls.find((c) => c.route === 'POST /api/notes')?.body).toEqual({
      note_type: 'CHECKLIST',
      title: '',
      items: [{ text: 'نان', is_checked: false }],
    })
  })

  it('test_fr015_mobile_new_note_button_opens_editor', async () => {
    fakeServer({ 'GET /api/notes': () => json(200, { pinned: [], others: [] }) })
    await mountBoard()
    ;(document.querySelector('button[aria-label="یادداشت جدید"]') as HTMLButtonElement).click()
    await flushPromises()
    expect(dialog()).not.toBeNull()
  })

  it('test_fr016_card_click_opens_editor_and_saves_in_place', async () => {
    const a = note({ title: 'الف' })
    const b = note({ title: 'ب' })
    fakeServer({
      'GET /api/notes': () => json(200, { pinned: [], others: [a, b] }),
      [`PATCH /api/notes/${b.id}`]: (body) => json(200, { ...b, ...(body as object), version: 2 }),
      [`POST /api/notes/${b.id}/versions/flush`]: () => json(200, { created: true }),
    })
    const wrapper = await mountBoard()
    ;(document.querySelectorAll('main article, article')[1] as HTMLElement).click()
    await flushPromises()
    expect(router.currentRoute.value.query.note).toBe(b.id)
    const title = document.querySelector('textarea[aria-label="عنوان یادداشت"]') as HTMLTextAreaElement
    title.value = 'ب تازه'
    title.dispatchEvent(new Event('input'))
    button('بستن').click()
    await flushPromises()
    expect(titles(wrapper)).toEqual(['الف', 'ب تازه'])
  })

  it('test_fr015_emptied_note_leaves_board_with_message', async () => {
    const a = note({ title: 'الف', content_html: null })
    fakeServer({
      'GET /api/notes': () => json(200, { pinned: [], others: [a] }),
      [`PATCH /api/notes/${a.id}`]: () => json(200, { ...a, status: 'TRASHED', version: 2 }),
    })
    const wrapper = await mountBoard()
    ;(document.querySelector('article') as HTMLElement).click()
    await flushPromises()
    const title = document.querySelector('textarea[aria-label="عنوان یادداشت"]') as HTMLTextAreaElement
    title.value = ''
    title.dispatchEvent(new Event('input'))
    button('بستن').click()
    await flushPromises()
    expect(titles(wrapper)).toEqual([])
    expect(document.body.textContent).toContain('یادداشت خالی به سطل زباله منتقل شد.')
  })

  it('test_fr015_back_button_closes_editor', async () => {
    const a = note({ title: 'الف' })
    fakeServer({ 'GET /api/notes': () => json(200, { pinned: [], others: [a] }) })
    await mountBoard()
    ;(document.querySelector('article') as HTMLElement).click()
    await flushPromises()
    expect(dialog()).not.toBeNull()
    await router.push({ query: {} })
    await flushPromises()
    expect(dialog()).toBeNull()
  })

  it('test_fr015_address_reopens_editor_after_refresh', async () => {
    const a = note({ title: 'الف' })
    fakeServer({ 'GET /api/notes': () => json(200, { pinned: [], others: [a] }) })
    await mountBoard(`/?note=${a.id}`)
    expect((document.querySelector('textarea[aria-label="عنوان یادداشت"]') as HTMLTextAreaElement).value).toBe('الف')
  })

  it('test_fr015_unknown_note_in_address_is_ignored', async () => {
    fakeServer({ 'GET /api/notes': () => json(200, { pinned: [], others: [] }) })
    await mountBoard('/?note=missing')
    expect(dialog()).toBeNull()
    expect(router.currentRoute.value.query.note).toBeUndefined()
  })
})

describe('drafts on the board (P5-T12)', () => {
  function signIn(): void {
    const auth = useAuthStore()
    auth.status = 'authenticated'
    auth.user = { id: 'u1', name: 'سارا', email: 'sara@example.com', phone: null }
  }
  function draft(overrides: Partial<NoteDraft> = {}): NoteDraft {
    return {
      noteId: 'n1',
      localId: 'l1',
      noteType: 'TEXT',
      baseVersion: 1,
      title: 'تغییر من',
      html: '<p>آفلاین</p>',
      savedAt: '2026-12-09T10:00:00Z',
      ...overrides,
    }
  }

  it('test_fr016_board_sends_drafts_when_it_loads', async () => {
    signIn()
    const store = memoryDraftStorage()
    setDraftStorage(store)
    await store.set('u1:n1', draft())
    const a = note({ id: 'n1', title: 'قدیمی', version: 1 })
    const server = fakeServer({
      'GET /api/notes': () => json(200, { pinned: [], others: [a] }),
      'PATCH /api/notes/n1': (b) => json(200, { ...a, ...(b as object), version: 2 }),
    })
    const wrapper = await mountBoard()
    await flushPromises()
    expect(server.headers.find((_, i) => server.calls[i]?.route === 'PATCH /api/notes/n1')?.['If-Match']).toBe('"1"')
    expect(titles(wrapper)).toEqual(['تغییر من'])
    expect(store.data.size).toBe(0)
  })

  it('test_uc003_waiting_draft_banner_opens_conflict', async () => {
    signIn()
    const store = memoryDraftStorage()
    setDraftStorage(store)
    await store.set('u1:n1', draft())
    const newer = note({ id: 'n1', title: 'از لپ‌تاپ', version: 2 })
    fakeServer({
      'GET /api/notes': () => json(200, { pinned: [], others: [newer] }),
      'PATCH /api/notes/n1': () => json(409, { code: 'VERSION_CONFLICT', detail: null, current_version: 2 }),
      'GET /api/notes/n1': () => json(200, newer),
    })
    const wrapper = await mountBoard()
    await flushPromises()
    const banner = wrapper.find('[aria-label="تغییرات ذخیره‌نشده"]')
    expect(banner.text()).toContain('«تغییر من»')
    expect(titles(wrapper)).toEqual(['از لپ‌تاپ'])
    await banner.find('button').trigger('click')
    await flushPromises()
    expect((document.querySelector('textarea[aria-label="عنوان یادداشت"]') as HTMLTextAreaElement).value).toBe('تغییر من')
    expect(document.querySelector('[role="alertdialog"]')?.textContent).toContain('در دستگاه دیگری تغییر کرده است')
    expect(store.data.size).toBe(1)
  })

  it('test_fr017_draft_of_deleted_note_can_be_saved_as_new', async () => {
    signIn()
    const store = memoryDraftStorage()
    setDraftStorage(store)
    await store.set('u1:gone', draft({ noteId: 'gone' }))
    const server = fakeServer({
      'GET /api/notes': () => json(200, { pinned: [], others: [] }),
      'PATCH /api/notes/gone': () => json(404, { code: 'NOTE_NOT_FOUND', detail: null }),
      'POST /api/notes': (b) => json(201, note({ id: 'again', ...(b as object) })),
      'POST /api/notes/again/versions/flush': () => json(200, { created: true }),
    })
    const wrapper = await mountBoard()
    await flushPromises()
    await wrapper.find('[aria-label="تغییرات ذخیره‌نشده"] button').trigger('click')
    await flushPromises()
    const saveNew = [...document.querySelectorAll('button')].find((b) =>
      b.textContent?.includes('به‌عنوان یادداشت جدید'),
    ) as HTMLButtonElement
    saveNew.click()
    await flushPromises()
    expect(server.calls.find((c) => c.route === 'POST /api/notes')?.body).toMatchObject({ title: 'تغییر من' })
    expect(store.data.size).toBe(0)
    expect(titles(wrapper)).toEqual(['تغییر من'])
  })

  it('test_fr016_drafts_sent_again_when_back_online', async () => {
    signIn()
    const store = memoryDraftStorage()
    setDraftStorage(store)
    const a = note({ id: 'n1', title: 'قدیمی', version: 1 })
    let up = false
    fakeServer({
      'GET /api/notes': () => json(200, { pinned: [], others: [a] }),
      'PATCH /api/notes/n1': (b) =>
        up ? json(200, { ...a, ...(b as object), version: 2 }) : json(503, { code: 'SERVICE_UNAVAILABLE', detail: null }),
    })
    await store.set('u1:n1', draft())
    const wrapper = await mountBoard()
    await flushPromises()
    expect(store.data.size).toBe(1)
    up = true
    window.dispatchEvent(new Event('online'))
    await flushPromises()
    expect(store.data.size).toBe(0)
    expect(titles(wrapper)).toEqual(['تغییر من'])
  })
})

describe('card colour, labels and copy (P6-T10)', () => {
  const article = (title: string) =>
    [...document.querySelectorAll('article')].find((a) => a.querySelector('h3')?.textContent?.trim() === title) as HTMLElement
  const button = (root: ParentNode, label: string) => root.querySelector(`button[aria-label="${label}"]`) as HTMLButtonElement

  it('test_fr026_card_palette_sets_color', async () => {
    const server = fakeServer({
      'GET /api/notes': () => json(200, { pinned: [], others: [note({ id: 'a', title: 'الف' })] }),
      'POST /api/notes/a/color': () => json(200, note({ id: 'a', title: 'الف', color_code: 'CORAL', version: 2 })),
    })
    await mountBoard()
    button(article('الف'), 'رنگ پس‌زمینه').click()
    await flushPromises()
    button(article('الف'), 'مرجانی').click()
    await flushPromises()
    expect(server.calls.find((c) => c.route === 'POST /api/notes/a/color')?.body).toEqual({ color_code: 'CORAL' })
    expect(article('الف').classList).toContain('bg-note-coral')
  })

  it('test_fr020_copy_from_card_menu_goes_on_top', async () => {
    const server = fakeServer({
      'GET /api/notes': () => json(200, { pinned: [], others: [note({ id: 'a', title: 'الف' }), note({ id: 'b', title: 'ب' })] }),
      'POST /api/notes/b/copy': () => json(201, note({ id: 'c', title: 'ب' })),
    })
    const wrapper = await mountBoard()
    button(article('ب'), 'گزینه‌های بیشتر').click()
    await flushPromises()
    const copy = [...document.querySelectorAll('[role="menuitem"]')].find((m) => m.textContent?.includes('کپی کردن')) as HTMLElement
    copy.click()
    await flushPromises()
    expect(server.calls.map((c) => c.route)).toContain('POST /api/notes/b/copy')
    expect(titles(wrapper)).toEqual(['ب', 'الف', 'ب'])
  })

  it('test_fr028_card_label_picker_links_label', async () => {
    const server = fakeServer({
      'GET /api/notes': () => json(200, { pinned: [], others: [note({ id: 'a', title: 'الف' })] }),
      'GET /api/labels': () => json(200, [{ id: 'l1', name: 'کار', created_at: '', updated_at: '' }]),
      'PUT /api/notes/a/labels/l1': () => json(200, note({ id: 'a', title: 'الف', labels: [{ id: 'l1', name: 'کار' }] })),
    })
    await mountBoard()
    button(article('الف'), 'برچسب‌ها').click()
    await flushPromises()
    const box = document.querySelector('[role="dialog"] input[type="checkbox"]') as HTMLInputElement
    box.checked = true
    box.dispatchEvent(new Event('change'))
    await flushPromises()
    expect(server.calls.map((c) => c.route)).toContain('PUT /api/notes/a/labels/l1')
    expect(article('الف').querySelector('[aria-label="برچسب‌ها"]')?.textContent).toContain('کار')
  })

  it('test_fr026_phone_card_menu_has_palette_labels_and_copy', async () => {
    fakeServer({ 'GET /api/notes': () => json(200, { pinned: [], others: [note({ id: 'a', title: 'الف' })] }) })
    await mountBoard()
    button(article('الف'), 'گزینه‌های یادداشت').click()
    await flushPromises()
    const sheet = document.querySelector('[role="dialog"][aria-labelledby="card-menu-title"]') as HTMLElement
    expect(sheet.querySelectorAll('[role="group"][aria-label="رنگ پس‌زمینه"] button')).toHaveLength(12)
    expect([...sheet.querySelectorAll('button')].map((b) => b.textContent?.trim()).filter(Boolean)).toEqual([
      'پین کردن',
      'برچسب‌ها',
      'آرشیو',
      'کپی کردن',
      'انتقال به سطل زباله',
    ])
  })
})

describe('archive and trash from the board (P7-T06)', () => {
  const button = (text: string) =>
    [...document.querySelectorAll('button')].find((b) => b.textContent?.trim() === text) as HTMLButtonElement

  it('test_fr030_archive_hides_card_and_undo_brings_it_back', async () => {
    const a = note({ title: 'الف', version: 2 })
    const b = note({ title: 'ب' })
    const { calls, headers } = fakeServer({
      'GET /api/notes': () => json(200, { pinned: [], others: [b, a] }),
      [`POST /api/notes/${a.id}/archive`]: () => json(200, { ...a, status: 'ARCHIVED', version: 3 }),
      [`POST /api/notes/${a.id}/unarchive`]: () => json(200, { ...a, status: 'ACTIVE', version: 4 }),
    })
    const wrapper = await mountBoard()
    await wrapper.findAll('button[aria-label="آرشیو"]')[1]!.trigger('click')
    await flushPromises()
    expect(titles(wrapper)).toEqual(['ب'])
    expect(document.body.textContent).toContain('یادداشت آرشیو شد')
    const i = calls.findIndex((c) => c.route === `POST /api/notes/${a.id}/archive`)
    expect(headers[i]?.['If-Match']).toBe('"2"')
    button('برگرداندن').click()
    await flushPromises()
    const j = calls.findIndex((c) => c.route === `POST /api/notes/${a.id}/unarchive`)
    expect(headers[j]?.['If-Match']).toBe('"3"')
    // Back on top of Others (FR-030 step 4).
    expect(titles(wrapper)).toEqual(['الف', 'ب'])
    expect(button('برگرداندن')).toBeUndefined()
  })

  it('test_fr031_trash_from_card_has_no_undo', async () => {
    const a = note({ title: 'الف' })
    fakeServer({
      'GET /api/notes': () => json(200, { pinned: [], others: [a] }),
      [`POST /api/notes/${a.id}/trash`]: () => json(200, { ...a, status: 'TRASHED', version: 2 }),
    })
    const wrapper = await mountBoard()
    await wrapper.find('button[aria-label="گزینه‌های بیشتر"]').trigger('click')
    await wrapper.findAll('[role="menuitem"]').find((m) => m.text() === 'انتقال به سطل زباله')!.trigger('click')
    await flushPromises()
    expect(titles(wrapper)).toEqual([])
    expect(document.body.textContent).toContain('یادداشت به سطل زباله منتقل شد')
    expect(button('برگرداندن')).toBeUndefined()
  })

  it('test_fr030_mobile_menu_archives', async () => {
    const a = note({ title: 'الف' })
    fakeServer({
      'GET /api/notes': () => json(200, { pinned: [], others: [a] }),
      [`POST /api/notes/${a.id}/archive`]: () => json(200, { ...a, status: 'ARCHIVED', version: 2 }),
    })
    const wrapper = await mountBoard()
    await wrapper.find('button[aria-label="گزینه‌های یادداشت"]').trigger('click')
    const sheet = document.querySelector('[role="dialog"]')!
    ;[...sheet.querySelectorAll('button')].find((b) => b.textContent?.trim() === 'آرشیو')!.click()
    await flushPromises()
    expect(titles(wrapper)).toEqual([])
  })

  it('test_fr030_archive_from_editor_saves_then_archives', async () => {
    const a = note({ title: 'الف' })
    const { calls } = fakeServer({
      'GET /api/notes': () => json(200, { pinned: [], others: [a] }),
      [`PATCH /api/notes/${a.id}`]: (body) => json(200, { ...a, ...(body as object), version: 2 }),
      [`POST /api/notes/${a.id}/versions/flush`]: () => json(200, { created: true }),
      [`POST /api/notes/${a.id}/archive`]: () => json(200, { ...a, title: 'الف تازه', status: 'ARCHIVED', version: 3 }),
    })
    const wrapper = await mountBoard()
    ;(document.querySelector('article') as HTMLElement).click()
    await flushPromises()
    const title = document.querySelector('textarea[aria-label="عنوان یادداشت"]') as HTMLTextAreaElement
    title.value = 'الف تازه'
    title.dispatchEvent(new Event('input'))
    const archive = document.querySelector('[aria-label="ویرایش یادداشت"] button[title="آرشیو"]') as HTMLButtonElement
    archive.click()
    await flushPromises()
    const routes = calls.map((c) => c.route)
    expect(routes.indexOf(`PATCH /api/notes/${a.id}`)).toBeLessThan(routes.indexOf(`POST /api/notes/${a.id}/archive`))
    expect(document.querySelector('[aria-label="ویرایش یادداشت"]')).toBeNull()
    expect(titles(wrapper)).toEqual([])
    expect(document.body.textContent).toContain('یادداشت آرشیو شد')
  })
})
