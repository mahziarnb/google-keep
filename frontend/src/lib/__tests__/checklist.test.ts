// Checklist items in the editor (P6-T08): FR-023, FR-019, BR-011, BR-017, A-33.
import { describe, expect, it } from 'vitest'

import {
  ITEMS_MAX,
  ITEMS_TEXT_MAX,
  ItemHistory,
  displayOrder,
  fromServer,
  idsAfterSave,
  limitError,
  moveInSection,
  newItem,
  sameItems,
  toContent,
  withIds,
  type LocalItem,
} from '../checklist'

function item(text: string, checked = false, id: string | null = null): LocalItem {
  return { ...newItem(text), id, checked }
}

const texts = (items: LocalItem[]) => items.map((i) => i.text)

describe('checklist items', () => {
  it('test_a33_server_items_in_sort_order', () => {
    const items = fromServer([
      { id: 'b', text: 'دو', is_checked: true, sort_order: 1 },
      { id: 'a', text: 'یک', is_checked: false, sort_order: 0 },
    ])
    expect(items.map((i) => [i.id, i.text, i.checked])).toEqual([
      ['a', 'یک', false],
      ['b', 'دو', true],
    ])
  })

  it('test_br011_empty_items_not_sent_and_text_trimmed', () => {
    const content = toContent([item('  شیر  ', false, 'a'), item('   '), item('نان', true)])
    expect(content).toEqual([
      { id: 'a', text: 'شیر', is_checked: false },
      { id: null, text: 'نان', is_checked: true },
    ])
  })

  it('test_fr023_ticked_items_shown_after_open_ones', () => {
    const items = [item('۱', true), item('۲'), item('۳', true), item('۴')]
    expect(texts(displayOrder(items))).toEqual(['۲', '۴', '۱', '۳'])
  })

  it('test_fr023_untick_returns_item_to_its_place', () => {
    // The list keeps the ticked item's place, so unticking puts it back.
    const items = [item('۱'), item('۲', true), item('۳')]
    const unticked = items.map((i) => ({ ...i, checked: false }))
    expect(texts(displayOrder(unticked))).toEqual(['۱', '۲', '۳'])
  })

  it('test_fr023_move_within_section_keeps_other_section', () => {
    const items = [item('الف'), item('ب', true), item('پ'), item('ت')]
    // Open section: الف, پ, ت. Move الف to the end.
    const moved = moveInSection(items, false, 0, 2)
    expect(texts(moved.filter((i) => !i.checked))).toEqual(['پ', 'ت', 'الف'])
    expect(texts(moved.filter((i) => i.checked))).toEqual(['ب'])
    // Move ت to the top.
    const top = moveInSection(items, false, 2, 0)
    expect(texts(top.filter((i) => !i.checked))).toEqual(['ت', 'الف', 'پ'])
  })

  it('test_a33_new_items_get_server_ids_by_position', () => {
    const a = item('یک', false, 'x')
    const b = item('دو')
    const empty = item('')
    const ids = idsAfterSave(
      [a, empty, b],
      [
        { id: 'x', text: 'یک', is_checked: false, sort_order: 0 },
        { id: 'y', text: 'دو', is_checked: false, sort_order: 1 },
      ],
    )
    expect(withIds([a, empty, b], ids).map((i) => i.id)).toEqual(['x', null, 'y'])
  })

  it('test_a33_same_items_ignores_empty_items_and_spaces', () => {
    const a = [item('شیر', false, 'a')]
    const b = [{ ...a[0]!, text: 'شیر ' }, item('  ')]
    expect(sameItems(a, b)).toBe(true)
    expect(sameItems(a, [{ ...a[0]!, checked: true }])).toBe(false)
  })

  it('test_br017_limits', () => {
    expect(limitError([item('یک')])).toBeNull()
    const many = Array.from({ length: ITEMS_MAX + 1 }, (_, n) => item(`مورد ${n}`))
    expect(limitError(many)).toBe('CHECKLIST_TOO_MANY_ITEMS')
    // Empty items do not count (BR-011).
    expect(limitError([...many.slice(0, ITEMS_MAX), item(''), item('  ')])).toBeNull()
    const long = Array.from({ length: 41 }, () => item('x'.repeat(500)))
    expect(41 * 500).toBeGreaterThan(ITEMS_TEXT_MAX)
    expect(limitError(long)).toBe('CONTENT_TOO_LONG')
  })
})

describe('checklist undo and redo (FR-019)', () => {
  it('test_fr019_typing_in_one_item_is_one_step', () => {
    const h = new ItemHistory()
    const a = item('')
    let list = [a]
    for (const text of ['ش', 'شی', 'شیر']) {
      h.record(list, a.key)
      list = [{ ...a, text }]
    }
    h.record(list, null)
    const ticked = [{ ...list[0]!, checked: true }]
    let back = h.undo(ticked)!
    expect(back[0]).toMatchObject({ text: 'شیر', checked: false })
    back = h.undo(back)!
    expect(back[0]!.text).toBe('')
    expect(h.canUndo).toBe(false)
    const again = h.redo(back)!
    expect(again[0]!.text).toBe('شیر')
    expect(h.redo(again)![0]!.checked).toBe(true)
    expect(h.canRedo).toBe(false)
  })

  it('test_fr019_new_change_clears_redo', () => {
    const h = new ItemHistory()
    h.record([item('یک')])
    h.undo([item('دو')])
    expect(h.canRedo).toBe(true)
    h.record([item('سه')])
    expect(h.canRedo).toBe(false)
  })
})
