<script setup lang="ts">
// Label view (FR-028; LabelView mockup): every active and archived note
// with this label, in board order (pinned, others, then archived, A-36).
// Archived cards show «آرشیو». There is no drag & drop here: order belongs
// to the board. A card opens the editor; colour, labels, copy and pin work
// as on the board. After any change the list is loaded again, so a note
// that lost the label (or was emptied into the trash) leaves the view.
// The open editor is in the address (?note=<id>), as on the board.
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import AppIcon from '../../components/base/AppIcon.vue'
import AppToast from '../../components/base/AppToast.vue'
import EmptyState from '../../components/base/EmptyState.vue'
import ErrorBanner from '../../components/base/ErrorBanner.vue'
import NoteCardSkeleton from '../../components/base/NoteCardSkeleton.vue'
import CardMenuSheet from '../../components/board/CardMenuSheet.vue'
import NoteCard from '../../components/board/NoteCard.vue'
import NoteEditor from '../../components/editor/NoteEditor.vue'
import LabelPicker from '../../components/labels/LabelPicker.vue'
import { ApiError } from '../../lib/api'
import { findDraft, type NoteDraft } from '../../lib/drafts'
import { errorMessage } from '../../lib/errors.fa'
import { fetchLabelNotes } from '../../lib/labels'
import type { NoteColor } from '../../lib/notePalette'
import { copyNote, setColor, setNoteLabel, setPinned, type Note } from '../../lib/notes'
import { leaveActions, type LeaveToast } from '../../lib/leaveNote'
import type { CloseResult, EditorRequest } from '../../lib/noteSession'
import { useAuthStore } from '../../stores/auth'
import { useLabelsStore } from '../../stores/labels'
import { useUiStore } from '../../stores/ui'

const route = useRoute()
const router = useRouter()
const ui = useUiStore()
const auth = useAuthStore()
const labelsStore = useLabelsStore()

const labelId = computed(() => String(route.params.labelId ?? ''))
const label = computed(() => labelsStore.byId(labelId.value))

const notes = ref<Note[]>([])
const status = ref<'loading' | 'ready' | 'error'>('loading')
const errorCode = ref<string | null>(null)
const busy = ref<Set<string>>(new Set())
const toast = ref<{ id: number; message: string; tone: 'error' | 'info'; action?: LeaveToast['action'] } | null>(null)
let toastId = 0

const layoutClass = computed(() =>
  ui.viewMode === 'list'
    ? 'mx-auto flex max-w-[640px] flex-col gap-2.5 md:gap-3'
    : 'grid grid-cols-2 items-start gap-2.5 md:grid-cols-[repeat(auto-fill,minmax(240px,1fr))] md:gap-4',
)

/** Load the notes; `quiet` keeps the cards on screen while it runs. */
async function load(quiet = false): Promise<void> {
  const id = labelId.value
  if (!quiet) status.value = 'loading'
  errorCode.value = null
  try {
    const result = await fetchLabelNotes(id)
    if (id !== labelId.value) return
    notes.value = [...result.pinned, ...result.others, ...result.archived]
    status.value = 'ready'
  } catch (err) {
    if (id !== labelId.value) return
    errorCode.value = err instanceof ApiError ? err.code : 'NETWORK_ERROR'
    status.value = 'error'
  }
}

watch(
  labelId,
  async () => {
    void labelsStore.load()
    await load()
    // A refresh with the editor open: open it again, if the note is here.
    const wanted = noteInAddress()
    if (wanted !== null) {
      const note = notes.value.find((n) => n.id === wanted)
      if (!note) void router.replace({ query: {} })
      else editing.value = { key: ++editorKey, note, draft: await draftOf(note) }
    }
  },
  { immediate: true },
)

// The tab shows the label's name.
watch(
  () => label.value?.name,
  (name) => {
    if (name) document.title = `${name} | برگ`
  },
  { immediate: true },
)

// The label was deleted (from "Edit labels"): its view is gone.
watch(
  () => labelsStore.status === 'ready' && !label.value,
  (gone) => {
    if (gone) void router.replace({ name: 'notes' })
  },
)

function showError(code: string | null): void {
  if (code) toast.value = { id: ++toastId, message: errorMessage(code), tone: 'error' }
}

/** Run a card action, then load the view again. */
async function act(note: Note, action: () => Promise<unknown>): Promise<string | null> {
  if (busy.value.has(note.id)) return null
  busy.value.add(note.id)
  let code: string | null = null
  try {
    await action()
  } catch (err) {
    code = err instanceof ApiError ? err.code : 'NETWORK_ERROR'
  } finally {
    busy.value.delete(note.id)
  }
  await load(true)
  return code
}

const togglePin = async (note: Note): Promise<void> => showError(await act(note, () => setPinned(note, !note.is_pinned)))
const colorNote = async (note: Note, color: NoteColor): Promise<void> => {
  if (note.color_code !== color) showError(await act(note, () => setColor(note, color)))
}
const copy = async (note: Note): Promise<void> => showError(await act(note, () => copyNote(note.id)))
// Archive (with «برگرداندن»), unarchive and trash (P7-T06).
const leave = leaveActions(act, (t) => (toast.value = { id: ++toastId, tone: 'info', ...t }), showError)
function runToastAction(): void {
  const run = toast.value?.action?.run
  toast.value = null
  if (run) void run()
}

// --- Card menu (phones) and label picker --------------------------------------

const find = (id: string | null): Note | null => (id === null ? null : (notes.value.find((n) => n.id === id) ?? null))
const menuNoteId = ref<string | null>(null)
const menuNote = computed(() => find(menuNoteId.value))
const pickerNoteId = ref<string | null>(null)
const pickerNote = computed(() => find(pickerNoteId.value))
const pickerError = ref<string | null>(null)

function openPicker(note: Note): void {
  pickerError.value = null
  pickerNoteId.value = note.id
}

async function toggleLabel(id: string, linked: boolean): Promise<void> {
  const note = pickerNote.value
  if (note) pickerError.value = await act(note, () => setNoteLabel(note.id, id, linked))
  // Unlinking this view's label takes the note out of the view.
  if (!pickerNote.value) pickerNoteId.value = null
}

async function createAndLink(name: string): Promise<void> {
  const result = await labelsStore.create(name)
  if ('code' in result) pickerError.value = result.code
  else await toggleLabel(result.label.id, true)
}

// --- Editor --------------------------------------------------------------------

const userId = computed(() => auth.user?.id ?? null)
const editing = ref<{ key: number; note: Note; draft: NoteDraft | null } | null>(null)
const editorRef = ref<InstanceType<typeof NoteEditor> | null>(null)
let editorKey = 0
let addressPushed = false

function noteInAddress(): string | null {
  const value = route.query.note
  return typeof value === 'string' && value !== '' ? value : null
}

async function draftOf(note: Note): Promise<NoteDraft | null> {
  return userId.value ? findDraft(userId.value, note.id) : null
}

async function openEditor(note: Note): Promise<void> {
  if (editing.value) return
  editing.value = { key: ++editorKey, note, draft: await draftOf(note) }
  addressPushed = true
  void router.push({ query: { note: note.id } })
}

// Back button while the editor is open: close it as the close button would.
watch(
  () => route.query.note,
  async () => {
    if (!editing.value || noteInAddress() !== null) return
    const current = editing.value
    const done = (await editorRef.value?.close()) ?? true
    if (!done && editing.value === current) {
      addressPushed = true
      void router.push({ query: { note: current.note.id } })
    }
  },
)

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
    toast.value = { id: ++toastId, message: 'یادداشت خالی به سطل زباله منتقل شد.', tone: 'info' }
  }
  if (result.kind === 'kept' && (request === 'archive' || request === 'unarchive')) void leave.archive(result.note)
  else if (result.kind === 'kept' && request === 'trash') void leave.trash(result.note)
  else void load(true)
}
</script>

<template>
  <section aria-labelledby="label-heading">
    <div class="mx-1 mb-6 flex items-center gap-2.5 md:mb-8">
      <AppIcon name="tag" :size="22" class="text-text-secondary" />
      <h1 id="label-heading" class="text-lg font-bold break-words md:text-xl">{{ label?.name ?? 'برچسب' }}</h1>
      <span class="hidden text-xs text-text-muted md:inline">یادداشت‌های فعال و آرشیوشده با این برچسب</span>
    </div>

    <div v-if="status === 'loading'" :class="layoutClass" aria-busy="true">
      <span class="sr-only" role="status">در حال بارگذاری یادداشت‌ها</span>
      <NoteCardSkeleton v-for="i in 4" :key="i" :lines="(i % 3) + 1" />
    </div>

    <div v-else-if="status === 'error'" class="mx-auto max-w-[640px]">
      <ErrorBanner :message="errorMessage(errorCode)" @retry="load()" />
    </div>

    <EmptyState v-else-if="notes.length === 0" icon="tag" title="یادداشتی با این برچسب وجود ندارد" />

    <div v-else :class="layoutClass">
      <NoteCard
        v-for="note in notes"
        :key="note.id"
        :note="note"
        :busy="busy.has(note.id)"
        @toggle-pin="togglePin(note)"
        @open-menu="menuNoteId = note.id"
        @open="openEditor(note)"
        @color="colorNote(note, $event)"
        @labels="openPicker(note)"
        @copy="copy(note)"
        @archive="leave.archive(note)"
        @trash="leave.trash(note)"
      />
    </div>

    <CardMenuSheet
      v-if="menuNote"
      :note="menuNote"
      :busy="busy.has(menuNote.id)"
      @close="menuNoteId = null"
      @toggle-pin="togglePin(menuNote)"
      @color="colorNote(menuNote, $event)"
      @labels="openPicker(menuNote)"
      @copy="copy(menuNote)"
      @archive="leave.archive(menuNote)"
      @trash="leave.trash(menuNote)"
    />

    <LabelPicker
      v-if="pickerNote"
      :selected="pickerNote.labels ?? []"
      :busy="busy.has(pickerNote.id)"
      :error="pickerError"
      @toggle="toggleLabel"
      @create="createAndLink"
      @close="pickerNoteId = null"
    />

    <NoteEditor
      v-if="editing"
      ref="editorRef"
      :key="editing.key"
      :note="editing.note"
      :user-id="userId"
      :draft="editing.draft"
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
        @action="runToastAction"
        @close="toast = null"
      />
    </div>
  </section>
</template>
