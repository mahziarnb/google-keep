// Days left in the trash (Trash mockup: «۶ روز مانده», «امروز حذف می‌شود»).
// A note is purged 168 hours after it went to the trash (FR-032, BR-025).
// Whole days left are rounded up, so a note trashed a moment ago shows
// seven days; under one day left it says "today" (A-43).
import { toPersianDigits } from './digits'

export const TRASH_HOURS = 168
const DAY_MS = 24 * 60 * 60 * 1000

/** Whole days until the purge, rounded up; 0 when less than a day is left. */
export function daysLeft(trashedAt: string | null | undefined, now: number = Date.now()): number {
  if (!trashedAt) return Math.ceil(TRASH_HOURS / 24)
  const left = Date.parse(trashedAt) + TRASH_HOURS * 60 * 60 * 1000 - now
  if (left < DAY_MS) return 0
  return Math.ceil(left / DAY_MS)
}

export function daysLeftLabel(trashedAt: string | null | undefined, now: number = Date.now()): string {
  const days = daysLeft(trashedAt, now)
  return days === 0 ? 'امروز حذف می‌شود' : `${toPersianDigits(days)} روز مانده`
}
