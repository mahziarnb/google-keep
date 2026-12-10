import { mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'

import { test as base, type Page } from '@playwright/test'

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
export const test = base.extend<{ account: SharedAccount; page: Page }>({
  account: async ({}, use) => {
    await use(readAccount())
  },
  page: async ({ browser }, use) => {
    const context = await browser.newContext({ storageState: STATE_FILE })
    const page = await context.newPage()
    await use(page)
    await context.storageState({ path: STATE_FILE })
    await context.close()
  },
})

export { expect } from '@playwright/test'
