// Search and filter (FR-029; GET /api/search, A-39). The filters live in the
// address (?q=...&type=LINK&label=<id>&color=STORM, repeatable), so a search
// survives a refresh and the browser's back button. Values of one kind are
// ORed and different kinds ANDed on the server (BR-023).
import type { LocationQuery, LocationQueryRaw } from 'vue-router'

import { apiRequest } from './api'
import { NOTE_COLORS, type NoteColor } from './notePalette'
import type { Note } from './notes'

export const CONTENT_TYPES = ['LINK', 'CHECKLIST', 'IMAGE'] as const
export type ContentType = (typeof CONTENT_TYPES)[number]

/** Chip order and names as in the MSearch mockup. */
export const CONTENT_TYPE_NAMES: Record<ContentType, string> = {
  LINK: 'لینک',
  CHECKLIST: 'چک‌لیست',
  IMAGE: 'تصویر',
}

/** The server's limit for the search text (A-39). */
export const MAX_QUERY = 200

export interface SearchFilters {
  q: string
  types: ContentType[]
  labels: string[]
  colors: NoteColor[]
}

const list = (value: LocationQuery[string] | undefined): string[] =>
  (Array.isArray(value) ? value : value == null ? [] : [value]).filter((v): v is string => typeof v === 'string' && v !== '')

/** Read the filters from the address; unknown values are dropped. */
export function filtersFromQuery(query: LocationQuery): SearchFilters {
  const q = list(query.q)[0] ?? ''
  return {
    q: q.slice(0, MAX_QUERY),
    types: CONTENT_TYPES.filter((t) => list(query.type).includes(t)),
    labels: [...new Set(list(query.label))],
    colors: NOTE_COLORS.filter((c) => list(query.color).includes(c)),
  }
}

/** The address for these filters (empty parts left out). */
export function queryFromFilters(filters: SearchFilters): LocationQueryRaw {
  const query: LocationQueryRaw = {}
  if (filters.q.trim()) query.q = filters.q
  if (filters.types.length) query.type = [...filters.types]
  if (filters.labels.length) query.label = [...filters.labels]
  if (filters.colors.length) query.color = [...filters.colors]
  return query
}

/** True when any filter chip is on (the text does not count). */
export const hasChipFilters = (f: SearchFilters): boolean =>
  f.types.length > 0 || f.labels.length > 0 || f.colors.length > 0

/** Add or remove one value of a filter list, keeping the order of `all`. */
export function toggleValue<T>(selected: readonly T[], value: T, all: readonly T[] = selected): T[] {
  const on = selected.includes(value)
  const next = on ? selected.filter((v) => v !== value) : [...selected, value]
  return all === selected ? next : all.filter((v) => next.includes(v))
}

/** Matching active and archived notes, newest edit first (no paging, A-39). */
export function searchNotes(filters: SearchFilters, signal?: AbortSignal): Promise<{ notes: Note[] }> {
  const params = new URLSearchParams()
  const q = filters.q.trim()
  if (q) params.append('q', q)
  for (const t of filters.types) params.append('type', t)
  for (const id of filters.labels) params.append('label_id', id)
  for (const c of filters.colors) params.append('color', c)
  const qs = params.toString()
  return apiRequest<{ notes: Note[] }>(`/search${qs ? `?${qs}` : ''}`, { signal })
}
