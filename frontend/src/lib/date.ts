// Dates (ADR-013): the API sends UTC ISO 8601; the UI shows the Persian
// (Solar Hijri) calendar in the browser's time zone, using Intl only.

const LOCALE = 'fa-IR-u-ca-persian-nu-arabext'

const dateFormat = new Intl.DateTimeFormat(LOCALE, {
  year: 'numeric',
  month: 'long',
  day: 'numeric',
})

const timeFormat = new Intl.DateTimeFormat(LOCALE, {
  hour: '2-digit',
  minute: '2-digit',
  hourCycle: 'h23',
})

function toDate(value: string | Date): Date {
  const date = value instanceof Date ? value : new Date(value)
  if (Number.isNaN(date.getTime())) throw new RangeError(`invalid date: ${String(value)}`)
  return date
}

/** "۱۷ آذر ۱۴۰۵" */
export function formatDate(value: string | Date): string {
  return dateFormat.format(toDate(value))
}

/** "۱۰:۲۴" (24-hour) */
export function formatTime(value: string | Date): string {
  return timeFormat.format(toDate(value))
}

/** "۱۷ آذر ۱۴۰۵، ۱۰:۲۴", as in the version history mockup. */
export function formatDateTime(value: string | Date): string {
  const date = toDate(value)
  return `${formatDate(date)}، ${formatTime(date)}`
}
