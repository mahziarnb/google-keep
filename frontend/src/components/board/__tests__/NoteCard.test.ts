// Note card layout fixes from the UI review (UI-T01): FR-021, NFR-008.
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'

import type { Note } from '../../../lib/notes'
import NoteCard from '../NoteCard.vue'

function note(overrides: Partial<Note> = {}): Note {
  return {
    id: 'n1',
    note_type: 'TEXT',
    title: 'English only note title',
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

const mounted: VueWrapper[] = []
afterEach(() => {
  for (const w of mounted.splice(0)) w.unmount()
  vi.restoreAllMocks()
  document.body.innerHTML = ''
})

/** Every element reports this box; the window is 800px tall in happy-dom tests. */
function boxes(top: number, height: number): void {
  vi.spyOn(window, 'innerHeight', 'get').mockReturnValue(800)
  vi.spyOn(Element.prototype, 'getBoundingClientRect').mockImplementation(
    () => ({ top, bottom: top + height, height, left: 0, right: 200, width: 200, x: 0, y: top, toJSON: () => ({}) }) as DOMRect,
  )
}

describe('note card (UI-T01)', () => {
  it('test_fr021_card_title_clamps_to_three_lines', () => {
    const wrapper = mount(NoteCard, { props: { note: note() } })
    mounted.push(wrapper)
    const title = wrapper.get('h3')
    expect(title.classes()).toContain('line-clamp-3')
    // Only the first line makes room for the pin and ⋮ buttons: a float, not padding.
    expect(title.classes()).not.toContain('pl-7')
    expect(title.find('span[aria-hidden="true"]').classes()).toContain('float-left')
  })

  it('test_nfr008_card_menu_opens_upward_near_the_window_bottom', async () => {
    boxes(700, 150) // the menu would end at 850, below the 800px window
    const wrapper = mount(NoteCard, { props: { note: note() }, attachTo: document.body })
    mounted.push(wrapper)
    await wrapper.get('button[aria-label="گزینه‌های بیشتر"]').trigger('click')
    await flushPromises()
    expect(wrapper.get('[role=menu]').classes()).toContain('bottom-full')
  })

  it('test_nfr008_card_menu_opens_downward_when_there_is_room', async () => {
    boxes(100, 150)
    const wrapper = mount(NoteCard, { props: { note: note() }, attachTo: document.body })
    mounted.push(wrapper)
    await wrapper.get('button[aria-label="رنگ پس‌زمینه"]').trigger('click')
    await flushPromises()
    const palette = wrapper.findAll('div').find((d) => d.classes().includes('w-[248px]'))!
    expect(palette.classes()).toContain('top-full')
    expect(palette.classes()).not.toContain('bottom-full')
  })
})
