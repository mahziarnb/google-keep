// UC-004: sending a refresh token that was already used ends the whole
// session at once (FR-005, BR-007, NFR-002).
import { request as apiRequest } from '@playwright/test'

import { expect, test } from './fixtures'
import { loginByUi, originHeaders } from './helpers'

test('uc004: reusing a spent refresh token revokes the session', async ({ page, account, browser, baseURL }) => {
  // A fresh session of its own; the shared one must survive.
  const context = await browser.newContext()
  const user = await context.newPage()
  await loginByUi(user, account.phone)
  const refreshCookie = async () => (await context.cookies()).find((c) => c.name === 'refresh_token')!.value
  const first = await refreshCookie()

  // Step 1: refresh with the first token; the server issues a second one.
  const rotated = await user.request.post('/api/auth/refresh', { headers: originHeaders(baseURL) })
  expect(rotated.status()).toBe(204)
  const second = await refreshCookie()
  expect(second).not.toBe(first)
  expect((await user.request.get('/api/auth/me')).status()).toBe(200)

  // Step 2: someone sends the first (spent) token again.
  const refreshWith = async (token: string): Promise<number> => {
    const client = await apiRequest.newContext({ baseURL, ignoreHTTPSErrors: true })
    const res = await client.post('/api/auth/refresh', {
      headers: { ...originHeaders(baseURL), Cookie: `refresh_token=${token}` },
    })
    await client.dispose()
    return res.status()
  }
  expect(await refreshWith(first)).toBe(401)

  // Step 3 / expected result: the whole session is revoked at once. Every
  // request fails with 401, even with the still-unexpired access token and
  // the newest refresh token.
  expect((await user.request.get('/api/auth/me')).status()).toBe(401)
  expect((await user.request.get('/api/notes')).status()).toBe(401)
  expect(await refreshWith(second)).toBe(401)
  await user.goto('/')
  await expect(user).toHaveURL(/\/login$/)

  // Only that session: the shared account's other session still works.
  expect((await page.request.get('/api/auth/me')).status()).toBe(200)
  await context.close()
})
