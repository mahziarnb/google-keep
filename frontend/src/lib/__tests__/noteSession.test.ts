// Editing session (P5-T11, P5-T12): FR-015, FR-016, FR-017, BR-011,
// BR-016, ADR-013, design document 4.4 to 4.6.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { ApiError } from '../api'
import type { NoteDraft } from '../drafts'
import type { Note, NoteContent } from '../notes'
import {
  NoteSession,
  SAVE_DELAY_MS,
  SAVE_MAX_WAIT_MS,
  hasContent,
  type SessionApi,
  type SessionOptions,
} from '../noteSession'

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
  convert: string[]
  images: string[]
}

interface FakeOptions {
  failSave?: () => boolean
  slowSave?: boolean
  /** Throw this from saveNote instead. */
  saveError?: () => ApiError | null
  /** Throw this from the image calls. */
  imageError?: () => ApiError | null
  /** What GET /notes/{id} returns (or throws). */
  server?: () => Note | ApiError
}

function fakeApi(opts: FakeOptions = {}) {
  const calls: Calls = { create: [], save: [], trash: [], flush: 0, convert: [], images: [] }
  const drafts = new Map<string, NoteDraft>()
  let release: (() => void)[] = []
  let itemSeq = 0
  // The server stores sent items in the order sent (A-33); new ones get ids.
  const stored = (content: NoteContent) =>
    content.items?.map((i, n) => ({ id: i.id ?? `s${++itemSeq}`, text: i.text, is_checked: i.is_checked, sort_order: n }))
  const api: SessionApi = {
    createNote: vi.fn(async (content: NoteContent) => {
      calls.create.push(content)
      const items = stored(content)
      return note({
        id: 'new1',
        title: content.title,
        content_html: content.content_html ?? null,
        version: 1,
        ...(items ? { note_type: 'CHECKLIST', items } : {}),
      })
    }),
    saveNote: vi.fn(async (n: Note, content: NoteContent, firstSave: boolean, keepalive = false) => {
      calls.save.push({ version: n.version, content, firstSave, keepalive })
      if (opts.slowSave) await new Promise<void>((r) => release.push(r))
      if (opts.failSave?.()) throw new ApiError(503, 'SERVICE_UNAVAILABLE', null)
      const err = opts.saveError?.()
      if (err) throw err
      const items = stored(content)
      return { ...n, ...content, ...(items ? { items } : {}), version: n.version + 1 } as Note
    }),
    uploadImage: vi.fn(async (n: Note, file: File) => {
      calls.images.push(`upload:${file.name}:${n.version}`)
      const err = opts.imageError?.()
      if (err) throw err
      const images = [...(n.images ?? []), { id: `img${calls.images.length}`, mime_type: file.type, size_bytes: file.size }]
      return { ...n, images, version: n.version + 1 } as Note
    }),
    createNoteWithImage: vi.fn(async (content: NoteContent, file: File) => {
      calls.images.push(`create:${file.name}:${content.title}`)
      const err = opts.imageError?.()
      if (err) throw err
      return note({
        id: 'new1',
        title: content.title,
        content_html: content.content_html ?? null,
        images: [{ id: 'img0', mime_type: file.type, size_bytes: file.size }],
      })
    }),
    deleteImage: vi.fn(async (n: Note, imageId: string) => {
      calls.images.push(`delete:${imageId}:${n.version}`)
      return { ...n, images: (n.images ?? []).filter((i) => i.id !== imageId), version: n.version + 1 } as Note
    }),
    setColor: vi.fn(async (n: Note, color: Note['color_code']) => {
      calls.images.push(`color:${color}:${n.version}`)
      return { ...n, color_code: color, version: n.version + 1 } as Note
    }),
    setNoteLabel: vi.fn(async (noteId: string, labelId: string, linked: boolean) => {
      calls.images.push(`label:${labelId}:${linked}`)
      // Links leave the version as it is (A-36).
      return note({ id: noteId, version: 2, labels: linked ? [{ id: labelId, name: labelId }] : [] })
    }),
    convertNote: vi.fn(async (n: Note, to: 'TEXT' | 'CHECKLIST') => {
      calls.convert.push(to)
      if (to === 'CHECKLIST') {
        const lines = (n.content_html ?? '')
          .replace(/<\/p>/g, '\n')
          .replace(/<[^>]+>/g, '')
          .split('\n')
        const items = lines
          .filter((l) => l.trim())
          .map((t, i) => ({ id: `c${i}`, text: t.trim(), is_checked: false, sort_order: i }))
        return { ...n, note_type: 'CHECKLIST', content_html: null, items, version: n.version + 1 } as Note
      }
      const html = [...n.items].sort((a, b) => Number(a.is_checked) - Number(b.is_checked)).map((i) => `<p>${i.text}</p>`)
      return { ...n, note_type: 'TEXT', content_html: html.join('') || null, items: [], version: n.version + 1 } as Note
    }),
    getNote: vi.fn(async () => {
      const r = opts.server?.() ?? note()
      if (r instanceof ApiError) throw r
      return r
    }),
    saveDraft: vi.fn(async (userId: string, d: NoteDraft) => {
      drafts.set(`${userId}:${d.noteId ?? d.localId}`, { ...d })
      return true
    }),
    deleteDraft: vi.fn(async (userId: string, d: Pick<NoteDraft, 'noteId' | 'localId'>) => {
      drafts.delete(`${userId}:${d.noteId ?? d.localId}`)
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
  return { api, calls, releaseAll, drafts }
}

function session(n: Note | null, api: SessionApi, options: SessionOptions = {}, saved: Note[] = []) {
  return new NoteSession(n, (x) => saved.push(x), api, { userId: 'u1', ...options })
}

const offline = () => new ApiError(0, 'NETWORK_ERROR')
const conflict = () => new ApiError(409, 'VERSION_CONFLICT')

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

describe('drafts on this device (P5-T12, FR-016)', () => {
  it('test_fr016_network_error_keeps_draft_and_allows_closing', async () => {
    const { api, drafts } = fakeApi({ saveError: offline })
    const s = session(note(), api)
    s.change({ title: 'عنوان', html: '<p>آفلاین</p>' })
    await vi.advanceTimersByTimeAsync(SAVE_DELAY_MS)
    expect(s.status.value).toBe('error')
    expect(s.drafted.value).toBe(true)
    expect([...drafts.values()]).toMatchObject([
      { noteId: 'n1', baseVersion: 1, noteType: 'TEXT', title: 'عنوان', html: '<p>آفلاین</p>' },
    ])
    expect(await s.close()).toMatchObject({ kind: 'drafted' })
  })

  it('test_fr016_draft_removed_after_successful_save', async () => {
    let down = true
    const { api, drafts } = fakeApi({ saveError: () => (down ? offline() : null) })
    const s = session(note(), api)
    s.change({ title: 'عنوان', html: '<p>آفلاین</p>' })
    await s.saveNow()
    expect(drafts.size).toBe(1)
    down = false
    expect(await s.saveNow()).toBe(true)
    await vi.advanceTimersByTimeAsync(0)
    expect(drafts.size).toBe(0)
  })

  it('test_fr016_new_note_draft_kept_without_id', async () => {
    const { api, drafts } = fakeApi()
    api.createNote = vi.fn(async () => {
      throw offline()
    })
    const s = session(null, api)
    s.change({ title: 'جدید', html: null })
    await s.saveNow()
    const [d] = [...drafts.values()]
    expect(d).toMatchObject({ noteId: null, baseVersion: null, title: 'جدید' })
    expect(d?.localId).toBeTruthy()
    expect(await s.close()).toEqual({ kind: 'drafted', note: null })
  })

  it('test_fr016_client_error_keeps_no_draft', async () => {
    const { api, drafts } = fakeApi({ saveError: () => new ApiError(422, 'CONTENT_TOO_LONG') })
    const s = session(note(), api)
    s.change({ title: 'عنوان', html: '<p>بلند</p>' })
    await s.saveNow()
    expect(s.status.value).toBe('error')
    expect(drafts.size).toBe(0)
    expect((await s.close()).kind).toBe('failed')
  })

  it('test_fr016_draft_opens_first_on_its_base_version', async () => {
    const { api, calls } = fakeApi()
    const draft: NoteDraft = {
      noteId: 'n1',
      localId: 'l1',
      noteType: 'TEXT',
      baseVersion: 3,
      title: 'پیش‌نویس',
      html: '<p>متن من</p>',
      savedAt: '2026-12-09T00:00:00Z',
    }
    const s = session(note({ version: 3 }), api, { draft })
    expect(s.initial).toEqual({ title: 'پیش‌نویس', html: '<p>متن من</p>' })
    await s.saveNow()
    expect(calls.save[0]).toMatchObject({ version: 3, firstSave: true, content: { content_html: '<p>متن من</p>' } })
  })

  it('test_fr016_draft_without_changes_is_just_removed', async () => {
    const { api, calls, drafts } = fakeApi()
    drafts.set('u1:n1', {} as NoteDraft)
    const draft = {
      noteId: 'n1',
      localId: 'l1',
      noteType: 'TEXT',
      baseVersion: 1,
      title: 'عنوان',
      html: '<p>متن</p>',
      savedAt: '',
    } as const
    const s = session(note(), api, { draft })
    expect(await s.saveNow()).toBe(true)
    expect(calls.save).toHaveLength(0)
    expect(drafts.size).toBe(0)
  })
})

describe('conflicts (P5-T12, FR-017, UC-003)', () => {
  const newer = () => note({ title: 'از لپ‌تاپ', content_html: '<p>نسخه ۴</p>', version: 4 })

  it('test_fr017_conflict_stops_saving_and_keeps_text', async () => {
    const { api, calls, drafts } = fakeApi({ saveError: conflict, server: newer })
    const s = session(note({ version: 3 }), api)
    s.change({ title: 'از موبایل', html: '<p>تغییر من</p>' })
    await vi.advanceTimersByTimeAsync(SAVE_DELAY_MS)
    expect(s.status.value).toBe('conflict')
    expect(s.conflict.value).toMatchObject({ kind: 'version', server: { version: 4 } })
    expect([...drafts.values()][0]).toMatchObject({ baseVersion: 3, html: '<p>تغییر من</p>' })
    // No automatic retry and no overwrite while the user decides.
    s.change({ title: 'از موبایل', html: '<p>تغییر من ۲</p>' })
    await vi.advanceTimersByTimeAsync(SAVE_MAX_WAIT_MS)
    expect(calls.save).toHaveLength(1)
    expect([...drafts.values()][0]?.html).toBe('<p>تغییر من ۲</p>')
    expect((await s.close()).kind).toBe('failed')
  })

  it('test_fr017_lost_answer_is_not_a_conflict', async () => {
    const { api } = fakeApi({
      saveError: conflict,
      server: () => note({ title: 'عنوان', content_html: '<p>تکرار</p>', version: 2 }),
    })
    const s = session(note(), api)
    s.change({ title: 'عنوان', html: '<p>تکرار</p>' })
    expect(await s.saveNow()).toBe(true)
    expect(s.conflict.value).toBeNull()
    expect(s.note.value?.version).toBe(2)
  })

  it('test_fr017_load_new_version_drops_my_changes', async () => {
    let fail = true
    const { api, calls, drafts } = fakeApi({ saveError: () => (fail ? conflict() : null), server: newer })
    const s = session(note({ version: 3 }), api)
    s.change({ title: 'از موبایل', html: '<p>تغییر من</p>' })
    await s.saveNow()
    fail = false
    const server = await s.loadServerVersion()
    expect(server?.version).toBe(4)
    expect(s.conflict.value).toBeNull()
    expect(drafts.size).toBe(0)
    s.change({ title: 'از لپ‌تاپ', html: '<p>نسخه ۴ و بیشتر</p>' })
    await s.saveNow()
    expect(calls.save.at(-1)).toMatchObject({ version: 4, firstSave: true })
  })

  it('test_fr017_save_mine_as_new_note', async () => {
    const { api, calls, drafts } = fakeApi({ saveError: conflict, server: newer })
    const others: unknown[] = []
    const saved: Note[] = []
    const s = session(note({ version: 3 }), api, { onOtherNote: (c) => others.push(c) }, saved)
    s.change({ title: 'از موبایل', html: '<p>تغییر من</p>' })
    await s.saveNow()
    expect(await s.saveAsNewNote()).toBe(true)
    expect(calls.create).toEqual([{ title: 'از موبایل', content_html: '<p>تغییر من</p>' }])
    expect(others).toEqual([{ saved: expect.objectContaining({ version: 4 }) }])
    expect(s.note.value?.id).toBe('new1')
    expect(s.conflict.value).toBeNull()
    expect(drafts.size).toBe(0)
    expect(saved.at(-1)?.id).toBe('new1')
  })

  it('test_fr017_deleted_note_offers_save_as_new', async () => {
    const { api, drafts } = fakeApi({ saveError: () => new ApiError(404, 'NOTE_NOT_FOUND') })
    const others: unknown[] = []
    const s = session(note(), api, { onOtherNote: (c) => others.push(c) })
    s.change({ title: 'عنوان', html: '<p>تغییر من</p>' })
    await s.saveNow()
    expect(s.conflict.value).toEqual({ kind: 'gone' })
    expect(others).toEqual([{ removedId: 'n1' }])
    expect(drafts.size).toBe(1)
    expect(s.closeKeepingDraft()).toEqual({ kind: 'drafted', note: null })
  })

  it('test_fr017_trashed_note_offers_save_as_new', async () => {
    const { api } = fakeApi({ saveError: () => new ApiError(409, 'NOTE_IS_TRASHED') })
    const s = session(note(), api)
    s.change({ title: 'عنوان', html: '<p>تغییر من</p>' })
    await s.saveNow()
    expect(s.conflict.value).toEqual({ kind: 'gone' })
    expect(await s.saveAsNewNote()).toBe(true)
    expect(s.note.value?.id).toBe('new1')
  })

  it('test_fr017_conflict_with_trashed_server_note_is_gone', async () => {
    const { api } = fakeApi({ saveError: conflict, server: () => note({ status: 'TRASHED', version: 5 }) })
    const s = session(note(), api)
    s.change({ title: 'عنوان', html: '<p>تغییر من</p>' })
    await s.saveNow()
    expect(s.conflict.value).toEqual({ kind: 'gone' })
  })
})

describe('checklists (P6-T08, A-33, A-34)', () => {
  const list = () =>
    note({
      note_type: 'CHECKLIST',
      content_html: null,
      items: [
        { id: 'a', text: 'نان', is_checked: false, sort_order: 0 },
        { id: 'b', text: 'شیر', is_checked: true, sort_order: 1 },
      ],
    })

  it('test_a33_whole_list_sent_and_new_items_get_ids', async () => {
    const { api, calls } = fakeApi()
    const s = session(list(), api)
    const items = s.initial.items!
    const added = { key: 'k-new', id: null, text: ' پنیر ', checked: false }
    s.change({ title: 'خرید', html: null, items: [items[0]!, added, { ...items[1]!, checked: false }] })
    await s.saveNow()
    expect(calls.save[0]!.content).toEqual({
      title: 'خرید',
      items: [
        { id: 'a', text: 'نان', is_checked: false },
        { id: null, text: 'پنیر', is_checked: false },
        { id: 'b', text: 'شیر', is_checked: false },
      ],
    })
    expect(s.itemIds.get('k-new')).toBe('s1')
    // The next save sends the new item with its id, and only when something changed.
    s.change({ title: 'خرید', html: null, items: [items[0]!, { ...added, text: 'پنیر' }, { ...items[1]!, checked: false }] })
    expect(await s.saveNow()).toBe(true)
    expect(calls.save).toHaveLength(1)
    s.change({ title: 'خرید', html: null, items: [items[0]!, added] })
    await s.saveNow()
    expect(calls.save[1]!.content.items).toEqual([
      { id: 'a', text: 'نان', is_checked: false },
      { id: 's1', text: 'پنیر', is_checked: false },
    ])
  })

  it('test_a33_deleted_item_brought_back_is_sent_as_new', async () => {
    const { api, calls } = fakeApi()
    const s = session(list(), api)
    const [a, b] = s.initial.items!
    s.change({ title: 'عنوان', html: null, items: [a!] })
    await s.saveNow()
    // Undo brings "b" back with its old id, which the server no longer has.
    s.change({ title: 'عنوان', html: null, items: [a!, b!] })
    await s.saveNow()
    expect(calls.save[1]!.content.items).toEqual([
      { id: 'a', text: 'نان', is_checked: false },
      { id: null, text: 'شیر', is_checked: true },
    ])
  })

  it('test_fr015_new_checklist_created_with_items', async () => {
    const { api, calls } = fakeApi()
    const s = session(null, api, { newType: 'CHECKLIST' })
    expect(s.isText).toBe(false)
    s.change({ title: '', html: null, items: [{ key: 'k1', id: null, text: 'نان', checked: false }] })
    await s.saveNow()
    expect(calls.create).toEqual([{ title: '', items: [{ id: null, text: 'نان', is_checked: false }] }])
    expect(s.note.value?.note_type).toBe('CHECKLIST')
  })

  it('test_br011_checklist_with_only_empty_items_has_no_content', () => {
    expect(hasContent({ title: '', html: null, items: [{ key: 'k', id: null, text: '  ', checked: false }] })).toBe(false)
    expect(hasContent({ title: '', html: null, items: [{ key: 'k', id: null, text: 'نان', checked: false }] })).toBe(true)
  })

  it('test_fr016_checklist_draft_keeps_items', async () => {
    const { api, drafts } = fakeApi({ failSave: () => true })
    const s = session(list(), api)
    s.change({ title: 'عنوان', html: null, items: [s.initial.items![0]!] })
    await s.saveNow()
    expect([...drafts.values()][0]).toMatchObject({
      noteType: 'CHECKLIST',
      items: [{ id: 'a', text: 'نان', is_checked: false }],
    })
  })

  it('test_fr024_convert_saves_first_then_takes_server_content', async () => {
    const { api, calls } = fakeApi()
    const s = session(note({ content_html: '<p>نان</p><p>شیر</p>' }), api)
    s.change({ title: 'خرید', html: '<p>نان</p><p>شیر</p><p>پنیر</p>' })
    expect(await s.convert('CHECKLIST')).toBeNull()
    expect(calls.save).toHaveLength(1)
    expect(calls.convert).toEqual(['CHECKLIST'])
    expect(s.isText).toBe(false)
    expect(s.initial.items!.map((i) => [i.text, i.checked])).toEqual([
      ['نان', false],
      ['شیر', false],
      ['پنیر', false],
    ])
    expect(await s.convert('TEXT')).toBeNull()
    expect(s.initial).toEqual({ title: 'خرید', html: '<p>نان</p><p>شیر</p><p>پنیر</p>' })
  })
})

describe('images (P6-T09, FR-025)', () => {
  const photo = (name = 'a.jpg') => new File(['x'], name, { type: 'image/jpeg' })

  it('test_fr025_image_saved_after_pending_text', async () => {
    const { api, calls } = fakeApi()
    const s = session(note(), api)
    s.change({ title: 'سفر', html: '<p>متن</p>' })
    expect(await s.addImage(photo())).toBeNull()
    // The text goes first (version 1 -> 2), then the image on version 2.
    expect(calls.save).toHaveLength(1)
    expect(calls.images).toEqual(['upload:a.jpg:2'])
    expect(s.note.value?.images).toHaveLength(1)
    expect(s.note.value?.version).toBe(3)
  })

  it('test_fr025_new_note_created_with_its_first_image', async () => {
    const { api, calls } = fakeApi()
    const saved: Note[] = []
    const s = session(null, api, {}, saved)
    expect(await s.addImage(photo())).toBeNull()
    expect(calls.create).toEqual([])
    expect(calls.images).toEqual(['create:a.jpg:'])
    expect(s.note.value?.id).toBe('new1')
    expect(saved.at(-1)?.id).toBe('new1')
    // A second image goes to the note just created.
    await s.addImage(photo('b.png'))
    expect(calls.images.at(-1)).toBe('upload:b.png:1')
  })

  it('test_fr025_image_only_note_is_kept_on_close', async () => {
    const { api, calls } = fakeApi()
    const s = session(note({ title: '', content_html: null }), api)
    await s.addImage(photo())
    expect(await s.close()).toMatchObject({ kind: 'kept' })
    expect(calls.trash).toEqual([])
  })

  it('test_fr025_removing_last_image_of_empty_note_trashes_it', async () => {
    const { api, calls } = fakeApi()
    const s = session(note({ title: '', content_html: null, images: [{ id: 'i1', mime_type: 'image/png', size_bytes: 1 }] }), api)
    expect(await s.removeImage('i1')).toBeNull()
    expect(calls.images).toEqual(['delete:i1:1'])
    expect(await s.close()).toMatchObject({ kind: 'trashed' })
  })

  it('test_br018_refused_image_returns_code', async () => {
    const { api } = fakeApi({ imageError: () => new ApiError(413, 'FILE_TOO_LARGE') })
    const s = session(note(), api)
    expect(await s.addImage(photo())).toBe('FILE_TOO_LARGE')
    expect(s.note.value?.version).toBe(1)
  })
})

describe('colour and labels (P6-T10)', () => {
  it('test_fr026_color_sent_after_pending_text', async () => {
    const { api, calls } = fakeApi()
    const saved: Note[] = []
    const s = session(note(), api, {}, saved)
    s.change({ title: 'سفر', html: '<p>متن</p>' })
    expect(await s.setColor('MINT')).toBeNull()
    // The text goes first (version 1 -> 2), then the colour on version 2.
    expect(calls.save).toHaveLength(1)
    expect(calls.images).toEqual(['color:MINT:2'])
    expect(s.note.value).toMatchObject({ color_code: 'MINT', version: 3 })
    expect(saved.at(-1)?.color_code).toBe('MINT')
  })

  it('test_fr026_same_color_sends_nothing', async () => {
    const { api, calls } = fakeApi()
    const s = session(note({ color_code: 'SAND' }), api)
    expect(await s.setColor('SAND')).toBeNull()
    expect(calls.images).toEqual([])
  })

  it('test_fr028_label_linked_after_pending_text', async () => {
    const { api, calls } = fakeApi()
    const s = session(note(), api)
    s.change({ title: 'کار', html: '<p>#کار</p>' })
    expect(await s.setLabel('l1', true)).toBeNull()
    expect(calls.save).toHaveLength(1)
    expect(calls.images).toEqual(['label:l1:true'])
    expect(s.note.value?.labels).toEqual([{ id: 'l1', name: 'l1' }])
    // The version is the saved one: linking does not change it.
    expect(s.note.value?.version).toBe(2)
  })
})
