import { describe, expect, it } from 'vitest'

import { formatDate, formatDateTime, formatTime } from '../date'

// 2026-12-08 is 17 Azar 1405 in the Persian calendar.
const ISO = '2026-12-08T12:00:00Z'

describe('Persian (Jalali) dates via Intl', () => {
  it('formats the date in the Persian calendar with Persian digits', () => {
    const text = formatDate(ISO)
    expect(text).toContain('آذر')
    expect(text).toContain('۱۴۰۵')
    expect(text).toContain('۱۷')
    expect(text).not.toMatch(/[0-9]/)
  })

  it('formats 24-hour time and date-time', () => {
    expect(formatTime(new Date(2026, 11, 8, 18, 5))).toBe('۱۸:۰۵')
    expect(formatDateTime(new Date(2026, 11, 8, 9, 15))).toMatch(/آذر ۱۴۰۵، ۰۹:۱۵$/)
  })

  it('rejects an invalid date', () => {
    expect(() => formatDate('not a date')).toThrow(RangeError)
  })
})
