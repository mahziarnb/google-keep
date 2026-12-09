// Notes API (P5-T01, P5-T05 on the backend). The version doubles as the
// note's ETag; changes that need it send If-Match (design document 4.3).
import { apiRequest } from './api'
import type { NoteColor } from './notePalette'

export interface NoteItem {
  id: string
  text: string
  is_checked: boolean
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
}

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

export interface NoteContent {
  title: string
  /** TEXT notes only; null when the body is empty. */
  content_html?: string | null
}

/** FR-015: a new text note, top of Others, version 1. */
export const createNote = (content: NoteContent, keepalive = false): Promise<Note> =>
  apiRequest<Note>('/notes', {
    method: 'POST',
    json: { note_type: 'TEXT', title: content.title, content_html: content.content_html ?? null },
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
