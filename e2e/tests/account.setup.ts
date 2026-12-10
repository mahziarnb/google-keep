// One shared account for UC-002, UC-003, UC-005 and UC-006 (P8-T01).
// The API allows only a few registrations and logins per IP (NFR-011,
// design document 3.3), so the run registers once here, logs in once, and
// the tests reuse the session (see fixtures.ts). UC-001 and UC-004 make
// their own registration or session because that is what they test.
import { expect, test as setup } from '@playwright/test'

import { STATE_FILE, writeAccount } from './fixtures'
import { originHeaders, PASSWORD, registerByApi, uniqueEmail, uniquePhone } from './helpers'

setup('shared account', async ({ page, baseURL }) => {
  const phone = uniquePhone()
  const email = uniqueEmail('e2e-old')
  const headers = originHeaders(baseURL)
  await registerByApi(page.request, baseURL, 'کاربر آزمون', phone)

  const login = await page.request.post('/api/auth/login', { data: { contact: phone, password: PASSWORD }, headers })
  expect(login.ok(), await login.text()).toBe(true)

  // A verified email to change later in UC-002 (FR-010).
  const add = await page.request.post('/api/profile/contacts/email', {
    data: { current_password: PASSWORD, value: email },
    headers,
  })
  expect(add.ok(), await add.text()).toBe(true)
  const verify = await page.request.post('/api/profile/contacts/email/verify', { data: { code: '123456' }, headers })
  expect(verify.ok(), await verify.text()).toBe(true)

  writeAccount({ phone, email })
  await page.context().storageState({ path: STATE_FILE })
})
