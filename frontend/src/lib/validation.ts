// Name, password, email and mobile rules (P3-T01: BR-001 to BR-004), the same
// as backend/app/domain/validation.py. Used for early messages in forms; the
// backend checks again and is the authority. Error codes match the API's, so
// errorMessage(code) gives the Persian text.

import { toLatinDigits, toPersianDigits } from './digits'

export type ContactType = 'EMAIL' | 'PHONE'

export type Validated = { ok: true; value: string } | { ok: false; code: string }

export const NAME_MIN = 2
export const NAME_MAX = 50
export const PASSWORD_MIN = 8
export const PASSWORD_MAX = 64
export const EMAIL_MAX = 254

// BR-001 (design document 2.3): Persian letters (with آ ئ ؤ ء ۀ and ي ك),
// A-Z, a-z, space, ZWNJ (U+200C), hyphen and apostrophe.
const PERSIAN_LETTERS = 'ابپتثجچحخدذرزژسشصضطظعغفقکگلمنوهی' + 'آئؤءۀ' + 'يك'
const NAME_CHARS = new Set([
  ...PERSIAN_LETTERS,
  ...'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz',
  ' ',
  '‌',
  '-',
  "'",
])

const EMAIL_RE = /^[^@\s]+@[^@\s]+\.[^@\s]+$/
const MOBILE_LOCAL_RE = /^09[0-9]{9}$/
const MOBILE_E164_RE = /^\+989[0-9]{9}$/

/** Python's str.strip(): removes whitespace at both ends. */
function strip(value: string): string {
  return value.trim()
}

export function validateName(raw: string): Validated {
  const name = strip(raw.normalize('NFC'))
  const chars = [...name]
  if (chars.length < NAME_MIN || chars.length > NAME_MAX) return { ok: false, code: 'INVALID_NAME' }
  if (chars.some((ch) => !NAME_CHARS.has(ch))) return { ok: false, code: 'INVALID_NAME' }
  return { ok: true, value: name }
}

export function validatePassword(password: string): Validated {
  // Code points, like Python's len(); never trimmed (BR-002).
  const length = [...password].length
  if (length < PASSWORD_MIN || length > PASSWORD_MAX || !/[A-Za-z]/.test(password)) {
    return { ok: false, code: 'INVALID_PASSWORD' }
  }
  return { ok: true, value: password }
}

export function normalizeEmail(raw: string): Validated {
  const email = strip(raw).toLowerCase()
  if ([...email].length > EMAIL_MAX || !EMAIL_RE.test(email)) {
    return { ok: false, code: 'INVALID_EMAIL' }
  }
  return { ok: true, value: email }
}

export function normalizeMobile(raw: string): Validated {
  const mobile = toLatinDigits(strip(raw))
  if (MOBILE_E164_RE.test(mobile)) return { ok: true, value: mobile }
  if (MOBILE_LOCAL_RE.test(mobile)) return { ok: true, value: '+98' + mobile.slice(1) }
  return { ok: false, code: 'INVALID_PHONE' }
}

/** One "email or mobile" field: '@' means email, anything else a mobile. */
export function normalizeContact(raw: string): Validated & { type: ContactType } {
  if (raw.includes('@')) return { ...normalizeEmail(raw), type: 'EMAIL' }
  return { ...normalizeMobile(raw), type: 'PHONE' }
}

/**
 * A contact as the user knows it: an email as is, a stored +98 mobile as
 * ۰۹۱۲ ۳۴۵ ۶۷۸۹ (Persian digits, grouped 4-3-4).
 */
export function displayContact(type: ContactType, value: string): string {
  if (type === 'EMAIL') return value
  const local = value.startsWith('+98') ? '0' + value.slice(3) : value
  const grouped = local.length === 11 ? `${local.slice(0, 4)} ${local.slice(4, 7)} ${local.slice(7)}` : local
  return toPersianDigits(grouped)
}
