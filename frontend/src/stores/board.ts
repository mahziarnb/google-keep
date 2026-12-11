// The active board (FR-021, FR-030): Pinned and Others, each in display
// order as the server sent it. Changes go to the server first; the board
// then shows the server's answer, so it never drifts from what is stored.
import { defineStore } from 'pinia'
import { ref } from 'vue'

import { ApiError } from '../lib/api'
import {
  copyNote,
  fetchBoard,
  moveNote,
  setArchived,
  setColor,
  setNoteLabel,
  setPinned,
  trashNote,
  type Note,
} from '../lib/notes'
import type { NoteColor } from '../lib/notePalette'

export type BoardStatus = 'idle' | 'loading' | 'ready' | 'error'
export type SectionName = 'pinned' | 'others'

/** Errors after which the board on screen no longer matches the server. */
const RELOAD_ON = new Set(['VERSION_CONFLICT', 'NOTE_NOT_FOUND', 'NOTE_IS_TRASHED', 'MOVE_ACROSS_SECTIONS', 'MOVE_NOT_ALLOWED'])

export const useBoardStore = defineStore('board', () => {
  const pinned = ref<Note[]>([])
  const others = ref<Note[]>([])
  const status = ref<BoardStatus>('idle')
  const errorCode = ref<string | null>(null)
  /** Notes with a pin change on its way, so their buttons wait. */
  const busy = ref<Set<string>>(new Set())

  async function load(): Promise<void> {
    status.value = 'loading'
    errorCode.value = null
    try {
      const board = await fetchBoard()
      pinned.value = board.pinned
      others.value = board.others
      status.value = 'ready'
    } catch (err) {
      errorCode.value = err instanceof ApiError ? err.code : 'NETWORK_ERROR'
      status.value = 'error'
    }
  }

  /** Put a note the server returned on top of its section (FR-021 step 3). */
  function placeOnTop(note: Note): void {
    pinned.value = pinned.value.filter((n) => n.id !== note.id)
    others.value = others.value.filter((n) => n.id !== note.id)
    if (note.status !== 'ACTIVE') return
    if (note.is_pinned) pinned.value.unshift(note)
    else others.value.unshift(note)
  }

  /**
   * Pin or unpin (FR-030). Returns null on success, else the error code.
   * A version conflict means the note changed elsewhere: the board reloads
   * so the user sees the current state.
   */
  async function togglePin(note: Note): Promise<string | null> {
    if (busy.value.has(note.id)) return null
    busy.value.add(note.id)
    try {
      placeOnTop(await setPinned(note, !note.is_pinned))
      return null
    } catch (err) {
      const code = err instanceof ApiError ? err.code : 'NETWORK_ERROR'
      if (RELOAD_ON.has(code)) await load()
      return code
    } finally {
      busy.value.delete(note.id)
    }
  }

  /**
   * Drag & Drop inside one section (FR-021, ADR-012). The card moves on
   * screen at once; the server is told which card it now follows. If the
   * server refuses, the section goes back to its order before the drag.
   * Returns null on success, else the error code.
   */
  async function moveWithin(section: SectionName, oldIndex: number, newIndex: number): Promise<string | null> {
    const list = section === 'pinned' ? pinned : others
    if (oldIndex === newIndex) return null
    const before = list.value.slice()
    const moved = before[oldIndex]
    if (!moved) return null
    const after = before.slice()
    after.splice(oldIndex, 1)
    after.splice(newIndex, 0, moved)
    list.value = after
    const previous = newIndex > 0 ? after[newIndex - 1] : undefined
    try {
      await moveNote(moved.id, previous?.id ?? null)
      return null
    } catch (err) {
      const code = err instanceof ApiError ? err.code : 'NETWORK_ERROR'
      // Put the cards back only if nothing else changed the section meanwhile.
      const ids = (notes: Note[]) => notes.map((n) => n.id).join()
      if (ids(list.value) === ids(after)) list.value = before
      if (RELOAD_ON.has(code)) await load()
      return code
    }
  }

  /**
   * The editor saved a note (P5-T11). An edit keeps the card where it is
   * (order is not content); a new note, or a note that changed section
   * (pin from the editor), goes on top of its section, as on the server.
   */
  function upsert(note: Note): void {
    const list = note.is_pinned ? pinned : others
    const at = list.value.findIndex((n) => n.id === note.id)
    if (at >= 0 && note.status === 'ACTIVE') list.value.splice(at, 1, note)
    else placeOnTop(note)
  }

  /**
   * A change from a card (colour, label). Returns null on success, else the
   * error code. The card keeps its place: order is not content.
   */
  async function change(note: Note, action: () => Promise<Note>): Promise<string | null> {
    if (busy.value.has(note.id)) return null
    busy.value.add(note.id)
    try {
      upsert(await action())
      return null
    } catch (err) {
      const code = err instanceof ApiError ? err.code : 'NETWORK_ERROR'
      if (RELOAD_ON.has(code)) await load()
      return code
    } finally {
      busy.value.delete(note.id)
    }
  }

  /** FR-026: palette colour (A-35). */
  function color(note: Note, colorCode: NoteColor): Promise<string | null> {
    if (note.color_code === colorCode) return Promise.resolve(null)
    return change(note, () => setColor(note, colorCode))
  }

  /** FR-028: link or unlink a label (A-36). */
  function label(note: Note, labelId: string, linked: boolean): Promise<string | null> {
    return change(note, () => setNoteLabel(note.id, labelId, linked))
  }

  /** FR-020: the copy goes on top of Others, unpinned (P6-T07). */
  async function copy(note: Note): Promise<string | null> {
    try {
      placeOnTop(await copyNote(note.id))
      return null
    } catch (err) {
      const code = err instanceof ApiError ? err.code : 'NETWORK_ERROR'
      if (RELOAD_ON.has(code)) await load()
      return code
    }
  }

  /**
   * Archive, take out of the archive (the archive toast's Undo) or move to
   * the trash (FR-030, FR-031). The card leaves the board, or comes back on
   * top of Others. Returns the server's note, or the error code.
   */
  async function leave(note: Note, action: 'archive' | 'unarchive' | 'trash'): Promise<{ note: Note } | { code: string }> {
    if (busy.value.has(note.id)) return { code: 'BUSY' }
    busy.value.add(note.id)
    try {
      const updated = await (action === 'trash' ? trashNote(note) : setArchived(note, action === 'archive'))
      placeOnTop(updated)
      return { note: updated }
    } catch (err) {
      const code = err instanceof ApiError ? err.code : 'NETWORK_ERROR'
      if (RELOAD_ON.has(code)) await load()
      return { code }
    } finally {
      busy.value.delete(note.id)
    }
  }

  /** A label was renamed (name) or deleted (null): update the cards' chips. */
  function relabel(labelId: string, name: string | null): void {
    const fix = (n: Note): Note => {
      if (!n.labels?.some((l) => l.id === labelId)) return n
      const labels = name === null ? n.labels.filter((l) => l.id !== labelId) : n.labels.map((l) => (l.id === labelId ? { id: l.id, name } : l))
      return { ...n, labels }
    }
    pinned.value = pinned.value.map(fix)
    others.value = others.value.map(fix)
  }

  /** The note left the board (moved to the trash from the editor). */
  function remove(noteId: string): void {
    pinned.value = pinned.value.filter((n) => n.id !== noteId)
    others.value = others.value.filter((n) => n.id !== noteId)
  }

  /** Forget everything: another account (or none) is signed in now. */
  function reset(): void {
    pinned.value = []
    others.value = []
    status.value = 'idle'
    errorCode.value = null
    busy.value = new Set()
  }

  return { reset, pinned, others, status, errorCode, busy, load, togglePin, placeOnTop, moveWithin, upsert, remove, color, label, copy, leave, relabel }
})
