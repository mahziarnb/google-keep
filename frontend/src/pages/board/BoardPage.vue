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
import { computed, onMounted, ref } from 'vue'
import draggable from 'vuedraggable'

import AppToast from '../../components/base/AppToast.vue'
import EmptyState from '../../components/base/EmptyState.vue'
import ErrorBanner from '../../components/base/ErrorBanner.vue'
import NoteCardSkeleton from '../../components/base/NoteCardSkeleton.vue'
import CardMenuSheet from '../../components/board/CardMenuSheet.vue'
import NoteCard from '../../components/board/NoteCard.vue'
import { errorMessage } from '../../lib/errors.fa'
import { mountRtlGrid } from '../../lib/sortableRtlGrid'
import type { Note } from '../../lib/notes'
import { useBoardStore, type SectionName } from '../../stores/board'
import { useUiStore } from '../../stores/ui'

mountRtlGrid()

const board = useBoardStore()
const ui = useUiStore()

const menuNote = ref<Note | null>(null)
const toast = ref<{ id: number; message: string } | null>(null)
let toastId = 0

const isEmpty = computed(() => board.pinned.length === 0 && board.others.length === 0)
const layoutClass = computed(() =>
  ui.viewMode === 'list'
    ? 'board-cards mx-auto flex max-w-[640px] flex-col gap-2.5 md:gap-3'
    : 'board-cards grid grid-cols-2 items-start gap-2.5 md:grid-cols-[repeat(auto-fill,minmax(240px,1fr))] md:gap-4',
)

onMounted(() => {
  void board.load()
})

function pinFromMenu(): void {
  if (menuNote.value) void togglePin(menuNote.value)
}

function showError(code: string | null): void {
  if (code) toast.value = { id: ++toastId, message: errorMessage(code) }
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
        >
          <template #item="{ element: note }">
            <NoteCard
              :note="note"
              :busy="board.busy.has(note.id)"
              @toggle-pin="togglePin(note)"
              @open-menu="menuNote = note"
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
        >
          <template #item="{ element: note }">
            <NoteCard
              :note="note"
              :busy="board.busy.has(note.id)"
              @toggle-pin="togglePin(note)"
              @open-menu="menuNote = note"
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

    <div class="pointer-events-none fixed inset-x-4 bottom-4 z-40 flex justify-center" aria-live="polite">
      <AppToast
        v-if="toast"
        :key="toast.id"
        class="pointer-events-auto"
        :message="toast.message"
        tone="error"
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
