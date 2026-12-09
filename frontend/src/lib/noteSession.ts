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
//
// When saving fails (P5-T12, FR-016, FR-017, design document 4.6):
// - Network or server error: the text is kept in the editor and as a draft
//   on this device (lib/drafts.ts); it is sent again after reconnecting.
// - 409 VERSION_CONFLICT: if the server already has exactly this text (the
//   answer to an earlier save was lost), the save counts as done. Otherwise
//   saving stops and the user chooses: load the new version, or save their
//   text as a new note. Nothing is merged or overwritten automatically.
// - The note was deleted (404) or is in the trash: the user's text can be
//   saved as a new note.
import { ref, type Ref } from 'vue'

import { ApiError } from './api'
import { deleteDraft, saveDraft, type NoteDraft } from './drafts'
import {
  createNote,
  flushVersions,
  getNote,
  saveNote,
  trashEmptiedNote,
  type Note,
  type NoteContent,
} from './notes'

export const SAVE_DELAY_MS = 1000
export const SAVE_MAX_WAIT_MS = 5000

export type SaveStatus = 'idle' | 'saving' | 'saved' | 'error' | 'conflict'

/** What the editor holds right now. */
export interface Draft {
  title: string
  /** Body HTML from the editor; null when the body has no visible text. */
  html: string | null
}

/** How a session ended. */
export type CloseResult =
  | { kind: 'kept'; note: Note } // saved note stays where it is
  | { kind: 'drafted'; note: Note | null } // could not save; kept on this device for later
  | { kind: 'discarded' } // new note with no content: nothing was created
  | { kind: 'trashed'; note: Note } // emptied note moved to the trash
  | { kind: 'failed'; code: string } // could not save; the editor stays open

/** Why saving stopped and the user has to choose (FR-017). */
export type Conflict =
  | { kind: 'version'; server: Note } // changed on another device
  | { kind: 'gone' } // deleted for good (404) or moved to the trash

export interface SessionApi {
  createNote: typeof createNote
  getNote: typeof getNote
  saveNote: typeof saveNote
  trashEmptiedNote: typeof trashEmptiedNote
  flushVersions: typeof flushVersions
  saveDraft: typeof saveDraft
  deleteDraft: typeof deleteDraft
}

const realApi: SessionApi = { createNote, getNote, saveNote, trashEmptiedNote, flushVersions, saveDraft, deleteDraft }

export interface SessionOptions {
  /** The signed-in user's id, for drafts; null keeps no drafts. */
  userId?: string | null
  /** Unsaved changes from an earlier session (a draft): they come first. */
  draft?: NoteDraft | null
  /** Another note changed or left the board while resolving a conflict. */
  onOtherNote?: (change: { saved: Note } | { removedId: string }) => void
}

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

/** A failure that may pass by itself: worth keeping a draft and trying again. */
export function isTransient(err: unknown): boolean {
  if (!(err instanceof ApiError)) return true
  return err.status === 0 || err.status === 429 || err.status >= 500
}

/** The note can no longer be edited (design document 4.6). */
function isGone(err: unknown): boolean {
  return (
    err instanceof ApiError &&
    ((err.status === 404 && err.code === 'NOTE_NOT_FOUND') || err.code === 'NOTE_IS_TRASHED')
  )
}

function isVersionConflict(err: unknown): boolean {
  return err instanceof ApiError && err.status === 409 && err.code === 'VERSION_CONFLICT'
}

let localSeq = 0
function newLocalId(): string {
  localSeq += 1
  return `${Date.now().toString(36)}-${localSeq}-${Math.random().toString(36).slice(2, 8)}`
}

export class NoteSession {
  /** The note as the server last returned it; null until a new note is created. */
  readonly note: Ref<Note | null>
  readonly status: Ref<SaveStatus>
  readonly errorCode = ref<string | null>(null)
  /** Set while saving waits for the user's choice (FR-017). */
  readonly conflict = ref<Conflict | null>(null)
  /** The last failed save is kept on this device. */
  readonly drafted = ref(false)

  private draft: Draft
  private saved: Draft
  private firstSaveDone = false
  private savedThisSession = false
  private inflight: Promise<boolean> | null = null
  private debounceTimer: ReturnType<typeof setTimeout> | null = null
  private maxWaitTimer: ReturnType<typeof setTimeout> | null = null
  private stopped = false
  private readonly userId: string | null
  /** The draft key of a new note; kept after it is created, to remove its draft. */
  private readonly localId: string
  /** A draft of this note may exist on this device. */
  private draftStored = false
  private readonly onOtherNote: NonNullable<SessionOptions['onOtherNote']>

  constructor(
    note: Note | null,
    private readonly onSaved: (note: Note) => void = () => {},
    private readonly api: SessionApi = realApi,
    options: SessionOptions = {},
  ) {
    this.userId = options.userId ?? null
    this.onOtherNote = options.onOtherNote ?? (() => {})
    const draft = options.draft ?? null
    this.localId = draft?.localId ?? newLocalId()
    // A draft's changes were made on its base version: saving them must
    // say so (If-Match), so a newer server version is a conflict.
    const base = note && draft?.baseVersion != null ? { ...note, version: draft.baseVersion } : note
    this.note = ref(base)
    this.status = ref<SaveStatus>(note ? 'saved' : 'idle')
    const start: Draft = { title: note?.title ?? '', html: note?.content_html ?? null }
    this.saved = { ...start }
    this.draft = draft ? { title: draft.title, html: draft.html } : { ...start }
    // A draft equal to the server's text has nothing left to send: the
    // first saveNow() just removes it.
    if (draft) this.draftStored = true
  }

  /** The text the editor should show first (a draft wins over the server). */
  get initial(): Draft {
    return { ...this.draft }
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
    if (this.conflict.value) {
      // Saving waits for the user's choice; keep the latest text safe.
      void this.keepDraft()
      return
    }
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
    if (this.conflict.value) return false
    if (this.inflight) {
      await this.inflight
      // The changes made meanwhile go out next, with the new version.
      return this.dirty ? this.saveNow() : this.status.value !== 'error'
    }
    if (!this.dirty) {
      if (this.draftStored) await this.forgetDraft()
      return true
    }
    // An emptied note is never sent (design document 4.5); leaving the
    // editor decides what happens to it.
    if (!hasContent(this.draft)) return true

    const sending = { ...this.draft }
    this.status.value = 'saving'
    this.errorCode.value = null
    this.drafted.value = false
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
      this.accept(note, draft)
      return true
    } catch (err) {
      if (isVersionConflict(err)) return this.onConflict(draft)
      if (isGone(err)) return this.markGone(errorCode(err))
      this.status.value = 'error'
      this.errorCode.value = errorCode(err)
      if (isTransient(err)) this.drafted.value = await this.keepDraft()
      return false
    }
  }

  private accept(note: Note, draft: Draft): void {
    this.note.value = note
    this.saved = draft
    this.savedThisSession = true
    this.status.value = 'saved'
    this.onSaved(note)
    if (this.draftStored && !this.dirty) void this.forgetDraft()
  }

  /**
   * 409 VERSION_CONFLICT. If the answer to an earlier save was lost, the
   * server already has this exact text: then the save is done (design
   * document 4.6). Otherwise the user decides (FR-017).
   */
  private async onConflict(draft: Draft): Promise<boolean> {
    const current = this.note.value
    let server: Note | null = null
    try {
      server = current ? await this.api.getNote(current.id) : null
    } catch (err) {
      if (isGone(err)) return this.markGone(errorCode(err))
      this.status.value = 'error'
      this.errorCode.value = errorCode(err)
      this.drafted.value = await this.keepDraft()
      return false
    }
    if (server && this.sameAsServer(draft, server)) {
      this.accept(server, draft)
      return true
    }
    if (!server || server.status === 'TRASHED') return this.markGone('NOTE_IS_TRASHED')
    this.conflict.value = { kind: 'version', server }
    this.status.value = 'conflict'
    this.errorCode.value = 'VERSION_CONFLICT'
    await this.keepDraft()
    return false
  }

  /** The note was deleted or trashed elsewhere: offer to save the text as a new note. */
  private async markGone(code: string): Promise<boolean> {
    this.conflict.value = { kind: 'gone' }
    this.status.value = 'conflict'
    this.errorCode.value = code
    await this.keepDraft()
    const id = this.note.value?.id
    if (id) this.onOtherNote({ removedId: id })
    return false
  }

  /**
   * Leave a note that is gone without deciding now: the text stays on this
   * device, and the board offers it again later.
   */
  closeKeepingDraft(): CloseResult {
    if (this.conflict.value?.kind !== 'gone' || !this.draftStored) {
      return { kind: 'failed', code: this.errorCode.value ?? 'NOTE_NOT_FOUND' }
    }
    this.stopped = true
    this.clearTimers()
    return { kind: 'drafted', note: null }
  }

  private sameAsServer(draft: Draft, server: Note): boolean {
    if (server.status !== 'ACTIVE' && server.status !== 'ARCHIVED') return false
    if (server.title.trim() !== draft.title.trim()) return false
    return !this.isText || (server.content_html ?? null) === draft.html
  }

  /** FR-017 "load the new version": the user's changes are dropped. */
  async loadServerVersion(): Promise<Note | null> {
    const c = this.conflict.value
    if (c?.kind !== 'version') return null
    const server = c.server
    this.conflict.value = null
    this.errorCode.value = null
    this.note.value = server
    this.saved = { title: server.title, html: server.content_html ?? null }
    this.draft = { ...this.saved }
    // The next change is the first one made on this version.
    this.firstSaveDone = false
    this.status.value = 'saved'
    await this.forgetDraft()
    this.onSaved(server)
    return server
  }

  /**
   * FR-017 "save my changes as a new note": the other note stays as it is
   * on the server, and the editor goes on with the new note.
   */
  async saveAsNewNote(): Promise<boolean> {
    const c = this.conflict.value
    if (!c) return false
    const sending = { ...this.draft }
    const oldDraftKey = { noteId: this.note.value?.id ?? null, localId: this.localId }
    this.status.value = 'saving'
    try {
      const created = await this.api.createNote({ title: sending.title, content_html: sending.html })
      if (this.userId) await this.api.deleteDraft(this.userId, oldDraftKey)
      this.draftStored = false
      if (c.kind === 'version') this.onOtherNote({ saved: c.server })
      this.conflict.value = null
      this.errorCode.value = null
      this.firstSaveDone = true // a new note has no earlier text to keep
      this.accept(created, sending)
      if (this.dirty) void this.saveNow()
      return true
    } catch (err) {
      this.status.value = 'conflict'
      this.errorCode.value = errorCode(err)
      return false
    }
  }

  /** Keep the current text on this device. Returns false when it could not be kept. */
  private async keepDraft(): Promise<boolean> {
    if (!this.userId || !hasContent(this.draft)) return false
    const note = this.note.value
    const ok = await this.api.saveDraft(this.userId, {
      noteId: note?.id ?? null,
      localId: this.localId,
      noteType: this.isText ? 'TEXT' : 'CHECKLIST',
      baseVersion: note?.version ?? null,
      title: this.draft.title,
      html: this.draft.html,
      savedAt: new Date().toISOString(),
    })
    if (ok) this.draftStored = true
    return ok
  }

  private async forgetDraft(): Promise<void> {
    if (!this.userId) return
    this.draftStored = false
    await this.api.deleteDraft(this.userId, { noteId: this.note.value?.id ?? null, localId: this.localId })
    // A new note's draft was kept under its local id before it was created.
    await this.api.deleteDraft(this.userId, { noteId: null, localId: this.localId })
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
    if (this.conflict.value) return { kind: 'failed', code: this.errorCode.value ?? 'VERSION_CONFLICT' }
    if (!(await this.saveNow())) {
      // Kept on this device: it is sent again after reconnecting (FR-016).
      if (this.drafted.value && !this.conflict.value) {
        this.stopped = true
        return { kind: 'drafted', note: this.note.value }
      }
      return { kind: 'failed', code: this.errorCode.value ?? 'NETWORK_ERROR' }
    }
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
    if (!this.dirty || this.inflight || this.conflict.value) {
      if (this.conflict.value) void this.keepDraft()
      return
    }
    // In case the keepalive request does not arrive.
    void this.keepDraft()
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
