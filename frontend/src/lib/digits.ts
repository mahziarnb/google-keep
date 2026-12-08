// Digits (ADR-013): the UI shows Persian digits; numeric inputs (mobile, OTP)
// are converted to Latin digits before they are sent. The backend repeats
// the same normalization and does not trust the client.

const PERSIAN = '۰۱۲۳۴۵۶۷۸۹'
const ARABIC = '٠١٢٣٤٥٦٧٨٩'

/** Persian (U+06F0–06F9) and Arabic-Indic (U+0660–0669) digits to 0–9. */
export function toLatinDigits(text: string): string {
  return text.replace(/[۰-۹٠-٩]/g, (ch) => {
    const p = PERSIAN.indexOf(ch)
    return String(p >= 0 ? p : ARABIC.indexOf(ch))
  })
}

/** 0–9 (and Arabic-Indic digits) to Persian digits, for display. */
export function toPersianDigits(value: string | number): string {
  return String(value).replace(/[0-9٠-٩]/g, (ch) => {
    const a = ARABIC.indexOf(ch)
    return PERSIAN[a >= 0 ? a : Number(ch)] ?? ch
  })
}
