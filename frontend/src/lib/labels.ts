// Labels (FR-027, FR-028; P6-T05 and P6-T06 APIs).
import { apiRequest } from './api'
import type { Note } from './notes'

export interface Label {
  id: string
  name: string
  created_at: string
  updated_at: string
}

/** The label view (A-36): active and archived notes in board order. */
export interface LabelNotes {
  pinned: Note[]
  others: Note[]
  archived: Note[]
}

/** At most 50 labels per user (BR-020). */
export const MAX_LABELS = 50
/** A label name has 1 to 50 characters (FR-027). */
export const MAX_LABEL_NAME = 50

export const listLabels = (): Promise<Label[]> => apiRequest<Label[]>('/labels')

export const createLabel = (name: string): Promise<Label> => apiRequest<Label>('/labels', { method: 'POST', json: { name } })

export const renameLabel = (id: string, name: string): Promise<Label> =>
  apiRequest<Label>(`/labels/${id}`, { method: 'PATCH', json: { name } })

export const deleteLabel = (id: string): Promise<null> => apiRequest<null>(`/labels/${id}`, { method: 'DELETE' })

export const fetchLabelNotes = (id: string): Promise<LabelNotes> => apiRequest<LabelNotes>(`/labels/${id}/notes`)

/**
 * The server's rule for "the same name" (FR-027, domain/labels.py): spaces
 * at the ends do not count, English letters are lower-cased and Arabic
 * ي/ك count as Persian ی/ک.
 */
export function normalizeLabel(name: string): string {
  return name.normalize('NFC').trim().replace(/ي/g, 'ی').replace(/ك/g, 'ک').replace(/[A-Z]/g, (c) => c.toLowerCase())
}

/** Labels whose name contains the query (same rule), in their order. */
export function matchLabels(labels: Label[], query: string): Label[] {
  const q = normalizeLabel(query)
  return q === '' ? labels : labels.filter((l) => normalizeLabel(l.name).includes(q))
}

/** The label with exactly this name (same rule), if any. */
export function findLabel(labels: Label[], name: string): Label | undefined {
  const q = normalizeLabel(name)
  return labels.find((l) => normalizeLabel(l.name) === q)
}
