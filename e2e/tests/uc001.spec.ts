// UC-001: unfinished registration, mock OTP, and coming back later with the
// continuation cookie (FR-001 to FR-003, BR-005, BR-006, NFR-002).
import { expect, test } from '@playwright/test'

import { enterOtp, loginByUi, PASSWORD, uniquePhone } from './helpers'

test('uc001: unfinished registration resumes at the password step', async ({ browser, baseURL }) => {
  const phone = uniquePhone()
  const first = await browser.newContext()
  const page = await first.newPage()

  // Step 1: name and mobile number; a PENDING_OTP registration is created.
  await page.goto('/register')
  await page.getByLabel('نام', { exact: true }).fill('علی رضایی')
  await page.getByLabel('شماره موبایل').fill(phone)
  await page.getByRole('button', { name: 'دریافت کد تأیید' }).click()
  await expect(page.getByRole('heading', { name: 'کد تأیید را وارد کنید' })).toBeVisible()

  // Step 2: the six-digit mock code; the HttpOnly, Secure continuation cookie is set.
  await enterOtp(page)
  await page.getByRole('button', { name: 'تأیید', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'رمز عبور را تعیین کنید' })).toBeVisible()
  const cookie = (await first.cookies()).find((c) => c.name === 'registration_token')
  expect(cookie, 'continuation cookie').toBeDefined()
  expect(cookie!.httpOnly).toBe(true)
  expect(cookie!.secure).toBe(true)
  expect(cookie!.expires, 'a persistent cookie survives closing the browser').toBeGreaterThan(Date.now() / 1000)
  // The registration is stored with the normalized number and a 24-hour deadline (BR-005).
  const current = await page.request.get('/api/auth/register/current')
  expect(current.ok()).toBe(true)
  const pending = (await current.json()) as { contact_value: string; status: string; expires_at: string }
  expect(pending.contact_value).toBe(phone.replace(/^0/, '+98'))
  expect(pending.status).toBe('OTP_VERIFIED')
  const hoursLeft = (Date.parse(pending.expires_at) - Date.now()) / 3_600_000
  expect(hoursLeft).toBeGreaterThan(23.5)
  expect(hoursLeft).toBeLessThanOrEqual(24)

  // Step 3: the browser is closed before the password is set. Reopening it
  // keeps only persistent cookies, as a real browser does.
  const kept = await first.storageState()
  await first.close()
  const second = await browser.newContext({
    storageState: { ...kept, cookies: kept.cookies.filter((c) => c.expires > 0) },
  })
  const back = await second.newPage()
  await back.goto('/register')
  await expect(back.getByRole('heading', { name: 'رمز عبور را تعیین کنید' })).toBeVisible()

  // Step 4: a valid password activates the account without a new OTP.
  await back.getByLabel('رمز عبور', { exact: true }).fill(PASSWORD)
  await back.getByRole('button', { name: 'ساخت حساب' }).click()
  // The password hash (Argon2id) can take a few seconds on a laptop.
  await expect(back).toHaveURL(/\/login$/, { timeout: 30_000 })
  await expect(back.getByText('حساب شما ساخته شد. اکنون وارد شوید.')).toBeVisible()

  // Expected result: the cookie and the pending registration are gone.
  expect((await second.cookies()).some((c) => c.name === 'registration_token')).toBe(false)
  expect((await back.request.get('/api/auth/register/current')).status()).toBe(401)
  await back.goto('/register')
  await expect(back.getByRole('heading', { name: 'ساخت حساب جدید' })).toBeVisible()

  // The new account works.
  await loginByUi(back, phone)
  await second.close()
})
