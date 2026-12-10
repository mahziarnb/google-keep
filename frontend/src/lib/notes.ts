// Notes API (P5-T01, P5-T05 on the backend). The version doubles as the
// note's ETag; changes that need it send If-Match (design document 4.3).
import { API_BASE, apiRequest } from './api'
import type { NoteColor } from './notePalette'

export interface NoteItem {
  id: string
  text: string
  is_checked: boolean
  /** Place in the list regardless of the tick (P6-T01, A-33). */
  sort_order: number
}

export interface Note {
  id: string
  note_type: 'TEXT' | 'CHECKLIST'
  title: string
  /** Sanitized on the server (P5-T03); sanitized again before rendering. */
  content_html: string | null
  color_code: NoteColor
  is_pinned: boolean
  status: 'ACTIVE' | 'ARCHIVED' | 'TRASHED'
  version: number
  created_at: string
  updated_at: string
  /** Display order: unchecked first, then checked. */
  items: NoteItem[]
  /** Oldest first (P6-T03, FR-025); the server always sends it. */
  images?: NoteImage[]
  /** Linked labels (P6-T06, FR-028); the server always sends it. */
  labels?: NoteLabel[]
  /** When the note went to the trash (P7-T03); null outside the trash. */
  trashed_at?: string | null
}

/** A label linked to a note. */
export interface NoteLabel {
  id: string
  name: string
}

/** One image of a note; the file itself comes from imageUrl(). */
export interface NoteImage {
  id: string
  mime_type: string
  size_bytes: number
}

/** The image file, served only to its owner (ADR-003); the session cookie goes with it. */
export const imageUrl = (noteId: string, imageId: string): string => `${API_BASE}/notes/${noteId}/images/${imageId}`

export interface Board {
  pinned: Note[]
  others: Note[]
}

export function ifMatch(version: number): Record<string, string> {
  return { 'If-Match': `"${version}"` }
}

export const fetchBoard = (): Promise<Board> => apiRequest<Board>('/notes')

/** FR-030: top of Pinned (or Others); the version goes up by one. */
export const setPinned = (note: Note, pinned: boolean): Promise<Note> =>
  apiRequest<Note>(`/notes/${note.id}/${pinned ? 'pin' : 'unpin'}`, {
    method: 'POST',
    headers: ifMatch(note.version),
  })

/**
 * FR-021 manual order: show the note right after `previousId` in its own
 * section, or first when it is null. Order is not content, so the version
 * stays the same and no If-Match is needed (SRS 4.6).
 */
export const moveNote = (noteId: string, previousId: string | null): Promise<Note> =>
  apiRequest<Note>(`/notes/${noteId}/move`, {
    method: 'POST',
    json: { previous_id: previousId },
  })

// --- Editor (P5-T11: FR-015, FR-016, FR-018) --------------------------------

/** One checklist item to save: no id for a new item (A-33). */
export interface ItemContent {
  id?: string | null
  text: string
  is_checked: boolean
}

export interface NoteContent {
  title: string
  /** TEXT notes only; null when the body is empty. */
  content_html?: string | null
  /**
   * CHECKLIST notes only: the whole list in sort order (A-33). Items left
   * out are deleted; empty items are dropped by the server (BR-011).
   */
  items?: ItemContent[]
}

/** FR-015: a new note, top of Others, version 1. A note with `items` is a checklist. */
export const createNote = (content: NoteContent, keepalive = false): Promise<Note> =>
  apiRequest<Note>('/notes', {
    method: 'POST',
    json:
      content.items !== undefined
        ? {
            note_type: 'CHECKLIST',
            title: content.title,
            items: content.items.map((i) => ({ text: i.text, is_checked: i.is_checked })),
          }
        : { note_type: 'TEXT', title: content.title, content_html: content.content_html ?? null },
    keepalive,
  })

export const getNote = (id: string): Promise<Note> => apiRequest<Note>(`/notes/${id}`)

/**
 * Save title and/or body. `firstSave` marks the first content save after
 * the editor was opened, so the server keeps the text from before it
 * (BR-016 rule 1).
 */
export const saveNote = (note: Note, content: NoteContent, firstSave: boolean, keepalive = false): Promise<Note> =>
  apiRequest<Note>(`/notes/${note.id}`, {
    method: 'PATCH',
    headers: ifMatch(note.version),
    json: { ...content, first_save_in_session: firstSave },
    keepalive,
  })

/** FR-025: add one image (multipart field "file"); version +1, no snapshot. */
export const uploadImage = (note: Note, file: File): Promise<Note> => {
  const form = new FormData()
  form.append('file', file)
  return apiRequest<Note>(`/notes/${note.id}/images`, { method: 'POST', headers: ifMatch(note.version), form })
}

/** FR-025: a new note whose first content is an image (design document 4.7). */
export const createNoteWithImage = (content: NoteContent, file: File): Promise<Note> => {
  const form = new FormData()
  form.append('file', file)
  form.append('title', content.title)
  if (content.content_html) form.append('content_html', content.content_html)
  return apiRequest<Note>('/notes', { method: 'POST', form })
}

/** FR-025: remove one image; version +1, no snapshot. */
export const deleteImage = (note: Note, imageId: string): Promise<Note> =>
  apiRequest<Note>(`/notes/${note.id}/images/${imageId}`, { method: 'DELETE', headers: ifMatch(note.version) })

/**
 * FR-024 (A-34): text to checklist (one unticked item per non-empty line)
 * or back (one paragraph per item, ticks dropped). The server keeps the
 * state before the change in the history.
 */
export const convertNote = (note: Note, to: 'TEXT' | 'CHECKLIST'): Promise<Note> =>
  apiRequest<Note>(`/notes/${note.id}/convert`, {
    method: 'POST',
    headers: ifMatch(note.version),
    json: { to_type: to },
  })

/** Leaving the editor with no content: the note goes to the trash (design document 4.5). */
export const trashEmptiedNote = (note: Note, keepalive = false): Promise<Note> =>
  apiRequest<Note>(`/notes/${note.id}`, {
    method: 'PATCH',
    headers: ifMatch(note.version),
    json: { finalize_empty_to_trash: true },
    keepalive,
  })

/** Leaving the editor: snapshot the text if it changed (BR-016 rule 3). */
export const flushVersions = (note: Note): Promise<{ created: boolean }> =>
  apiRequest<{ created: boolean }>(`/notes/${note.id}/versions/flush`, { method: 'POST' })

// --- Version history (P5-T08: FR-022) ----------------------------------------

/** One text snapshot (no rich text, no images). */
export interface NoteVersion {
  id: string
  note_type: 'TEXT' | 'CHECKLIST'
  title: string
  created_at: string
}

/** Up to 30 snapshots, newest first. */
export const listVersions = (noteId: string): Promise<NoteVersion[]> =>
  apiRequest<NoteVersion[]>(`/notes/${noteId}/versions`)

/** One snapshot as a .txt file; the note itself is not changed (FR-022). */
export async function downloadVersion(noteId: string, versionId: string): Promise<{ blob: Blob; filename: string }> {
  const response = await apiRequest<Response>(`/notes/${noteId}/versions/${versionId}`, { raw: true })
  const disposition = response.headers.get('Content-Disposition') ?? ''
  const filename = /filename="([^"]+)"/.exec(disposition)?.[1] ?? 'note-version.txt'
  return { blob: await response.blob(), filename }
}

/** FR-026: one of the 12 palette colours (A-35). Version + 1, no snapshot. */
export const setColor = (note: Note, color: NoteColor): Promise<Note> =>
  apiRequest<Note>(`/notes/${note.id}/color`, {
    method: 'POST',
    headers: ifMatch(note.version),
    json: { color_code: color },
  })

/** FR-020: an independent copy at the top of Others (P6-T07). */
export const copyNote = (noteId: string): Promise<Note> => apiRequest<Note>(`/notes/${noteId}/copy`, { method: 'POST' })

/**
 * FR-028: link or unlink a label (A-36). No If-Match: links are independent
 * of the version, so the answer keeps the note's version.
 */
export const setNoteLabel = (noteId: string, labelId: string, linked: boolean): Promise<Note> =>
  apiRequest<Note>(`/notes/${noteId}/labels/${labelId}`, { method: linked ? 'PUT' : 'DELETE' })

// --- Archive and trash (P7-T02, P7-T03: FR-030, FR-031) ----------------------

/** FR-030: archive (unpinned, hidden from the board) or back to the top of Others. */
export const setArchived = (note: Note, archived: boolean): Promise<Note> =>
  apiRequest<Note>(`/notes/${note.id}/${archived ? 'archive' : 'unarchive'}`, {
    method: 'POST',
    headers: ifMatch(note.version),
  })

/** The archive, newest archived first (A-40). */
export const fetchArchive = (): Promise<{ notes: Note[] }> => apiRequest<{ notes: Note[] }>('/notes/archived')

/** FR-031: to the trash; the previous status is kept for restoring. */
export const trashNote = (note: Note): Promise<Note> =>
  apiRequest<Note>(`/notes/${note.id}/trash`, { method: 'POST', headers: ifMatch(note.version) })

/** FR-031: back to its previous status (ACTIVE or ARCHIVED), unpinned; 410 after 7 days. */
export const restoreNote = (note: Note): Promise<Note> =>
  apiRequest<Note>(`/notes/${note.id}/restore`, { method: 'POST', headers: ifMatch(note.version) })

/** The trash, most recently trashed first (A-41). */
export const fetchTrash = (): Promise<{ notes: Note[] }> => apiRequest<{ notes: Note[] }>('/trash')

/** FR-031: a trashed note, with its items, history, links and images, forever. */
export const deleteForever = (noteId: string): Promise<null> =>
  apiRequest<null>(`/notes/${noteId}`, { method: 'DELETE' })

/** FR-031: every note in the trash, forever. */
export const emptyTrash = (): Promise<{ deleted: number }> =>
  apiRequest<{ deleted: number }>('/trash', { method: 'DELETE' })
