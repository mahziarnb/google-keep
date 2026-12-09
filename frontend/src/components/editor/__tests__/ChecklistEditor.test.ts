// Checklist items in the editor (P6-T08, EditorChecklist mockup): FR-023, BR-017.
import { mount, type VueWrapper } from '@vue/test-utils'
import { nextTick } from 'vue'
import { afterEach, describe, expect, it } from 'vitest'

import { ITEMS_MAX, newItem, type LocalItem } from '../../../lib/checklist'
import ChecklistEditor from '../ChecklistEditor.vue'

const mounted: VueWrapper[] = []

function item(text: string, checked = false): LocalItem {
  return { ...newItem(text), id: null, checked }
}

function mountList(items: LocalItem[]) {
  const wrapper = mount(ChecklistEditor, { props: { items }, attachTo: document.body })
  mounted.push(wrapper)
  return wrapper
}

function last(wrapper: VueWrapper): LocalItem[] {
  const all = wrapper.emitted('change') as [LocalItem[], string | null][]
  return all[all.length - 1]![0]
}

/** Take the last emitted list, as NoteEditor does. */
async function apply(wrapper: VueWrapper): Promise<void> {
  await wrapper.setProps({ items: last(wrapper) })
  await nextTick()
}

const open = (w: VueWrapper) => w.findAll('ul[aria-label="موارد چک‌لیست"] li')
const done = (w: VueWrapper) => w.findAll('ul[aria-label="موارد انجام‌شده"] li')

afterEach(() => {
  for (const w of mounted.splice(0)) w.unmount()
  document.body.innerHTML = ''
})

describe('checklist editor (FR-023)', () => {
  it('test_fr023_two_sections_and_done_count', () => {
    const wrapper = mountList([item('نان'), item('شیر', true), item('پنیر', true)])
    expect(open(wrapper)).toHaveLength(1)
    expect(done(wrapper)).toHaveLength(2)
    expect(wrapper.text()).toContain('۲ مورد انجام‌شده')
    const box = open(wrapper)[0]!.find('[role="checkbox"]')
    expect(box.attributes('aria-checked')).toBe('false')
    expect(box.attributes('aria-label')).toBe('نان')
    expect(done(wrapper)[0]!.find('input').classes()).toContain('line-through')
  })

  it('test_fr023_tick_moves_item_to_done', async () => {
    const wrapper = mountList([item('نان'), item('شیر')])
    await open(wrapper)[0]!.find('[role="checkbox"]').trigger('click')
    await apply(wrapper)
    expect(open(wrapper).map((li) => (li.find('input').element as HTMLInputElement).value)).toEqual(['شیر'])
    expect(done(wrapper)).toHaveLength(1)
    await done(wrapper)[0]!.find('[role="checkbox"]').trigger('click')
    await apply(wrapper)
    expect(open(wrapper).map((li) => (li.find('input').element as HTMLInputElement).value)).toEqual(['نان', 'شیر'])
  })

  it('test_fr023_done_section_folds', async () => {
    const wrapper = mountList([item('شیر', true)])
    const toggle = wrapper.find('button[aria-expanded]')
    expect(toggle.attributes('aria-expanded')).toBe('true')
    await toggle.trigger('click')
    expect(toggle.attributes('aria-expanded')).toBe('false')
    expect(wrapper.find('ul[aria-label="موارد انجام‌شده"]').isVisible()).toBe(false)
  })

  it('test_fr023_edit_and_delete_item', async () => {
    const wrapper = mountList([item('نان'), item('شیر')])
    await open(wrapper)[0]!.find('input').setValue('نان تازه')
    const [list, typing] = (wrapper.emitted('change') as [LocalItem[], string | null][])[0]!
    expect(list[0]!.text).toBe('نان تازه')
    expect(typing).toBe(list[0]!.key)
    await apply(wrapper)
    await open(wrapper)[1]!.find('button[aria-label="حذف مورد"]').trigger('click')
    expect(last(wrapper).map((i) => i.text)).toEqual(['نان تازه'])
  })

  it('test_fr023_new_item_row_adds_at_end_of_open_items', async () => {
    const wrapper = mountList([item('نان'), item('شیر', true)])
    await wrapper.find('input[aria-label="مورد جدید"]').setValue('پنیر')
    expect(last(wrapper).map((i) => [i.text, i.checked])).toEqual([
      ['نان', false],
      ['پنیر', false],
      ['شیر', true],
    ])
    expect((wrapper.find('input[aria-label="مورد جدید"]').element as HTMLInputElement).value).toBe('')
  })

  it('test_fr023_enter_adds_item_after_and_backspace_removes_empty', async () => {
    const wrapper = mountList([item('نان'), item('شیر')])
    await open(wrapper)[0]!.find('input').trigger('keydown', { key: 'Enter' })
    expect(last(wrapper).map((i) => i.text)).toEqual(['نان', '', 'شیر'])
    await apply(wrapper)
    await open(wrapper)[1]!.find('input').trigger('keydown', { key: 'Backspace' })
    expect(last(wrapper).map((i) => i.text)).toEqual(['نان', 'شیر'])
  })

  it('test_br017_item_length_and_count_limits', async () => {
    const full = Array.from({ length: ITEMS_MAX }, (_, n) => item(`مورد ${n}`))
    const wrapper = mountList(full)
    expect(open(wrapper)[0]!.find('input').attributes('maxlength')).toBe('500')
    const add = wrapper.find('input[aria-label="مورد جدید"]')
    expect(add.attributes('disabled')).toBeDefined()
    expect(wrapper.text()).toContain('چک‌لیست حداکثر ۲۰۰ مورد دارد.')
    // 200 (or 41 long) item rows take a while to render under a busy test run.
  }, 20_000)
})
