// Sending drafts again after reconnecting (FR-016 step 3, NFR-009).
//
// The board calls this when it loads and when the browser comes back
// online. Each draft is saved on the version it was made on (If-Match),
// so nothing newer on the server is overwritten (FR-016, FR-017):
// - saved: the draft is removed and the board shows the note;
// - 409 with the same text already on the server (an answer was lost):
//   counts as saved (design document 4.6);
// - a real conflict, a deleted or trashed note, or another refusal: the
//   draft stays and waits for the user, who resolves it in the editor;
// - still offline (or a server error): stop and try again later.
import { ApiError } from './api'
import { deleteDraft, listDrafts, type NoteDraft } from './drafts'
import { createNote, getNote, saveNote, type Note, type NoteContent } from './notes'
import { isTransient } from './noteSession'

export interface SyncApi {
  listDrafts: typeof listDrafts
  deleteDraft: typeof deleteDraft
  createNote: typeof createNote
  getNote: typeof getNote
  saveNote: typeof saveNote
}

const realApi: SyncApi = { listDrafts, deleteDraft, createNote, getNote, saveNote }

export interface SyncResult {
  /** Notes the server now has (new or changed). */
  saved: Note[]
  /** Drafts the user has to look at in the editor. */
  waiting: NoteDraft[]
  /** Stopped because the server could not be reached. */
  offline: boolean
}

function content(draft: NoteDraft): NoteContent {
  const c: NoteContent = { title: draft.title }
  if (draft.noteType === 'TEXT') c.content_html = draft.html
  // A draft from before P6-T08 has no items: only its title is sent.
  else if (draft.items) c.items = draft.items
  return c
}

function sameText(draft: NoteDraft, note: Note): boolean {
  if (note.status !== 'ACTIVE' && note.status !== 'ARCHIVED') return false
  if (note.title.trim() !== draft.title.trim()) return false
  if (draft.noteType === 'TEXT') return note.note_type === 'TEXT' && (note.content_html ?? null) === draft.html
  if (!draft.items) return note.note_type === 'CHECKLIST'
  const items = [...note.items].sort((a, b) => a.sort_order - b.sort_order)
  const mine = draft.items
  return (
    note.note_type === 'CHECKLIST' &&
    items.length === mine.length &&
    items.every((i, n) => i.text === mine[n]!.text && i.is_checked === mine[n]!.is_checked)
  )
}

/**
 * Send this user's drafts. `skip` leaves out drafts that an open editor
 * is handling.
 */
export async function syncDrafts(
  userId: string,
  skip: (draft: NoteDraft) => boolean = () => false,
  api: SyncApi = realApi,
): Promise<SyncResult> {
  const result: SyncResult = { saved: [], waiting: [], offline: false }
  for (const draft of await api.listDrafts(userId)) {
    if (skip(draft)) continue
    try {
      let note: Note
      if (draft.noteId === null) {
        note = await api.createNote(
          draft.noteType === 'CHECKLIST'
            ? { title: draft.title, items: (draft.items ?? []).map((i) => ({ ...i, id: null })) }
            : { title: draft.title, content_html: draft.html },
        )
      } else {
        const base = { id: draft.noteId, version: draft.baseVersion ?? 0 } as Note
        try {
          // A new editing session on the server's side: keep its text first.
          note = await api.saveNote(base, content(draft), true)
        } catch (err) {
          if (!(err instanceof ApiError && err.code === 'VERSION_CONFLICT')) throw err
          const server = await api.getNote(draft.noteId)
          if (!sameText(draft, server)) {
            result.waiting.push(draft)
            continue
          }
          note = server
        }
      }
      await api.deleteDraft(userId, draft)
      result.saved.push(note)
    } catch (err) {
      if (isTransient(err)) {
        result.offline = true
        break
      }
      result.waiting.push(draft)
    }
  }
  return result
}
