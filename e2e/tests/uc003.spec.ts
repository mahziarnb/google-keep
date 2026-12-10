// UC-003: the same note edited on a laptop and a phone at once; the stale
// save gets 409 and the phone keeps its text (FR-017, NFR-009).
import { devices } from '@playwright/test'

import { expect, test } from './fixtures'
import { changeNote, createNote, getNote, loginByUi, marker, searchNotes } from './helpers'

test('uc003: concurrent edit shows the conflict and loses nothing', async ({ page, account, browser, baseURL }) => {
  const title = marker('uc003')
  let note = await createNote(page, baseURL, { title, content_html: '<p>نسخه اول</p>' })
  note = await changeNote(page, baseURL, note, '', { content_html: '<p>نسخه دوم</p>' }, 'PATCH')
  note = await changeNote(page, baseURL, note, '', { content_html: '<p>نسخه سوم</p>' }, 'PATCH')
  expect(note.version).toBe(3)

  // The phone is a second device with its own session.
  const { defaultBrowserType: _, ...phoneDevice } = devices['Pixel 7']
  const phoneContext = await browser.newContext({ ...phoneDevice })
  const phone = await phoneContext.newPage()
  await loginByUi(phone, account.phone)

  // Step 1: the note is open on both devices (version 3).
  for (const device of [page, phone]) {
    await device.goto('/')
    await device.getByRole('article', { name: title }).click()
    await expect(device.getByRole('dialog', { name: 'ویرایش یادداشت' })).toBeVisible()
  }

  // Step 2: the laptop saves first; the server moves to version 4.
  const laptopBody = page.getByRole('textbox', { name: 'متن یادداشت' })
  await laptopBody.click()
  await page.keyboard.press('Control+End')
  await page.keyboard.type(' از لپ‌تاپ')
  await expect.poll(async () => (await getNote(page, note.id)).version).toBe(4)

  // Step 3: the phone saves with version 3 and gets 409 Conflict.
  const conflict = phone.waitForResponse((r) => r.url().includes(`/api/notes/${note.id}`) && r.status() === 409)
  const phoneBody = phone.getByRole('textbox', { name: 'متن یادداشت' })
  await phoneBody.click()
  await phone.keyboard.press('Control+End')
  await phone.keyboard.type(' از موبایل')
  expect((await (await conflict).json()).code).toBe('VERSION_CONFLICT')

  // Step 4: the phone shows the conflict and still has the user's text.
  const dialog = phone.getByRole('alertdialog', { name: 'این یادداشت در دستگاه دیگری تغییر کرده است' })
  await expect(dialog).toBeVisible()
  await expect(phoneBody).toContainText('نسخه سوم از موبایل')
  await dialog.getByRole('button', { name: 'ذخیره تغییرات من به‌عنوان یادداشت جدید' }).click()
  await expect(dialog).toBeHidden()

  // Expected result: neither change is lost.
  expect((await getNote(page, note.id)).content_html).toContain('نسخه سوم از لپ‌تاپ')
  await expect
    .poll(async () => (await searchNotes(page, `q=${encodeURIComponent('از موبایل')}`)).map((n) => n.content_html ?? ''))
    .toContainEqual(expect.stringContaining('نسخه سوم از موبایل'))

  await phoneContext.close()
})
