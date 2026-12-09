// Same cases as backend/tests/test_validation.py (P3-T01: BR-001 to BR-004).
import { describe, expect, it } from 'vitest'

import { errorMessage } from '../errors.fa'
import {
  displayContact,
  normalizeContact,
  normalizeEmail,
  normalizeMobile,
  validateName,
  validatePassword,
} from '../validation'

describe('BR-001 name', () => {
  it.each([
    ['علی', 'علی'],
    ['  علی رضایی  ', 'علی رضایی'],
    ['Ali', 'Ali'],
    ['علی‌اکبر', 'علی‌اکبر'],
    ['ژاله-آرین', 'ژاله-آرین'],
    ["O'Brien", "O'Brien"],
    ['آیدا ئیلا مؤمن ء ۀ', 'آیدا ئیلا مؤمن ء ۀ'],
    ['علي كريمي', 'علي كريمي'],
    ['آب', 'آب'],
    ['a'.repeat(50), 'a'.repeat(50)],
  ])('accepts %j', (raw, stored) => {
    expect(validateName(raw)).toEqual({ ok: true, value: stored })
  })

  it.each(['ع', '   ع   ', 'a'.repeat(51), 'علی۲', 'Ali2', 'علی_رضا', 'Émile', 'ریحانه😀', ''])(
    'rejects %j',
    (raw) => {
      expect(validateName(raw)).toEqual({ ok: false, code: 'INVALID_NAME' })
    },
  )
})

describe('BR-002 password', () => {
  it.each(['abcdefgh', 'Password1', 'رمزعبور۱۲a', 'a' + '!'.repeat(63), ' spaced pass '])(
    'accepts %j unchanged',
    (password) => {
      expect(validatePassword(password)).toEqual({ ok: true, value: password })
    },
  )

  it.each(['abc1234', '12345678', '!@#$%^&*', 'رمزعبور۱۲۳۴', 'a'.repeat(65), ''])(
    'rejects %j',
    (password) => {
      expect(validatePassword(password)).toEqual({ ok: false, code: 'INVALID_PASSWORD' })
    },
  )
})

describe('BR-003 email', () => {
  it('trims and lower-cases, keeping dots and +', () => {
    expect(normalizeEmail('  Ali.Rezaei+Notes@Example.COM ')).toEqual({
      ok: true,
      value: 'ali.rezaei+notes@example.com',
    })
  })

  it.each(['ali', 'ali@', '@example.com', 'ali@example', 'ali @example.com', 'a@@b.com', ''])(
    'rejects %j',
    (raw) => {
      expect(normalizeEmail(raw)).toEqual({ ok: false, code: 'INVALID_EMAIL' })
    },
  )
})

describe('BR-004 mobile', () => {
  it.each(['09123456789', '+989123456789', ' 09123456789 ', '۰۹۱۲۳۴۵۶۷۸۹', '+٩٨٩١٢٣٤٥٦٧٨٩'])(
    'normalizes %j to E.164',
    (raw) => {
      expect(normalizeMobile(raw)).toEqual({ ok: true, value: '+989123456789' })
    },
  )

  it.each(['9123456789', '989123456789', '00989123456789', '0912345678', '02112345678', '0912 345 6789', ''])(
    'rejects %j',
    (raw) => {
      expect(normalizeMobile(raw)).toEqual({ ok: false, code: 'INVALID_PHONE' })
    },
  )
})

describe('contact field', () => {
  it('detects email or mobile', () => {
    expect(normalizeContact(' Ali@Example.com')).toEqual({
      ok: true,
      value: 'ali@example.com',
      type: 'EMAIL',
    })
    expect(normalizeContact('09123456789')).toEqual({
      ok: true,
      value: '+989123456789',
      type: 'PHONE',
    })
  })
})

describe('displayContact', () => {
  it('shows a stored mobile as a grouped local number in Persian digits', () => {
    expect(displayContact('PHONE', '+989123456789')).toBe('۰۹۱۲ ۳۴۵ ۶۷۸۹')
    expect(displayContact('EMAIL', 'sara@example.com')).toBe('sara@example.com')
  })
})

describe('error messages', () => {
  it.each(['INVALID_NAME', 'INVALID_PASSWORD', 'INVALID_EMAIL', 'INVALID_PHONE'])(
    '%s has a Persian message',
    (code) => {
      expect(errorMessage(code)).not.toBe(errorMessage('UNKNOWN_CODE'))
    },
  )
})
