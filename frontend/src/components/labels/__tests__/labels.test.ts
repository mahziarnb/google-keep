// Labels (P6-T10): FR-027, FR-028, BR-020, BR-021.
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { setFetch } from '../../../lib/api'
import { errorMessage } from '../../../lib/errors.fa'
import { findLabel, matchLabels, normalizeLabel, type Label } from '../../../lib/labels'
import type { Note } from '../../../lib/notes'
import { fail, fakeServer, json } from '../../../pages/auth/__tests__/fakeServer'
import { useBoardStore } from '../../../stores/board'
import LabelPicker from '../LabelPicker.vue'
import LabelsDialog from '../LabelsDialog.vue'

const label = (id: string, name: string): Label => ({ id, name, created_at: '2026-12-10T00:00:00Z', updated_at: '2026-12-10T00:00:00Z' })
const mounted: VueWrapper[] = []

beforeEach(() => setActivePinia(createPinia()))
afterEach(() => {
  for (const w of mounted.splice(0)) if (w.vm) w.unmount()
  setFetch((...args) => fetch(...args))
  document.body.innerHTML = ''
  document.documentElement.classList.remove('overflow-hidden')
})

async function open<T>(component: T, props: Record<string, unknown> = {}): Promise<VueWrapper> {
  const wrapper = mount(component as never, { props: props as never, attachTo: document.body })
  mounted.push(wrapper)
  await flushPromises()
  return wrapper
}

const names = (wrapper: VueWrapper) => wrapper.findAll('ul[aria-label="برچسب‌ها"] li span').map((s) => s.text())

async function typeNew(wrapper: VueWrapper, name: string): Promise<void> {
  const field = wrapper.find('#new-label')
  await field.setValue(name)
  await field.trigger('keydown', { key: 'Enter' })
  await flushPromises()
}

describe('name rule (FR-027)', () => {
  it('test_fr027_same_name_rule_as_server', () => {
    expect(normalizeLabel('  Work ')).toBe('work')
    expect(normalizeLabel('كاري')).toBe('کاری')
    const labels = [label('1', 'کار'), label('2', 'کارهای خانه'), label('3', 'ایده')]
    expect(findLabel(labels, 'كار')?.id).toBe('1')
    expect(matchLabels(labels, 'كار').map((l) => l.id)).toEqual(['1', '2'])
    expect(matchLabels(labels, '')).toHaveLength(3)
  })
})

describe('edit labels dialog (FR-027)', () => {
  it('test_fr027_create_rename_and_delete', async () => {
    const server = fakeServer({
      'GET /api/labels': () => json(200, [label('l1', 'کار')]),
      'POST /api/labels': (b) => json(201, label('l2', (b as { name: string }).name)),
      'PATCH /api/labels/l1': (b) => json(200, label('l1', (b as { name: string }).name)),
      'DELETE /api/labels/l2': () => new Response(null, { status: 204 }),
    })
    const wrapper = await open(LabelsDialog)
    expect(names(wrapper)).toEqual(['کار'])

    await typeNew(wrapper, '  ایده ')
    expect(server.calls.find((c) => c.route === 'POST /api/labels')?.body).toEqual({ name: 'ایده' })
    expect(names(wrapper)).toEqual(['کار', 'ایده'])

    await wrapper.find('button[aria-label="تغییر نام کار"]').trigger('click')
    const field = wrapper.find('#rename-l1')
    await field.setValue('کارها')
    await field.trigger('keydown', { key: 'Enter' })
    await flushPromises()
    expect(names(wrapper)).toEqual(['کارها', 'ایده'])

    await wrapper.find('button[aria-label="حذف برچسب ایده"]').trigger('click')
    await flushPromises()
    expect(names(wrapper)).toEqual(['کارها'])
  })

  it('test_br021_same_name_error_under_field', async () => {
    fakeServer({ 'GET /api/labels': () => json(200, [label('l1', 'کار')]), 'POST /api/labels': () => fail(409, 'LABEL_EXISTS') })
    const wrapper = await open(LabelsDialog)
    await typeNew(wrapper, 'كار')
    expect(wrapper.find('#new-label-error').text()).toBe(errorMessage('LABEL_EXISTS'))
    expect(names(wrapper)).toEqual(['کار'])
  })

  it('test_br020_limit_error', async () => {
    fakeServer({ 'GET /api/labels': () => json(200, []), 'POST /api/labels': () => fail(409, 'LABEL_LIMIT_REACHED') })
    const wrapper = await open(LabelsDialog)
    await typeNew(wrapper, 'تازه')
    expect(wrapper.find('#new-label-error').text()).toBe(errorMessage('LABEL_LIMIT_REACHED'))
  })

  it('test_fr027_delete_keeps_notes_and_drops_chips', async () => {
    fakeServer({
      'GET /api/labels': () => json(200, [label('l1', 'کار')]),
      'DELETE /api/labels/l1': () => new Response(null, { status: 204 }),
    })
    const board = useBoardStore()
    board.others = [{ id: 'n1', title: 'الف', labels: [{ id: 'l1', name: 'کار' }] } as Note]
    const wrapper = await open(LabelsDialog)
    await wrapper.find('button[aria-label="حذف برچسب کار"]').trigger('click')
    await flushPromises()
    expect(board.others.map((n) => [n.title, n.labels])).toEqual([['الف', []]])
  })
})

describe('label picker (FR-028)', () => {
  it('test_fr028_picker_filters_and_offers_create_only_for_new_name', async () => {
    fakeServer({ 'GET /api/labels': () => json(200, [label('l1', 'کار'), label('l2', 'ایده')]) })
    const wrapper = await open(LabelPicker, { selected: [{ id: 'l2', name: 'ایده' }] })
    const boxes = () => wrapper.findAll('input[type="checkbox"]')
    expect(boxes().map((b) => (b.element as HTMLInputElement).checked)).toEqual([false, true])
    const field = wrapper.find('#label-picker-name')
    await field.setValue('كار')
    expect(boxes()).toHaveLength(1)
    expect(wrapper.text()).not.toContain('ایجاد برچسب')
    await field.setValue('سفر')
    expect(wrapper.text()).toContain('ایجاد برچسب «سفر»')
    await field.trigger('keydown', { key: 'Enter' })
    expect(wrapper.emitted('create')).toEqual([['سفر']])
  })

  it('test_fr028_picker_toggle_emits_link_and_unlink', async () => {
    fakeServer({ 'GET /api/labels': () => json(200, [label('l1', 'کار')]) })
    const wrapper = await open(LabelPicker, { selected: [] })
    await wrapper.find('input[type="checkbox"]').setValue(true)
    await wrapper.setProps({ selected: [{ id: 'l1', name: 'کار' }] })
    await wrapper.find('input[type="checkbox"]').setValue(false)
    expect(wrapper.emitted('toggle')).toEqual([
      ['l1', true],
      ['l1', false],
    ])
  })
})
