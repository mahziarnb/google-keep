// Note editor (P5-T11, P5-T12): FR-015, FR-016, FR-017, FR-018, FR-019,
// FR-030, A-31, UC-003.
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { nextTick } from 'vue'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { setFetch } from '../../../lib/api'
import { memoryDraftStorage, setDraftStorage, type NoteDraft } from '../../../lib/drafts'
import type { Note } from '../../../lib/notes'
import { fakeServer, json } from '../../../pages/auth/__tests__/fakeServer'
import NoteEditor from '../NoteEditor.vue'

function note(overrides: Partial<Note> = {}): Note {
  return {
    id: 'n1',
    note_type: 'TEXT',
    title: 'عنوان',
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

const mounted: VueWrapper[] = []

async function mountEditor(n: Note | null, draft: NoteDraft | null = null): Promise<VueWrapper> {
  const wrapper = mount(NoteEditor, { props: { note: n, userId: 'u1', draft }, attachTo: document.body })
  mounted.push(wrapper)
  await flushPromises()
  return wrapper
}

/** TipTap's Vue binding shows a new editor state two animation frames later. */
async function frames(): Promise<void> {
  for (let i = 0; i < 2; i++) await new Promise((r) => requestAnimationFrame(() => r(null)))
  await nextTick()
}

function body(wrapper: VueWrapper): HTMLElement {
  return wrapper.find('[aria-label="متن یادداشت"]').element as HTMLElement
}

/** The visible desktop toolbar button with this label. */
function tool(wrapper: VueWrapper, label: string) {
  return wrapper.findAll(`[role="toolbar"] button[aria-label="${label}"]`)[0]!
}

// eslint-disable-next-line @typescript-eslint/no-explicit-any
function tiptap(wrapper: VueWrapper): any {
  // The TipTap editor instance behind the body element.
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  return (body(wrapper) as any).editor
}

beforeEach(() => {
  // Labels come from a store (P6-T10).
  setActivePinia(createPinia())
})

afterEach(() => {
  // Unmount first, so no auto-save timer of this test runs in the next one.
  for (const w of mounted.splice(0)) if (w.vm) w.unmount()
  setFetch((...args) => fetch(...args))
  document.body.innerHTML = ''
  document.documentElement.classList.remove('overflow-hidden')
})

describe('formatting (FR-018, A-31)', () => {
  it('test_fr018_toolbar_formats_with_allowed_tags_only', async () => {
    fakeServer({})
    const wrapper = await mountEditor(note({ content_html: '<p>سلام دنیا</p>' }))
    const ed = tiptap(wrapper)
    ed.commands.selectAll()
    await tool(wrapper, 'پررنگ').trigger('click')
    await tool(wrapper, 'مورب').trigger('click')
    await tool(wrapper, 'زیرخط').trigger('click')
    await tool(wrapper, 'عنوان ۱').trigger('click')
    expect(ed.getHTML()).toBe('<h1><b><i><u>سلام دنیا</u></i></b></h1>')
    await frames()
    expect(tool(wrapper, 'پررنگ').attributes('aria-pressed')).toBe('true')
    await tool(wrapper, 'عنوان ۲').trigger('click')
    expect(ed.getHTML()).toBe('<h2><b><i><u>سلام دنیا</u></i></b></h2>')
    await tool(wrapper, 'حذف قالب‌بندی').trigger('click')
    expect(ed.getHTML()).toBe('<p>سلام دنیا</p>')
  })

  it('test_fr018_pasted_html_keeps_only_allowed_tags', async () => {
    fakeServer({})
    const wrapper = await mountEditor(note({ content_html: '' }))
    const ed = tiptap(wrapper)
    ed.commands.setContent(
      '<h3 style="color:red">سه</h3><ul><li>یک</li></ul><p><a href="https://x">لینک</a> <strong>قوی</strong><br>خط</p><img src="x">',
    )
    const html: string = ed.getHTML()
    expect(html.match(/<\/?([a-z0-9]+)/g)?.map((t) => t.replace(/[</]/g, ''))).toSatisfy((tags: string[]) =>
      tags.every((t) => ['p', 'b', 'i', 'u', 'h1', 'h2'].includes(t)),
    )
    expect(html).not.toContain('href')
    expect(html).not.toContain('style')
  })

  it('test_a31_only_undo_and_redo_shortcuts', async () => {
    fakeServer({})
    const wrapper = await mountEditor(note({ content_html: '<p>متن</p>' }))
    const ed = tiptap(wrapper)
    ed.commands.selectAll()
    for (const key of ['b', 'i', 'u']) {
      body(wrapper).dispatchEvent(new KeyboardEvent('keydown', { key, ctrlKey: true, bubbles: true, cancelable: true }))
    }
    expect(ed.getHTML()).toBe('<p>متن</p>')
  })

  it('test_nfr006_editor_adds_no_style_tag_for_strict_csp', async () => {
    // The Production CSP has style-src 'self' without 'unsafe-inline' (P8-T02).
    fakeServer({})
    await mountEditor(note({ content_html: '<p>متن</p>' }))
    expect(document.querySelectorAll('style').length).toBe(0)
  })
})

describe('undo and redo (FR-019)', () => {
  it('test_fr019_undo_and_redo_buttons', async () => {
    fakeServer({})
    const wrapper = await mountEditor(note({ content_html: '<p>متن</p>' }))
    const ed = tiptap(wrapper)
    const undo = wrapper.find('button[aria-label="واگرد (Ctrl+Z)"]')
    const redo = wrapper.find('button[aria-label="انجام دوباره (Ctrl+Y)"]')
    expect(undo.attributes('disabled')).toBeDefined()
    ed.commands.selectAll()
    await tool(wrapper, 'پررنگ').trigger('click')
    await frames()
    expect(undo.attributes('disabled')).toBeUndefined()
    await undo.trigger('click')
    expect(ed.getHTML()).toBe('<p>متن</p>')
    await frames()
    await redo.trigger('click')
    expect(ed.getHTML()).toBe('<p><b>متن</b></p>')
  })
})

describe('saving and leaving (FR-015, FR-016)', () => {
  it('test_fr016_close_saves_and_shows_status', async () => {
    const server = fakeServer({
      'PATCH /api/notes/n1': (b) => json(200, note({ ...(b as object), version: 2 })),
      'POST /api/notes/n1/versions/flush': () => json(200, { created: true }),
    })
    const wrapper = await mountEditor(note())
    const title = wrapper.find('textarea[aria-label="عنوان یادداشت"]')
    await title.setValue('عنوان تازه')
    await wrapper.findAll('button').find((b) => b.text() === 'بستن')!.trigger('click')
    await flushPromises()
    expect(server.calls.map((c) => c.route)).toEqual(['PATCH /api/notes/n1', 'POST /api/notes/n1/versions/flush'])
    expect(server.calls[0]?.body).toMatchObject({ title: 'عنوان تازه', first_save_in_session: true })
    expect(server.headers[0]?.['If-Match']).toBe('"1"')
    const closed = wrapper.emitted('closed')?.[0]?.[0] as { kind: string }
    expect(closed.kind).toBe('kept')
    expect(wrapper.emitted('saved')).toHaveLength(1)
  })

  it('test_fr016_failed_save_keeps_editor_open_with_retry', async () => {
    let up = false
    fakeServer({
      'PATCH /api/notes/n1': (b) =>
        up ? json(200, note({ ...(b as object), version: 2 })) : json(503, { code: 'SERVICE_UNAVAILABLE', detail: null }),
      'POST /api/notes/n1/versions/flush': () => json(200, { created: true }),
    })
    const wrapper = await mountEditor(note())
    await wrapper.find('textarea[aria-label="عنوان یادداشت"]').setValue('تازه')
    await wrapper.findAll('button').find((b) => b.text() === 'بستن')!.trigger('click')
    await flushPromises()
    expect(wrapper.emitted('closed')).toBeUndefined()
    expect(wrapper.text()).toContain('خطا در ذخیره')
    up = true
    await wrapper.findAll('button').find((b) => b.text() === 'تلاش دوباره')!.trigger('click')
    await flushPromises()
    expect(wrapper.text()).toContain('ذخیره شد')
  })

  it('test_fr015_emptied_note_goes_to_trash_on_escape', async () => {
    const server = fakeServer({
      'PATCH /api/notes/n1': () => json(200, note({ status: 'TRASHED', version: 2 })),
    })
    const wrapper = await mountEditor(note())
    await wrapper.find('textarea[aria-label="عنوان یادداشت"]').setValue('')
    tiptap(wrapper).commands.clearContent(true)
    await wrapper.find('[role="dialog"]').trigger('keydown', { key: 'Escape' })
    await flushPromises()
    expect(server.calls).toHaveLength(1)
    expect(server.calls[0]?.body).toEqual({ finalize_empty_to_trash: true })
    expect((wrapper.emitted('closed')?.[0]?.[0] as { kind: string }).kind).toBe('trashed')
  })

  it('test_fr015_new_empty_note_creates_nothing', async () => {
    const server = fakeServer({})
    const wrapper = await mountEditor(null)
    expect(wrapper.find('button[aria-label="پین کردن"]').exists()).toBe(false)
    await wrapper.findAll('button').find((b) => b.text() === 'بستن')!.trigger('click')
    await flushPromises()
    expect(server.calls.map((c) => [c.route, c.body])).toEqual([])
    expect(wrapper.emitted('closed')?.[0]?.[0]).toEqual({ kind: 'discarded' })
  })
})

describe('checklist notes (P6-T08)', () => {
  const list = (overrides: Partial<Note> = {}) =>
    note({
      note_type: 'CHECKLIST',
      content_html: null,
      items: [
        { id: 'a', text: 'نان', is_checked: false, sort_order: 0 },
        { id: 'b', text: 'شیر', is_checked: true, sort_order: 1 },
      ],
      ...overrides,
    })
  const openMore = async (wrapper: VueWrapper) => {
    await wrapper.findAll('button[aria-label="گزینه‌های بیشتر"]')[0]!.trigger('click')
  }
  /** Items of the first open menu (the phone and desktop menus share one state). */
  const menuItems = (wrapper: VueWrapper) => wrapper.find('[role="menu"]').findAll('[role="menuitem"]')
  const menuItem = (wrapper: VueWrapper, text: string) => menuItems(wrapper).find((b) => b.text() === text)!
  const save = async (wrapper: VueWrapper) => {
    await (wrapper.vm as unknown as { session: { saveNow: () => Promise<boolean> } }).session.saveNow()
    await flushPromises()
  }

  it('test_fr023_checklist_items_editable_no_text_toolbar', async () => {
    fakeServer({})
    const wrapper = await mountEditor(list())
    expect(wrapper.find('[role="toolbar"]').exists()).toBe(false)
    expect(wrapper.find('[aria-label="متن یادداشت"]').isVisible()).toBe(false)
    expect(wrapper.findAll('input[aria-label="متن مورد"]').map((i) => (i.element as HTMLInputElement).value)).toEqual([
      'نان',
      'شیر',
    ])
    expect(wrapper.text()).toContain('۱ مورد انجام‌شده')
  })

  it('test_fr023_tick_saves_whole_list', async () => {
    const server = fakeServer({
      'PATCH /api/notes/n1': () => json(200, list({ version: 2 })),
      'POST /api/notes/n1/versions/flush': () => json(200, { created: true }),
    })
    const wrapper = await mountEditor(list())
    await wrapper.find('[role="checkbox"][aria-checked="false"]').trigger('click')
    await save(wrapper)
    expect(server.calls[0]).toEqual({
      route: 'PATCH /api/notes/n1',
      body: {
        title: 'عنوان',
        items: [
          { id: 'a', text: 'نان', is_checked: true },
          { id: 'b', text: 'شیر', is_checked: true },
        ],
        first_save_in_session: true,
      },
    })
  })

  it('test_fr023_more_menu_untick_all_and_delete_ticked', async () => {
    fakeServer({})
    const wrapper = await mountEditor(list())
    await openMore(wrapper)
    expect(menuItems(wrapper).map((b) => b.text())).toEqual([
      'برداشتن تیک همه',
      'حذف موارد تیک‌خورده',
      'تبدیل به یادداشت متنی',
      'تاریخچه نسخه‌ها',
      'انتقال به سطل زباله',
    ])
    await menuItem(wrapper, 'برداشتن تیک همه').trigger('click')
    expect(wrapper.findAll('[role="checkbox"][aria-checked="true"]')).toHaveLength(0)
    await openMore(wrapper)
    expect(menuItem(wrapper, 'حذف موارد تیک‌خورده').attributes('disabled')).toBeDefined()
  })

  it('test_fr023_delete_ticked_then_undo_and_redo', async () => {
    fakeServer({})
    const wrapper = await mountEditor(list())
    await openMore(wrapper)
    await menuItem(wrapper, 'حذف موارد تیک‌خورده').trigger('click')
    expect(wrapper.findAll('input[aria-label="متن مورد"]')).toHaveLength(1)
    const undo = wrapper.find('button[aria-label="واگرد (Ctrl+Z)"]')
    const redo = wrapper.find('button[aria-label="انجام دوباره (Ctrl+Y)"]')
    expect(undo.attributes('disabled')).toBeUndefined()
    await undo.trigger('click')
    expect(wrapper.findAll('input[aria-label="متن مورد"]')).toHaveLength(2)
    await redo.trigger('click')
    expect(wrapper.findAll('input[aria-label="متن مورد"]')).toHaveLength(1)
  })

  it('test_fr019_ctrl_z_in_checklist', async () => {
    fakeServer({})
    const wrapper = await mountEditor(list())
    const field = wrapper.find('input[aria-label="متن مورد"]')
    await field.setValue('نان تازه')
    await field.trigger('keydown', { key: 'z', ctrlKey: true })
    expect((wrapper.find('input[aria-label="متن مورد"]').element as HTMLInputElement).value).toBe('نان')
  })

  it('test_br017_limit_message', async () => {
    fakeServer({})
    const items = Array.from({ length: 41 }, (_, n) => ({
      id: `i${n}`,
      text: 'x'.repeat(500),
      is_checked: false,
      sort_order: n,
    }))
    const wrapper = await mountEditor(list({ items }))
    expect(wrapper.text()).toContain('متن یادداشت از حد مجاز طولانی‌تر است.')
    // 200 (or 41 long) item rows take a while to render under a busy test run.
  }, 20_000)

  it('test_fr024_convert_checklist_to_text', async () => {
    const server = fakeServer({
      'POST /api/notes/n1/convert': () =>
        json(200, note({ note_type: 'TEXT', content_html: '<p>نان</p><p>شیر</p>', items: [], version: 2 })),
    })
    const wrapper = await mountEditor(list())
    await openMore(wrapper)
    await menuItem(wrapper, 'تبدیل به یادداشت متنی').trigger('click')
    await flushPromises()
    expect(server.calls.map((c) => [c.route, c.body])).toEqual([['POST /api/notes/n1/convert', { to_type: 'TEXT' }]])
    expect(server.headers[0]).toMatchObject({ 'If-Match': '"1"' })
    expect(wrapper.find('[role="toolbar"]').exists()).toBe(true)
    expect(tiptap(wrapper).getHTML()).toBe('<p>نان</p><p>شیر</p>')
    expect(wrapper.emitted('saved')?.at(-1)?.[0]).toMatchObject({ note_type: 'TEXT' })
  })

  it('test_fr024_convert_text_to_checklist', async () => {
    fakeServer({
      'POST /api/notes/n1/convert': () =>
        json(
          200,
          list({
            version: 2,
            items: [
              { id: 'x', text: 'نان', is_checked: false, sort_order: 0 },
              { id: 'y', text: 'شیر', is_checked: false, sort_order: 1 },
            ],
          }),
        ),
    })
    const wrapper = await mountEditor(note({ content_html: '<p>نان</p><p>شیر</p>' }))
    await openMore(wrapper)
    expect(menuItems(wrapper).map((b) => b.text())).toEqual(['تبدیل به چک‌لیست', 'تاریخچه نسخه‌ها', 'انتقال به سطل زباله'])
    await menuItem(wrapper, 'تبدیل به چک‌لیست').trigger('click')
    await flushPromises()
    expect(wrapper.find('[role="toolbar"]').exists()).toBe(false)
    expect(wrapper.findAll('input[aria-label="متن مورد"]').map((i) => (i.element as HTMLInputElement).value)).toEqual([
      'نان',
      'شیر',
    ])
  })

  it('test_fr024_convert_error_is_shown', async () => {
    fakeServer({
      'POST /api/notes/n1/convert': () =>
        json(422, { code: 'CHECKLIST_TOO_MANY_ITEMS', detail: { max: 200 } }),
    })
    const wrapper = await mountEditor(note({ content_html: '<p>نان</p>' }))
    await openMore(wrapper)
    await menuItem(wrapper, 'تبدیل به چک‌لیست').trigger('click')
    await flushPromises()
    expect(wrapper.find('[role="alert"]').text()).toBe('چک‌لیست حداکثر ۲۰۰ آیتم دارد.')
    expect(wrapper.find('[role="toolbar"]').exists()).toBe(true)
  })

  it('test_fr024_phone_add_menu_turns_new_note_into_checklist', async () => {
    fakeServer({})
    const wrapper = await mountEditor(null)
    const plus = wrapper.find('button[aria-label="افزودن تصویر یا چک‌لیست"]')
    await plus.trigger('click')
    const items = () => wrapper.findAll('[aria-label="افزودن"] [role="menuitem"]')
    expect(items().map((b) => b.text())).toEqual(['تصویر', 'چک‌لیست'])
    await items()[1]!.trigger('click')
    await flushPromises()
    expect(wrapper.find('input[aria-label="مورد جدید"]').exists()).toBe(true)
    await plus.trigger('click')
    expect(items().map((b) => b.text())).toEqual(['تصویر'])
  })

  it('test_fr015_new_checklist_is_created_with_items', async () => {
    const server = fakeServer({
      'POST /api/notes': () => json(201, list({ title: '', items: [{ id: 'z', text: 'نان', is_checked: false, sort_order: 0 }] })),
    })
    const wrapper = mount(NoteEditor, {
      props: { note: null, userId: 'u1', newType: 'CHECKLIST' },
      attachTo: document.body,
    })
    mounted.push(wrapper)
    await flushPromises()
    await wrapper.find('input[aria-label="مورد جدید"]').setValue('نان')
    await save(wrapper)
    expect(server.calls[0]).toEqual({
      route: 'POST /api/notes',
      body: { note_type: 'CHECKLIST', title: '', items: [{ text: 'نان', is_checked: false }] },
    })
  })
})

describe('images (P6-T09, FR-025)', () => {
  const photo = (name: string) => new File(['x'], name, { type: 'image/jpeg' })
  const withImages = (n: number, overrides: Partial<Note> = {}) =>
    note({
      images: Array.from({ length: n }, (_, k) => ({ id: `m${k}`, mime_type: 'image/jpeg', size_bytes: 10 })),
      ...overrides,
    })
  /** Choose files in a hidden file input. */
  const choose = async (input: Element, files: File[]) => {
    Object.defineProperty(input, 'files', { value: files, configurable: true })
    input.dispatchEvent(new Event('change'))
    await flushPromises()
  }

  it('test_fr025_images_shown_at_top_with_delete', async () => {
    fakeServer({})
    const wrapper = await mountEditor(withImages(2))
    const imgs = wrapper.findAll('[aria-label="تصاویر یادداشت"] img')
    expect(imgs.map((i) => i.attributes('src'))).toEqual(['/api/notes/n1/images/m0', '/api/notes/n1/images/m1'])
    expect(wrapper.findAll('[aria-label="تصاویر یادداشت"] button[aria-label="حذف تصویر"]')).toHaveLength(2)
  })

  it('test_fr025_files_sent_one_by_one_with_if_match', async () => {
    let version = 1
    const server = fakeServer({
      'POST /api/notes/n1/images': () => {
        version += 1
        return json(200, withImages(version - 1, { version }))
      },
    })
    const wrapper = await mountEditor(note())
    await choose(wrapper.find('[data-testid="image-input"]').element, [photo('a.jpg'), photo('b.jpg')])
    expect(server.calls.map((c) => c.route)).toEqual(['POST /api/notes/n1/images', 'POST /api/notes/n1/images'])
    expect(server.headers.map((h) => h['If-Match'])).toEqual(['"1"', '"2"'])
    expect(server.calls[0]!.body).toBeInstanceOf(FormData)
    expect((server.calls[0]!.body as FormData).get('file')).toMatchObject({ name: 'a.jpg' })
    expect(wrapper.findAll('[aria-label="تصاویر یادداشت"] img')).toHaveLength(2)
  })

  it('test_br018_each_refused_file_named_with_its_reason', async () => {
    let n = 0
    fakeServer({
      'POST /api/notes/n1/images': () => {
        n += 1
        if (n === 1) return json(413, { code: 'FILE_TOO_LARGE', detail: null })
        if (n === 2) return json(200, withImages(1, { version: 2 }))
        return json(422, { code: 'UNSUPPORTED_IMAGE_TYPE', detail: null })
      },
    })
    const wrapper = await mountEditor(note())
    await choose(wrapper.find('[data-testid="image-input"]').element, [photo('big.jpg'), photo('ok.jpg'), photo('x.gif')])
    const lines = wrapper.findAll('ul[role="alert"] li').map((li) => li.text())
    expect(lines).toEqual(['big.jpg: حجم فایل بیش از ۵ مگابایت است.', 'x.gif: این نوع فایل پشتیبانی نمی‌شود.'])
    expect(wrapper.findAll('[aria-label="تصاویر یادداشت"] img')).toHaveLength(1)
  })

  it('test_fr025_delete_image', async () => {
    const server = fakeServer({
      'DELETE /api/notes/n1/images/m0': () => json(200, withImages(0, { version: 2 })),
    })
    const wrapper = await mountEditor(withImages(1))
    await wrapper.find('[aria-label="تصاویر یادداشت"] button[aria-label="حذف تصویر"]').trigger('click')
    await flushPromises()
    expect(server.headers[0]).toMatchObject({ 'If-Match': '"1"' })
    expect(wrapper.find('[aria-label="تصاویر یادداشت"]').exists()).toBe(false)
  })

  it('test_fr025_full_screen_viewer_moves_and_closes', async () => {
    fakeServer({})
    const wrapper = await mountEditor(withImages(3))
    await wrapper.findAll('[aria-label="تصاویر یادداشت"] img')[1]!.trigger('click')
    const viewer = () => wrapper.find('[aria-label="نمایش تمام‌صفحه تصویر"]')
    expect(viewer().text()).toContain('۲ از ۳')
    await viewer().find('button[aria-label="تصویر بعدی"]').trigger('click')
    expect(viewer().text()).toContain('۳ از ۳')
    expect(viewer().find('button[aria-label="تصویر بعدی"]').exists()).toBe(false)
    // Right-to-left: the right arrow goes back.
    await viewer().trigger('keydown', { key: 'ArrowRight' })
    expect(viewer().text()).toContain('۲ از ۳')
    await viewer().trigger('keydown', { key: 'Escape' })
    expect(viewer().exists()).toBe(false)
    expect(wrapper.emitted('closed')).toBeUndefined()
  })

  it('test_fr025_phone_camera_or_gallery', async () => {
    fakeServer({})
    const wrapper = await mountEditor(note())
    await wrapper.find('button[aria-label="افزودن تصویر یا چک‌لیست"]').trigger('click')
    await wrapper.findAll('[aria-label="افزودن"] [role="menuitem"]')[0]!.trigger('click')
    const sheet = wrapper.find('[aria-label="افزودن تصویر"][role="dialog"]')
    expect(sheet.text()).toContain('گرفتن عکس با دوربین')
    expect(sheet.text()).toContain('انتخاب از گالری')
    expect(wrapper.find('[data-testid="camera-input"]').attributes('capture')).toBe('environment')
    expect(wrapper.find('[data-testid="gallery-input"]').attributes('multiple')).toBeDefined()
  })

  it('test_fr025_image_button_off_at_five_images', async () => {
    fakeServer({})
    const wrapper = await mountEditor(withImages(5))
    expect(wrapper.find('button[aria-label="افزودن تصویر"]').attributes('disabled')).toBeDefined()
  })

  it('test_fr025_new_note_created_by_its_first_image', async () => {
    const server = fakeServer({
      'POST /api/notes': () => json(201, withImages(1, { id: 'n9', title: '', content_html: null })),
    })
    const wrapper = mount(NoteEditor, {
      props: { note: null, userId: 'u1', files: [photo('first.jpg')] },
      attachTo: document.body,
    })
    mounted.push(wrapper)
    await flushPromises()
    expect(server.calls[0]!.route).toBe('POST /api/notes')
    const form = server.calls[0]!.body as FormData
    expect(form.get('title')).toBe('')
    expect(form.get('file')).toMatchObject({ name: 'first.jpg' })
    expect(wrapper.emitted('saved')?.at(-1)?.[0]).toMatchObject({ id: 'n9' })
  })
})

describe('save errors and conflicts (P5-T12)', () => {
  const clickText = async (wrapper: VueWrapper, text: string) => {
    await wrapper.findAll('button').find((b) => b.text() === text)!.trigger('click')
    await flushPromises()
  }
  const typeTitle = (wrapper: VueWrapper, value: string) =>
    wrapper.find('textarea[aria-label="عنوان یادداشت"]').setValue(value)

  it('test_fr016_offline_banner_and_close_keeps_draft', async () => {
    const store = memoryDraftStorage()
    setDraftStorage(store)
    fakeServer({ 'PATCH /api/notes/n1': () => json(503, { code: 'SERVICE_UNAVAILABLE', detail: null }) })
    const wrapper = await mountEditor(note())
    await typeTitle(wrapper, 'آفلاین')
    await clickText(wrapper, 'بستن')
    expect(wrapper.emitted('closed')?.[0]?.[0]).toMatchObject({ kind: 'drafted' })
    expect([...store.data.values()][0]).toMatchObject({ noteId: 'n1', title: 'آفلاین' })
  })

  it('test_fr016_banner_says_changes_are_kept', async () => {
    setDraftStorage(memoryDraftStorage())
    fakeServer({ 'PATCH /api/notes/n1': () => json(503, { code: 'SERVICE_UNAVAILABLE', detail: null }) })
    const wrapper = await mountEditor(note())
    await typeTitle(wrapper, 'آفلاین')
    await (wrapper.vm as unknown as { session: { saveNow: () => Promise<boolean> } }).session.saveNow()
    await flushPromises()
    const banner = wrapper.find('[role="alert"]')
    expect(banner.text()).toContain('تغییرات روی همین دستگاه نگه داشته شده‌اند')
    expect(banner.text()).toContain('تلاش دوباره')
  })

  it('test_uc003_conflict_dialog_then_load_new_version', async () => {
    setDraftStorage(memoryDraftStorage())
    const newer = note({ title: 'از لپ‌تاپ', content_html: '<p>نسخه ۴</p>', version: 4 })
    fakeServer({
      'PATCH /api/notes/n1': () => json(409, { code: 'VERSION_CONFLICT', detail: null, current_version: 4 }),
      'GET /api/notes/n1': () => json(200, newer),
    })
    const wrapper = await mountEditor(note({ version: 3 }))
    await typeTitle(wrapper, 'از موبایل')
    await clickText(wrapper, 'بستن')
    expect(wrapper.emitted('closed')).toBeUndefined()
    const dialog = wrapper.find('[role="alertdialog"]')
    expect(dialog.text()).toContain('این یادداشت در دستگاه دیگری تغییر کرده است')
    expect(dialog.text()).toContain('تغییرات شما هنوز ذخیره نشده‌اند و از بین نرفته‌اند')
    // Escape does not skip the question.
    await wrapper.find('[role="dialog"]').trigger('keydown', { key: 'Escape' })
    await flushPromises()
    expect(wrapper.emitted('closed')).toBeUndefined()
    await clickText(wrapper, 'بارگذاری نسخه جدید')
    expect(wrapper.find('[role="alertdialog"]').exists()).toBe(false)
    expect((wrapper.find('textarea[aria-label="عنوان یادداشت"]').element as HTMLTextAreaElement).value).toBe('از لپ‌تاپ')
    expect(tiptap(wrapper).getHTML()).toBe('<p>نسخه ۴</p>')
  })

  it('test_uc003_conflict_dialog_save_mine_as_new_note', async () => {
    setDraftStorage(memoryDraftStorage())
    const newer = note({ title: 'از لپ‌تاپ', version: 4 })
    const server = fakeServer({
      'PATCH /api/notes/n1': () => json(409, { code: 'VERSION_CONFLICT', detail: null, current_version: 4 }),
      'GET /api/notes/n1': () => json(200, newer),
      'POST /api/notes': (b) => json(201, note({ id: 'mine', ...(b as object) })),
    })
    const wrapper = await mountEditor(note({ version: 3 }))
    await typeTitle(wrapper, 'از موبایل')
    await clickText(wrapper, 'بستن')
    await clickText(wrapper, 'ذخیره تغییرات من به‌عنوان یادداشت جدید')
    expect(server.calls.find((c) => c.route === 'POST /api/notes')?.body).toMatchObject({ title: 'از موبایل' })
    expect(wrapper.emitted('other')?.[0]?.[0]).toEqual({ saved: newer })
    expect(wrapper.find('[role="alertdialog"]').exists()).toBe(false)
    expect((wrapper.emitted('saved')?.at(-1)?.[0] as Note).id).toBe('mine')
  })

  it('test_fr017_deleted_note_dialog_later_keeps_draft', async () => {
    const store = memoryDraftStorage()
    setDraftStorage(store)
    fakeServer({ 'PATCH /api/notes/n1': () => json(404, { code: 'NOTE_NOT_FOUND', detail: null }) })
    const wrapper = await mountEditor(note())
    await typeTitle(wrapper, 'تغییر من')
    await clickText(wrapper, 'بستن')
    expect(wrapper.find('[role="alertdialog"]').text()).toContain('این یادداشت دیگر قابل ویرایش نیست')
    expect(wrapper.emitted('other')?.[0]?.[0]).toEqual({ removedId: 'n1' })
    await clickText(wrapper, 'بعداً')
    expect(wrapper.emitted('closed')?.[0]?.[0]).toEqual({ kind: 'drafted', note: null })
    expect(store.data.size).toBe(1)
  })

  it('test_fr016_draft_shown_instead_of_server_text', async () => {
    setDraftStorage(memoryDraftStorage())
    const server = fakeServer({
      'PATCH /api/notes/n1': (b) => json(200, note({ ...(b as object), version: 4 })),
    })
    const draft: NoteDraft = {
      noteId: 'n1',
      localId: 'l1',
      noteType: 'TEXT',
      baseVersion: 3,
      title: 'پیش‌نویس',
      html: '<p>متن من</p>',
      savedAt: '2026-12-09T00:00:00Z',
    }
    const wrapper = await mountEditor(note({ version: 3 }), draft)
    expect((wrapper.find('textarea[aria-label="عنوان یادداشت"]').element as HTMLTextAreaElement).value).toBe('پیش‌نویس')
    expect(tiptap(wrapper).getHTML()).toBe('<p>متن من</p>')
    await flushPromises()
    expect(server.calls[0]?.body).toMatchObject({ title: 'پیش‌نویس', content_html: '<p>متن من</p>' })
    expect(server.headers[0]?.['If-Match']).toBe('"3"')
  })
})

describe('more menu (P5-T08)', () => {
  it('test_fr022_more_menu_opens_version_history', async () => {
    fakeServer({ 'GET /api/notes/n1/versions': () => json(200, []) })
    const wrapper = await mountEditor(note())
    const more = wrapper.findAll('button[aria-label="گزینه‌های بیشتر"]')
    expect(more.length).toBeGreaterThan(0)
    await more[0]!.trigger('click')
    const item = wrapper.find('[role="menu"]').findAll('[role="menuitem"]').at(-2)!
    expect(item.text()).toBe('تاریخچه نسخه‌ها')
    await item.trigger('click')
    await flushPromises()
    expect(wrapper.find('[aria-labelledby="history-title"]').exists()).toBe(true)
    expect(wrapper.find('[role="menu"]').exists()).toBe(false)
    // Escape closes the history, not the editor.
    await wrapper.find('[aria-labelledby="history-title"]').trigger('keydown', { key: 'Escape' })
    expect(wrapper.find('[aria-labelledby="history-title"]').exists()).toBe(false)
    expect(wrapper.emitted('closed')).toBeUndefined()
  })

  it('test_fr022_no_history_for_a_new_note', async () => {
    fakeServer({})
    const wrapper = await mountEditor(null)
    expect(wrapper.find('button[aria-label="گزینه‌های بیشتر"]').exists()).toBe(false)
  })
})

describe('colour and labels (P6-T10)', () => {
  const label = (id: string, name: string) => ({ id, name, created_at: '2026-12-10T00:00:00Z', updated_at: '2026-12-10T00:00:00Z' })
  const suggestions = () => document.querySelector('[role="listbox"][aria-label="پیشنهاد برچسب"]')
  const optionTexts = () => [...(suggestions()?.querySelectorAll('[role="option"]') ?? [])].map((o) => o.textContent?.trim())
  /** Type at the end of the text, as the user would. */
  async function typeAtEnd(wrapper: VueWrapper, text: string): Promise<void> {
    tiptap(wrapper).chain().focus('end').insertContent(text).run()
    await flushPromises()
  }

  it('test_fr026_editor_palette_sets_color', async () => {
    const server = fakeServer({
      'POST /api/notes/n1/color': (b) => json(200, note({ color_code: (b as { color_code: Note['color_code'] }).color_code, version: 2 })),
    })
    const wrapper = await mountEditor(note())
    await wrapper.find('button[aria-label="رنگ پس‌زمینه"]').trigger('click')
    const swatches = wrapper.findAll('[role="group"][aria-label="رنگ پس‌زمینه"] button')
    expect(swatches).toHaveLength(12)
    await swatches.find((b) => b.attributes('aria-label') === 'نعنایی')!.trigger('click')
    await flushPromises()
    const call = server.calls.findIndex((c) => c.route === 'POST /api/notes/n1/color')
    expect(server.calls[call]?.body).toEqual({ color_code: 'MINT' })
    expect(server.headers[call]?.['If-Match']).toBe('"1"')
    expect(wrapper.find('[aria-label="ویرایش یادداشت"]').classes()).toContain('bg-note-mint')
  })

  it('test_fr026_palette_waits_for_new_note', async () => {
    fakeServer({})
    const wrapper = await mountEditor(null)
    expect(wrapper.find('button[aria-label="رنگ پس‌زمینه"]').attributes('disabled')).toBeDefined()
    expect(wrapper.find('button[aria-label="برچسب‌ها"]').attributes('disabled')).toBeDefined()
  })

  it('test_fr028_editor_chip_unlinks_label', async () => {
    const server = fakeServer({ 'DELETE /api/notes/n1/labels/l1': () => json(200, note({ labels: [] })) })
    const wrapper = await mountEditor(note({ labels: [{ id: 'l1', name: 'کار' }] }))
    expect(wrapper.find('[aria-label="برچسب‌های یادداشت"]').text()).toContain('کار')
    await wrapper.find('button[aria-label="حذف برچسب کار از یادداشت"]').trigger('click')
    await flushPromises()
    expect(server.calls.map((c) => c.route)).toContain('DELETE /api/notes/n1/labels/l1')
    // No If-Match: links are independent of the version (A-36).
    expect(server.headers.at(-1)?.['If-Match']).toBeUndefined()
    expect(wrapper.find('[aria-label="برچسب‌های یادداشت"]').exists()).toBe(false)
  })

  it('test_fr028_editor_label_picker_links_label', async () => {
    const server = fakeServer({
      'GET /api/labels': () => json(200, [label('l1', 'کار'), label('l2', 'ایده')]),
      'PUT /api/notes/n1/labels/l2': () => json(200, note({ labels: [{ id: 'l2', name: 'ایده' }] })),
    })
    const wrapper = await mountEditor(note())
    await wrapper.find('button[aria-label="برچسب‌ها"]').trigger('click')
    await flushPromises()
    const picker = document.querySelector('[role="dialog"][aria-labelledby]') as HTMLElement
    expect(picker.textContent).toContain('برچسب‌گذاری یادداشت')
    const boxes = [...picker.querySelectorAll<HTMLInputElement>('input[type="checkbox"]')]
    expect(boxes.map((b) => b.closest('label')?.textContent?.trim())).toEqual(['کار', 'ایده'])
    boxes[1]!.checked = true
    boxes[1]!.dispatchEvent(new Event('change'))
    await flushPromises()
    expect(server.calls.map((c) => c.route)).toContain('PUT /api/notes/n1/labels/l2')
    expect(wrapper.find('[aria-label="برچسب‌های یادداشت"]').text()).toContain('ایده')
  })

  it('test_fr028_hashtag_suggests_and_links_label', async () => {
    const server = fakeServer({
      'GET /api/labels': () => json(200, [label('l1', 'کار'), label('l2', 'سفر')]),
      'PATCH /api/notes/n1': (b) => json(200, note({ ...(b as Partial<Note>), version: 2 })),
      'PUT /api/notes/n1/labels/l1': () => json(200, note({ version: 2, labels: [{ id: 'l1', name: 'کار' }] })),
    })
    const wrapper = await mountEditor(note({ content_html: '<p>متن</p>' }))
    await typeAtEnd(wrapper, ' #کا')
    expect(optionTexts()).toEqual(['کار', 'ایجاد برچسب «کا»'])
    ;(suggestions()!.querySelector('[role="option"]') as HTMLElement).click()
    await flushPromises()
    // The full name replaces what was typed; the text stays in the note.
    expect(tiptap(wrapper).getText()).toBe('متن #کار ')
    expect(server.calls.map((c) => c.route)).toContain('PUT /api/notes/n1/labels/l1')
    expect(suggestions()).toBeNull()
  })

  it('test_fr028_hashtag_creates_new_label', async () => {
    const server = fakeServer({
      'GET /api/labels': () => json(200, []),
      'POST /api/labels': (b) => json(201, label('l9', (b as { name: string }).name)),
      'PATCH /api/notes/n1': (b) => json(200, note({ ...(b as Partial<Note>), version: 2 })),
      'PUT /api/notes/n1/labels/l9': () => json(200, note({ version: 2, labels: [{ id: 'l9', name: 'سفر' }] })),
    })
    const wrapper = await mountEditor(note({ content_html: '<p>متن</p>' }))
    await typeAtEnd(wrapper, ' #سفر')
    expect(optionTexts()).toEqual(['ایجاد برچسب «سفر»'])
    ;(suggestions()!.querySelector('[role="option"]') as HTMLElement).click()
    await flushPromises()
    expect(server.calls.find((c) => c.route === 'POST /api/labels')?.body).toEqual({ name: 'سفر' })
    expect(server.calls.map((c) => c.route)).toContain('PUT /api/notes/n1/labels/l9')
    expect(wrapper.find('[aria-label="برچسب‌های یادداشت"]').text()).toContain('سفر')
  })

  it('test_fr028_hashtag_without_choosing_is_plain_text', async () => {
    const server = fakeServer({
      'GET /api/labels': () => json(200, [label('l1', 'کار')]),
      'PATCH /api/notes/n1': (b) => json(200, note({ ...(b as Partial<Note>), version: 2 })),
    })
    const wrapper = await mountEditor(note({ content_html: '<p>متن</p>' }))
    await typeAtEnd(wrapper, ' #کار')
    expect(suggestions()).not.toBeNull()
    await typeAtEnd(wrapper, ' ادامه')
    expect(suggestions()).toBeNull()
    expect(server.calls.some((c) => c.route.includes('/labels/'))).toBe(false)
  })
})
