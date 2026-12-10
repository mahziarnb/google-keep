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
// new note.
//
// Failed saves (P5-T12, FR-016, FR-017): on a network or server error the
// text stays in the editor and is kept on this device (Dialogs mockup,
// "save error" banner); the editor may be closed and the text is sent
// after reconnecting. A note changed on another device, or deleted, opens
// the conflict dialog: load the new version, or save the user's text as a
// new note. Opened with a draft, the editor shows the draft, not the
// server's text, and sends it at once.
//
// Checklists (P6-T08, EditorChecklist mockup, FR-023): the body is
// ChecklistEditor; undo and redo work on the item list (FR-019).
//
// The "more" menu (⋮): for a checklist "untick all" and "delete ticked
// items" (FR-023), then convert to the other type (FR-024, A-34) and the
// version history (P5-T08, FR-022). Copy and trash come with their own
// tasks.
//
// Images (P6-T09, FR-025): at the top, sent one file at a time; each
// file's failure is shown by its name. Desktop: the footer button picks
// files. Phones: "+" then "تصویر" asks camera or gallery. A click opens
// the image full screen.
//
// Colour and labels (P6-T10): the palette button sets the background
// (FR-026); the labels button opens the label picker and the chips under
// the text unlink a label (FR-028). Typing "#" in the text suggests labels
// (HashtagSuggest). Both wait until the note exists on the server (a few
// letters typed are saved within a second).
//
// Archive and trash (P7-T06, EditorText and MEditor mockups): the archive
// button (footer on desktop, header on phones; «خروج از آرشیو» for an
// archived note) and «انتقال به سطل زباله» in the more menu close the
// editor as the close button does (save, snapshot) and then hand the request
// to the page, which runs it as from a card (the archive toast has Undo).
import { EditorContent, useEditor } from '@tiptap/vue-3'
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'

import AppIcon, { type IconName } from '../base/AppIcon.vue'
import LabelPicker from '../labels/LabelPicker.vue'
import ColorPalette from '../notes/ColorPalette.vue'
import ChecklistEditor from './ChecklistEditor.vue'
import HashtagSuggest from './HashtagSuggest.vue'
import ImageSourceSheet from './images/ImageSourceSheet.vue'
import ImageViewer from './images/ImageViewer.vue'
import NoteImages from './images/NoteImages.vue'
import { ItemHistory, fromServer, limitError, withIds, type LocalItem } from '../../lib/checklist'
import { formatDateTime, formatTime } from '../../lib/date'
import { noteExtensions } from '../../lib/editorExtensions'
import { errorMessage } from '../../lib/errors.fa'
import type { NoteDraft } from '../../lib/drafts'
import type { Label } from '../../lib/labels'
import { NOTE_COLOR_BG_CLASS, type NoteColor } from '../../lib/notePalette'
import { useLabelsStore } from '../../stores/labels'
import VersionHistory from './VersionHistory.vue'
import { setPinned, type Note } from '../../lib/notes'
import { NoteSession, type CloseResult, type Draft, type EditorRequest } from '../../lib/noteSession'

const props = withDefaults(
  defineProps<{
    /** The note to edit, or null for a new one. */
    note: Note | null
    /** The signed-in user, for drafts on this device. */
    userId?: string | null
    /** Unsaved changes kept on this device for this note. */
    draft?: NoteDraft | null
    /** For a new note: text or checklist (FR-015). */
    newType?: 'TEXT' | 'CHECKLIST'
    /** Images picked before the editor opened ("note with image" on the board). */
    files?: File[]
  }>(),
  { userId: null, draft: null, newType: 'TEXT', files: () => [] },
)
const emit = defineEmits<{
  /** The note on the server changed (saved, created, pinned). */
  saved: [note: Note]
  /** Another note changed or left the board (resolving a conflict). */
  other: [change: { saved: Note } | { removedId: string }]
  /** The editor is done; the board shows the result. */
  closed: [result: Exclude<CloseResult, { kind: 'failed' }>, request?: EditorRequest]
}>()

const TITLE_MAX = 200

const session = new NoteSession(
  props.note,
  (note) => {
    syncItemIds()
    emit('saved', note)
  },
  undefined,
  {
    userId: props.userId,
    draft: props.draft,
    onOtherNote: (change) => emit('other', change),
    newType: props.newType,
  },
)
const current = session.note
const status = session.status
const conflict = session.conflict
const title = ref(session.initial.title)
const items = ref<LocalItem[]>(session.initial.items ?? [])
const checklistRef = ref<InstanceType<typeof ChecklistEditor> | null>(null)
const closing = ref(false)
const panel = ref<HTMLElement | null>(null)
const titleField = ref<HTMLTextAreaElement | null>(null)
let opener: HTMLElement | null = null

/** A new note's type until the server has it (it can change before that). */
const newType = ref<'TEXT' | 'CHECKLIST'>(session.isText ? 'TEXT' : 'CHECKLIST')
const isChecklist = computed(() => (current.value?.note_type ?? newType.value) === 'CHECKLIST')
const colorClass = computed(() => NOTE_COLOR_BG_CLASS[current.value?.color_code ?? 'DEFAULT'] ?? 'bg-note-default')
const pinLabel = computed(() => (current.value?.is_pinned ? 'برداشتن پین' : 'پین کردن'))
const editedAt = computed(() => current.value?.updated_at ?? null)

const editor = useEditor({
  content: session.initial.html ?? '',
  extensions: noteExtensions('یادداشت بنویسید…'),
  // TipTap would add its base CSS as a <style> tag, which the Production
  // Content-Security-Policy (style-src 'self') blocks; the same rules live in
  // styles/main.css instead (P8-T02).
  injectCSS: false,
  editorProps: {
    attributes: {
      class: 'note-body min-h-24 outline-none',
      'aria-label': 'متن یادداشت',
      'aria-multiline': 'true',
      role: 'textbox',
    },
    // The # suggestions use the arrow keys, Enter and Escape while open.
    handleKeyDown: (_view, event) => hashtag.value?.onKey(event) ?? false,
  },
  onUpdate: () => report(),
})

function bodyHtml(): string | null {
  const ed = editor.value
  if (isChecklist.value) return null
  if (!ed) return current.value?.content_html ?? null
  // Whitespace alone is no body (BR-011), as on the server.
  return ed.getText().trim() === '' ? null : ed.getHTML()
}

function draft(): Draft {
  return { title: title.value, html: bodyHtml(), items: isChecklist.value ? items.value : null }
}

// --- Checklist (FR-023, FR-019) -----------------------------------------------

const history = new ItemHistory()
const historyTick = ref(0)
const limitText = computed(() => {
  const code = isChecklist.value ? limitError(items.value) : null
  return code ? errorMessage(code) : ''
})

/** New items get the server's ids once saved. */
function syncItemIds(): void {
  const next = withIds(items.value, session.itemIds)
  if (next.some((i, n) => i !== items.value[n])) items.value = next
}

function onItems(next: LocalItem[], typingKey: string | null): void {
  history.record(items.value, typingKey)
  historyTick.value++
  items.value = withIds(next, session.itemIds)
  report()
}

/** A new list that undo does not go back from (reloaded or converted). */
function setItems(next: LocalItem[]): void {
  items.value = next
  history.clear()
  historyTick.value++
}

function untickAll(): void {
  closeMenu()
  onItems(
    items.value.map((i) => ({ ...i, checked: false })),
    null,
  )
}

function deleteTicked(): void {
  closeMenu()
  onItems(
    items.value.filter((i) => !i.checked),
    null,
  )
}

const hasTicked = computed(() => items.value.some((i) => i.checked))

function report(): void {
  session.change(draft())
}

function onTitleInput(): void {
  report()
}

/** Enter in the title goes to the body; titles are one line. */
function onTitleEnter(event: KeyboardEvent): void {
  event.preventDefault()
  if (isChecklist.value) checklistRef.value?.focusStart()
  else editor.value?.commands.focus('start')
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

const canUndo = computed(() => {
  void historyTick.value
  return isChecklist.value ? history.canUndo : (editor.value?.can().undo() ?? false)
})
const canRedo = computed(() => {
  void historyTick.value
  return isChecklist.value ? history.canRedo : (editor.value?.can().redo() ?? false)
})

function undo(): void {
  if (!isChecklist.value) {
    editor.value?.chain().focus().undo().run()
    return
  }
  const previous = history.undo(items.value)
  historyTick.value++
  if (!previous) return
  items.value = withIds(previous, session.itemIds)
  report()
}

function redo(): void {
  if (!isChecklist.value) {
    editor.value?.chain().focus().redo().run()
    return
  }
  const next = history.redo(items.value)
  historyTick.value++
  if (!next) return
  items.value = withIds(next, session.itemIds)
  report()
}

/** Ctrl+Z and Ctrl+Y (or Ctrl+Shift+Z) inside the checklist use its own history. */
function onChecklistKeydown(event: KeyboardEvent): void {
  if (!(event.ctrlKey || event.metaKey)) return
  const key = event.key.toLowerCase()
  if (key === 'z' && !event.shiftKey) {
    event.preventDefault()
    undo()
  } else if (key === 'y' || (key === 'z' && event.shiftKey)) {
    event.preventDefault()
    redo()
  }
}

// --- Status ------------------------------------------------------------------

const statusView = computed<{ text: string; icon: IconName | null; tone: string } | null>(() => {
  switch (status.value) {
    case 'saving':
      return { text: 'در حال ذخیره…', icon: null, tone: 'text-text-muted' }
    case 'saved':
      return { text: 'ذخیره شد', icon: 'cloud-check', tone: 'text-success' }
    case 'error':
    case 'conflict':
      return { text: 'خطا در ذخیره', icon: 'alert', tone: 'text-error' }
    default:
      return null
  }
})
const errorText = computed(() => {
  if (session.drafted.value) {
    return 'خطا در ذخیره. تغییرات روی همین دستگاه نگه داشته شده‌اند و پس از اتصال دوباره ارسال می‌شوند.'
  }
  return session.errorCode.value ? errorMessage(session.errorCode.value) : ''
})

// --- Conflict (FR-017, UC-003) -------------------------------------------------

const resolving = ref(false)
const conflictError = ref('')
const conflictDialog = ref<HTMLElement | null>(null)

async function loadNewVersion(): Promise<void> {
  if (resolving.value) return
  resolving.value = true
  const server = await session.loadServerVersion()
  resolving.value = false
  if (!server) return
  title.value = server.title
  if (server.note_type === 'CHECKLIST') {
    setItems(fromServer(server.items))
    return
  }
  setBody(server.content_html)
  await nextTick()
  editor.value?.commands.focus('end')
}

/** New body text that undo does not go back from. */
function setBody(html: string | null): void {
  editor.value?.chain().setMeta('addToHistory', false).setContent(html ?? '', { emitUpdate: false }).run()
}

async function saveAsNew(): Promise<void> {
  if (resolving.value) return
  resolving.value = true
  conflictError.value = ''
  const ok = await session.saveAsNewNote()
  resolving.value = false
  if (!ok) conflictError.value = errorMessage(session.errorCode.value)
  else if (isChecklist.value) setItems(session.initial.items ?? [])
  else editor.value?.commands.focus('end')
}

watch(conflict, async (value) => {
  if (!value) return
  conflictError.value = ''
  await nextTick()
  conflictDialog.value?.querySelector<HTMLElement>('button')?.focus()
})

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

// --- Colour (FR-026) and labels (FR-028) -------------------------------------

const labelsStore = useLabelsStore()
const hashtag = ref<InstanceType<typeof HashtagSuggest> | null>(null)
/** The palette popover of the phone's bottom bar or of the desktop footer. */
const paletteOpen = ref<'mobile' | 'desktop' | null>(null)

function togglePalette(where: 'mobile' | 'desktop'): void {
  paletteOpen.value = paletteOpen.value === where ? null : where
}
const pickerOpen = ref(false)
const labelBusy = ref(false)
const labelError = ref<string | null>(null)
const noteLabels = computed(() => current.value?.labels ?? [])

async function pickColor(color: NoteColor): Promise<void> {
  if (actionBusy.value) return
  actionBusy.value = true
  actionError.value = ''
  const code = await session.setColor(color)
  actionBusy.value = false
  if (code) actionError.value = errorMessage(code)
}

function openPicker(): void {
  closeMenu()
  paletteOpen.value = null
  labelError.value = null
  pickerOpen.value = true
}

/** Link or unlink; returns false on error (shown in the picker or under the title). */
async function setLabel(labelId: string, linked: boolean): Promise<boolean> {
  labelBusy.value = true
  const code = await session.setLabel(labelId, linked)
  labelBusy.value = false
  labelError.value = code
  if (code && !pickerOpen.value) actionError.value = errorMessage(code)
  return code === null
}

/** A new label from the picker or from "#": create it, then link it. */
async function createAndLink(name: string): Promise<void> {
  labelBusy.value = true
  const result = await labelsStore.create(name)
  labelBusy.value = false
  if ('code' in result) {
    labelError.value = result.code
    if (!pickerOpen.value) actionError.value = errorMessage(result.code)
    return
  }
  await setLabel(result.label.id, true)
}

function onHashtag(choice: { label: Label | null; name: string }): void {
  actionError.value = ''
  if (choice.label) void setLabel(choice.label.id, true)
  else void createAndLink(choice.name)
}

// --- Convert (FR-024, A-34) ---------------------------------------------------

const actionBusy = ref(false)
const actionError = ref('')

async function convert(): Promise<void> {
  closeMenu()
  addOpen.value = false
  if (actionBusy.value) return
  const to = isChecklist.value ? 'TEXT' : 'CHECKLIST'
  actionBusy.value = true
  actionError.value = ''
  // Typed text of a new note is created first, then converted on the server.
  if (!current.value) await session.saveNow()
  if (!current.value) {
    convertLocally(to)
    actionBusy.value = false
    return
  }
  const code = await session.convert(to)
  actionBusy.value = false
  if (code) {
    actionError.value = errorMessage(code)
    return
  }
  const fresh = session.initial
  if (to === 'CHECKLIST') {
    setItems(fresh.items ?? [])
    await nextTick()
    checklistRef.value?.focusStart()
  } else {
    setItems([])
    setBody(fresh.html)
    await nextTick()
    editor.value?.commands.focus('end')
  }
}

/** A new, empty note (nothing to save yet) changes type on this device. */
function convertLocally(to: 'TEXT' | 'CHECKLIST'): void {
  session.setNewType(to)
  newType.value = to
  if (to === 'CHECKLIST') {
    setItems([])
    void nextTick(() => checklistRef.value?.focusStart())
  } else {
    setItems([])
    setBody(null)
    void nextTick(() => editor.value?.commands.focus('end'))
  }
  report()
}

// --- Add menu on phones (MEditor: "add image or checklist") -----------------

const addOpen = ref(false)

// --- Images (FR-025, BR-018) ----------------------------------------------------

const images = computed(() => current.value?.images ?? [])
const uploading = ref(0)
const imageBusy = ref(false)
/** One line per file that was refused: its name and why. */
const imageErrors = ref<{ name: string; message: string }[]>([])
const fileInput = ref<HTMLInputElement | null>(null)
const sourceOpen = ref(false)
const viewerIndex = ref<number | null>(null)

/** Send the files one by one, each on the version the previous one left. */
async function addFiles(files: File[]): Promise<void> {
  sourceOpen.value = false
  addOpen.value = false
  if (files.length === 0) return
  imageErrors.value = []
  uploading.value += files.length
  imageBusy.value = true
  for (const file of files) {
    const code = await session.addImage(file)
    uploading.value--
    if (code) imageErrors.value.push({ name: file.name, message: errorMessage(code) })
  }
  imageBusy.value = false
}

function onFileInput(event: Event): void {
  const input = event.target as HTMLInputElement
  const files = [...(input.files ?? [])]
  input.value = ''
  void addFiles(files)
}

function pickImages(): void {
  addOpen.value = false
  fileInput.value?.click()
}

function chooseImageSource(): void {
  addOpen.value = false
  sourceOpen.value = true
}

async function removeImage(imageId: string): Promise<void> {
  if (imageBusy.value) return
  imageBusy.value = true
  imageErrors.value = []
  const code = await session.removeImage(imageId)
  imageBusy.value = false
  if (code) actionError.value = errorMessage(code)
}

// --- More menu and version history (FR-022) ----------------------------------

const moreOpen = ref(false)
const historyOpen = ref(false)
let moreButton: HTMLElement | null = null

interface MenuItem {
  label: string
  icon: IconName
  run: () => void
  disabled?: boolean
  /** A line above this item. */
  separated?: boolean
}

const menuItems = computed<MenuItem[]>(() => {
  const list: MenuItem[] = []
  if (isChecklist.value) {
    list.push(
      { label: 'برداشتن تیک همه', icon: 'check-square', run: untickAll, disabled: !hasTicked.value },
      { label: 'حذف موارد تیک‌خورده', icon: 'trash', run: deleteTicked, disabled: !hasTicked.value },
    )
  }
  list.push(
    isChecklist.value
      ? { label: 'تبدیل به یادداشت متنی', icon: 'text', run: () => void convert(), separated: true }
      : { label: 'تبدیل به چک‌لیست', icon: 'check-square', run: () => void convert() },
    { label: 'تاریخچه نسخه‌ها', icon: 'history', run: openHistory },
    { label: 'انتقال به سطل زباله', icon: 'trash', run: () => void leaveWith('trash'), separated: true },
  )
  return list
})

function closeMenu(): void {
  moreOpen.value = false
}

function toggleMore(event: MouseEvent): void {
  moreButton = event.currentTarget as HTMLElement
  moreOpen.value = !moreOpen.value
  if (moreOpen.value) {
    void nextTick(() => {
      const items = panel.value?.querySelectorAll<HTMLElement>('[role="menu"] [role="menuitem"]') ?? []
      ;[...items].find((el) => el.offsetParent !== null)?.focus()
    })
  }
}

/** A click outside the open menu closes it. */
function onPointerDown(event: PointerEvent): void {
  const target = event.target as Node
  if (addOpen.value && !(target as Element).closest?.('[data-add-menu]')) addOpen.value = false
  if (paletteOpen.value && !(target as Element).closest?.('[data-palette]')) paletteOpen.value = null
  if (!moreOpen.value) return
  const inMenu = [...(panel.value?.querySelectorAll('[role="menu"]') ?? [])].some((m) => m.contains(target))
  if (!inMenu && !moreButton?.contains(target)) moreOpen.value = false
}

function closeMore(): void {
  moreOpen.value = false
  moreButton?.focus()
}

function openHistory(): void {
  moreOpen.value = false
  historyOpen.value = true
}

function closeHistory(): void {
  historyOpen.value = false
  moreButton?.focus()
}

// --- Leaving -----------------------------------------------------------------

let closed = false

/** Returns false when the last save failed and the editor stays open. */
async function close(): Promise<boolean> {
  return closeWith()
}

/** Archive, unarchive or trash: close (save first), then the page acts. */
function leaveWith(request: EditorRequest): Promise<boolean> {
  moreOpen.value = false
  return closeWith(request)
}

const archiveLabel = computed(() => (current.value?.status === 'ARCHIVED' ? 'خروج از آرشیو' : 'آرشیو'))
const archiveRequest = computed<EditorRequest>(() => (current.value?.status === 'ARCHIVED' ? 'unarchive' : 'archive'))

async function closeWith(request?: EditorRequest): Promise<boolean> {
  if (closing.value) return false
  closing.value = true
  const result = await session.close()
  closing.value = false
  if (result.kind === 'failed') return false // the error and "try again" are on screen
  closed = true
  emit('closed', result, request)
  return true
}

/** "Later" in the dialog for a deleted note: its text stays on this device. */
function closeKeepingDraft(): void {
  const result = session.closeKeepingDraft()
  if (result.kind === 'failed') return
  closed = true
  emit('closed', result)
}

/** The body area below the text also puts the cursor in the text. */
function focusBody(event: MouseEvent): void {
  if (event.target === event.currentTarget && !isChecklist.value) editor.value?.commands.focus('end')
}

const FOCUSABLE =
  'button:not([disabled]), input:not([disabled]), textarea:not([disabled]), [contenteditable="true"], [tabindex]:not([tabindex="-1"])'

function onKeydown(event: KeyboardEvent): void {
  if (event.key === 'Escape') {
    event.preventDefault()
    // The conflict needs an answer; Escape does not skip it. An open menu
    // closes first.
    if (moreOpen.value) closeMore()
    else if (addOpen.value) addOpen.value = false
    else if (paletteOpen.value) paletteOpen.value = null
    else if (!conflict.value) void close()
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
  document.addEventListener('pointerdown', onPointerDown)
  await nextTick()
  // A new note starts in the title; an existing one at the end of its text.
  // A draft from an earlier session goes out at once (FR-016 step 3).
  if (props.draft) void session.saveNow()
  if (props.files.length > 0) void addFiles(props.files)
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
  document.removeEventListener('pointerdown', onPointerDown)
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
      class="relative flex h-full w-full flex-col md:h-auto md:max-h-full md:max-w-[640px] md:rounded-2xl md:shadow-[0_16px_48px_rgba(28,32,36,.28)]"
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
        <button
          v-if="current"
          type="button"
          :aria-label="archiveLabel"
          :disabled="closing"
          class="inline-flex size-11 items-center justify-center rounded-full text-text-secondary hover:bg-black/5 focus-visible:outline-2 focus-visible:outline-primary disabled:opacity-50 md:hidden"
          @click="leaveWith(archiveRequest)"
        >
          <AppIcon :name="archiveRequest === 'unarchive' ? 'unarchive' : 'archive'" :size="20" />
        </button>
      </header>

      <div class="min-h-0 flex-1 overflow-y-auto md:flex-initial">
        <!-- Images (EditorText mockup): edge to edge at the top. -->
        <NoteImages
          class="md:rounded-t-2xl"
          :note-id="current?.id ?? null"
          :images="images"
          :uploading="uploading"
          :busy="imageBusy"
          @open="viewerIndex = $event"
          @remove="removeImage"
        />
        <ul v-if="imageErrors.length > 0" role="alert" class="mx-5 mt-2 flex flex-col gap-0.5 text-xs text-error">
          <li v-for="(e, n) in imageErrors" :key="n">
            <bdi>{{ e.name }}</bdi>: {{ e.message }}
          </li>
        </ul>
        <!-- Title (+ desktop pin). -->
        <div class="flex items-start gap-2 px-5 pt-1 pb-1 md:pt-3.5">
          <textarea
            ref="titleField"
            v-model="title"
            rows="1"
            :maxlength="TITLE_MAX"
            placeholder="عنوان"
            aria-label="عنوان یادداشت"
            class="note-text min-w-0 flex-1 resize-none bg-transparent text-[22px] leading-[1.6] font-bold text-text outline-none [field-sizing:content] placeholder:font-normal placeholder:text-text-muted md:text-xl"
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
        <p v-if="actionError" role="alert" class="px-5 text-xs text-error">{{ actionError }}</p>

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

        <!-- Save error (Dialogs mockup): the text is safe; try again. -->
        <div
          v-if="status === 'error'"
          role="alert"
          class="mx-4 mt-3 flex items-center gap-3 rounded-card bg-error-bg px-4 py-2.5 text-sm leading-[1.7] text-error"
        >
          <AppIcon name="alert" :size="20" class="shrink-0" />
          <span class="flex-1">{{ errorText }}</span>
          <button
            type="button"
            class="inline-flex shrink-0 items-center gap-1.5 rounded-md p-2 font-bold focus-visible:outline-2 focus-visible:outline-error"
            @click="retry"
          >
            <AppIcon name="refresh" :size="16" />
            تلاش دوباره
          </button>
        </div>

        <!-- Body. -->
        <div
          class="min-h-40 cursor-text px-5 pt-3 pb-4 text-base leading-[1.9] text-text md:min-h-0 md:pb-1 md:text-[15px]"
          @click="focusBody"
        >
          <EditorContent v-show="!isChecklist" :editor="editor" />
          <div v-if="isChecklist" class="-mx-3" @keydown="onChecklistKeydown">
            <ChecklistEditor ref="checklistRef" :items="items" @change="onItems" />
            <p v-if="limitText" role="alert" class="mt-2 px-3 text-xs text-error">{{ limitText }}</p>
          </div>
        </div>

        <!-- Labels (EditorText mockup): chips under the text; × unlinks. -->
        <ul v-if="noteLabels.length" class="flex flex-wrap gap-1.5 px-5 pb-2" aria-label="برچسب‌های یادداشت">
          <li
            v-for="label in noteLabels"
            :key="label.id"
            class="inline-flex max-w-full items-center gap-1 rounded-full bg-black/[.07] py-1 ps-2.5 pe-1 text-xs text-text-secondary"
          >
            <span class="min-w-0 truncate">{{ label.name }}</span>
            <button
              type="button"
              :aria-label="`حذف برچسب ${label.name} از یادداشت`"
              :title="`حذف برچسب ${label.name} از یادداشت`"
              :disabled="labelBusy"
              class="-my-3 inline-flex size-11 items-center justify-center rounded-full hover:bg-black/10 focus-visible:outline-2 focus-visible:outline-primary md:my-0 md:size-5"
              @click="setLabel(label.id, false)"
            >
              <AppIcon name="close" :size="12" />
            </button>
          </li>
        </ul>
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
          class="tool min-w-11 shrink-0"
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

      <!-- Mobile bottom bar: add, last edit, undo, redo, more. -->
      <div class="flex items-center border-t border-black/10 px-1.5 pt-1 pb-4 md:hidden">
        <div class="relative" data-add-menu>
          <button
            type="button"
            aria-label="افزودن تصویر یا چک‌لیست"
            aria-haspopup="menu"
            :aria-expanded="addOpen"
            class="tool-round"
            @click="addOpen = !addOpen"
          >
            <AppIcon name="plus" :size="22" />
          </button>
          <ul
            v-if="addOpen"
            role="menu"
            aria-label="افزودن"
            class="absolute start-0 bottom-12 z-10 min-w-[200px] rounded-[10px] border border-border bg-surface py-1.5 shadow-[0_8px_24px_rgba(28,32,36,.16)]"
          >
            <li role="none">
              <button
                type="button"
                role="menuitem"
                :disabled="imageBusy || images.length >= 5"
                class="flex h-11 w-full items-center gap-3 px-4 text-start text-sm text-text hover:bg-hover focus-visible:bg-hover focus-visible:outline-none disabled:opacity-45"
                @click="chooseImageSource"
              >
                <AppIcon name="image" :size="18" class="text-text-secondary" />
                تصویر
              </button>
            </li>
            <li v-if="!isChecklist" role="none">
              <button
                type="button"
                role="menuitem"
                :disabled="actionBusy"
                class="flex h-11 w-full items-center gap-3 px-4 text-start text-sm text-text hover:bg-hover focus-visible:bg-hover focus-visible:outline-none"
                @click="convert"
              >
                <AppIcon name="check-square" :size="18" class="text-text-secondary" />
                چک‌لیست
              </button>
            </li>
          </ul>
        </div>
        <div class="relative" data-palette>
          <button
            type="button"
            aria-label="رنگ"
            title="رنگ پس‌زمینه"
            aria-haspopup="true"
            :aria-expanded="paletteOpen === 'mobile'"
            class="tool-round"
            :class="paletteOpen === 'mobile' ? 'bg-primary-soft text-primary-dark' : ''"
            :disabled="!current || actionBusy"
            @click="togglePalette('mobile')"
          >
            <AppIcon name="palette" :size="22" />
          </button>
          <div
            v-if="paletteOpen === 'mobile' && current"
            class="absolute bottom-full start-0 z-20 mb-1 w-[290px] rounded-xl border border-border bg-surface p-3 shadow-[0_10px_30px_rgba(28,32,36,.18)]"
          >
            <p class="mb-2 text-xs text-text-secondary">رنگ پس‌زمینه</p>
            <ColorPalette :value="current.color_code" :disabled="actionBusy" @pick="pickColor" />
          </div>
        </div>
        <button
          type="button"
          aria-label="برچسب"
          title="برچسب‌ها"
          class="tool-round"
          :disabled="!current"
          @click="openPicker"
        >
          <AppIcon name="tag" :size="22" />
        </button>
        <span class="flex-1 text-center text-xs text-text-muted">
          <template v-if="editedAt">ویرایش: {{ formatTime(editedAt) }}</template>
        </span>
        <button type="button" aria-label="واگرد" class="tool-round" :disabled="!canUndo" @mousedown.prevent @click="undo">
          <AppIcon name="undo" :size="20" />
        </button>
        <button
          type="button"
          aria-label="انجام دوباره"
          class="tool-round"
          :disabled="!canRedo"
          @mousedown.prevent
          @click="redo"
        >
          <AppIcon name="redo" :size="20" />
        </button>
        <div v-if="current" class="relative">
          <button
            type="button"
            aria-label="گزینه‌های بیشتر"
            title="گزینه‌های بیشتر"
            aria-haspopup="menu"
            :aria-expanded="moreOpen"
            class="tool-round"
            @click="toggleMore"
          >
            <AppIcon name="more" :size="20" />
          </button>
          <ul
            v-if="moreOpen"
            role="menu"
            aria-label="گزینه‌های بیشتر"
            class="absolute bottom-full end-0 z-20 mb-1 min-w-52 rounded-menu border border-border bg-surface py-1.5 shadow-[0_10px_30px_rgba(28,32,36,.18)]"
          >
            <template v-for="entry in menuItems" :key="entry.label">
              <li v-if="entry.separated" role="separator" class="my-1 h-px bg-border" />
              <li role="none">
                <button
                  type="button"
                  role="menuitem"
                  :disabled="entry.disabled || actionBusy"
                  class="flex h-11 w-full items-center gap-3 px-4 md:h-10 text-start text-sm text-text hover:bg-hover focus-visible:bg-hover focus-visible:outline-none disabled:cursor-default disabled:opacity-45 disabled:hover:bg-transparent"
                  @click="entry.run"
                >
                  <AppIcon :name="entry.icon" :size="18" class="text-text-secondary" />
                  {{ entry.label }}
                </button>
              </li>
            </template>
          </ul>
        </div>
      </div>

      <!-- Desktop footer: last edit, status, close. -->
      <div class="hidden items-center gap-0.5 px-2.5 pt-1.5 pb-2.5 md:flex">
        <div class="relative" data-palette>
          <button
            type="button"
            aria-label="رنگ پس‌زمینه"
            title="رنگ پس‌زمینه"
            aria-haspopup="true"
            :aria-expanded="paletteOpen === 'desktop'"
            class="tool-round"
            :class="paletteOpen === 'desktop' ? 'bg-primary-soft text-primary-dark' : ''"
            :disabled="!current || actionBusy"
            @click="togglePalette('desktop')"
          >
            <AppIcon name="palette" :size="18" />
          </button>
          <div
            v-if="paletteOpen === 'desktop' && current"
            class="absolute bottom-full start-0 z-20 mb-1 w-[248px] rounded-xl border border-border bg-surface p-3 shadow-[0_10px_30px_rgba(28,32,36,.18)]"
          >
            <p class="mb-2 text-xs text-text-secondary">رنگ پس‌زمینه</p>
            <ColorPalette :value="current.color_code" :disabled="actionBusy" @pick="pickColor" />
          </div>
        </div>
          <button
            type="button"
            aria-label="افزودن تصویر"
            title="افزودن تصویر"
            class="tool-round"
            :disabled="imageBusy || images.length >= 5"
            @click="pickImages"
          >
            <AppIcon name="image" :size="18" />
          </button>
        <button
          type="button"
          aria-label="برچسب‌ها"
          title="برچسب‌ها"
          class="tool-round"
          :disabled="!current"
          @click="openPicker"
        >
          <AppIcon name="tag" :size="18" />
        </button>
        <button
          v-if="current"
          type="button"
          :aria-label="archiveLabel"
          :title="archiveLabel"
          class="tool-round"
          :disabled="closing"
          @click="leaveWith(archiveRequest)"
        >
          <AppIcon :name="archiveRequest === 'unarchive' ? 'unarchive' : 'archive'" :size="18" />
        </button>
          <div v-if="current" class="relative">
            <button
              type="button"
              aria-label="گزینه‌های بیشتر"
              title="گزینه‌های بیشتر"
              aria-haspopup="menu"
              :aria-expanded="moreOpen"
              class="tool-round "
              @click="toggleMore"
            >
              <AppIcon name="more" :size="18" />
            </button>
            <ul
              v-if="moreOpen"
              role="menu"
              aria-label="گزینه‌های بیشتر"
              class="absolute bottom-full start-0 z-20 mb-1 min-w-52 rounded-menu border border-border bg-surface py-1.5 shadow-[0_10px_30px_rgba(28,32,36,.18)]"
            >
              <template v-for="entry in menuItems" :key="entry.label">
              <li v-if="entry.separated" role="separator" class="my-1 h-px bg-border" />
              <li role="none">
                <button
                  type="button"
                  role="menuitem"
                  :disabled="entry.disabled || actionBusy"
                  class="flex h-11 w-full items-center gap-3 px-4 md:h-10 text-start text-sm text-text hover:bg-hover focus-visible:bg-hover focus-visible:outline-none disabled:cursor-default disabled:opacity-45 disabled:hover:bg-transparent"
                  @click="entry.run"
                >
                  <AppIcon :name="entry.icon" :size="18" class="text-text-secondary" />
                  {{ entry.label }}
                </button>
              </li>
            </template>
            </ul>
          </div>
        <template v-if="isChecklist">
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
        </template>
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
          type="button"
          class="ms-3 h-10 rounded-[10px] px-4 text-sm font-bold text-text hover:bg-black/5 focus-visible:outline-2 focus-visible:outline-primary disabled:opacity-60"
          :disabled="closing"
          @click="close"
        >
          بستن
        </button>
      </div>

      <VersionHistory v-if="historyOpen && current" :note="current" @close="closeHistory" />
      <input
        ref="fileInput"
        type="file"
        accept="image/jpeg,image/png,image/webp"
        multiple
        class="hidden"
        data-testid="image-input"
        @change="onFileInput"
      />
      <ImageSourceSheet v-if="sourceOpen" @pick="addFiles" @close="sourceOpen = false" />
      <LabelPicker
        v-if="pickerOpen && current"
        :selected="noteLabels"
        :busy="labelBusy"
        :error="labelError"
        @toggle="setLabel"
        @create="createAndLink"
        @close="pickerOpen = false"
      />
      <HashtagSuggest v-if="!isChecklist" ref="hashtag" :editor="editor" @choose="onHashtag" />
      <ImageViewer
        v-if="viewerIndex !== null && current && images.length > 0"
        v-model:index="viewerIndex"
        :note-id="current.id"
        :images="images"
        :busy="imageBusy"
        @close="viewerIndex = null"
        @remove="removeImage"
      />

      <!-- Conflict (Dialogs mockup, FR-017 / UC-003): over the editor. -->
      <div
        v-if="conflict"
        class="fixed inset-0 z-[60] flex items-center justify-center bg-[rgba(28,32,36,.45)] p-4"
      >
        <div
          ref="conflictDialog"
          role="alertdialog"
          aria-modal="true"
          aria-labelledby="conflict-title"
          aria-describedby="conflict-text"
          class="w-[480px] max-w-full rounded-2xl border border-border bg-surface p-6 shadow-[0_16px_48px_rgba(28,32,36,.22)]"
        >
          <div class="mb-3 flex items-center gap-2.5">
            <AppIcon name="alert" :size="24" class="shrink-0 text-[#9A5B00]" />
            <h3 id="conflict-title" class="text-lg font-bold text-text">
              {{
                conflict.kind === 'version'
                  ? 'این یادداشت در دستگاه دیگری تغییر کرده است'
                  : 'این یادداشت دیگر قابل ویرایش نیست'
              }}
            </h3>
          </div>
          <p id="conflict-text" class="text-sm leading-[1.85] text-text-secondary">
            {{
              conflict.kind === 'version'
                ? 'نسخه جدیدتری از این یادداشت ذخیره شده است. تغییرات شما هنوز ذخیره نشده‌اند و از بین نرفته‌اند. چه کنیم؟'
                : 'این یادداشت حذف شده یا به سطل زباله رفته است. تغییرات شما هنوز ذخیره نشده‌اند و از بین نرفته‌اند.'
            }}
          </p>
          <p v-if="conflictError" role="alert" class="mt-3 text-sm text-error">{{ conflictError }}</p>
          <div class="mt-5 flex flex-wrap justify-end gap-2">
            <button
              v-if="conflict.kind === 'version'"
              type="button"
              class="h-11 rounded-[10px] border border-border bg-surface px-[18px] text-sm font-bold text-text hover:bg-hover focus-visible:outline-2 focus-visible:outline-primary disabled:opacity-60"
              :disabled="resolving"
              @click="loadNewVersion"
            >
              بارگذاری نسخه جدید
            </button>
            <button
              v-else
              type="button"
              class="h-11 rounded-[10px] border border-border bg-surface px-[18px] text-sm font-bold text-text hover:bg-hover focus-visible:outline-2 focus-visible:outline-primary disabled:opacity-60"
              :disabled="resolving"
              @click="closeKeepingDraft"
            >
              بعداً
            </button>
            <button
              type="button"
              class="h-11 rounded-[10px] border border-primary bg-primary px-[18px] text-sm font-bold text-white hover:bg-primary-dark focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary disabled:opacity-60"
              :disabled="resolving"
              @click="saveAsNew"
            >
              ذخیره تغییرات من به‌عنوان یادداشت جدید
            </button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
@reference "../../styles/main.css";

.tool {
  /* 44px touch targets below md, as the mobile toolbars need (ADR-012). */
  @apply inline-flex h-11 items-center justify-center rounded-lg text-sm md:h-9 text-text-secondary hover:bg-black/5 focus-visible:outline-2 focus-visible:outline-primary;
}
.tool-on {
  @apply bg-primary-soft text-primary-dark hover:bg-primary-soft;
}
.tool-round {
  @apply inline-flex size-11 items-center justify-center rounded-full text-text-secondary hover:bg-black/5 focus-visible:outline-2 focus-visible:outline-primary disabled:opacity-40 md:size-9;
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
