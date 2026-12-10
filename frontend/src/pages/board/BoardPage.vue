<script setup lang="ts">
// Notes board (Board, BoardList, MBoard mockups; FR-021, FR-030, NFR-008).
//
// Grid: equal-width columns, never masonry (ADR-012): two on phones, then as
// many 240px+ columns as fit. List: one column, at most 640px wide. The
// choice comes from the top bar and is kept per device (stores/ui.ts).
// Headings appear only when there are pinned notes, so a board without
// them is one plain section.
//
// Drag & Drop (FR-021, ADR-011, ADR-012): each section is its own sortable
// list, so a card never leaves Pinned or Others. A mouse drags at once; on
// touch screens a long press (300 ms) starts the drag, so scrolling the
// board still works. The empty dashed box shows where the card will land.
//
// New notes and editing (P5-T11): the "write a note" box on desktop and the
// + button on phones open the editor for a new note; a click on a card
// opens it for that note. The board shows what the editor saved.
// The open editor is in the address (?note=<id> or ?note=new), so the
// phone's back button closes it like a page, and a refresh reopens it.
//
// Drafts (P5-T12, FR-016): changes that failed to save are kept on this
// device. The board sends them when it loads, when the connection comes
// back and when the editor closes. A draft that needs the user (the note
// changed elsewhere or was deleted) is listed in a banner above the
// notes; opening it shows the user's text and the conflict dialog.
//
// Card actions (P6-T10): colour (FR-026), labels (FR-028, the label
// picker) and copy (FR-020), from the card's desktop bar or the phone's
// card menu.
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import draggable from 'vuedraggable'

import AppIcon from '../../components/base/AppIcon.vue'
import AppToast from '../../components/base/AppToast.vue'
import EmptyState from '../../components/base/EmptyState.vue'
import ErrorBanner from '../../components/base/ErrorBanner.vue'
import NoteCardSkeleton from '../../components/base/NoteCardSkeleton.vue'
import CardMenuSheet from '../../components/board/CardMenuSheet.vue'
import NoteCard from '../../components/board/NoteCard.vue'
import NoteEditor from '../../components/editor/NoteEditor.vue'
import LabelPicker from '../../components/labels/LabelPicker.vue'
import { errorMessage } from '../../lib/errors.fa'
import type { NoteColor } from '../../lib/notePalette'
import { mountRtlGrid } from '../../lib/sortableRtlGrid'
import type { Note } from '../../lib/notes'
import { findDraft, type NoteDraft } from '../../lib/drafts'
import { syncDrafts } from '../../lib/draftSync'
import type { CloseResult, EditorRequest } from '../../lib/noteSession'
import { useAuthStore } from '../../stores/auth'
import { useBoardStore, type SectionName } from '../../stores/board'
import { useLabelsStore } from '../../stores/labels'
import { useUiStore } from '../../stores/ui'

mountRtlGrid()

const board = useBoardStore()
const ui = useUiStore()

const labelsStore = useLabelsStore()
const findNote = (id: string | null): Note | null =>
  id === null ? null : ([...board.pinned, ...board.others].find((n) => n.id === id) ?? null)
/** The phone's card menu follows the note, so a new colour shows at once. */
const menuNoteId = ref<string | null>(null)
const menuNote = computed(() => findNote(menuNoteId.value))
/** The note whose labels are being picked (FR-028). */
const pickerNoteId = ref<string | null>(null)
const pickerNote = computed(() => findNote(pickerNoteId.value))
const pickerError = ref<string | null>(null)
const pickerBusy = ref(false)
const toast = ref<{
  id: number
  message: string
  tone: 'error' | 'info'
  /** Only the archive toast has one: «برگرداندن» (ADR-012, FR-030). */
  action?: { label: string; run: () => void }
} | null>(null)
/** The note in the editor; `note: null` is a new note. */
const editing = ref<{
  key: number
  note: Note | null
  draft: NoteDraft | null
  /** A new note: text or checklist (FR-015, Board mockup). */
  newType?: 'TEXT' | 'CHECKLIST'
  /** A new note with images picked on the board (FR-025). */
  files?: File[]
} | null>(null)
const editorRef = ref<InstanceType<typeof NoteEditor> | null>(null)
let editorKey = 0
const route = useRoute()
const router = useRouter()
/** The editor's address entry was added by this page (so Back removes it). */
let addressPushed = false

/** The note id in the address, 'new', or null. */
function noteInAddress(): string | null {
  const value = route.query.note
  return typeof value === 'string' && value !== '' ? value : null
}
let toastId = 0

const auth = useAuthStore()
/** Drafts are kept per user (design document 4.6). */
const userId = computed(() => auth.user?.id ?? null)
/** Drafts that wait for the user (conflict, deleted note). */
const waitingDrafts = ref<NoteDraft[]>([])
let syncing = false

/** Send drafts kept on this device. Not while the editor is open: it handles its own. */
async function syncNow(): Promise<void> {
  const owner = userId.value
  if (!owner || syncing || editing.value || board.status !== 'ready') return
  syncing = true
  try {
    const result = await syncDrafts(owner)
    for (const note of result.saved) board.upsert(note)
    if (!result.offline) waitingDrafts.value = result.waiting
  } finally {
    syncing = false
  }
}

function onOnline(): void {
  void syncNow()
}

/**
 * Open a waiting draft. Its note may be gone from the board (deleted or in
 * the trash); the editor then finds that out and offers "save as new".
 */
function openDraft(draft: NoteDraft): void {
  const onBoard = [...board.pinned, ...board.others].find((n) => n.id === draft.noteId)
  const note: Note | null =
    onBoard ??
    (draft.noteId === null
      ? null
      : {
          id: draft.noteId,
          note_type: draft.noteType,
          // The server's text is unknown: the draft is what gets sent.
          title: '',
          content_html: null,
          color_code: 'DEFAULT',
          is_pinned: false,
          status: 'ACTIVE',
          version: draft.baseVersion ?? 0,
          created_at: draft.savedAt,
          updated_at: draft.savedAt,
          items: [],
        })
  waitingDrafts.value = waitingDrafts.value.filter((d) => d !== draft)
  showEditor(note, draft)
}

const isEmpty = computed(() => board.pinned.length === 0 && board.others.length === 0)
const layoutClass = computed(() =>
  ui.viewMode === 'list'
    ? 'board-cards mx-auto flex max-w-[640px] flex-col gap-2.5 md:gap-3'
    : 'board-cards grid grid-cols-2 items-start gap-2.5 md:grid-cols-[repeat(auto-fill,minmax(240px,1fr))] md:gap-4',
)

onMounted(async () => {
  window.addEventListener('online', onOnline)
  await board.load()
  // A refresh with the editor open: open it again, if the note is here.
  const wanted = noteInAddress()
  if (wanted !== null) {
    const note = wanted === 'new' ? null : [...board.pinned, ...board.others].find((n) => n.id === wanted)
    if (note === undefined) void router.replace({ query: {} })
    else editing.value = { key: ++editorKey, note, draft: note ? await draftOf(note) : null }
  }
  await syncNow()
})

onBeforeUnmount(() => {
  window.removeEventListener('online', onOnline)
})

async function draftOf(note: Note): Promise<NoteDraft | null> {
  return userId.value ? findDraft(userId.value, note.id) : null
}

// Back button (or any change of the address) while the editor is open:
// close it as the close button would. If the last save failed, the editor
// stays open and its address comes back.
watch(
  () => route.query.note,
  async () => {
    if (!editing.value || noteInAddress() !== null) return
    const current = editing.value
    const done = (await editorRef.value?.close()) ?? true
    if (!done && editing.value === current) {
      addressPushed = true
      void router.push({ query: { note: editorRef.value?.session.note.value?.id ?? 'new' } })
    }
  },
)

function pinFromMenu(): void {
  if (menuNote.value) void togglePin(menuNote.value)
}

function showError(code: string | null): void {
  if (code) toast.value = { id: ++toastId, message: errorMessage(code), tone: 'error' }
}

async function colorNote(note: Note, color: NoteColor): Promise<void> {
  showError(await board.color(note, color))
}

async function copyNote(note: Note): Promise<void> {
  showError(await board.copy(note))
}

/** FR-030: archive; the toast's «برگرداندن» takes it out again (ADR-012). */
async function archiveNote(note: Note): Promise<void> {
  const result = await board.leave(note, 'archive')
  if ('code' in result) return showError(result.code)
  const id = ++toastId
  toast.value = {
    id,
    message: 'یادداشت آرشیو شد',
    tone: 'info',
    action: {
      label: 'برگرداندن',
      run: async () => {
        if (toast.value?.id === id) toast.value = null
        const undone = await board.leave(result.note, 'unarchive')
        if ('code' in undone) showError(undone.code)
      },
    },
  }
}

/** FR-031: to the trash; no Undo (ADR-012), the trash page restores it. */
async function trashFromCard(note: Note): Promise<void> {
  const result = await board.leave(note, 'trash')
  if ('code' in result) return showError(result.code)
  toast.value = { id: ++toastId, message: 'یادداشت به سطل زباله منتقل شد', tone: 'info' }
}

function openPicker(note: Note): void {
  pickerError.value = null
  pickerNoteId.value = note.id
}

async function toggleLabel(labelId: string, linked: boolean): Promise<void> {
  const note = pickerNote.value
  if (!note) return
  pickerBusy.value = true
  pickerError.value = await board.label(note, labelId, linked)
  pickerBusy.value = false
}

async function createAndLink(name: string): Promise<void> {
  pickerBusy.value = true
  const result = await labelsStore.create(name)
  pickerBusy.value = false
  if ('code' in result) pickerError.value = result.code
  else await toggleLabel(result.label.id, true)
}

// A drag ends with a mouse-up on the card, and the browser may follow it
// with a click: that click must not open the editor.
let dragging = false

function onDragStart(): void {
  dragging = true
}

function onDragEnd(): void {
  setTimeout(() => {
    dragging = false
  }, 0)
}

function showEditor(note: Note | null, draft: NoteDraft | null, newType: 'TEXT' | 'CHECKLIST' = 'TEXT'): void {
  editing.value = { key: ++editorKey, note, draft, newType }
  addressPushed = true
  void router.push({ query: { note: note?.id ?? 'new' } })
}

/** "Note with image" (Board mockup): pick files, then a new note gets them. */
const imageInput = ref<HTMLInputElement | null>(null)

function onBoardImages(event: Event): void {
  const input = event.target as HTMLInputElement
  const files = [...(input.files ?? [])]
  input.value = ''
  if (files.length === 0 || editing.value) return
  showEditor(null, null)
  editing.value!.files = files
}

async function openEditor(note: Note | null, newType: 'TEXT' | 'CHECKLIST' = 'TEXT'): Promise<void> {
  if (dragging || editing.value) return
  // Unsaved changes of this note on this device come first (FR-016).
  showEditor(note, note ? await draftOf(note) : null, newType)
}

/** The editor resolved a conflict: the other note changed or left. */
function onOther(change: { saved: Note } | { removedId: string }): void {
  if ('saved' in change) board.upsert(change.saved)
  else board.remove(change.removedId)
}

/** Saved from the editor: update the card; a new note gets its id in the address. */
function onSaved(note: Note): void {
  board.upsert(note)
  // A new note, or the user's text saved as a new note after a conflict.
  const inAddress = noteInAddress()
  if (inAddress !== null && inAddress !== note.id && editorRef.value?.session.note.value?.id === note.id) {
    void router.replace({ query: { note: note.id } })
  }
}

function onEditorClosed(result: Exclude<CloseResult, { kind: 'failed' }>, request?: EditorRequest): void {
  editing.value = null
  if (noteInAddress() !== null) {
    if (addressPushed) router.back()
    else void router.replace({ query: {} })
  }
  addressPushed = false
  if (result.kind === 'drafted') {
    toast.value = {
      id: ++toastId,
      message: 'تغییرات روی همین دستگاه نگه داشته شد و پس از اتصال دوباره ارسال می‌شود.',
      tone: 'info',
    }
  }
  if (result.kind === 'trashed') {
    board.remove(result.note.id)
    toast.value = { id: ++toastId, message: 'یادداشت خالی به سطل زباله منتقل شد.', tone: 'info' }
  }
  // Archive or trash from the editor: saved first, then as from a card.
  if (result.kind === 'kept' && request === 'archive') void archiveNote(result.note)
  if (result.kind === 'kept' && request === 'trash') void trashFromCard(result.note)
  // Other drafts may be waiting for the editor to close.
  void syncNow()
}

async function togglePin(note: Note): Promise<void> {
  showError(await board.togglePin(note))
}

/**
 * Sortable options shared by both sections.
 *
 * forceFallback: SortableJS draws its own copy of the card under the
 * pointer instead of the browser's native drag image, so mouse and touch
 * behave the same and the copy follows the pointer smoothly.
 * fallbackOnBody: that copy lives on <body>, outside the card grid, so it
 * never counts as a card or gets clipped.
 * fallbackTolerance: the pointer must move a few pixels before a drag
 * starts, so a click on the card stays a click.
 * delay + delayOnTouchOnly: on touch screens a long press starts the drag
 * (ADR-012) and a quick swipe still scrolls the page.
 * rtlGrid: our plugin decides where the card goes, because SortableJS's own
 * rule assumes a left-to-right grid (see lib/sortableRtlGrid.ts).
 * filter: buttons on the card (pin, ⋮) never start a drag.
 */
const dragOptions = {
  animation: 180,
  forceFallback: true,
  fallbackTolerance: 5,
  fallbackOnBody: true,
  delay: 300,
  delayOnTouchOnly: true,
  touchStartThreshold: 8,
  rtlGrid: true,
  filter: 'button',
  preventOnFilter: false,
  scroll: true,
  scrollSensitivity: 80,
  ghostClass: 'drag-ghost',
  chosenClass: 'drag-chosen',
  dragClass: 'drag-moving',
}

interface SortableChange {
  moved?: { oldIndex: number; newIndex: number }
}

async function onChange(section: SectionName, e: SortableChange): Promise<void> {
  if (e.moved) showError(await board.moveWithin(section, e.moved.oldIndex, e.moved.newIndex))
}
</script>

<template>
  <!-- pb-20: the phone + button (84px from the bottom) must not cover the last cards. -->
  <section aria-labelledby="board-heading" class="pb-20 md:pb-0">
    <h1 id="board-heading" class="sr-only">یادداشت‌ها</h1>

    <!-- New note (Board mockup): desktop box with "new checklist"; phones use the + button. -->
    <div
      class="mx-auto mb-8 hidden h-[52px] w-full max-w-[600px] items-center gap-1 rounded-card border border-border bg-surface ps-4 pe-2 shadow-[0_1px_3px_rgba(28,32,36,.08)] hover:shadow-[0_2px_6px_rgba(28,32,36,.12)] md:flex"
    >
      <button
        type="button"
        class="h-full flex-1 text-start text-[15px] text-text-muted focus-visible:outline-2 focus-visible:outline-primary"
        @click="openEditor(null)"
      >
        یادداشت بنویسید…
      </button>
      <button
        type="button"
        aria-label="چک‌لیست جدید"
        title="چک‌لیست جدید"
        class="inline-flex size-10 items-center justify-center rounded-full text-text-secondary hover:bg-hover focus-visible:outline-2 focus-visible:outline-primary"
        @click="openEditor(null, 'CHECKLIST')"
      >
        <AppIcon name="check-square" :size="20" />
      </button>
      <button
        type="button"
        aria-label="یادداشت با تصویر"
        title="یادداشت با تصویر"
        class="inline-flex size-10 items-center justify-center rounded-full text-text-secondary hover:bg-hover focus-visible:outline-2 focus-visible:outline-primary"
        @click="imageInput?.click()"
      >
        <AppIcon name="image" :size="20" />
      </button>
      <input
        ref="imageInput"
        type="file"
        accept="image/jpeg,image/png,image/webp"
        multiple
        class="hidden"
        data-testid="board-image-input"
        @change="onBoardImages"
      />
    </div>

    <!-- Drafts that need the user (FR-016, FR-017). -->
    <ul v-if="waitingDrafts.length" class="mx-auto mb-6 flex max-w-[600px] flex-col gap-2" aria-label="تغییرات ذخیره‌نشده">
      <li
        v-for="draft in waitingDrafts"
        :key="draft.noteId ?? draft.localId"
        class="flex items-center gap-3 rounded-card bg-warning-bg px-4 py-2.5 text-sm leading-[1.7] text-warning"
      >
        <AppIcon name="alert" :size="20" class="shrink-0" />
        <span class="min-w-0 flex-1">
          تغییرات ذخیره‌نشده
          <b v-if="draft.title.trim()">«{{ draft.title.trim() }}»</b>
          روی همین دستگاه مانده است.
        </span>
        <button
          type="button"
          class="shrink-0 rounded-md p-2 font-bold focus-visible:outline-2 focus-visible:outline-warning"
          @click="openDraft(draft)"
        >
          بررسی
        </button>
      </li>
    </ul>

    <div v-if="board.status === 'loading' || board.status === 'idle'" :class="layoutClass" aria-busy="true">
      <span class="sr-only" role="status">در حال بارگذاری یادداشت‌ها</span>
      <NoteCardSkeleton v-for="i in 6" :key="i" :lines="i % 3 + 1" />
    </div>

    <div v-else-if="board.status === 'error'" class="mx-auto max-w-[640px]">
      <ErrorBanner :message="errorMessage(board.errorCode)" @retry="board.load()" />
    </div>

    <EmptyState
      v-else-if="isEmpty"
      icon="note"
      title="یادداشت‌هایی که اضافه می‌کنید اینجا نمایش داده می‌شوند"
    />

    <template v-else>
      <section v-if="board.pinned.length" aria-labelledby="pinned-heading" class="mb-6 md:mb-8">
        <h2 id="pinned-heading" class="mx-1 mb-2 text-xs font-bold text-text-muted md:mb-2.5">پین‌شده</h2>
        <draggable
          :model-value="board.pinned"
          item-key="id"
          tag="div"
          :class="layoutClass"
          group="pinned"
          v-bind="dragOptions"
          @change="onChange('pinned', $event)"
          @start="onDragStart"
          @end="onDragEnd"
        >
          <template #item="{ element: note }">
            <NoteCard
              :note="note"
              :busy="board.busy.has(note.id)"
              @toggle-pin="togglePin(note)"
              @open-menu="menuNoteId = note.id"
              @open="openEditor(note)"
              @color="colorNote(note, $event)"
              @labels="openPicker(note)"
              @copy="copyNote(note)"
              @archive="archiveNote(note)"
              @trash="trashFromCard(note)"
            />
          </template>
        </draggable>
      </section>

      <section v-if="board.others.length" :aria-labelledby="board.pinned.length ? 'others-heading' : undefined">
        <h2 v-if="board.pinned.length" id="others-heading" class="mx-1 mb-2 text-xs font-bold text-text-muted md:mb-2.5">
          سایر یادداشت‌ها
        </h2>
        <draggable
          :model-value="board.others"
          item-key="id"
          tag="div"
          :class="layoutClass"
          group="others"
          v-bind="dragOptions"
          @change="onChange('others', $event)"
          @start="onDragStart"
          @end="onDragEnd"
        >
          <template #item="{ element: note }">
            <NoteCard
              :note="note"
              :busy="board.busy.has(note.id)"
              @toggle-pin="togglePin(note)"
              @open-menu="menuNoteId = note.id"
              @open="openEditor(note)"
              @color="colorNote(note, $event)"
              @labels="openPicker(note)"
              @copy="copyNote(note)"
              @archive="archiveNote(note)"
              @trash="trashFromCard(note)"
            />
          </template>
        </draggable>
      </section>
    </template>

    <CardMenuSheet
      v-if="menuNote"
      :note="menuNote"
      :busy="board.busy.has(menuNote.id)"
      @close="menuNoteId = null"
      @toggle-pin="pinFromMenu"
      @color="colorNote(menuNote, $event)"
      @labels="openPicker(menuNote)"
      @copy="copyNote(menuNote)"
      @archive="archiveNote(menuNote)"
      @trash="trashFromCard(menuNote)"
    />

    <LabelPicker
      v-if="pickerNote"
      :selected="pickerNote.labels ?? []"
      :busy="pickerBusy || board.busy.has(pickerNote.id)"
      :error="pickerError"
      @toggle="toggleLabel"
      @create="createAndLink"
      @close="pickerNoteId = null"
    />

    <!-- New note on phones (MBoard mockup). -->
    <button
      type="button"
      aria-label="یادداشت جدید"
      class="fixed bottom-6 left-4 z-30 inline-flex size-15 items-center justify-center rounded-[18px] bg-primary text-white shadow-[0_6px_18px_rgba(15,110,98,.35)] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary md:hidden"
      @click="openEditor(null)"
    >
      <AppIcon name="plus" :size="28" />
    </button>

    <NoteEditor
      v-if="editing"
      ref="editorRef"
      :key="editing.key"
      :note="editing.note"
      :user-id="userId"
      :draft="editing.draft"
      :new-type="editing.newType"
      :files="editing.files"
      @saved="onSaved"
      @other="onOther"
      @closed="onEditorClosed"
    />

    <div class="pointer-events-none fixed inset-x-4 bottom-4 z-40 flex justify-center" aria-live="polite">
      <AppToast
        v-if="toast"
        :key="toast.id"
        class="pointer-events-auto"
        :message="toast.message"
        :tone="toast.tone"
        :action-label="toast.action?.label"
        @action="toast.action?.run()"
        @close="toast = null"
      />
    </div>
  </section>
</template>

<style>
/*
 * Not scoped: SortableJS puts the dragged copy on <body> (fallbackOnBody),
 * outside this component. The class names are used only by the board.
 */

/* Drop target (Board mockup): a dashed box where the card will land. */
.drag-ghost {
  border: 2px dashed var(--color-primary) !important;
  background: rgb(15 110 98 / 0.05) !important;
  box-shadow: none !important;
}
.drag-ghost > * {
  visibility: hidden;
}
.drag-moving {
  box-shadow: 0 10px 28px rgb(28 32 36 / 0.22) !important;
  opacity: 0.95 !important;
  cursor: grabbing;
}
/* A long press must not select text or open the phone's callout menu. */
.board-cards > article {
  user-select: none;
  -webkit-user-select: none;
  -webkit-touch-callout: none;
}
</style>
