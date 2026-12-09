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
import { computed, onMounted, ref, watch } from 'vue'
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
import { errorMessage } from '../../lib/errors.fa'
import { mountRtlGrid } from '../../lib/sortableRtlGrid'
import type { Note } from '../../lib/notes'
import type { CloseResult } from '../../lib/noteSession'
import { useBoardStore, type SectionName } from '../../stores/board'
import { useUiStore } from '../../stores/ui'

mountRtlGrid()

const board = useBoardStore()
const ui = useUiStore()

const menuNote = ref<Note | null>(null)
const toast = ref<{ id: number; message: string; tone: 'error' | 'info' } | null>(null)
/** The note in the editor; `note: null` is a new note. */
const editing = ref<{ key: number; note: Note | null } | null>(null)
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

const isEmpty = computed(() => board.pinned.length === 0 && board.others.length === 0)
const layoutClass = computed(() =>
  ui.viewMode === 'list'
    ? 'board-cards mx-auto flex max-w-[640px] flex-col gap-2.5 md:gap-3'
    : 'board-cards grid grid-cols-2 items-start gap-2.5 md:grid-cols-[repeat(auto-fill,minmax(240px,1fr))] md:gap-4',
)

onMounted(async () => {
  await board.load()
  // A refresh with the editor open: open it again, if the note is here.
  const wanted = noteInAddress()
  if (wanted === null) return
  const note = wanted === 'new' ? null : [...board.pinned, ...board.others].find((n) => n.id === wanted)
  if (note === undefined) void router.replace({ query: {} })
  else editing.value = { key: ++editorKey, note }
})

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

function openEditor(note: Note | null): void {
  if (dragging || editing.value) return
  editing.value = { key: ++editorKey, note }
  addressPushed = true
  void router.push({ query: { note: note?.id ?? 'new' } })
}

/** Saved from the editor: update the card; a new note gets its id in the address. */
function onSaved(note: Note): void {
  board.upsert(note)
  if (noteInAddress() === 'new') void router.replace({ query: { note: note.id } })
}

function onEditorClosed(result: Exclude<CloseResult, { kind: 'failed' }>): void {
  editing.value = null
  if (noteInAddress() !== null) {
    if (addressPushed) router.back()
    else void router.replace({ query: {} })
  }
  addressPushed = false
  if (result.kind === 'trashed') {
    board.remove(result.note.id)
    toast.value = { id: ++toastId, message: 'یادداشت خالی به سطل زباله منتقل شد.', tone: 'info' }
  }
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
  <section aria-labelledby="board-heading">
    <h1 id="board-heading" class="sr-only">یادداشت‌ها</h1>

    <!-- New note (Board mockup): desktop box; phones use the + button. -->
    <button
      type="button"
      class="mx-auto mb-8 hidden h-[52px] w-full max-w-[600px] items-center rounded-card border border-border bg-surface px-4 text-start text-[15px] text-text-muted shadow-[0_1px_3px_rgba(28,32,36,.08)] hover:shadow-[0_2px_6px_rgba(28,32,36,.12)] focus-visible:outline-2 focus-visible:outline-primary md:flex"
      @click="openEditor(null)"
    >
      یادداشت بنویسید…
    </button>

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
              @open-menu="menuNote = note"
              @open="openEditor(note)"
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
              @open-menu="menuNote = note"
              @open="openEditor(note)"
            />
          </template>
        </draggable>
      </section>
    </template>

    <CardMenuSheet
      v-if="menuNote"
      :note="menuNote"
      @close="menuNote = null"
      @toggle-pin="pinFromMenu"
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
      @saved="onSaved"
      @closed="onEditorClosed"
    />

    <div class="pointer-events-none fixed inset-x-4 bottom-4 z-40 flex justify-center" aria-live="polite">
      <AppToast
        v-if="toast"
        :key="toast.id"
        class="pointer-events-auto"
        :message="toast.message"
        :tone="toast.tone"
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
