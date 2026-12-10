// UC-005: a hashtag that picks a label, checklist <-> text conversion, and a
// combined search (FR-024, FR-028, FR-029, BR-012, BR-021, BR-022).
import { expect, test } from './fixtures'
import { addLabel, changeNote, createLabel, createNote, getNote, marker, type NoteOut } from './helpers'

test('uc005: hashtag, checklist round trip and combined filters', async ({ page, baseURL }) => {
  const work = await createLabel(page, baseURL, 'کار')
  const personal = await createLabel(page, baseURL, 'شخصی')
  const tag = marker('uc005')
  const note = await createNote(page, baseURL, {
    title: tag,
    content_html: '<p>خرید نان</p><p>تماس با علی</p><p>ارسال گزارش</p>',
  })

  // Step 1: #کار in a text note, then the label from the suggestions.
  await page.goto('/')
  await page.getByRole('article', { name: tag }).click()
  const editor = page.getByRole('dialog', { name: 'ویرایش یادداشت' })
  const body = editor.getByRole('textbox', { name: 'متن یادداشت' })
  await body.click()
  await page.keyboard.press('Control+End')
  await page.keyboard.press('Enter')
  await page.keyboard.type('#کا')
  const suggestions = page.getByRole('listbox', { name: 'پیشنهاد برچسب' })
  await suggestions.getByRole('option', { name: 'کار', exact: true }).click()
  await expect.poll(async () => (await getNote(page, note.id)).labels.map((l) => l.name)).toEqual(['کار'])

  // ... then to a checklist, and two items ticked.
  const more = editor.getByRole('button', { name: 'گزینه‌های بیشتر' }).first()
  await more.click()
  await page.getByRole('menuitem', { name: 'تبدیل به چک‌لیست' }).click()
  await editor.getByRole('checkbox', { name: 'خرید نان' }).click()
  await editor.getByRole('checkbox', { name: 'تماس با علی' }).click()
  await expect
    .poll(async () => (await getNote(page, note.id)).items.filter((i) => i.is_checked).map((i) => i.text))
    .toEqual(['خرید نان', 'تماس با علی'])

  // Step 2: back to text; ticked items go to the end and the checklist is gone.
  await more.click()
  await page.getByRole('menuitem', { name: 'تبدیل به یادداشت متنی' }).click()
  await expect(editor.getByRole('checkbox')).toHaveCount(0)
  await expect.poll(async () => (await getNote(page, note.id)).note_type).toBe('TEXT')
  const text = await getNote(page, note.id)
  expect(text.items).toEqual([])
  const lines = [...text.content_html!.matchAll(/<p>(.*?)<\/p>/g)].map((m) => m[1])
  expect(lines.slice(-2)).toEqual(['خرید نان', 'تماس با علی'])
  expect(lines).toContain('ارسال گزارش')
  // The hashtag and the label stay independent of the conversion (BR-021).
  expect(text.labels.map((l) => l.name)).toEqual(['کار'])
  await editor.getByRole('button', { name: 'بستن' }).click()

  // Step 3: STORM + labels «کار» and «شخصی» + «has a link».
  const make = async (title: string, color: string, link: boolean, labels: string[]): Promise<NoteOut> => {
    let n = await createNote(page, baseURL, {
      title: `${tag} ${title}`,
      content_html: link ? '<p>ببینید https://example.com/doc</p>' : '<p>بدون نشانی</p>',
    })
    if (color !== 'DEFAULT') n = await changeNote(page, baseURL, n, '/color', { color_code: color })
    for (const id of labels) await addLabel(page, baseURL, n.id, id)
    return n
  }
  await make('الف', 'STORM', true, [work])
  await make('ب', 'STORM', false, [work]) // no link
  await make('ج', 'DEFAULT', true, [work]) // another colour
  await make('د', 'STORM', true, []) // no label
  await make('ه', 'STORM', true, [personal, work])

  await page.goto(`/search?q=${encodeURIComponent(tag)}`)
  const filter = (row: string) => page.getByRole('group', { name: row, exact: true })
  await filter('نوع').getByRole('button', { name: 'لینک' }).click()
  await filter('برچسب').getByRole('button', { name: 'کار', exact: true }).click()
  await filter('برچسب').getByRole('button', { name: 'شخصی', exact: true }).click()
  await filter('رنگ').getByRole('button', { name: 'طوفانی' }).click()
  await expect(page).toHaveURL(/type=LINK/)

  // Expected result: same colour, a link, at least one of the two labels,
  // newest edit first.
  const results = page.getByRole('article')
  await expect(results).toHaveCount(2)
  await expect(results.nth(0)).toHaveAccessibleName(`${tag} ه`)
  await expect(results.nth(1)).toHaveAccessibleName(`${tag} الف`)
})
