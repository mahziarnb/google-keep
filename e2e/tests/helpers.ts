import { devices, expect, type APIRequestContext, type BrowserContextOptions, type Page } from '@playwright/test'

/** A fresh, valid Iranian mobile number for this run (local form 09xxxxxxxxx). */
export function uniquePhone(): string {
  const tail = String(Date.now() % 10_000_000).padStart(7, '0')
  return `0912${tail}`
}

/** A fresh e-mail address on a reserved test domain (RFC 2606). */
export function uniqueEmail(prefix: string): string {
  return `${prefix}-${Date.now()}-${Math.floor(Math.random() * 1000)}@example.com`
}

export const PASSWORD = 'e2ePass2026'

/** Type the six-digit mock code (BR-006: any six digits are accepted). */
export async function enterOtp(page: Page, code = '123456'): Promise<void> {
  await page.getByRole('textbox', { name: 'رقم ۱' }).fill(code)
}

/**
 * Headers for API calls made outside the page: the API refuses state-changing
 * requests whose Origin is not the app's (CSRF check, P1-T05), and a browser
 * always sends it, so tests do too.
 */
export function originHeaders(baseURL: string | undefined): Record<string, string> {
  return { Origin: new URL(baseURL ?? 'https://localhost').origin }
}

/** Register a new account through the API, as the UI does (FR-001 to FR-003). */
export async function registerByApi(
  request: APIRequestContext,
  baseURL: string | undefined,
  name: string,
  contact: string,
  password = PASSWORD,
): Promise<void> {
  const headers = originHeaders(baseURL)
  const started = await request.post('/api/auth/register', { data: { name, contact }, headers })
  expect(started.ok(), await started.text()).toBeTruthy()
  const { registration_id: id } = (await started.json()) as { registration_id: string }
  const verified = await request.post(`/api/auth/register/${id}/otp`, { data: { code: '123456' }, headers })
  expect(verified.ok(), await verified.text()).toBeTruthy()
  const created = await request.post('/api/auth/register/password', { data: { password }, headers })
  expect(created.ok(), await created.text()).toBeTruthy()
}

/** Log in through the login page and wait for the notes board. */
export async function loginByUi(page: Page, contact: string, password = PASSWORD): Promise<void> {
  await page.goto('/login')
  await page.getByLabel('ایمیل یا شماره موبایل').fill(contact)
  await page.getByLabel('رمز عبور', { exact: true }).fill(password)
  await page.getByRole('button', { name: 'ورود', exact: true }).click()
  await expect(page).toHaveURL(/\/$/, { timeout: 30_000 })
}

export interface NoteOut {
  id: string
  version: number
  title: string
  note_type: 'TEXT' | 'CHECKLIST'
  content_html: string | null
  status: string
  is_pinned: boolean
  updated_at: string
  color_code: string
  items: { id: string; text: string; is_checked: boolean }[]
  labels: { id: string; name: string }[]
}

/** Create a note through the API with the page's session (FR-015). */
export async function createNote(
  page: Page,
  baseURL: string | undefined,
  data: Record<string, unknown>,
): Promise<NoteOut> {
  const res = await page.request.post('/api/notes', { data, headers: originHeaders(baseURL) })
  expect(res.status(), await res.text()).toBe(201)
  return (await res.json()) as NoteOut
}

export async function getNote(page: Page, id: string): Promise<NoteOut> {
  const res = await page.request.get(`/api/notes/${id}`)
  expect(res.ok(), await res.text()).toBe(true)
  return (await res.json()) as NoteOut
}

/** POST or PATCH with If-Match, as the app does for every note change (FR-017). */
export async function changeNote(
  page: Page,
  baseURL: string | undefined,
  note: NoteOut,
  path: string,
  data: Record<string, unknown> = {},
  method: 'POST' | 'PATCH' = 'POST',
): Promise<NoteOut> {
  const res = await page.request.fetch(`/api/notes/${note.id}${path}`, {
    method,
    data,
    headers: { ...originHeaders(baseURL), 'If-Match': `"${note.version}"` },
  })
  expect(res.ok(), await res.text()).toBe(true)
  return (await res.json()) as NoteOut
}

/** Notes whose text matches `q` (FR-029); ACTIVE and ARCHIVED only. */
export async function searchNotes(page: Page, query: string): Promise<NoteOut[]> {
  const res = await page.request.get(`/api/search?${query}`)
  expect(res.ok(), await res.text()).toBe(true)
  return ((await res.json()) as { notes: NoteOut[] }).notes
}

/** A short marker that makes this run's notes easy to find. */
export function marker(prefix: string): string {
  return `${prefix}-${Date.now().toString(36)}`
}

/** Create a label (FR-027) and return its id. */
export async function createLabel(page: Page, baseURL: string | undefined, name: string): Promise<string> {
  const res = await page.request.post('/api/labels', { data: { name }, headers: originHeaders(baseURL) })
  expect(res.status(), await res.text()).toBe(201)
  return ((await res.json()) as { id: string }).id
}

/** Put a label on a note (FR-028); no If-Match (A-36). */
export async function addLabel(page: Page, baseURL: string | undefined, noteId: string, labelId: string): Promise<void> {
  const res = await page.request.put(`/api/notes/${noteId}/labels/${labelId}`, { headers: originHeaders(baseURL) })
  expect(res.ok(), await res.text()).toBe(true)
}

/**
 * A phone for this browser engine: Android Chrome for Chromium and Edge,
 * an iPhone for WebKit. Firefox has no mobile mode in Playwright, so it gets
 * a phone-sized window only.
 */
export function phoneFor(browserName: string): BrowserContextOptions {
  const pick = (name: string): BrowserContextOptions => {
    const { defaultBrowserType: _, ...options } = devices[name]
    return options
  }
  if (browserName === 'webkit') return pick('iPhone 15')
  if (browserName === 'firefox') return { viewport: { width: 393, height: 852 } }
  return pick('Pixel 7')
}
