// UC-002: changing the email in the profile; the new address is not reserved
// before the code is confirmed, and the switch is atomic (FR-010, FR-011,
// BR-004, BR-006).
import { request as apiRequest } from '@playwright/test'

import { expect, test, writeAccount } from './fixtures'
import { originHeaders, PASSWORD, enterOtp, uniqueEmail } from './helpers'

test('uc002: email change stays pending until the code, then switches atomically', async ({
  page,
  account,
  baseURL,
}) => {
  const newEmail = uniqueEmail('e2e-new')
  const profile = async () => (await (await page.request.get('/api/profile')).json()) as {
    email: string | null
    pending_email: { value: string } | null
  }

  // Step 1: current password and the new email.
  await page.goto('/profile')
  const emailRow = page.locator('[data-contact="EMAIL"]')
  await expect(emailRow).toContainText(account.email)
  await emailRow.getByRole('button', { name: 'تغییر' }).click()
  const change = page.getByRole('dialog')
  await change.getByLabel('ایمیل جدید').fill(newEmail)
  await change.getByLabel('رمز عبور فعلی').fill(PASSWORD)
  await change.getByRole('button', { name: 'ارسال کد تأیید' }).click()

  // Step 2: the new email waits for the code; the old one still applies.
  const verify = page.getByRole('dialog', { name: 'تأیید ایمیل جدید' })
  await expect(verify).toBeVisible()
  await verify.getByRole('button', { name: 'انصراف' }).click()
  const pending = page.locator('[data-pending="EMAIL"]')
  await expect(pending).toContainText('در انتظار تأیید است')
  await expect(pending).toContainText(newEmail)
  await expect(emailRow).toContainText(account.email)
  expect(await profile()).toMatchObject({ email: account.email, pending_email: { value: newEmail } })

  // Not reserved: someone else can still start a registration with it.
  const stranger = await apiRequest.newContext({ baseURL, ignoreHTTPSErrors: true })
  const start = await stranger.post('/api/auth/register', {
    data: { name: 'کاربر دیگر', contact: newEmail },
    headers: originHeaders(baseURL),
  })
  expect(start.status(), await start.text()).toBe(201)
  await stranger.dispose()

  // Step 3: the six-digit code switches the email in one step.
  await pending.getByRole('button', { name: 'وارد کردن کد' }).click()
  await enterOtp(page)
  await verify.getByRole('button', { name: 'تأیید', exact: true }).click()
  await expect(page.getByText('ایمیل جدید تأیید شد.')).toBeVisible()
  await expect(emailRow).toContainText(newEmail)
  await expect(pending).toHaveCount(0)
  expect(await profile()).toMatchObject({ email: newEmail, pending_email: null })

  writeAccount({ ...account, email: newEmail })
})
