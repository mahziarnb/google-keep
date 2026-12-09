<script setup lang="ts">
// Notes board (Board, BoardList, MBoard mockups; FR-021, FR-030, NFR-008).
//
// Grid: equal-width columns, never masonry (ADR-012): two on phones, then as
// many 240px+ columns as fit. List: one column, at most 640px wide. The
// choice comes from the top bar and is kept per device (stores/ui.ts).
// Headings appear only when there are pinned notes, so a board without
// them is one plain section.
import { computed, onMounted, ref } from 'vue'

import AppToast from '../../components/base/AppToast.vue'
import EmptyState from '../../components/base/EmptyState.vue'
import ErrorBanner from '../../components/base/ErrorBanner.vue'
import NoteCardSkeleton from '../../components/base/NoteCardSkeleton.vue'
import CardMenuSheet from '../../components/board/CardMenuSheet.vue'
import NoteCard from '../../components/board/NoteCard.vue'
import { errorMessage } from '../../lib/errors.fa'
import type { Note } from '../../lib/notes'
import { useBoardStore } from '../../stores/board'
import { useUiStore } from '../../stores/ui'

const board = useBoardStore()
const ui = useUiStore()

const menuNote = ref<Note | null>(null)
const toast = ref<{ id: number; message: string } | null>(null)
let toastId = 0

const isEmpty = computed(() => board.pinned.length === 0 && board.others.length === 0)
const layoutClass = computed(() =>
  ui.viewMode === 'list'
    ? 'mx-auto flex max-w-[640px] flex-col gap-2.5 md:gap-3'
    : 'grid grid-cols-2 items-start gap-2.5 md:grid-cols-[repeat(auto-fill,minmax(240px,1fr))] md:gap-4',
)

onMounted(() => {
  void board.load()
})

function pinFromMenu(): void {
  if (menuNote.value) void togglePin(menuNote.value)
}

async function togglePin(note: Note): Promise<void> {
  const code = await board.togglePin(note)
  if (code) toast.value = { id: ++toastId, message: errorMessage(code) }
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
        <div :class="layoutClass">
          <NoteCard
            v-for="note in board.pinned"
            :key="note.id"
            :note="note"
            :busy="board.busy.has(note.id)"
            @toggle-pin="togglePin(note)"
            @open-menu="menuNote = note"
          />
        </div>
      </section>

      <section v-if="board.others.length" :aria-labelledby="board.pinned.length ? 'others-heading' : undefined">
        <h2 v-if="board.pinned.length" id="others-heading" class="mx-1 mb-2 text-xs font-bold text-text-muted md:mb-2.5">
          سایر یادداشت‌ها
        </h2>
        <div :class="layoutClass">
          <NoteCard
            v-for="note in board.others"
            :key="note.id"
            :note="note"
            :busy="board.busy.has(note.id)"
            @toggle-pin="togglePin(note)"
            @open-menu="menuNote = note"
          />
        </div>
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
