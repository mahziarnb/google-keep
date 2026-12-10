<script setup lang="ts">
// Trash (FR-031, UC-006; Trash and TrashPreview mockups): notes in the trash,
// most recently trashed first (A-41), each with the days left before the
// purge (FR-032). Notes here are read-only: a click opens the preview.
// Restore puts the note back where it was (active or archived, unpinned).
// Delete forever and "empty the trash" ask first: they cannot be undone
// (A-43). No toast here has an Undo (ADR-012).
import { computed, onMounted, ref } from 'vue'

import AppIcon from '../../components/base/AppIcon.vue'
import AppToast from '../../components/base/AppToast.vue'
import BaseButton from '../../components/base/BaseButton.vue'
import BaseDialog from '../../components/base/BaseDialog.vue'
import EmptyState from '../../components/base/EmptyState.vue'
import ErrorBanner from '../../components/base/ErrorBanner.vue'
import NoteCardSkeleton from '../../components/base/NoteCardSkeleton.vue'
import TrashCard from '../../components/trash/TrashCard.vue'
import TrashPreview from '../../components/trash/TrashPreview.vue'
import { ApiError } from '../../lib/api'
import { errorMessage } from '../../lib/errors.fa'
import { deleteForever, emptyTrash, fetchTrash, restoreNote, type Note } from '../../lib/notes'
import { useUiStore } from '../../stores/ui'

const ui = useUiStore()

const notes = ref<Note[]>([])
const status = ref<'loading' | 'ready' | 'error'>('loading')
const errorCode = ref<string | null>(null)
const busy = ref<Set<string>>(new Set())
const toast = ref<{ id: number; message: string; tone: 'error' | 'info' } | null>(null)
let toastId = 0

const layoutClass = computed(() =>
  ui.viewMode === 'list'
    ? 'mx-auto flex max-w-[640px] flex-col gap-2.5 md:gap-3'
    : 'grid grid-cols-2 items-start gap-2.5 md:grid-cols-[repeat(auto-fill,minmax(240px,1fr))] md:gap-4',
)

/** Errors after which the list no longer matches the server. */
const RELOAD_ON = new Set(['VERSION_CONFLICT', 'NOTE_NOT_FOUND', 'NOTE_EXPIRED', 'NOTE_NOT_TRASHED'])

async function load(quiet = false): Promise<void> {
  if (!quiet) status.value = 'loading'
  errorCode.value = null
  try {
    notes.value = (await fetchTrash()).notes
    status.value = 'ready'
  } catch (err) {
    errorCode.value = err instanceof ApiError ? err.code : 'NETWORK_ERROR'
    status.value = 'error'
  }
}
onMounted(() => void load())

function say(message: string, tone: 'error' | 'info' = 'info'): void {
  toast.value = { id: ++toastId, message, tone }
}

const codeOf = (err: unknown): string => (err instanceof ApiError ? err.code : 'NETWORK_ERROR')

// --- Preview -----------------------------------------------------------------

const previewId = ref<string | null>(null)
const preview = computed(() => notes.value.find((n) => n.id === previewId.value) ?? null)

// --- Restore -----------------------------------------------------------------

async function restore(note: Note): Promise<void> {
  if (busy.value.has(note.id)) return
  busy.value.add(note.id)
  try {
    await restoreNote(note)
    notes.value = notes.value.filter((n) => n.id !== note.id)
    if (previewId.value === note.id) previewId.value = null
    say('یادداشت بازیابی شد')
  } catch (err) {
    const code = codeOf(err)
    say(errorMessage(code), 'error')
    if (RELOAD_ON.has(code)) await load(true)
  } finally {
    busy.value.delete(note.id)
  }
}

// --- Delete forever and empty the trash (asked first, A-43) ------------------

const confirm = ref<{ kind: 'one'; note: Note } | { kind: 'all' } | null>(null)
const confirmBusy = ref(false)

async function confirmed(): Promise<void> {
  const what = confirm.value
  if (!what || confirmBusy.value) return
  confirmBusy.value = true
  try {
    if (what.kind === 'one') {
      await deleteForever(what.note.id)
      notes.value = notes.value.filter((n) => n.id !== what.note.id)
      if (previewId.value === what.note.id) previewId.value = null
      say('یادداشت برای همیشه حذف شد')
    } else {
      await emptyTrash()
      notes.value = []
      previewId.value = null
      say('سطل زباله خالی شد')
    }
    confirm.value = null
  } catch (err) {
    const code = codeOf(err)
    confirm.value = null
    say(errorMessage(code), 'error')
    await load(true)
  } finally {
    confirmBusy.value = false
  }
}
</script>

<template>
  <section aria-labelledby="trash-heading">
    <!-- Visible on phones, where no sidebar shows the page (like Archive); desktop keeps the mockup. -->
    <div class="mx-1 mb-4 flex items-center gap-2.5 md:sr-only">
      <AppIcon name="trash" :size="22" class="text-text-secondary" />
      <h1 id="trash-heading" class="text-lg font-bold">سطل زباله</h1>
    </div>
    <div
      class="mx-auto mb-5 flex max-w-[760px] flex-wrap items-center justify-center gap-x-4 gap-y-1 text-center text-sm text-text-secondary md:mb-7"
    >
      <span>یادداشت‌های سطل زباله پس از ۷ روز برای همیشه حذف می‌شوند.</span>
      <BaseButton v-if="status === 'ready' && notes.length" variant="ghost" @click="confirm = { kind: 'all' }">
        خالی کردن سطل زباله
      </BaseButton>
    </div>

    <div v-if="status === 'loading'" :class="layoutClass" aria-busy="true">
      <span class="sr-only" role="status">در حال بارگذاری یادداشت‌ها</span>
      <NoteCardSkeleton v-for="i in 4" :key="i" :lines="(i % 3) + 1" />
    </div>

    <div v-else-if="status === 'error'" class="mx-auto max-w-[640px]">
      <ErrorBanner :message="errorMessage(errorCode)" @retry="load()" />
    </div>

    <EmptyState v-else-if="notes.length === 0" icon="trash" title="سطل زباله خالی است" />

    <div v-else :class="layoutClass">
      <TrashCard
        v-for="note in notes"
        :key="note.id"
        :note="note"
        :busy="busy.has(note.id)"
        @open="previewId = note.id"
        @restore="restore(note)"
        @delete="confirm = { kind: 'one', note }"
      />
    </div>

    <TrashPreview
      v-if="preview && !confirm"
      :note="preview"
      :busy="busy.has(preview.id)"
      @close="previewId = null"
      @restore="restore(preview)"
      @delete="confirm = { kind: 'one', note: preview }"
    />

    <BaseDialog
      v-if="confirm"
      :title="confirm.kind === 'all' ? 'سطل زباله خالی شود؟' : 'یادداشت برای همیشه حذف شود؟'"
      icon="trash"
      tone="danger"
      :width="420"
      :busy="confirmBusy"
      @close="confirm = null"
    >
      <p class="text-sm leading-[1.85] text-text-secondary">
        {{
          confirm.kind === 'all'
            ? 'همه یادداشت‌های سطل زباله، همراه با تصاویر و تاریخچه آن‌ها، برای همیشه حذف می‌شوند. این کار برگشت‌پذیر نیست.'
            : 'این یادداشت، همراه با تصاویر و تاریخچه آن، برای همیشه حذف می‌شود. این کار برگشت‌پذیر نیست.'
        }}
      </p>
      <template #actions>
        <BaseButton variant="secondary" :disabled="confirmBusy" @click="confirm = null">انصراف</BaseButton>
        <BaseButton variant="danger" :loading="confirmBusy" @click="confirmed">
          {{ confirm.kind === 'all' ? 'خالی کردن سطل زباله' : 'حذف برای همیشه' }}
        </BaseButton>
      </template>
    </BaseDialog>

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
