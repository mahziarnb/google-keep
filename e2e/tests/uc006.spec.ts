// UC-006: unpin, archive, trash, restore to the archive, and downloading an
// earlier text version (FR-020, FR-022, FR-030 to FR-032, BR-014, BR-017).
import { readFileSync } from 'node:fs'

import { expect, test } from './fixtures'
import { changeNote, createNote, getNote, marker } from './helpers'

test('uc006: pin, archive, trash, restore and version download', async ({ page, baseURL }) => {
  const tag = marker('uc006')
  await createNote(page, baseURL, { title: `${tag} دیگری`, content_html: '<p>یادداشت دیگر</p>' })
  let note = await createNote(page, baseURL, { title: tag, content_html: '<p>متن نخست</p>' })
  // Two editing sessions leave two earlier text versions (BR-016).
  for (const text of ['متن دوم', 'متن سوم']) {
    note = await changeNote(page, baseURL, note, '', { content_html: `<p>${text}</p>`, first_save_in_session: true }, 'PATCH')
  }
  note = await changeNote(page, baseURL, note, '/pin')
  const editedAt = (await getNote(page, note.id)).updated_at

  // Step 1: unpin; the note goes to the top of Others without a new updated_at.
  await page.goto('/')
  const pinned = page.getByRole('region', { name: 'پین‌شده' })
  const card = page.getByRole('article', { name: tag, exact: true })
  await expect(pinned.getByRole('article', { name: tag, exact: true })).toBeVisible()
  await card.hover()
  await card.getByRole('button', { name: 'برداشتن پین' }).click()
  await expect(page.getByRole('region', { name: 'پین‌شده' })).toHaveCount(0)
  await expect(page.getByRole('article').first()).toHaveAccessibleName(tag)
  let fresh = await getNote(page, note.id)
  expect(fresh.is_pinned).toBe(false)
  expect(fresh.updated_at).toBe(editedAt)

  // ... then archive it: ARCHIVED and not pinned.
  await card.hover()
  await card.getByRole('button', { name: 'آرشیو', exact: true }).click()
  await expect(page.getByText('یادداشت آرشیو شد')).toBeVisible()
  await expect(card).toHaveCount(0)
  fresh = await getNote(page, note.id)
  expect(fresh).toMatchObject({ status: 'ARCHIVED', is_pinned: false })

  // Step 2: from the archive to the trash.
  await page.goto('/archive')
  await card.hover()
  await card.getByRole('button', { name: 'گزینه‌های بیشتر' }).click()
  await page.getByRole('menuitem', { name: 'انتقال به سطل زباله' }).click()
  await expect(card).toHaveCount(0)
  expect((await getNote(page, note.id)).status).toBe('TRASHED')

  // Step 3: restore before 7 days; it goes back to the archive, unpinned.
  await page.goto('/trash')
  await card.hover()
  await card.getByRole('button', { name: 'بازیابی' }).click()
  await expect(page.getByText('یادداشت بازیابی شد')).toBeVisible()
  expect(await getNote(page, note.id)).toMatchObject({ status: 'ARCHIVED', is_pinned: false })
  await page.goto('/archive')
  await expect(card).toBeVisible()

  // Step 4: download an earlier text version as .txt from the history.
  await card.click()
  const editor = page.getByRole('dialog', { name: 'ویرایش یادداشت' })
  await editor.getByRole('button', { name: 'گزینه‌های بیشتر' }).first().click()
  await page.getByRole('menuitem', { name: 'تاریخچه نسخه‌ها' }).click()
  const history = page.getByRole('dialog', { name: 'تاریخچه نسخه‌ها' })
  const versions = history.getByRole('list', { name: 'نسخه‌ها' }).getByRole('listitem')
  // The current version first (no download), then the two earlier ones, newest first.
  await expect(versions).toHaveCount(3)
  await expect(versions.first()).toContainText('نسخه فعلی')
  const download = page.waitForEvent('download')
  await versions.last().getByRole('button', { name: /^دانلود نسخه/ }).click()
  const file = await download
  expect(file.suggestedFilename()).toMatch(/\.txt$/)
  const text = readFileSync(await file.path(), 'utf8')
  expect(text).toContain('متن نخست')
  expect(text).toContain(tag)

  // Expected result: the archived state is kept and the current note is unchanged.
  expect(await getNote(page, note.id)).toMatchObject({
    status: 'ARCHIVED',
    is_pinned: false,
    content_html: '<p>متن سوم</p>',
  })
})
