// Note editor (P5-T11): FR-015, FR-016, FR-018, FR-019, FR-030, A-31.
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { nextTick } from 'vue'
import { afterEach, describe, expect, it } from 'vitest'

import { setFetch } from '../../../lib/api'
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

async function mountEditor(n: Note | null): Promise<VueWrapper> {
  const wrapper = mount(NoteEditor, { props: { note: n }, attachTo: document.body })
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

describe('checklist notes', () => {
  it('test_fr015_checklist_items_read_only_no_toolbar', async () => {
    fakeServer({})
    const wrapper = await mountEditor(
      note({
        note_type: 'CHECKLIST',
        content_html: null,
        items: [{ id: 'i1', text: 'شیر', is_checked: false }],
      }),
    )
    expect(wrapper.find('[role="toolbar"]').exists()).toBe(false)
    expect(wrapper.find('[aria-label="متن یادداشت"]').exists()).toBe(false)
    expect(wrapper.text()).toContain('شیر')
  })
})
