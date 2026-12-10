import { mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'

import { test as base, expect, type BrowserContext, type Page } from '@playwright/test'

const AUTH_DIR = join(import.meta.dirname, '..', '.auth')
export const STATE_FILE = join(AUTH_DIR, 'state.json')
export const ACCOUNT_FILE = join(AUTH_DIR, 'account.json')

export interface SharedAccount {
  phone: string
  /** The verified email; UC-002 replaces it and records the new one. */
  email: string
}

export function writeAccount(account: SharedAccount): void {
  mkdirSync(AUTH_DIR, { recursive: true })
  writeFileSync(ACCOUNT_FILE, JSON.stringify(account, null, 2))
}

export function readAccount(): SharedAccount {
  return JSON.parse(readFileSync(ACCOUNT_FILE, 'utf8')) as SharedAccount
}

/**
 * `page` signed in as the shared account. Tests run one at a time, and each
 * one saves the cookies back when it ends: a refresh rotates the refresh
 * token (FR-005), and the next test must not send the old one, which would
 * count as reuse and end the session (UC-004).
 */
const CSP_MARK = '[csp-violation]'

/**
 * Reports every Content-Security-Policy violation of the context's pages as a
 * console message with CSP_MARK. The `securitypolicyviolation` event is the
 * same in every engine, unlike the browsers' own console texts.
 */
async function watchCsp(context: BrowserContext, found: string[]): Promise<void> {
  context.on('console', (message) => {
    if (message.text().startsWith(CSP_MARK)) found.push(message.text())
  })
  await context.addInitScript((mark) => {
    document.addEventListener('securitypolicyviolation', (event) => {
      console.error(`${mark} ${event.violatedDirective} blocked=${event.blockedURI || 'inline'} on ${location.pathname}`)
    })
  }, CSP_MARK)
}

export const test = base.extend<{ account: SharedAccount; page: Page; cspGuard: void }>({
  /**
   * Fails a test whose pages broke the Content-Security-Policy (F-03). Runs
   * for every test and watches every context it opens, including contexts a
   * test makes itself with browser.newContext().
   */
  cspGuard: [
    async ({ browser }, use) => {
      const found: string[] = []
      const original = browser.newContext.bind(browser)
      browser.newContext = async (options) => {
        const context = await original(options)
        await watchCsp(context, found)
        return context
      }
      try {
        await use()
      } finally {
        browser.newContext = original
      }
      expect(found, 'Content-Security-Policy violations (F-03)').toEqual([])
    },
    { auto: true },
  ],
  account: async ({}, use) => {
    await use(readAccount())
  },
  // Depends on cspGuard so the shared page is watched too.
  page: async ({ browser, cspGuard: _ }, use) => {
    const context = await browser.newContext({ storageState: STATE_FILE })
    const page = await context.newPage()
    await use(page)
    await context.storageState({ path: STATE_FILE })
    await context.close()
  },
})

export { expect } from '@playwright/test'
