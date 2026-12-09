// Editing session (P5-T11): FR-015, FR-016, BR-011, BR-016, ADR-013,
// design document 4.4 and 4.5.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { ApiError } from '../api'
import type { Note, NoteContent } from '../notes'
import { NoteSession, SAVE_DELAY_MS, SAVE_MAX_WAIT_MS, hasContent, type SessionApi } from '../noteSession'

function note(overrides: Partial<Note> = {}): Note {
  return {
    id: 'n1',
    note_type: 'TEXT',
    title: 'عنوان',
    content_html: '<p>متن</p>',
    color_code: 'DEFAULT',
    is_pinned: false,
    status: 'ACTIVE',
    version: 1,
    created_at: '2026-12-09T00:00:00Z',
    updated_at: '2026-12-09T00:00:00Z',
    items: [],
    ...overrides,
  }
}

interface Calls {
  create: NoteContent[]
  save: { version: number; content: NoteContent; firstSave: boolean; keepalive: boolean }[]
  trash: { version: number; keepalive: boolean }[]
  flush: number
}

function fakeApi(opts: { failSave?: () => boolean; slowSave?: boolean } = {}) {
  const calls: Calls = { create: [], save: [], trash: [], flush: 0 }
  let release: (() => void)[] = []
  const api: SessionApi = {
    createNote: vi.fn(async (content: NoteContent) => {
      calls.create.push(content)
      return note({ id: 'new1', title: content.title, content_html: content.content_html ?? null, version: 1 })
    }),
    saveNote: vi.fn(async (n: Note, content: NoteContent, firstSave: boolean, keepalive = false) => {
      calls.save.push({ version: n.version, content, firstSave, keepalive })
      if (opts.slowSave) await new Promise<void>((r) => release.push(r))
      if (opts.failSave?.()) throw new ApiError(503, 'SERVICE_UNAVAILABLE', null)
      return { ...n, ...content, version: n.version + 1 } as Note
    }),
    trashEmptiedNote: vi.fn(async (n: Note, keepalive = false) => {
      calls.trash.push({ version: n.version, keepalive })
      return { ...n, status: 'TRASHED', version: n.version + 1 } as Note
    }),
    flushVersions: vi.fn(async () => {
      calls.flush += 1
      return { created: true }
    }),
  }
  const releaseAll = () => {
    const r = release
    release = []
    r.forEach((f) => f())
  }
  return { api, calls, releaseAll }
}

beforeEach(() => {
  vi.useFakeTimers()
})
afterEach(() => {
  vi.useRealTimers()
})

describe('auto-save timing (ADR-013)', () => {
  it('test_fr016_saves_one_second_after_typing_stops', async () => {
    const { api, calls } = fakeApi()
    const s = new NoteSession(note(), undefined, api)
    s.change({ title: 'عنوان', html: '<p>متن تازه</p>' })
    await vi.advanceTimersByTimeAsync(SAVE_DELAY_MS - 1)
    expect(calls.save).toHaveLength(0)
    await vi.advanceTimersByTimeAsync(1)
    expect(calls.save).toHaveLength(1)
    expect(s.status.value).toBe('saved')
  })

  it('test_fr016_saves_at_most_every_five_seconds_while_typing', async () => {
    const { api, calls } = fakeApi()
    const s = new NoteSession(note(), undefined, api)
    for (let t = 0; t < SAVE_MAX_WAIT_MS; t += 500) {
      s.change({ title: 'عنوان', html: `<p>متن ${t}</p>` })
      await vi.advanceTimersByTimeAsync(500)
    }
    expect(calls.save).toHaveLength(1)
  })

  it('test_fr016_no_save_when_nothing_changed', async () => {
    const { api, calls } = fakeApi()
    const s = new NoteSession(note(), undefined, api)
    s.change({ title: '  عنوان ', html: '<p>متن</p>' })
    await vi.advanceTimersByTimeAsync(SAVE_MAX_WAIT_MS)
    expect(calls.save).toHaveLength(0)
  })
})

describe('saving', () => {
  it('test_fr015_new_note_created_on_first_valid_save_only', async () => {
    const { api, calls } = fakeApi()
    const saved: Note[] = []
    const s = new NoteSession(null, (n) => saved.push(n), api)
    s.change({ title: '   ', html: null })
    await vi.advanceTimersByTimeAsync(SAVE_MAX_WAIT_MS)
    expect(calls.create).toHaveLength(0)
    s.change({ title: 'خرید', html: null })
    await vi.advanceTimersByTimeAsync(SAVE_DELAY_MS)
    expect(calls.create).toEqual([{ title: 'خرید', content_html: null }])
    s.change({ title: 'خرید', html: '<p>نان</p>' })
    await vi.advanceTimersByTimeAsync(SAVE_DELAY_MS)
    expect(calls.create).toHaveLength(1)
    expect(calls.save).toHaveLength(1)
    expect(saved.map((n) => n.id)).toEqual(['new1', 'new1'])
  })

  it('test_br016_first_save_in_session_sent_once', async () => {
    const { api, calls } = fakeApi()
    const s = new NoteSession(note(), undefined, api)
    s.change({ title: 'عنوان', html: '<p>یک</p>' })
    await s.saveNow()
    s.change({ title: 'عنوان', html: '<p>دو</p>' })
    await s.saveNow()
    expect(calls.save.map((c) => c.firstSave)).toEqual([true, false])
    expect(calls.save.map((c) => c.version)).toEqual([1, 2])
  })

  it('test_br011_emptied_note_is_never_sent', async () => {
    const { api, calls } = fakeApi()
    const s = new NoteSession(note(), undefined, api)
    s.change({ title: '', html: null })
    await vi.advanceTimersByTimeAsync(SAVE_MAX_WAIT_MS)
    expect(calls.save).toHaveLength(0)
  })

  it('test_fr016_one_request_at_a_time_with_new_version', async () => {
    const { api, calls, releaseAll } = fakeApi({ slowSave: true })
    const s = new NoteSession(note(), undefined, api)
    s.change({ title: 'عنوان', html: '<p>یک</p>' })
    const first = s.saveNow()
    await vi.advanceTimersByTimeAsync(0)
    s.change({ title: 'عنوان', html: '<p>دو</p>' })
    const second = s.saveNow()
    await vi.advanceTimersByTimeAsync(0)
    expect(calls.save).toHaveLength(1)
    releaseAll()
    await vi.advanceTimersByTimeAsync(0)
    releaseAll()
    await Promise.all([first, second])
    expect(calls.save.map((c) => [c.version, c.content.content_html])).toEqual([
      [1, '<p>یک</p>'],
      [2, '<p>دو</p>'],
    ])
  })

  it('test_fr016_failed_save_shows_error_and_retry_works', async () => {
    let fail = true
    const { api } = fakeApi({ failSave: () => fail })
    const s = new NoteSession(note(), undefined, api)
    s.change({ title: 'عنوان', html: '<p>تازه</p>' })
    await vi.advanceTimersByTimeAsync(SAVE_DELAY_MS)
    expect(s.status.value).toBe('error')
    expect(s.errorCode.value).toBe('SERVICE_UNAVAILABLE')
    fail = false
    expect(await s.saveNow()).toBe(true)
    expect(s.status.value).toBe('saved')
  })

  it('test_fr015_checklist_saves_title_only', async () => {
    const { api, calls } = fakeApi()
    const s = new NoteSession(note({ note_type: 'CHECKLIST', content_html: null }), undefined, api)
    s.change({ title: 'خرید', html: null })
    await s.saveNow()
    expect(calls.save[0]?.content).toEqual({ title: 'خرید' })
  })
})

describe('leaving (FR-015, BR-016)', () => {
  it('test_fr015_empty_new_note_is_discarded', async () => {
    const { api, calls } = fakeApi()
    const s = new NoteSession(null, undefined, api)
    s.change({ title: ' ', html: null })
    expect(await s.close()).toEqual({ kind: 'discarded' })
    expect(calls.create).toHaveLength(0)
  })

  it('test_fr015_emptied_note_moves_to_trash', async () => {
    const { api, calls } = fakeApi()
    const s = new NoteSession(note(), undefined, api)
    s.change({ title: '', html: null })
    const result = await s.close()
    expect(result.kind).toBe('trashed')
    expect(calls.trash).toEqual([{ version: 1, keepalive: false }])
    expect(calls.save).toHaveLength(0)
  })

  it('test_br016_close_saves_rest_then_flushes', async () => {
    const { api, calls } = fakeApi()
    const s = new NoteSession(note(), undefined, api)
    s.change({ title: 'عنوان', html: '<p>آخر</p>' })
    const result = await s.close()
    expect(result.kind).toBe('kept')
    expect(calls.save).toHaveLength(1)
    expect(calls.flush).toBe(1)
  })

  it('test_br016_no_flush_when_nothing_saved', async () => {
    const { api, calls } = fakeApi()
    const s = new NoteSession(note(), undefined, api)
    expect((await s.close()).kind).toBe('kept')
    expect(calls.flush).toBe(0)
  })

  it('test_fr016_close_fails_when_last_save_fails', async () => {
    const { api, calls } = fakeApi({ failSave: () => true })
    const s = new NoteSession(note(), undefined, api)
    s.change({ title: 'عنوان', html: '<p>آخر</p>' })
    expect(await s.close()).toEqual({ kind: 'failed', code: 'SERVICE_UNAVAILABLE' })
    expect(calls.flush).toBe(0)
  })

  it('test_fr016_pagehide_sends_rest_with_keepalive', async () => {
    const { api, calls } = fakeApi()
    const s = new NoteSession(note(), undefined, api)
    s.change({ title: 'عنوان', html: '<p>آخر</p>' })
    s.leaveNow()
    await vi.advanceTimersByTimeAsync(SAVE_MAX_WAIT_MS)
    expect(calls.save).toHaveLength(1)
    expect(calls.save[0]?.keepalive).toBe(true)
  })

  it('test_fr015_pagehide_trashes_emptied_note', async () => {
    const { api, calls } = fakeApi()
    const s = new NoteSession(note(), undefined, api)
    s.change({ title: '', html: null })
    s.leaveNow()
    expect(calls.trash).toEqual([{ version: 1, keepalive: true }])
  })
})

describe('hasContent (BR-011)', () => {
  it('test_br011_title_or_body_counts', () => {
    expect(hasContent({ title: '  ', html: null })).toBe(false)
    expect(hasContent({ title: 'x', html: null })).toBe(true)
    expect(hasContent({ title: '', html: '<p>x</p>' })).toBe(true)
  })
})
