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
