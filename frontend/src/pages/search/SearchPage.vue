<script setup lang="ts">
// Search and filter (FR-029, UC-005; Search and MSearch mockups). The text
// comes from the top bar; the filters (type, label, colour) are chips. Both
// live in the address, so a search survives a refresh and the back button.
// Values of one kind are ORed, kinds are ANDed (server, A-39). Results are
// active and archived notes, newest edit first, with the match highlighted.
// With no text and no filter nothing is asked of the server: the page shows
// a hint instead. On phones the filter rows scroll sideways (design review).
// Card actions and the editor work as in the label view; after a change the
// search runs again, so a note that stops matching leaves the results.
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
import { toPersianDigits } from '../../lib/digits'
import { findDraft, type NoteDraft } from '../../lib/drafts'
import { errorMessage } from '../../lib/errors.fa'
import { NOTE_COLOR_BG_CLASS, NOTE_COLOR_NAMES, NOTE_COLORS, type NoteColor } from '../../lib/notePalette'
import { copyNote, setColor, setNoteLabel, setPinned, type Note } from '../../lib/notes'
import { leaveActions, type LeaveToast } from '../../lib/leaveNote'
import type { CloseResult, EditorRequest } from '../../lib/noteSession'
import {
  CONTENT_TYPE_NAMES,
  CONTENT_TYPES,
  filtersFromQuery,
  hasChipFilters,
  queryFromFilters,
  searchNotes,
  toggleValue,
  type ContentType,
  type SearchFilters,
} from '../../lib/search'
import { useAuthStore } from '../../stores/auth'
import { useLabelsStore } from '../../stores/labels'
import { useUiStore } from '../../stores/ui'

const route = useRoute()
const router = useRouter()
const ui = useUiStore()
const auth = useAuthStore()
const labelsStore = useLabelsStore()

const filters = computed<SearchFilters>(() => filtersFromQuery(route.query))
const text = computed(() => filters.value.q.trim())
const anyFilter = computed(() => hasChipFilters(filters.value))
const idle = computed(() => !text.value && !anyFilter.value)

const notes = ref<Note[]>([])
const status = ref<'idle' | 'loading' | 'ready' | 'error'>('idle')
const errorCode = ref<string | null>(null)
const busy = ref<Set<string>>(new Set())
const toast = ref<{ id: number; message: string; tone: 'error' | 'info'; action?: LeaveToast['action'] } | null>(null)
let toastId = 0
let requestId = 0

const layoutClass = computed(() =>
  ui.viewMode === 'list'
    ? 'mx-auto flex max-w-[640px] flex-col gap-2.5 md:gap-3'
    : 'grid grid-cols-2 items-start gap-2.5 md:grid-cols-[repeat(auto-fill,minmax(240px,1fr))] md:gap-4',
)

/** The filters part of the address, without the open editor. */
const searchKey = computed(() => JSON.stringify(queryFromFilters(filters.value)))

/** Run the search; `quiet` keeps the cards on screen while it runs. */
async function load(quiet = false): Promise<void> {
  const id = ++requestId
  if (idle.value) {
    notes.value = []
    status.value = 'idle'
    return
  }
  if (!quiet) status.value = 'loading'
  errorCode.value = null
  try {
    const result = await searchNotes(filters.value)
    if (id !== requestId) return
    notes.value = result.notes
    status.value = 'ready'
  } catch (err) {
    if (id !== requestId) return
    errorCode.value = err instanceof ApiError ? err.code : 'NETWORK_ERROR'
    status.value = 'error'
  }
}

watch(
  searchKey,
  async (_key, previous) => {
    if (previous === undefined) void labelsStore.load()
    await load()
    // A refresh with the editor open: open it again, if the note is here.
    const wanted = noteInAddress()
    if (previous === undefined && wanted !== null) {
      const note = notes.value.find((n) => n.id === wanted)
      if (!note) void router.replace({ query: queryFromFilters(filters.value) })
      else editing.value = { key: ++editorKey, note, draft: await draftOf(note) }
    }
  },
  { immediate: true },
)

// --- Filters ---------------------------------------------------------------------

function setFilters(next: SearchFilters): void {
  void router.replace({ query: queryFromFilters(next) })
}
const toggleType = (t: ContentType): void =>
  setFilters({ ...filters.value, types: toggleValue(filters.value.types, t, CONTENT_TYPES) })
const toggleLabel = (id: string): void => setFilters({ ...filters.value, labels: toggleValue(filters.value.labels, id) })
const toggleColor = (c: NoteColor): void =>
  setFilters({ ...filters.value, colors: toggleValue(filters.value.colors, c, NOTE_COLORS) })
/** «پاک کردن همه» clears the filter chips; the text stays (FR-029). */
const clearFilters = (): void => setFilters({ ...filters.value, types: [], labels: [], colors: [] })

const labelChips = computed(() => labelsStore.labels)

const summary = computed(() => {
  const count = `${toPersianDigits(notes.value.length)} نتیجه`
  return text.value ? `${count} برای «${text.value}»` : count
})

// --- Card actions (as in the label view) ------------------------------------------

function showError(code: string | null): void {
  if (code) toast.value = { id: ++toastId, message: errorMessage(code), tone: 'error' }
}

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

async function linkLabel(id: string, linked: boolean): Promise<void> {
  const note = pickerNote.value
  if (note) pickerError.value = await act(note, () => setNoteLabel(note.id, id, linked))
  if (!pickerNote.value) pickerNoteId.value = null
}

async function createAndLink(name: string): Promise<void> {
  const result = await labelsStore.create(name)
  if ('code' in result) pickerError.value = result.code
  else await linkLabel(result.label.id, true)
}

// --- Editor ------------------------------------------------------------------------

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
  void router.push({ query: { ...queryFromFilters(filters.value), note: note.id } })
}

watch(
  () => route.query.note,
  async () => {
    if (!editing.value || noteInAddress() !== null) return
    const current = editing.value
    const done = (await editorRef.value?.close()) ?? true
    if (!done && editing.value === current) {
      addressPushed = true
      void router.push({ query: { ...queryFromFilters(filters.value), note: current.note.id } })
    }
  },
)

function onEditorClosed(result: Exclude<CloseResult, { kind: 'failed' }>, request?: EditorRequest): void {
  editing.value = null
  if (noteInAddress() !== null) {
    if (addressPushed) router.back()
    else void router.replace({ query: queryFromFilters(filters.value) })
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

const chipBase =
  'inline-flex h-11 shrink-0 items-center gap-1.5 rounded-full border px-3.5 text-[13px] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary md:h-9'
const chipOn = 'border-primary bg-primary-soft font-bold text-primary-dark'
const chipOff = 'border-border bg-surface text-text-secondary hover:bg-hover'
</script>

<template>
  <section aria-labelledby="search-heading">
    <h1 id="search-heading" class="sr-only">جست‌وجو</h1>

    <!-- Filters (Search mockup: a panel; MSearch: rows that scroll sideways). -->
    <section
      aria-label="فیلترها"
      class="-mx-3 -mt-4 mb-4 border-b border-border bg-surface pb-1.5 md:mx-auto md:mt-0 md:mb-7 md:max-w-[900px] md:rounded-2xl md:border md:px-5 md:pt-2 md:pb-3"
    >
      <div class="hidden items-center justify-between pt-1.5 pb-2.5 md:flex">
        <span class="flex items-center gap-2 text-[15px] font-bold">
          <AppIcon name="filter" :size="18" />
          فیلترها
        </span>
        <button
          v-if="anyFilter"
          type="button"
          class="rounded-control p-2 text-[13px] font-bold text-primary-dark hover:bg-hover focus-visible:outline-2 focus-visible:outline-primary"
          @click="clearFilters"
        >
          پاک کردن همه
        </button>
      </div>

      <div
        v-for="row in (['type', 'label', 'color'] as const)"
        :key="row"
        class="py-1.5 md:flex md:items-center md:gap-4 md:border-t md:border-border md:py-3"
        :class="row === 'label' && labelChips.length === 0 ? 'hidden md:hidden' : ''"
        role="group"
        :aria-labelledby="`filter-${row}`"
      >
        <p
          :id="`filter-${row}`"
          class="mx-4 mb-1.5 text-xs font-bold text-text-muted md:mx-0 md:mb-0 md:w-[72px] md:shrink-0 md:text-[13px] md:text-text-secondary"
        >
          {{ row === 'type' ? 'نوع' : row === 'label' ? 'برچسب' : 'رنگ' }}
        </p>
        <div class="flex gap-2 overflow-x-auto px-4 [scrollbar-width:none] md:flex-1 md:flex-wrap md:overflow-visible md:px-0">
          <template v-if="row === 'type'">
            <button
              v-for="t in CONTENT_TYPES"
              :key="t"
              type="button"
              :aria-pressed="filters.types.includes(t)"
              :class="[chipBase, filters.types.includes(t) ? chipOn : chipOff]"
              @click="toggleType(t)"
            >
              <AppIcon v-if="filters.types.includes(t)" name="check" :size="14" />
              {{ CONTENT_TYPE_NAMES[t] }}
            </button>
          </template>
          <template v-else-if="row === 'label'">
            <button
              v-for="l in labelChips"
              :key="l.id"
              type="button"
              :aria-pressed="filters.labels.includes(l.id)"
              :class="[chipBase, 'max-w-[220px]', filters.labels.includes(l.id) ? chipOn : chipOff]"
              @click="toggleLabel(l.id)"
            >
              <AppIcon v-if="filters.labels.includes(l.id)" name="check" :size="14" />
              <span class="truncate">{{ l.name }}</span>
            </button>
          </template>
          <template v-else>
            <button
              v-for="c in NOTE_COLORS"
              :key="c"
              type="button"
              :aria-pressed="filters.colors.includes(c)"
              :aria-label="NOTE_COLOR_NAMES[c]"
              :title="NOTE_COLOR_NAMES[c]"
              class="inline-flex size-11 shrink-0 items-center justify-center rounded-full text-primary-dark md:size-8 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
              :class="[
                NOTE_COLOR_BG_CLASS[c],
                filters.colors.includes(c) ? 'border-2 border-primary' : 'border border-black/[.18]',
              ]"
              @click="toggleColor(c)"
            >
              <AppIcon v-if="filters.colors.includes(c)" name="check" :size="16" />
            </button>
          </template>
        </div>
      </div>
    </section>

    <!-- Result line (MSearch: «پاک کردن همه» sits here on phones). -->
    <div v-if="status === 'ready' && notes.length" class="mx-1 mb-3 flex items-center justify-between gap-3">
      <p class="text-[13px] text-text-muted" role="status">
        {{ summary }}<span class="hidden md:inline"> | مرتب‌شده بر اساس آخرین ویرایش</span
        ><span class="md:hidden"> | جدیدترین ویرایش</span>
      </p>
      <button
        v-if="anyFilter"
        type="button"
        class="min-h-11 shrink-0 rounded-control px-2 text-[13px] font-bold text-primary-dark focus-visible:outline-2 focus-visible:outline-primary md:hidden"
        @click="clearFilters"
      >
        پاک کردن همه
      </button>
    </div>

    <EmptyState
      v-if="status === 'idle'"
      icon="search"
      title="جست‌وجو در یادداشت‌ها"
      description="عبارتی را در کادر جست‌وجو بنویسید یا یک فیلتر را انتخاب کنید."
    />

    <div v-else-if="status === 'loading'" :class="layoutClass" aria-busy="true">
      <span class="sr-only" role="status">در حال جست‌وجو</span>
      <NoteCardSkeleton v-for="i in 4" :key="i" :lines="(i % 3) + 1" />
    </div>

    <div v-else-if="status === 'error'" class="mx-auto max-w-[640px]">
      <ErrorBanner :message="errorMessage(errorCode)" @retry="load()" />
    </div>

    <EmptyState v-else-if="notes.length === 0" icon="search" title="نتیجه‌ای پیدا نشد" description="عبارت دیگری را امتحان کنید یا فیلترها را تغییر دهید.">
      <button
        v-if="anyFilter"
        type="button"
        class="rounded-control px-4 py-2 text-sm font-bold text-primary-dark hover:bg-hover focus-visible:outline-2 focus-visible:outline-primary"
        @click="clearFilters"
      >
        پاک کردن فیلترها
      </button>
    </EmptyState>

    <div v-else :class="layoutClass">
      <NoteCard
        v-for="note in notes"
        :key="note.id"
        :note="note"
        :busy="busy.has(note.id)"
        :highlight="text"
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
      @toggle="linkLabel"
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
