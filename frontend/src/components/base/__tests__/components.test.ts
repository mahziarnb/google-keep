import { mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'

import AppToast from '../AppToast.vue'
import BaseButton from '../BaseButton.vue'
import BaseInput from '../BaseInput.vue'
import EmptyState from '../EmptyState.vue'
import ErrorBanner from '../ErrorBanner.vue'
import FieldError from '../FieldError.vue'
import IconButton from '../IconButton.vue'
import NoteCardSkeleton from '../NoteCardSkeleton.vue'
import PageSpinner from '../PageSpinner.vue'

const FOCUS_RING = 'focus-visible:outline-primary'

afterEach(() => {
  vi.useRealTimers()
})

describe('BaseButton', () => {
  it('renders the variant, 44px height and focus ring', () => {
    const w = mount(BaseButton, { props: { variant: 'danger' }, slots: { default: 'حذف' } })
    const cls = w.get('button').classes()
    expect(cls).toContain('h-11')
    expect(cls).toContain('bg-error')
    expect(cls).toContain(FOCUS_RING)
    expect(w.text()).toBe('حذف')
    expect(w.get('button').attributes('type')).toBe('button')
  })

  it('is disabled and busy while loading', async () => {
    const w = mount(BaseButton, { props: { loading: true }, slots: { default: 'ورود' } })
    const btn = w.get('button')
    expect(btn.attributes('disabled')).toBeDefined()
    expect(btn.attributes('aria-busy')).toBe('true')
    expect(w.text()).toContain('در حال انجام')
    await btn.trigger('click')
    expect(w.emitted('click')).toBeUndefined()
  })

  it('supports disabled', () => {
    const w = mount(BaseButton, { props: { disabled: true }, slots: { default: 'x' } })
    expect(w.get('button').attributes('disabled')).toBeDefined()
    expect(w.get('button').classes()).toContain('disabled:opacity-50')
  })
})

describe('IconButton', () => {
  it('has an accessible name, a 44px touch target and a focus ring', () => {
    const w = mount(IconButton, { props: { icon: 'archive', label: 'آرشیو', size: 'sm' } })
    const btn = w.get('button')
    expect(btn.attributes('aria-label')).toBe('آرشیو')
    expect(btn.classes()).toContain('size-11') // 44px on mobile
    expect(btn.classes()).toContain('md:size-9') // smaller only from md up
    expect(btn.classes()).toContain(FOCUS_RING)
    expect(btn.find('svg').attributes('aria-hidden')).toBe('true')
  })

  it('supports disabled and pressed', () => {
    const w = mount(IconButton, {
      props: { icon: 'tag', label: 'برچسب', disabled: true, pressed: true },
    })
    expect(w.get('button').attributes('disabled')).toBeDefined()
    expect(w.get('button').attributes('aria-pressed')).toBe('true')
  })
})

describe('BaseInput', () => {
  it('links the label and updates v-model', async () => {
    const w = mount(BaseInput, {
      props: { label: 'نام', modelValue: '', 'onUpdate:modelValue': (v: string) => w.setProps({ modelValue: v }) },
    })
    const input = w.get('input')
    expect(w.get('label').attributes('for')).toBe(input.attributes('id'))
    await input.setValue('سارا')
    expect(w.props('modelValue')).toBe('سارا')
  })

  it('shows the error in red and marks the field invalid', () => {
    const w = mount(BaseInput, { props: { label: 'رمز عبور', error: 'نادرست', hint: 'راهنما' } })
    const input = w.get('input')
    expect(input.attributes('aria-invalid')).toBe('true')
    expect(input.classes()).toContain('border-error')
    const error = w.get('[role="alert"]')
    expect(error.text()).toBe('نادرست')
    expect(input.attributes('aria-describedby')).toContain(error.attributes('id'))
    expect(w.text()).not.toContain('راهنما') // the hint gives way to the error
  })

  it('toggles password visibility', async () => {
    const w = mount(BaseInput, { props: { label: 'رمز عبور', type: 'password' } })
    expect(w.get('input').attributes('type')).toBe('password')
    const toggle = w.get('button')
    expect(toggle.attributes('aria-label')).toBe('نمایش رمز عبور')
    await toggle.trigger('click')
    expect(w.get('input').attributes('type')).toBe('text')
    expect(toggle.attributes('aria-label')).toBe('پنهان کردن رمز عبور')
  })

  it('types emails and mobile numbers left to right', () => {
    const w = mount(BaseInput, { props: { label: 'ایمیل', type: 'email', ltr: true } })
    expect(w.get('input').attributes('dir')).toBe('ltr')
    expect(w.get('input').classes()).toContain('text-left')
  })

  it('supports disabled', () => {
    const w = mount(BaseInput, { props: { label: 'ایمیل', disabled: true } })
    expect(w.get('input').attributes('disabled')).toBeDefined()
  })
})

describe('FieldError', () => {
  it('renders only with a message', () => {
    expect(mount(FieldError, { props: { message: null } }).find('p').exists()).toBe(false)
    expect(mount(FieldError, { props: { message: 'خطا' } }).get('p').text()).toBe('خطا')
  })
})

describe('AppToast', () => {
  it('shows the action only when given (Undo is used only for archive)', async () => {
    const withAction = mount(AppToast, {
      props: { message: 'یادداشت آرشیو شد', actionLabel: 'برگرداندن', duration: 0 },
    })
    const buttons = withAction.findAll('button')
    expect(buttons.map((b) => b.text())).toContain('برگرداندن')
    await buttons[0]!.trigger('click')
    expect(withAction.emitted('action')).toHaveLength(1)

    const without = mount(AppToast, {
      props: { message: 'یادداشت به سطل زباله منتقل شد', duration: 0 },
    })
    expect(without.findAll('button')).toHaveLength(1) // close only
    expect(without.text()).not.toContain('برگرداندن')
  })

  it('closes by itself after the duration', () => {
    vi.useFakeTimers()
    const w = mount(AppToast, { props: { message: 'x', duration: 3000 } })
    vi.advanceTimersByTime(2999)
    expect(w.emitted('close')).toBeUndefined()
    vi.advanceTimersByTime(1)
    expect(w.emitted('close')).toHaveLength(1)
  })

  it('uses role alert for errors', () => {
    const w = mount(AppToast, { props: { message: 'x', tone: 'error', duration: 0 } })
    expect(w.find('[role="alert"]').exists()).toBe(true)
  })
})

describe('ErrorBanner and EmptyState', () => {
  it('ErrorBanner emits retry and can hide the button', async () => {
    const w = mount(ErrorBanner, { props: { message: 'بارگذاری نشد' } })
    expect(w.get('[role="alert"]').text()).toContain('بارگذاری نشد')
    await w.get('button').trigger('click')
    expect(w.emitted('retry')).toHaveLength(1)
    expect(
      mount(ErrorBanner, { props: { message: 'x', retryable: false } }).find('button').exists(),
    ).toBe(false)
  })

  it('EmptyState shows title and description', () => {
    const w = mount(EmptyState, {
      props: { icon: 'archive', title: 'آرشیو خالی است', description: 'توضیح' },
    })
    expect(w.get('h2').text()).toBe('آرشیو خالی است')
    expect(w.text()).toContain('توضیح')
  })
})

describe('loading states', () => {
  it('PageSpinner announces loading', () => {
    expect(mount(PageSpinner).get('[role="status"]').text()).toBe('در حال بارگذاری…')
  })

  it('NoteCardSkeleton is hidden from screen readers and has the requested lines', () => {
    const w = mount(NoteCardSkeleton, { props: { lines: 4 } })
    expect(w.attributes('aria-hidden')).toBe('true')
    expect(w.findAll('.space-y-2\\.5 > div')).toHaveLength(4)
  })
})
