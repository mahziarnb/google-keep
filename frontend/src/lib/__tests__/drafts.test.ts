// Drafts on this device (P5-T12): FR-016, NFR-009, design document 4.6.
import { beforeEach, describe, expect, it } from 'vitest'

import {
  clearDrafts,
  deleteDraft,
  findDraft,
  listDrafts,
  memoryDraftStorage,
  saveDraft,
  setDraftStorage,
  type NoteDraft,
} from '../drafts'

function draft(overrides: Partial<NoteDraft> = {}): NoteDraft {
  return {
    noteId: 'n1',
    localId: 'l1',
    noteType: 'TEXT',
    baseVersion: 1,
    title: 'عنوان',
    html: '<p>متن</p>',
    savedAt: '2026-12-09T10:00:00Z',
    ...overrides,
  }
}

let store: ReturnType<typeof memoryDraftStorage>
beforeEach(() => {
  store = memoryDraftStorage()
  setDraftStorage(store)
})

describe('drafts', () => {
  it('test_fr016_draft_saved_replaced_and_deleted', async () => {
    await saveDraft('u1', draft())
    await saveDraft('u1', draft({ html: '<p>تازه‌تر</p>' }))
    expect(await listDrafts('u1')).toEqual([draft({ html: '<p>تازه‌تر</p>' })])
    expect((await findDraft('u1', 'n1'))?.html).toBe('<p>تازه‌تر</p>')
    await deleteDraft('u1', draft())
    expect(await listDrafts('u1')).toEqual([])
  })

  it('test_fr016_new_notes_kept_apart_by_local_id', async () => {
    await saveDraft('u1', draft({ noteId: null, localId: 'a', savedAt: '2026-12-09T10:00:02Z' }))
    await saveDraft('u1', draft({ noteId: null, localId: 'b', savedAt: '2026-12-09T10:00:01Z' }))
    expect((await listDrafts('u1')).map((d) => d.localId)).toEqual(['b', 'a'])
  })

  it('test_fr016_drafts_belong_to_one_user', async () => {
    await saveDraft('u1', draft())
    await saveDraft('u2', draft({ title: 'دیگری' }))
    expect((await listDrafts('u1')).map((d) => d.title)).toEqual(['عنوان'])
    expect(await findDraft('u2', 'n1')).toMatchObject({ title: 'دیگری' })
  })

  it('test_fr016_logout_clears_only_that_users_drafts', async () => {
    await saveDraft('u1', draft())
    await saveDraft('u1', draft({ noteId: null, localId: 'x' }))
    await saveDraft('u2', draft())
    await clearDrafts('u1')
    expect(await listDrafts('u1')).toEqual([])
    expect(await listDrafts('u2')).toHaveLength(1)
  })

  it('test_nfr009_storage_failure_does_not_throw', async () => {
    setDraftStorage({
      set: async () => {
        throw new Error('quota')
      },
      del: async () => {
        throw new Error('quota')
      },
      entries: async () => {
        throw new Error('blocked')
      },
    })
    expect(await saveDraft('u1', draft())).toBe(false)
    expect(await listDrafts('u1')).toEqual([])
    await expect(deleteDraft('u1', draft())).resolves.toBeUndefined()
    await expect(clearDrafts('u1')).resolves.toBeUndefined()
  })
})
