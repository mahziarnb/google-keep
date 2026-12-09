// Unsaved note changes kept on this device (FR-016, NFR-009, design
// document 4.6).
//
// When a save fails (network or server error), the editor writes what the
// user typed here, in IndexedDB. The draft is sent again when the
// connection comes back, and removed once the server has it. A draft is
// never overwritten with older data from the server (FR-016).
//
// Drafts belong to one user: every key starts with the user's id, and
// logging out removes all of that user's drafts. This is not an offline
// mode (FR-016): only changes that failed to save are kept.
import { createStore, del, entries, set, type UseStore } from 'idb-keyval'

import type { ItemContent } from './notes'

/** One unsaved note. */
export interface NoteDraft {
  /** The note's id, or null for a new note the server never created. */
  noteId: string | null
  /** For a new note: a local id, so several new notes can wait at once. */
  localId: string
  noteType: 'TEXT' | 'CHECKLIST'
  /** The version the changes were made on (If-Match); null for a new note. */
  baseVersion: number | null
  title: string
  /** Body HTML; null when the body has no visible text (or a checklist). */
  html: string | null
  /** A checklist's whole item list in sort order (P6-T08); absent or null for text. */
  items?: ItemContent[] | null
  /** When the draft was written (ISO 8601). */
  savedAt: string
}

/** Where drafts are kept. IndexedDB in the app; a Map in tests. */
export interface DraftStorage {
  set(key: string, value: NoteDraft): Promise<void>
  del(key: string): Promise<void>
  entries(): Promise<[string, NoteDraft][]>
}

function indexedDbStorage(): DraftStorage {
  let store: UseStore | null = null
  const use = (): UseStore => (store ??= createStore('barg-drafts', 'drafts'))
  return {
    set: (key, value) => set(key, value, use()),
    del: (key) => del(key, use()),
    entries: async () => (await entries<string, NoteDraft>(use())).map(([k, v]) => [String(k), v]),
  }
}

let storage: DraftStorage = indexedDbStorage()

/** Tests use their own storage. */
export function setDraftStorage(value: DraftStorage): void {
  storage = value
}

/** An in-memory storage, for tests. */
export function memoryDraftStorage(): DraftStorage & { data: Map<string, NoteDraft> } {
  const data = new Map<string, NoteDraft>()
  return {
    data,
    set: async (key, value) => {
      data.set(key, structuredClone(value))
    },
    del: async (key) => {
      data.delete(key)
    },
    entries: async () => [...data.entries()].map(([k, v]) => [k, structuredClone(v)]),
  }
}

function key(userId: string, draft: Pick<NoteDraft, 'noteId' | 'localId'>): string {
  return `${userId}:${draft.noteId ?? `new:${draft.localId}`}`
}

/** Keep (or replace) a draft. Errors are swallowed: the editor still shows the text. */
export async function saveDraft(userId: string, draft: NoteDraft): Promise<boolean> {
  try {
    await storage.set(key(userId, draft), draft)
    return true
  } catch {
    return false
  }
}

/** Forget a draft (it reached the server, or the user chose the server's version). */
export async function deleteDraft(userId: string, draft: Pick<NoteDraft, 'noteId' | 'localId'>): Promise<void> {
  try {
    await storage.del(key(userId, draft))
  } catch {
    // Nothing to do: at worst the draft is offered again later.
  }
}

/** All drafts of this user, oldest first. */
export async function listDrafts(userId: string): Promise<NoteDraft[]> {
  try {
    const prefix = `${userId}:`
    return (await storage.entries())
      .filter(([k]) => k.startsWith(prefix))
      .map(([, v]) => v)
      .sort((a, b) => a.savedAt.localeCompare(b.savedAt))
  } catch {
    return []
  }
}

/** The draft of one note, if any. */
export async function findDraft(userId: string, noteId: string): Promise<NoteDraft | null> {
  return (await listDrafts(userId)).find((d) => d.noteId === noteId) ?? null
}

/** Logout: remove every draft of this user from this device. */
export async function clearDrafts(userId: string): Promise<void> {
  try {
    const prefix = `${userId}:`
    for (const [k] of await storage.entries()) if (k.startsWith(prefix)) await storage.del(k)
  } catch {
    // IndexedDB unavailable: there is nothing stored either.
  }
}
