import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { defineComponent, h, ref } from 'vue'

import OtpInput from '../OtpInput.vue'
import PasswordRules from '../PasswordRules.vue'

function mountOtp() {
  const code = ref('')
  const completed: string[] = []
  const Host = defineComponent({
    setup: () => () =>
      h(OtpInput, {
        modelValue: code.value,
        'onUpdate:modelValue': (v: string) => (code.value = v),
        onComplete: (v: string) => completed.push(v),
      }),
  })
  const wrapper = mount(Host, { attachTo: document.body })
  return { wrapper, code, completed }
}

describe('OtpInput', () => {
  it('test_fr003_accepts Persian digits, shows them as Persian and keeps Latin', async () => {
    const { wrapper, code } = mountOtp()
    const boxes = wrapper.findAll('input')
    expect(boxes).toHaveLength(6)
    await boxes[0]!.setValue('۴')
    await boxes[1]!.setValue('8')
    expect(code.value).toBe('48')
    expect((boxes[0]!.element as HTMLInputElement).value).toBe('۴')
    expect((boxes[1]!.element as HTMLInputElement).value).toBe('۸')
    wrapper.unmount()
  })

  it('test_fr003_fills every box from a pasted code and reports it complete', async () => {
    const { wrapper, code, completed } = mountOtp()
    const paste = new Event('paste', { bubbles: true, cancelable: true }) as ClipboardEvent
    Object.defineProperty(paste, 'clipboardData', { value: { getData: () => '۱۲۳ ۴۵۶' } })
    wrapper.findAll('input')[0]!.element.dispatchEvent(paste)
    await wrapper.vm.$nextTick()
    expect(code.value).toBe('123456')
    expect(completed).toEqual(['123456'])
    wrapper.unmount()
  })

  it('test_fr003_ignores letters and goes back with Backspace', async () => {
    const { wrapper, code } = mountOtp()
    const boxes = wrapper.findAll('input')
    await boxes[0]!.setValue('a')
    expect(code.value).toBe('')
    await boxes[0]!.setValue('1')
    await boxes[1]!.setValue('2')
    await boxes[2]!.trigger('keydown', { key: 'Backspace' })
    expect(code.value).toBe('1')
    wrapper.unmount()
  })

  it('test_fr003_a digit typed past the end fills the first empty box', async () => {
    const { wrapper, code } = mountOtp()
    await wrapper.findAll('input')[4]!.setValue('7')
    expect(code.value).toBe('7')
    wrapper.unmount()
  })
})

describe('PasswordRules', () => {
  function states(password: string): string[] {
    return mount(PasswordRules, { props: { password } })
      .findAll('li')
      .map((li) => li.text())
  }

  it('test_br002_shows each rule as met or not, live', () => {
    expect(states('')).toEqual(['۸ تا ۶۴ کاراکتر(رعایت نشده)', 'حداقل یک حرف انگلیسی(رعایت نشده)'])
    expect(states('12345678')).toEqual(['۸ تا ۶۴ کاراکتر(رعایت شده)', 'حداقل یک حرف انگلیسی(رعایت نشده)'])
    expect(states('abc')).toEqual(['۸ تا ۶۴ کاراکتر(رعایت نشده)', 'حداقل یک حرف انگلیسی(رعایت شده)'])
    expect(states('a'.repeat(65))[0]).toContain('(رعایت نشده)')
  })
})
