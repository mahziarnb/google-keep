// Days left in the trash (P7-T06): FR-032, BR-025, A-43.
import { describe, expect, it } from 'vitest'

import { daysLeft, daysLeftLabel } from '../trash'

const H = 60 * 60 * 1000
const at = Date.parse('2026-12-10T12:00:00Z')
const ago = (hours: number) => new Date(at - hours * H).toISOString()

describe('days left in the trash (FR-032)', () => {
  it('test_fr032_days_left_rounds_up_and_says_today_under_a_day', () => {
    expect(daysLeft(ago(0), at)).toBe(7)
    expect(daysLeft(ago(1), at)).toBe(7)
    expect(daysLeft(ago(24), at)).toBe(6)
    expect(daysLeft(ago(144), at)).toBe(1)
    expect(daysLeft(ago(145), at)).toBe(0)
    expect(daysLeft(ago(200), at)).toBe(0)
    expect(daysLeftLabel(ago(30), at)).toBe('۶ روز مانده')
    expect(daysLeftLabel(ago(150), at)).toBe('امروز حذف می‌شود')
  })
})
