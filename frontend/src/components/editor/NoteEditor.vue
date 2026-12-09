<script setup lang="ts">
// Note editor (EditorText and MEditor mockups; FR-015, FR-016, FR-018,
// FR-019, FR-030, NFR-008).
//
// Desktop: a 640px dialog over the board. Mobile: full screen, with the
// formatting bar above the bottom bar. The same parts in both: title, body
// (TipTap, lib/editorExtensions.ts), formatting toolbar, undo and redo,
// save status, last edit time, pin.
//
// Saving is lib/noteSession.ts: auto-save while typing, and on leaving
// either a snapshot, the trash for an emptied note, or nothing for an empty
// new note. If the last save fails, the editor stays open with the error
// and a "try again" button, so nothing typed is lost.
//
// Not here yet: colour, images, labels and archive (P6, P7), the "more"
// menu with history (P5-T08), offline drafts and the conflict dialog
// (P5-T12), editing checklist items (P6-T08: shown read-only for now).
import { EditorContent, useEditor } from '@tiptap/vue-3'
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'

import AppIcon, { type IconName } from '../base/AppIcon.vue'
import { formatDateTime, formatTime } from '../../lib/date'
import { noteExtensions } from '../../lib/editorExtensions'
import { errorMessage } from '../../lib/errors.fa'
import { NOTE_COLOR_BG_CLASS } from '../../lib/notePalette'
import { setPinned, type Note } from '../../lib/notes'
import { NoteSession, type CloseResult, type Draft } from '../../lib/noteSession'

const props = defineProps<{
  /** The note to edit, or null for a new one. */
  note: Note | null
}>()
const emit = defineEmits<{
  /** The note on the server changed (saved, created, pinned). */
  saved: [note: Note]
  /** The editor is done; the board shows the result. */
  closed: [result: Exclude<CloseResult, { kind: 'failed' }>]
}>()

const TITLE_MAX = 200

const session = new NoteSession(props.note, (note) => emit('saved', note))
const current = session.note
const status = session.status
const title = ref(props.note?.title ?? '')
const closing = ref(false)
const panel = ref<HTMLElement | null>(null)
const titleField = ref<HTMLTextAreaElement | null>(null)
let opener: HTMLElement | null = null

const isChecklist = computed(() => current.value?.note_type === 'CHECKLIST')
const colorClass = computed(() => NOTE_COLOR_BG_CLASS[current.value?.color_code ?? 'DEFAULT'] ?? 'bg-note-default')
const pinLabel = computed(() => (current.value?.is_pinned ? 'برداشتن پین' : 'پین کردن'))
const editedAt = computed(() => current.value?.updated_at ?? null)

const editor = useEditor({
  content: props.note?.content_html ?? '',
  extensions: noteExtensions('یادداشت بنویسید…'),
  editorProps: {
    attributes: {
      class: 'note-body min-h-24 outline-none',
      'aria-label': 'متن یادداشت',
      'aria-multiline': 'true',
      role: 'textbox',
    },
  },
  onUpdate: () => report(),
})

function bodyHtml(): string | null {
  const ed = editor.value
  if (!ed || isChecklist.value) return current.value?.content_html ?? null
  // Whitespace alone is no body (BR-011), as on the server.
  return ed.getText().trim() === '' ? null : ed.getHTML()
}

function draft(): Draft {
  return { title: title.value, html: bodyHtml() }
}

function report(): void {
  session.change(draft())
}

function onTitleInput(): void {
  report()
}

/** Enter in the title goes to the body; titles are one line. */
function onTitleEnter(event: KeyboardEvent): void {
  event.preventDefault()
  editor.value?.commands.focus('start')
}

// --- Toolbar (FR-018) --------------------------------------------------------

interface Tool {
  label: string
  text: string
  active: () => boolean
  run: () => void
  wide?: boolean
}

const tools = computed<Tool[]>(() => {
  const ed = editor.value
  if (!ed) return []
  const chain = () => ed.chain().focus()
  return [
    { label: 'پررنگ', text: 'B', active: () => ed.isActive('bold'), run: () => chain().toggleBold().run() },
    { label: 'مورب', text: 'I', active: () => ed.isActive('italic'), run: () => chain().toggleItalic().run() },
    { label: 'زیرخط', text: 'U', active: () => ed.isActive('underline'), run: () => chain().toggleUnderline().run() },
    {
      label: 'عنوان ۱',
      text: 'H1',
      active: () => ed.isActive('heading', { level: 1 }),
      run: () => chain().toggleHeading({ level: 1 }).run(),
    },
    {
      label: 'عنوان ۲',
      text: 'H2',
      active: () => ed.isActive('heading', { level: 2 }),
      run: () => chain().toggleHeading({ level: 2 }).run(),
    },
    { label: 'متن عادی', text: 'متن عادی', active: () => false, run: () => chain().setParagraph().run(), wide: true },
    {
      label: 'حذف قالب‌بندی',
      text: 'پاک کردن قالب',
      active: () => false,
      run: () => chain().unsetAllMarks().setParagraph().run(),
      wide: true,
    },
  ]
})

const canUndo = computed(() => editor.value?.can().undo() ?? false)
const canRedo = computed(() => editor.value?.can().redo() ?? false)

function undo(): void {
  editor.value?.chain().focus().undo().run()
}

function redo(): void {
  editor.value?.chain().focus().redo().run()
}

// --- Status ------------------------------------------------------------------

const statusView = computed<{ text: string; icon: IconName | null; tone: string } | null>(() => {
  switch (status.value) {
    case 'saving':
      return { text: 'در حال ذخیره…', icon: null, tone: 'text-text-muted' }
    case 'saved':
      return { text: 'ذخیره شد', icon: 'cloud-check', tone: 'text-success' }
    case 'error':
      return { text: 'خطا در ذخیره', icon: 'alert', tone: 'text-error' }
    default:
      return null
  }
})
const errorText = computed(() => (session.errorCode.value ? errorMessage(session.errorCode.value) : ''))

function retry(): void {
  void session.saveNow()
}

// --- Pin (FR-030) ------------------------------------------------------------

const pinBusy = ref(false)
const pinError = ref('')

async function togglePin(): Promise<void> {
  const note = current.value
  if (!note || pinBusy.value) return
  pinBusy.value = true
  pinError.value = ''
  const code = await session.apply((n) => setPinned(n, !n.is_pinned))
  if (code) pinError.value = errorMessage(code)
  pinBusy.value = false
}

// --- Leaving -----------------------------------------------------------------

let closed = false

/** Returns false when the last save failed and the editor stays open. */
async function close(): Promise<boolean> {
  if (closing.value) return false
  closing.value = true
  const result = await session.close()
  closing.value = false
  if (result.kind === 'failed') return false // the error and "try again" are on screen
  closed = true
  emit('closed', result)
  return true
}

/** The body area below the text also puts the cursor in the text. */
function focusBody(event: MouseEvent): void {
  if (event.target === event.currentTarget) editor.value?.commands.focus('end')
}

const FOCUSABLE =
  'button:not([disabled]), textarea:not([disabled]), [contenteditable="true"], [tabindex]:not([tabindex="-1"])'

function onKeydown(event: KeyboardEvent): void {
  if (event.key === 'Escape') {
    event.preventDefault()
    void close()
    return
  }
  if (event.key !== 'Tab' || !panel.value) return
  const items = [...panel.value.querySelectorAll<HTMLElement>(FOCUSABLE)].filter((el) => el.offsetParent !== null)
  const first = items[0]
  const last = items[items.length - 1]
  if (!first || !last) return
  if (event.shiftKey && document.activeElement === first) {
    event.preventDefault()
    last.focus()
  } else if (!event.shiftKey && document.activeElement === last) {
    event.preventDefault()
    first.focus()
  }
}

function onPageHide(): void {
  session.leaveNow()
}

function onOnline(): void {
  if (status.value === 'error') void session.saveNow()
}

onMounted(async () => {
  opener = document.activeElement instanceof HTMLElement ? document.activeElement : null
  document.documentElement.classList.add('overflow-hidden')
  window.addEventListener('pagehide', onPageHide)
  window.addEventListener('online', onOnline)
  await nextTick()
  // A new note starts in the title; an existing one at the end of its text.
  if (props.note === null) titleField.value?.focus()
  else if (!isChecklist.value) editor.value?.commands.focus('end')
  else titleField.value?.focus()
})

onBeforeUnmount(() => {
  // Removed without close() (the user left the page): send what is left.
  if (!closed) session.leaveNow()
  document.documentElement.classList.remove('overflow-hidden')
  window.removeEventListener('pagehide', onPageHide)
  window.removeEventListener('online', onOnline)
  editor.value?.destroy() // the undo history ends with the editor (FR-019)
  opener?.focus()
})

defineExpose({ close, session })
</script>

<template>
  <div
    class="fixed inset-0 z-50 flex items-stretch justify-center md:items-start md:bg-[rgba(28,32,36,.45)] md:px-4 md:pt-[72px] md:pb-6"
    @click.self="close"
  >
    <div
      ref="panel"
      role="dialog"
      aria-modal="true"
      aria-label="ویرایش یادداشت"
      class="flex h-full w-full flex-col md:h-auto md:max-h-full md:max-w-[640px] md:rounded-2xl md:shadow-[0_16px_48px_rgba(28,32,36,.28)]"
      :class="colorClass"
      @keydown="onKeydown"
    >
      <!-- Mobile top bar (MEditor): back, status, pin. -->
      <header class="flex items-center gap-0.5 p-2 md:hidden">
        <button
          type="button"
          aria-label="بستن"
          class="inline-flex size-11 items-center justify-center rounded-full text-text hover:bg-black/5 focus-visible:outline-2 focus-visible:outline-primary"
          :disabled="closing"
          @click="close"
        >
          <AppIcon name="arrow-back" :size="22" />
        </button>
        <span class="flex-1" />
        <span
          v-if="statusView"
          role="status"
          class="inline-flex items-center gap-1.5 text-xs"
          :class="statusView.tone"
          :title="errorText"
        >
          <AppIcon v-if="statusView.icon" :name="statusView.icon" :size="16" />
          {{ statusView.text }}
        </span>
        <button
          v-if="status === 'error'"
          type="button"
          class="ms-1 rounded-md px-2 py-1 text-xs font-bold text-primary focus-visible:outline-2 focus-visible:outline-primary"
          @click="retry"
        >
          تلاش دوباره
        </button>
        <span class="w-2" />
        <button
          v-if="current"
          type="button"
          :aria-label="pinLabel"
          :aria-pressed="current.is_pinned"
          :disabled="pinBusy"
          class="inline-flex size-11 items-center justify-center rounded-full text-text-secondary hover:bg-black/5 focus-visible:outline-2 focus-visible:outline-primary disabled:opacity-50"
          @click="togglePin"
        >
          <AppIcon name="pin" :size="20" :class="current.is_pinned ? 'fill-current' : ''" />
        </button>
      </header>

      <div class="min-h-0 flex-1 overflow-y-auto md:flex-initial">
        <!-- Title (+ desktop pin). -->
        <div class="flex items-start gap-2 px-5 pt-1 pb-1 md:pt-3.5">
          <textarea
            ref="titleField"
            v-model="title"
            rows="1"
            :maxlength="TITLE_MAX"
            placeholder="عنوان"
            aria-label="عنوان یادداشت"
            class="min-w-0 flex-1 resize-none bg-transparent text-[22px] leading-[1.6] font-bold text-text outline-none [field-sizing:content] placeholder:font-normal placeholder:text-text-muted md:text-xl"
            @input="onTitleInput"
            @keydown.enter="onTitleEnter"
          />
          <button
            v-if="current"
            type="button"
            :aria-label="pinLabel"
            :title="pinLabel"
            :aria-pressed="current.is_pinned"
            :disabled="pinBusy"
            class="hidden size-10 shrink-0 items-center justify-center rounded-full focus-visible:outline-2 focus-visible:outline-primary disabled:opacity-50 md:inline-flex"
            :class="current.is_pinned ? 'bg-primary/12 text-primary-dark' : 'text-text-secondary hover:bg-black/5'"
            @click="togglePin"
          >
            <AppIcon name="pin" :size="20" :class="current.is_pinned ? 'fill-current' : ''" />
          </button>
        </div>
        <p v-if="pinError" role="alert" class="px-5 text-xs text-error">{{ pinError }}</p>

        <!-- Desktop formatting toolbar (EditorText): under the title. -->
        <div
          v-if="!isChecklist"
          role="toolbar"
          aria-label="قالب‌بندی متن"
          class="hidden flex-wrap items-center gap-0.5 border-y border-black/8 px-3 py-1.5 md:flex"
        >
          <template v-for="(tool, i) in tools" :key="tool.label">
            <span v-if="i === 3" class="mx-1.5 h-5 w-px bg-black/15" aria-hidden="true" />
            <button
              type="button"
              :aria-label="tool.label"
              :aria-pressed="tool.active()"
              class="tool"
              :class="[tool.wide ? 'px-2' : 'min-w-9', tool.active() ? 'tool-on' : '']"
              @mousedown.prevent
              @click="tool.run"
            >
              <b v-if="tool.text === 'B'">B</b>
              <i v-else-if="tool.text === 'I'" class="font-serif">I</i>
              <u v-else-if="tool.text === 'U'">U</u>
              <template v-else>{{ tool.text }}</template>
            </button>
          </template>
          <span class="flex-1" />
          <button
            type="button"
            aria-label="واگرد (Ctrl+Z)"
            title="واگرد (Ctrl+Z)"
            class="tool-round"
            :disabled="!canUndo"
            @mousedown.prevent
            @click="undo"
          >
            <AppIcon name="undo" :size="18" />
          </button>
          <button
            type="button"
            aria-label="انجام دوباره (Ctrl+Y)"
            title="انجام دوباره (Ctrl+Y)"
            class="tool-round"
            :disabled="!canRedo"
            @mousedown.prevent
            @click="redo"
          >
            <AppIcon name="redo" :size="18" />
          </button>
        </div>

        <!-- Body. -->
        <div
          class="min-h-40 cursor-text px-5 pt-3 pb-4 text-base leading-[1.9] text-text md:min-h-0 md:pb-1 md:text-[15px]"
          @click="focusBody"
        >
          <EditorContent v-if="!isChecklist" :editor="editor" />
          <ul v-else class="flex flex-col gap-1.5" aria-label="آیتم‌های چک‌لیست">
            <li v-for="item in current?.items ?? []" :key="item.id" class="flex items-start gap-2 text-text-secondary">
              <AppIcon :name="item.is_checked ? 'check-square' : 'square'" :size="18" class="mt-1.5 shrink-0" />
              <span :class="item.is_checked ? 'line-through' : ''">{{ item.text }}</span>
            </li>
          </ul>
        </div>
      </div>

      <!-- Mobile formatting bar (MEditor): above the bottom bar. -->
      <div
        v-if="!isChecklist"
        role="toolbar"
        aria-label="قالب‌بندی متن"
        class="flex items-center gap-0.5 overflow-x-auto border-t border-black/10 px-2 py-1 md:hidden"
      >
        <button
          v-for="tool in tools"
          :key="tool.label"
          type="button"
          :aria-label="tool.label"
          :aria-pressed="tool.active()"
          class="tool min-w-10 shrink-0"
          :class="tool.active() ? 'tool-on' : ''"
          @mousedown.prevent
          @click="tool.run"
        >
          <b v-if="tool.text === 'B'">B</b>
          <i v-else-if="tool.text === 'I'" class="font-serif">I</i>
          <u v-else-if="tool.text === 'U'">U</u>
          <template v-else>{{ tool.text === 'متن عادی' ? 'عادی' : tool.text === 'پاک کردن قالب' ? 'پاک' : tool.text }}</template>
        </button>
      </div>

      <!-- Mobile bottom bar: last edit, undo, redo. -->
      <div class="flex items-center border-t border-black/10 px-1.5 pt-1 pb-4 md:hidden">
        <span class="flex-1 text-center text-xs text-text-muted">
          <template v-if="editedAt">ویرایش: {{ formatTime(editedAt) }}</template>
        </span>
        <template v-if="!isChecklist">
          <button type="button" aria-label="واگرد" class="tool-round size-11" :disabled="!canUndo" @mousedown.prevent @click="undo">
            <AppIcon name="undo" :size="20" />
          </button>
          <button
            type="button"
            aria-label="انجام دوباره"
            class="tool-round size-11"
            :disabled="!canRedo"
            @mousedown.prevent
            @click="redo"
          >
            <AppIcon name="redo" :size="20" />
          </button>
        </template>
      </div>

      <!-- Desktop footer: last edit, status, close. -->
      <div class="hidden items-center gap-0.5 px-2.5 pt-1.5 pb-2.5 md:flex">
        <span class="flex-1" />
        <span v-if="editedAt" class="ms-3 text-xs text-text-muted">ویرایش: {{ formatDateTime(editedAt) }}</span>
        <span
          v-if="statusView"
          role="status"
          class="ms-3 inline-flex items-center gap-1.5 text-xs"
          :class="statusView.tone"
          :title="errorText"
        >
          <AppIcon v-if="statusView.icon" :name="statusView.icon" :size="16" />
          {{ statusView.text }}
        </span>
        <button
          v-if="status === 'error'"
          type="button"
          class="ms-2 rounded-md px-2 py-1 text-xs font-bold text-primary hover:bg-black/5 focus-visible:outline-2 focus-visible:outline-primary"
          @click="retry"
        >
          تلاش دوباره
        </button>
        <button
          type="button"
          class="ms-3 h-10 rounded-[10px] px-4 text-sm font-bold text-text hover:bg-black/5 focus-visible:outline-2 focus-visible:outline-primary disabled:opacity-60"
          :disabled="closing"
          @click="close"
        >
          بستن
        </button>
      </div>
      <p v-if="status === 'error' && errorText" class="px-5 pb-3 text-xs text-error">{{ errorText }}</p>
    </div>
  </div>
</template>

<style scoped>
@reference "../../styles/main.css";

.tool {
  @apply inline-flex h-9 items-center justify-center rounded-lg text-sm text-text-secondary hover:bg-black/5 focus-visible:outline-2 focus-visible:outline-primary;
}
.tool-on {
  @apply bg-primary-soft text-primary-dark hover:bg-primary-soft;
}
.tool-round {
  @apply inline-flex size-9 items-center justify-center rounded-full text-text-secondary hover:bg-black/5 focus-visible:outline-2 focus-visible:outline-primary disabled:opacity-40;
}

/* Body formatting (EditorText mockup). */
:deep(.note-body h1) {
  margin: 0 0 4px;
  font-size: 20px;
  font-weight: 700;
}
:deep(.note-body h2) {
  margin: 0 0 4px;
  font-size: 18px;
  font-weight: 700;
}
:deep(.note-body p) {
  margin: 0;
}
:deep(.note-body p.is-editor-empty:first-child::before) {
  content: attr(data-placeholder);
  float: right;
  height: 0;
  pointer-events: none;
  color: var(--color-text-muted);
}
</style>
