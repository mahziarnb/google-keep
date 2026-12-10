// Responsive layout, touch targets, LTR and mixed text, and basic
// accessibility (P8-T03: NFR-008, ADR-012, design review items 4, 14, 15).
// Runs in every browser project (Chromium, Firefox, WebKit, Edge).
import type { Browser, Page } from '@playwright/test'

import { expect, test } from './fixtures'
import { addLabel, createLabel, createNote, marker, phoneFor } from './helpers'

const WIDTHS = [
  { width: 360, height: 780 }, // small phone
  { width: 768, height: 1024 }, // tablet, icon rail
  { width: 1023, height: 768 }, // tablet landscape, last width with the rail
  { width: 1280, height: 800 }, // desktop, full sidebar
]
const APP_PAGES = ['/', '/archive', '/trash', '/search?q=e2e', '/profile']
const AUTH_PAGES = ['/login', '/register']
// The touch-target check also covers the recovery page's "back to login" link (UI-T01).
const TOUCH_AUTH_PAGES = [...AUTH_PAGES, '/recovery']

/** Page width beyond the window: a horizontal scroll bar. */
async function overflowX(page: Page): Promise<number> {
  return page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)
}

/**
 * Visible controls smaller than 44px on a phone (ADR-012). Text fields are
 * left out. Links inside a sentence are measured by height only: they are as
 * wide as their text (UI-T01: they used to be about 20px tall).
 */
async function smallTargets(page: Page): Promise<string[]> {
  return page.evaluate(() => {
    const sel = 'button, a[href], select, [role=button], [role=checkbox], [role=menuitem], [role=option], [role=tab], [role=radio], input[type=checkbox], input[type=radio]'
    const out: string[] = []
    for (const el of Array.from(document.querySelectorAll<HTMLElement>(sel))) {
      // A checkbox inside a <label> is tapped through its whole row (the label picker).
      const box = el.tagName === 'INPUT' ? (el.closest('label') ?? el) : el
      const r = box.getBoundingClientRect()
      if (r.width === 0 || r.height === 0 || getComputedStyle(el).visibility === 'hidden') continue
      if (el.closest('[aria-hidden="true"], [inert]')) continue
      const inline = el.tagName === 'A' && el.parentElement?.closest('p')
      if ((!inline && r.width < 44) || r.height < 44) {
        const name = el.getAttribute('aria-label') || el.textContent?.trim().slice(0, 30) || el.tagName
        out.push(`${name} ${Math.round(r.width)}x${Math.round(r.height)}`)
      }
    }
    return out
  })
}

/** Controls without an accessible name, images without alt, and fields without a label. */
async function unnamed(page: Page): Promise<string[]> {
  return page.evaluate(() => {
    const out: string[] = []
    const visible = (el: Element) => {
      const r = el.getBoundingClientRect()
      return r.width > 0 && r.height > 0 && !el.closest('[aria-hidden="true"]')
    }
    for (const el of Array.from(document.querySelectorAll<HTMLElement>('button, a[href], [role=button], [role=menuitem], [role=checkbox]'))) {
      if (!visible(el)) continue
      const name = el.getAttribute('aria-label') || el.getAttribute('aria-labelledby') || el.textContent?.trim() || el.getAttribute('title')
      if (!name) out.push(`${el.tagName.toLowerCase()} ${el.outerHTML.slice(0, 80)}`)
    }
    for (const img of Array.from(document.querySelectorAll('img'))) {
      if (visible(img) && !img.hasAttribute('alt')) out.push(`img ${img.outerHTML.slice(0, 80)}`)
    }
    for (const field of Array.from(document.querySelectorAll<HTMLInputElement>('input:not([type=hidden]), textarea, select'))) {
      if (!visible(field) && field.type !== 'file') continue
      if (field.type === 'file') continue
      const labelled = field.getAttribute('aria-label') || field.getAttribute('aria-labelledby') || field.labels?.length
      if (!labelled) out.push(`field ${field.outerHTML.slice(0, 80)}`)
    }
    return out
  })
}

async function phonePage(browser: Browser, browserName: string, baseURL: string | undefined, storageState?: string): Promise<Page> {
  const context = await browser.newContext({ ...phoneFor(browserName), baseURL, ignoreHTTPSErrors: true, locale: 'fa-IR', storageState })
  return context.newPage()
}

test('nfr008: no horizontal scroll from phone to desktop width', async ({ page, browser, baseURL }) => {
  test.setTimeout(180_000)
  await createNote(page, baseURL, { title: `${marker('wide')} عنوانی بلند برای آزمودن شکستن خط در کارت‌ها`, content_html: '<p>https://example.com/a/very/long/address/without/any/space/inside/it/at/all</p>' })
  for (const size of WIDTHS) {
    await page.setViewportSize(size)
    for (const path of APP_PAGES) {
      await page.goto(path)
      await page.waitForLoadState('networkidle')
      expect(await overflowX(page), `${path} at ${size.width}px`).toBeLessThanOrEqual(0)
    }
  }
  const anon = await browser.newContext({ baseURL, ignoreHTTPSErrors: true })
  const guest = await anon.newPage()
  for (const size of WIDTHS) {
    await guest.setViewportSize(size)
    for (const path of AUTH_PAGES) {
      await guest.goto(path)
      await guest.waitForLoadState('networkidle')
      expect(await overflowX(guest), `${path} at ${size.width}px`).toBeLessThanOrEqual(0)
    }
  }
  await anon.close()
})

test('nfr008: sidebar is full, an icon rail or a drawer by width', async ({ page }) => {
  const nav = page.getByRole('navigation', { name: 'منوی اصلی' })
  await page.setViewportSize({ width: 1280, height: 800 })
  await page.goto('/')
  await expect(nav.getByText('آرشیو', { exact: true })).toBeVisible()
  await page.setViewportSize({ width: 900, height: 800 })
  await expect(nav.getByRole('link', { name: 'آرشیو' })).toBeVisible()
  expect(Math.round((await nav.boundingBox())!.width)).toBe(72)
  await page.setViewportSize({ width: 390, height: 844 })
  await expect(nav).toBeHidden()
  await page.getByRole('button', { name: 'منو', exact: true }).click()
  await expect(page.getByRole('navigation', { name: 'منوی اصلی' }).getByRole('link', { name: 'آرشیو' })).toBeVisible()
})

test('nfr008: touch targets are at least 44px on a phone', async ({ page, browser, browserName, baseURL }, testInfo) => {
  test.setTimeout(120_000)
  const tag = marker('touch')
  const note = await createNote(page, baseURL, { title: tag, content_html: '<p>متن</p>' })
  // A label, so the editor shows its chip and the × that unlinks it (UI-T01).
  await addLabel(page, baseURL, note.id, await createLabel(page, baseURL, tag))
  await createNote(page, baseURL, { note_type: 'CHECKLIST', title: `${tag}-c`, items: [{ text: 'یک' }, { text: 'دو', is_checked: true }] })
  await page.context().storageState({ path: testInfo.outputPath('state.json') })
  const phone = await phonePage(browser, browserName, baseURL, testInfo.outputPath('state.json'))
  const problems: string[] = []
  const check = async (where: string) => {
    for (const s of await smallTargets(phone)) problems.push(`${where}: ${s}`)
  }
  for (const path of APP_PAGES) {
    await phone.goto(path)
    await phone.waitForLoadState('networkidle')
    await check(path)
  }
  await phone.goto('/')
  await phone.getByRole('button', { name: 'منو', exact: true }).click()
  await check('drawer')
  await phone.getByRole('button', { name: 'ویرایش برچسب‌ها' }).click()
  await expect(phone.getByRole('dialog')).toBeVisible()
  await check('labels dialog')
  await phone.keyboard.press('Escape')

  const card = phone.getByRole('article', { name: tag, exact: true })
  await card.getByRole('button', { name: 'گزینه‌های یادداشت' }).click()
  await check('card menu')
  await phone.keyboard.press('Escape')

  await card.click()
  const editor = phone.getByRole('dialog')
  await expect(editor.getByRole('textbox', { name: 'عنوان یادداشت' })).toBeVisible()
  await check('editor')
  await editor.getByRole('button', { name: 'رنگ', exact: true }).click()
  await check('editor colours')
  await phone.keyboard.press('Escape')
  await editor.getByRole('button', { name: 'گزینه‌های بیشتر' }).last().click()
  await check('editor menu')
  await phone.keyboard.press('Escape')
  await editor.getByRole('button', { name: 'برچسب', exact: true }).click()
  await check('label picker')
  await phone.getByRole('button', { name: 'تمام' }).click()

  await phone.goto('/')
  await phone.getByRole('article', { name: `${tag}-c`, exact: true }).click()
  await expect(phone.getByRole('textbox', { name: 'مورد جدید' })).toBeVisible()
  await check('checklist editor')
  await phone.context().close()

  const guest = await phonePage(browser, browserName, baseURL)
  for (const path of TOUCH_AUTH_PAGES) {
    await guest.goto(path)
    await guest.waitForLoadState('networkidle')
    for (const s of await smallTargets(guest)) problems.push(`${path}: ${s}`)
  }
  await guest.context().close()
  expect(problems).toEqual([])
})

test('nfr008: the phone + button leaves the last cards uncovered', async ({ page, browser, browserName, baseURL }, testInfo) => {
  const tag = marker('fab')
  for (let i = 0; i < 6; i++) await createNote(page, baseURL, { title: `${tag}-${i}`, content_html: '<p>متن</p>' })
  await page.context().storageState({ path: testInfo.outputPath('state.json') })
  const phone = await phonePage(browser, browserName, baseURL, testInfo.outputPath('state.json'))
  await phone.goto('/')
  await phone.waitForLoadState('networkidle')
  await phone.evaluate(() => window.scrollTo(0, document.documentElement.scrollHeight))
  const fab = (await phone.getByRole('button', { name: 'یادداشت جدید' }).boundingBox())!
  const covered = await phone.evaluate((f) => {
    return Array.from(document.querySelectorAll('article')).filter((a) => {
      const r = a.getBoundingClientRect()
      return r.bottom > f.y && r.top < f.y + f.height && r.left < f.x + f.width && r.right > f.x
    }).length
  }, fab)
  expect(covered).toBe(0)
  await phone.context().close()
})

test('nfr008: mixed Persian and English text keeps each line in order', async ({ page, baseURL }) => {
  const tag = marker('bidi')
  await createNote(page, baseURL, {
    title: `${tag} Meeting notes`,
    content_html: '<p>Call Ali at 10:30 درباره پروژه</p><p>جلسه با team در https://example.com ساعت 10:30</p>',
  })
  await page.goto('/')
  const card = page.getByRole('article', { name: `${tag} Meeting notes`, exact: true })
  const bidi = await card.evaluate((el) =>
    [el.querySelector('h3'), ...Array.from(el.querySelectorAll('.note-html p'))].map((n) => n && getComputedStyle(n).unicodeBidi),
  )
  expect(bidi).toEqual(['plaintext', 'plaintext', 'plaintext'])
  // A line that starts in English is laid out left to right, so it starts at the card's left edge.
  const [en, fa] = await card.locator('.note-html p').evaluateAll((ps) =>
    ps.map((p) => {
      const range = document.createRange()
      range.selectNodeContents(p)
      const text = range.getBoundingClientRect()
      const box = p.getBoundingClientRect()
      return { left: text.left - box.left, right: box.right - text.right }
    }),
  )
  expect(en.left).toBeLessThan(2)
  expect(fa.right).toBeLessThan(2)

  await card.click()
  const body = page.locator('.note-body p').first()
  await expect(body).toHaveCSS('unicode-bidi', 'plaintext')
  await expect(page.getByRole('textbox', { name: 'عنوان یادداشت' })).toHaveCSS('unicode-bidi', 'plaintext')
})

test('nfr008: email and phone fields are typed left to right', async ({ browser, baseURL }) => {
  const anon = await browser.newContext({ baseURL, ignoreHTTPSErrors: true })
  const guest = await anon.newPage()
  await guest.goto('/login')
  const contact = guest.getByLabel('ایمیل یا شماره موبایل')
  await expect(contact).toHaveAttribute('dir', 'ltr')
  await expect(contact).toHaveCSS('text-align', 'left')
  await expect(guest.getByLabel('رمز عبور', { exact: true })).toHaveAttribute('dir', 'ltr')
  await anon.close()
})

test('a11y: Persian rtl pages with named controls, labelled fields and image alt', async ({ page, browser, baseURL }) => {
  const tag = marker('a11y')
  await createNote(page, baseURL, { title: tag, content_html: '<p>متن</p>' })
  const problems: string[] = []
  for (const path of APP_PAGES) {
    await page.goto(path)
    await page.waitForLoadState('networkidle')
    for (const p of await unnamed(page)) problems.push(`${path}: ${p}`)
  }
  await page.goto('/')
  await expect(page.locator('html')).toHaveAttribute('lang', 'fa')
  await expect(page.locator('html')).toHaveAttribute('dir', 'rtl')
  await expect(page.getByRole('main')).toHaveCount(1)
  await page.getByRole('article', { name: tag, exact: true }).click()
  await expect(page.getByRole('dialog')).toBeVisible()
  for (const p of await unnamed(page)) problems.push(`editor: ${p}`)
  // Keyboard: Escape closes the editor and focus does not get lost.
  await page.keyboard.press('Escape')
  await expect(page.getByRole('dialog')).toHaveCount(0)
  expect(await page.evaluate(() => document.activeElement && document.activeElement !== document.body)).toBe(true)

  const anon = await browser.newContext({ baseURL, ignoreHTTPSErrors: true })
  const guest = await anon.newPage()
  for (const path of AUTH_PAGES) {
    await guest.goto(path)
    await guest.waitForLoadState('networkidle')
    for (const p of await unnamed(guest)) problems.push(`${path}: ${p}`)
  }
  await anon.close()
  expect(problems).toEqual([])
})
