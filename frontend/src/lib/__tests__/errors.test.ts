import { describe, expect, it } from 'vitest'

import { ERROR_MESSAGES, FALLBACK_MESSAGE, errorMessage } from '../errors.fa'

describe('errors.fa', () => {
  it('maps a known API code to its Persian message', () => {
    expect(errorMessage('RATE_LIMITED')).toBe(ERROR_MESSAGES.RATE_LIMITED)
    expect(errorMessage('VERSION_CONFLICT')).toContain('دستگاه دیگری')
  })

  it('falls back to a generic message for unknown or missing codes', () => {
    expect(errorMessage('SOMETHING_NEW')).toBe(FALLBACK_MESSAGE)
    expect(errorMessage(null)).toBe(FALLBACK_MESSAGE)
    expect(errorMessage(undefined)).toBe(FALLBACK_MESSAGE)
  })

  it('covers the codes the backend already returns', () => {
    for (const code of [
      'NOT_FOUND',
      'METHOD_NOT_ALLOWED',
      'VALIDATION_ERROR',
      'INTERNAL_ERROR',
      'ORIGIN_MISMATCH',
      'UNSUPPORTED_MEDIA_TYPE',
      'DATABASE_UNAVAILABLE',
      'RATE_LIMITED',
      'ACCOUNT_EXISTS',
      'REGISTRATION_NOT_FOUND',
      'REGISTRATION_ALREADY_VERIFIED',
      'INVALID_OTP',
      'REGISTRATION_TOKEN_INVALID',
      'CONTACT_TAKEN',
      'INVALID_CREDENTIALS',
      'WRONG_PASSWORD',
      'RESET_TOKEN_INVALID',
      'UNAUTHORIZED',
      'LOGIN_REQUIRED',
      'REFRESH_EXPIRED',
      'SAME_CONTACT',
      'CONTACT_REQUEST_NOT_FOUND',
      'CONTACT_NOT_SET',
      'LAST_CONTACT',
      'IMAGE_DIMENSIONS_TOO_LARGE',
      'AVATAR_NOT_FOUND',
    ]) {
      expect(ERROR_MESSAGES[code], code).toBeTruthy()
    }
  })
})
