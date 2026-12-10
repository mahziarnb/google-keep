// End-to-end tests for UC-001 to UC-006 (P8-T01, ADR-010, ADR-011).
// They drive the real stack behind Caddy (Development Compose by default),
// so the browser, cookies, CSRF Origin check and API are all exercised.
// Run: from e2e/, `npm test` (or scripts/e2e from the repository root).
import { defineConfig, devices } from '@playwright/test'

const baseURL = process.env.E2E_BASE_URL ?? 'https://localhost'

export default defineConfig({
  testDir: './tests',
  // One at a time: every test creates accounts, and the API rate limits
  // registrations and logins per IP (NFR-011).
  workers: 1,
  fullyParallel: false,
  forbidOnly: !!process.env.CI,
  retries: 0,
  timeout: 60_000,
  expect: { timeout: 10_000 },
  reporter: [['list']],
  use: {
    baseURL,
    // Caddy's local CA in Development; a real certificate in Production.
    ignoreHTTPSErrors: true,
    locale: 'fa-IR',
    timezoneId: 'Asia/Tehran',
    trace: 'retain-on-failure',
  },
  // NFR-008: Chrome, Firefox, Edge and Safari. Safari is WebKit here (D-09);
  // Edge is the Edge installed on the machine. scripts/e2e runs one browser
  // at a time and restarts the api in between (rate limits, A-44).
  projects: [
    { name: 'setup', testMatch: /account\.setup\.ts/ },
    { name: 'chromium', use: { ...devices['Desktop Chrome'] }, dependencies: ['setup'] },
    { name: 'firefox', use: { ...devices['Desktop Firefox'] }, dependencies: ['setup'] },
    { name: 'webkit', use: { ...devices['Desktop Safari'] }, dependencies: ['setup'] },
    { name: 'edge', use: { ...devices['Desktop Edge'], channel: 'msedge' }, dependencies: ['setup'] },
  ],
})
