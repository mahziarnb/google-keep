// Sending drafts after reconnecting (P5-T12): FR-016, FR-017, NFR-009.
import { describe, expect, it, vi } from 'vitest'

import { ApiError } from '../api'
import type { NoteDraft } from '../drafts'
import { syncDrafts, type SyncApi } from '../draftSync'
import type { Note, NoteContent } from '../notes'

function note(overrides: Partial<Note> = {}): Note {
  return {
    id: 'n1',
    note_type: 'TEXT',
    title: 'عنوان',
    content_html: '<p>متن</p>',
    color_code: 'DEFAULT',
    is_pinned: false,
    status: 'ACTIVE',
    version: 2,
    created_at: '2026-12-09T00:00:00Z',
    updated_at: '2026-12-09T00:00:00Z',
    items: [],
    ...overrides,
  }
}

function draft(overrides: Partial<NoteDraft> = {}): NoteDraft {
  return {
    noteId: 'n1',
    localId: 'l1',
    noteType: 'TEXT',
    baseVersion: 1,
    title: 'عنوان',
    html: '<p>تغییر من</p>',
    savedAt: '2026-12-09T10:00:00Z',
    ...overrides,
  }
}

function fakeApi(drafts: NoteDraft[], save: (n: Note, c: NoteContent) => Note | ApiError, server?: Note | ApiError) {
  const deleted: NoteDraft[] = []
  const saves: { version: number; content: NoteContent; firstSave: boolean }[] = []
  const api: SyncApi = {
    listDrafts: vi.fn(async () => drafts),
    deleteDraft: vi.fn(async (_u: string, d: Pick<NoteDraft, 'noteId' | 'localId'>) => {
      deleted.push(d as NoteDraft)
    }),
    createNote: vi.fn(async (c: NoteContent) => note({ id: 'created', title: c.title, content_html: c.content_html })),
    getNote: vi.fn(async () => {
      if (server instanceof ApiError) throw server
      return server ?? note()
    }),
    saveNote: vi.fn(async (n: Note, c: NoteContent, firstSave: boolean) => {
      saves.push({ version: n.version, content: c, firstSave })
      const r = save(n, c)
      if (r instanceof ApiError) throw r
      return r
    }),
  }
  return { api, deleted, saves }
}

describe('syncDrafts', () => {
  it('test_fr016_draft_sent_on_its_base_version_then_removed', async () => {
    const { api, deleted, saves } = fakeApi([draft()], (n, c) => note({ title: c.title, content_html: c.content_html, version: n.version + 1 }))
    const result = await syncDrafts('u1', undefined, api)
    expect(saves).toEqual([{ version: 1, content: { title: 'عنوان', content_html: '<p>تغییر من</p>' }, firstSave: true }])
    expect(result.saved.map((n) => n.content_html)).toEqual(['<p>تغییر من</p>'])
    expect(deleted).toHaveLength(1)
    expect(result.waiting).toEqual([])
  })

  it('test_fr016_new_note_draft_is_created', async () => {
    const { api, deleted } = fakeApi([draft({ noteId: null, baseVersion: null })], () => note())
    const result = await syncDrafts('u1', undefined, api)
    expect(result.saved.map((n) => n.id)).toEqual(['created'])
    expect(deleted).toHaveLength(1)
  })

  it('test_fr016_checklist_draft_sends_title_only', async () => {
    const { api, saves } = fakeApi([draft({ noteType: 'CHECKLIST', html: null })], () => note())
    await syncDrafts('u1', undefined, api)
    expect(saves[0]?.content).toEqual({ title: 'عنوان' })
  })

  it('test_a33_checklist_draft_sends_its_items', async () => {
    const items = [
      { id: 'a', text: 'نان', is_checked: true },
      { id: null, text: 'شیر', is_checked: false },
    ]
    const { api, saves } = fakeApi([draft({ noteType: 'CHECKLIST', html: null, items })], () => note())
    await syncDrafts('u1', undefined, api)
    expect(saves[0]?.content).toEqual({ title: 'عنوان', items })
  })

  it('test_fr016_lost_answer_checklist_counts_as_saved', async () => {
    const server = note({
      note_type: 'CHECKLIST',
      content_html: null,
      items: [
        { id: 'a', text: 'نان', is_checked: true, sort_order: 0 },
        { id: 'b', text: 'شیر', is_checked: false, sort_order: 1 },
      ],
    })
    const items = [
      { id: 'a', text: 'نان', is_checked: true },
      { id: null, text: 'شیر', is_checked: false },
    ]
    const { api, deleted } = fakeApi(
      [draft({ noteType: 'CHECKLIST', html: null, items })],
      () => new ApiError(409, 'VERSION_CONFLICT'),
      server,
    )
    const result = await syncDrafts('u1', undefined, api)
    expect(result.saved).toHaveLength(1)
    expect(deleted).toHaveLength(1)
  })

  it('test_fr017_conflicting_draft_waits_and_is_not_overwritten', async () => {
    const { api, deleted } = fakeApi(
      [draft()],
      () => new ApiError(409, 'VERSION_CONFLICT'),
      note({ content_html: '<p>از دستگاه دیگر</p>' }),
    )
    const result = await syncDrafts('u1', undefined, api)
    expect(result.waiting).toHaveLength(1)
    expect(result.saved).toEqual([])
    expect(deleted).toEqual([])
  })

  it('test_fr017_lost_answer_counts_as_saved', async () => {
    const { api, deleted } = fakeApi(
      [draft()],
      () => new ApiError(409, 'VERSION_CONFLICT'),
      note({ content_html: '<p>تغییر من</p>' }),
    )
    const result = await syncDrafts('u1', undefined, api)
    expect(result.saved).toHaveLength(1)
    expect(deleted).toHaveLength(1)
  })

  it('test_fr017_deleted_or_trashed_note_draft_waits', async () => {
    const { api, deleted } = fakeApi(
      [draft(), draft({ noteId: 'n2' })],
      (n) => (n.id === 'n1' ? new ApiError(404, 'NOTE_NOT_FOUND') : new ApiError(409, 'NOTE_IS_TRASHED')),
    )
    const result = await syncDrafts('u1', undefined, api)
    expect(result.waiting.map((d) => d.noteId)).toEqual(['n1', 'n2'])
    expect(deleted).toEqual([])
  })

  it('test_nfr009_stops_while_still_offline', async () => {
    const { api, deleted, saves } = fakeApi([draft(), draft({ noteId: 'n2' })], () => new ApiError(0, 'NETWORK_ERROR'))
    const result = await syncDrafts('u1', undefined, api)
    expect(result.offline).toBe(true)
    expect(saves).toHaveLength(1)
    expect(deleted).toEqual([])
  })

  it('test_fr016_skipped_drafts_are_left_alone', async () => {
    const { api, saves } = fakeApi([draft()], () => note())
    await syncDrafts('u1', () => true, api)
    expect(saves).toEqual([])
  })
})
