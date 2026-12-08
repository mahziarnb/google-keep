import { describe, expect, it } from 'vitest'

import { toLatinDigits, toPersianDigits } from '../digits'

describe('digits', () => {
  it('converts Persian and Arabic-Indic digits to Latin', () => {
    expect(toLatinDigits('۰۹۱۲۳۴۵۶۷۸۹')).toBe('09123456789')
    expect(toLatinDigits('٠١٢٣٤٥٦٧٨٩')).toBe('0123456789')
    expect(toLatinDigits('کد ۴۸۱۵a9')).toBe('کد 4815a9')
  })

  it('converts Latin digits to Persian for display', () => {
    expect(toPersianDigits('2 مورد | 5 از 50')).toBe('۲ مورد | ۵ از ۵۰')
    expect(toPersianDigits(1405)).toBe('۱۴۰۵')
    expect(toPersianDigits('٣')).toBe('۳')
  })

  it('round-trips', () => {
    expect(toLatinDigits(toPersianDigits('0123456789'))).toBe('0123456789')
  })
})
