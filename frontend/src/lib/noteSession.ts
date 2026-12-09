// One editing session of a note (FR-015, FR-016, ADR-013, design document
// 4.4 and 4.5). Pure logic, no UI: the editor reports every change with
// `change()`, and this class decides when and how to save.
//
// Rules:
// - Auto-save 1 second after typing stops; while typing goes on, at most
//   every 5 seconds (ADR-013).
// - Only valid content is sent (BR-011): an emptied note is never saved, so
//   the server always keeps its last valid content.
// - A new note is created on its first valid save; a new note left empty is
//   never created.
// - One request at a time: changes made while a save is on its way are sent
//   right after it, with the new version.
// - The first content save of the session tells the server so, which keeps
//   the text from before the session in the history (BR-016 rule 1).
// - Leaving: save what is left, then either snapshot the text (flush), move
//   a note that was emptied to the trash, or do nothing for an empty new note.
import { ref, type Ref } from 'vue'

import { ApiError } from './api'
import {
  createNote,
  flushVersions,
  saveNote,
  trashEmptiedNote,
  type Note,
  type NoteContent,
} from './notes'

export const SAVE_DELAY_MS = 1000
export const SAVE_MAX_WAIT_MS = 5000

export type SaveStatus = 'idle' | 'saving' | 'saved' | 'error'

/** What the editor holds right now. */
export interface Draft {
  title: string
  /** Body HTML from the editor; null when the body has no visible text. */
  html: string | null
}

/** How a session ended. */
export type CloseResult =
  | { kind: 'kept'; note: Note } // saved note stays where it is
  | { kind: 'discarded' } // new note with no content: nothing was created
  | { kind: 'trashed'; note: Note } // emptied note moved to the trash
  | { kind: 'failed'; code: string } // could not save; the editor stays open

export interface SessionApi {
  createNote: typeof createNote
  saveNote: typeof saveNote
  trashEmptiedNote: typeof trashEmptiedNote
  flushVersions: typeof flushVersions
}

const realApi: SessionApi = { createNote, saveNote, trashEmptiedNote, flushVersions }

/** BR-011 as the client sees it: a title or visible body text. */
export function hasContent(draft: Draft): boolean {
  return draft.title.trim() !== '' || draft.html !== null
}

function sameDraft(a: Draft, b: Draft): boolean {
  return a.title.trim() === b.title.trim() && a.html === b.html
}

function errorCode(err: unknown): string {
  return err instanceof ApiError ? err.code : 'NETWORK_ERROR'
}

export class NoteSession {
  /** The note as the server last returned it; null until a new note is created. */
  readonly note: Ref<Note | null>
  readonly status: Ref<SaveStatus>
  readonly errorCode = ref<string | null>(null)

  private draft: Draft
  private saved: Draft
  private firstSaveDone = false
  private savedThisSession = false
  private inflight: Promise<boolean> | null = null
  private debounceTimer: ReturnType<typeof setTimeout> | null = null
  private maxWaitTimer: ReturnType<typeof setTimeout> | null = null
  private stopped = false

  constructor(
    note: Note | null,
    private readonly onSaved: (note: Note) => void = () => {},
    private readonly api: SessionApi = realApi,
  ) {
    this.note = ref(note)
    this.status = ref<SaveStatus>(note ? 'saved' : 'idle')
    const start: Draft = { title: note?.title ?? '', html: note?.content_html ?? null }
    this.draft = { ...start }
    this.saved = { ...start }
  }

  get isText(): boolean {
    return (this.note.value?.note_type ?? 'TEXT') === 'TEXT'
  }

  /** Unsaved changes exist. */
  get dirty(): boolean {
    return !sameDraft(this.draft, this.saved)
  }

  /** The editor content changed. */
  change(draft: Draft): void {
    if (this.stopped) return
    this.draft = { ...draft }
    if (!this.dirty) {
      this.clearTimers()
      return
    }
    if (this.debounceTimer) clearTimeout(this.debounceTimer)
    this.debounceTimer = setTimeout(() => void this.saveNow(), SAVE_DELAY_MS)
    this.maxWaitTimer ??= setTimeout(() => void this.saveNow(), SAVE_MAX_WAIT_MS)
  }

  /** Save now (also the "try again" button). Resolves true when nothing is left unsaved. */
  async saveNow(): Promise<boolean> {
    this.clearTimers()
    if (this.inflight) {
      await this.inflight
      // The changes made meanwhile go out next, with the new version.
      return this.dirty ? this.saveNow() : this.status.value !== 'error'
    }
    if (!this.dirty) return true
    // An emptied note is never sent (design document 4.5); leaving the
    // editor decides what happens to it.
    if (!hasContent(this.draft)) return true

    const sending = { ...this.draft }
    this.status.value = 'saving'
    this.errorCode.value = null
    this.inflight = this.send(sending)
    const ok = await this.inflight
    this.inflight = null
    if (ok && this.dirty && !this.stopped) return this.saveNow()
    return ok
  }

  private async send(draft: Draft): Promise<boolean> {
    try {
      const current = this.note.value
      let note: Note
      if (current === null) {
        note = await this.api.createNote({ title: draft.title, content_html: draft.html })
      } else {
        const content: NoteContent = { title: draft.title }
        if (this.isText) content.content_html = draft.html
        note = await this.api.saveNote(current, content, !this.firstSaveDone)
        this.firstSaveDone = true
      }
      this.note.value = note
      this.saved = draft
      this.savedThisSession = true
      this.status.value = 'saved'
      this.onSaved(note)
      return true
    } catch (err) {
      this.status.value = 'error'
      this.errorCode.value = errorCode(err)
      return false
    }
  }

  /**
   * Another change to the saved note from inside the editor (pin, unpin).
   * It waits for the save in progress and takes the new version, so it
   * never races a save. Returns null on success, else the error code.
   */
  async apply(action: (note: Note) => Promise<Note>): Promise<string | null> {
    if (!(await this.saveNow())) return this.errorCode.value
    const note = this.note.value
    if (note === null) return null
    let code: string | null = null
    const run = (async () => {
      try {
        const updated = await action(note)
        this.note.value = updated
        this.onSaved(updated)
      } catch (err) {
        code = errorCode(err)
      }
      return true
    })()
    this.inflight = run
    await run
    this.inflight = null
    if (this.dirty) void this.saveNow()
    return code
  }

  /** Leave the editor (FR-015 alternative flows, BR-016 rule 3). */
  async close(): Promise<CloseResult> {
    this.clearTimers()
    if (!(await this.saveNow())) return { kind: 'failed', code: this.errorCode.value ?? 'NETWORK_ERROR' }
    this.stopped = true
    const note = this.note.value
    if (note === null) return { kind: 'discarded' }
    if (!hasContent(this.draft)) {
      try {
        return { kind: 'trashed', note: await this.api.trashEmptiedNote(note) }
      } catch (err) {
        this.stopped = false
        this.status.value = 'error'
        this.errorCode.value = errorCode(err)
        return { kind: 'failed', code: this.errorCode.value }
      }
    }
    if (this.savedThisSession) {
      // Best effort: the content is already saved; only the snapshot is lost.
      await this.api.flushVersions(note).catch(() => undefined)
    }
    return { kind: 'kept', note }
  }

  /**
   * The tab is closing (pagehide): send what is left with keepalive and
   * without waiting. If it does not arrive the note keeps its last saved
   * content (accepted MVP limit, design document 4.5).
   */
  leaveNow(): void {
    if (this.stopped) return
    this.stopped = true
    this.clearTimers()
    const note = this.note.value
    const draft = this.draft
    const ignore = () => undefined
    if (!hasContent(draft)) {
      if (note) this.api.trashEmptiedNote(note, true).catch(ignore)
      return
    }
    if (!this.dirty || this.inflight) return
    if (note === null) {
      this.api.createNote({ title: draft.title, content_html: draft.html }, true).catch(ignore)
    } else {
      const content: NoteContent = { title: draft.title }
      if (this.isText) content.content_html = draft.html
      this.api.saveNote(note, content, !this.firstSaveDone, true).catch(ignore)
    }
  }

  private clearTimers(): void {
    if (this.debounceTimer) clearTimeout(this.debounceTimer)
    if (this.maxWaitTimer) clearTimeout(this.maxWaitTimer)
    this.debounceTimer = null
    this.maxWaitTimer = null
  }
}
