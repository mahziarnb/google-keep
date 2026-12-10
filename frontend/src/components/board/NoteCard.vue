<script setup lang="ts">
// Note card (Board, BoardList, MBoard mockups): colour, title, a preview of
// the text or of the open checklist items, and "+ N done". Desktop: the pin
// button shows on hover or keyboard focus. Mobile: the ⋮ button opens the
// card menu (MCardMenu). The first image, if any, sits edge to edge at
// the top (P6-T09, FR-025); several images form a grid (CardImages, A-38). Linked labels show as chips under the text;
// in the label view an archived note also shows «آرشیو» (LabelView mockup).
// Desktop actions bar (Board mockup), on hover or keyboard focus: colour
// (palette), labels, archive (or «خروج از آرشیو» for an archived note), and
// more (copy, move to the trash; P7-T06, FR-030, FR-031). On the archive
// page (`inArchive`) an archived note shows the pin button, since pinning
// takes it out of the archive (FR-030 step 1), and no «آرشیو» chip
// (ArchiveFull mockup).
// A click (or Enter) on the card opens the editor (P5-T11).
// In search results (P7-T05, FR-029) `highlight` marks the matching text in
// the title, the body and the checklist items (Search mockup).
import { computed, nextTick, onBeforeUnmount, ref } from 'vue'

import AppIcon from '../base/AppIcon.vue'
import ColorPalette from '../notes/ColorPalette.vue'
import CardImages from './CardImages.vue'
import { toPersianDigits } from '../../lib/digits'
import { splitHighlight } from '../../lib/highlight'
import { NOTE_COLOR_BG_CLASS, type NoteColor } from '../../lib/notePalette'
import type { Note } from '../../lib/notes'
import { safeNoteHtml } from '../../lib/richText'

const props = withDefaults(defineProps<{ note: Note; busy?: boolean; highlight?: string; inArchive?: boolean }>(), {
  busy: false,
  highlight: '',
  inArchive: false,
})
const emit = defineEmits<{
  togglePin: []
  openMenu: []
  open: []
  color: [color: NoteColor]
  labels: []
  copy: []
  archive: []
  trash: []
}>()

/** The colour popover or the "more" menu of the actions bar. */
const popup = ref<'color' | 'more' | null>(null)
const root = ref<HTMLElement | null>(null)
const actions = ref<HTMLElement | null>(null)
const popupEl = ref<HTMLElement | null>(null)
/** Open the popup upward when it would run past the bottom of the window. */
const dropUp = ref(false)

function onOutside(event: Event): void {
  if (root.value && !root.value.contains(event.target as Node)) closePopup()
}
function onEscape(event: KeyboardEvent): void {
  if (event.key === 'Escape') closePopup()
}
function openPopup(which: 'color' | 'more'): void {
  if (popup.value === which) return closePopup()
  popup.value = which
  document.addEventListener('pointerdown', onOutside, true)
  document.addEventListener('keydown', onEscape)
  void placePopup()
}
async function placePopup(): Promise<void> {
  dropUp.value = false
  await nextTick()
  const menu = popupEl.value?.getBoundingClientRect()
  const bar = actions.value?.getBoundingClientRect()
  if (!menu || !bar) return
  dropUp.value = menu.bottom > window.innerHeight && bar.top - menu.height - 4 >= 0
}
function closePopup(): void {
  popup.value = null
  document.removeEventListener('pointerdown', onOutside, true)
  document.removeEventListener('keydown', onEscape)
}
onBeforeUnmount(closePopup)

function pickColor(color: NoteColor): void {
  emit('color', color)
}
function copy(): void {
  closePopup()
  emit('copy')
}
function trash(): void {
  closePopup()
  emit('trash')
}

/** Open items shown on the card; the rest only count. */
const MAX_OPEN_ITEMS = 6

const html = computed(() => safeNoteHtml(props.note.content_html, props.highlight))
const titleParts = computed(() => splitHighlight(props.note.title, props.highlight))
const openItems = computed(() => props.note.items.filter((i) => !i.is_checked))
const shownItems = computed(() => openItems.value.slice(0, MAX_OPEN_ITEMS))
const moreOpen = computed(() => openItems.value.length - shownItems.value.length)
const doneCount = computed(() => props.note.items.length - openItems.value.length)
const pinLabel = computed(() => (props.note.is_pinned ? 'برداشتن پین' : 'پین کردن'))
const images = computed(() => props.note.images ?? [])
const colorClass = computed(() => NOTE_COLOR_BG_CLASS[props.note.color_code] ?? 'bg-note-default')
const labels = computed(() => props.note.labels ?? [])
const archived = computed(() => props.note.status === 'ARCHIVED')
const archiveLabel = computed(() => (archived.value ? 'خروج از آرشیو' : 'آرشیو'))
const showPin = computed(() => !archived.value || props.inArchive)
const archiveChip = computed(() => archived.value && !props.inArchive)
</script>

<template>
  <article
    ref="root"
    tabindex="0"
    :aria-label="note.title || 'یادداشت بدون عنوان'"
    class="group relative cursor-pointer focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary rounded-card border px-3.5 pt-3 pb-2.5 transition-shadow md:px-4 md:pt-3.5 md:hover:shadow-[0_6px_18px_rgba(28,32,36,.14)] md:focus-within:shadow-[0_6px_18px_rgba(28,32,36,.14)]"
    :class="[colorClass, note.color_code === 'DEFAULT' ? 'border-border' : 'border-black/[.06]', popup ? 'z-20' : '']"
    @click="emit('open')"
    @keydown.enter.self="emit('open')"
  >
    <CardImages
      v-if="images.length"
      :note-id="note.id"
      :images="images"
      class="-mx-3.5 -mt-3 mb-3 w-[calc(100%+1.75rem)] max-w-none overflow-hidden rounded-t-[11px] md:-mx-4 md:-mt-3.5 md:w-[calc(100%+2rem)]"
    />
    <!-- At most three lines; only the first line leaves room for the pin and ⋮ buttons (top left). -->
    <h3
      v-if="note.title"
      class="note-text mb-1.5 line-clamp-3 text-[15px] leading-[1.6] font-bold break-words text-text md:text-base"
    >
      <span aria-hidden="true" class="float-left h-6 w-7" /><template v-for="(part, i) in titleParts" :key="i"
        ><mark v-if="part.hit" class="search-hit">{{ part.text }}</mark
        ><template v-else>{{ part.text }}</template></template
      >
    </h3>

    <!-- v-html is safe here: safeNoteHtml keeps six tags and escapes all text. -->
    <div
      v-if="html"
      class="note-html line-clamp-6 text-sm leading-[1.85] break-words text-text-secondary md:line-clamp-[10]"
      :class="note.title ? '' : 'pl-7'"
      v-html="html"
    />

    <template v-if="note.note_type === 'CHECKLIST'">
      <ul class="flex flex-col gap-1" :class="note.title ? '' : 'pl-7'">
        <li
          v-for="item in shownItems"
          :key="item.id"
          class="flex items-start gap-2 text-sm leading-[1.7] text-text-secondary"
        >
          <AppIcon name="square" :size="16" class="mt-1 text-text-muted" />
          <span class="note-text min-w-0 break-words"
            ><template v-for="(part, i) in splitHighlight(item.text, highlight)" :key="i"
              ><mark v-if="part.hit" class="search-hit">{{ part.text }}</mark
              ><template v-else>{{ part.text }}</template></template
            ></span
          >
        </li>
      </ul>
      <p v-if="moreOpen > 0" class="mt-1 text-xs text-text-muted">
        + {{ toPersianDigits(moreOpen) }} مورد دیگر
      </p>
      <p v-if="doneCount > 0" class="mt-1.5 text-xs text-text-muted">
        + {{ toPersianDigits(doneCount) }} مورد انجام‌شده
      </p>
    </template>

    <!-- Labels (Board, LabelView mockups). -->
    <ul v-if="labels.length || archiveChip" class="mt-2 flex flex-wrap gap-1.5" aria-label="برچسب‌ها">
      <li
        v-for="label in labels"
        :key="label.id"
        class="max-w-full truncate rounded-full bg-black/[.07] px-2.5 py-[5px] text-xs leading-none text-text-secondary"
      >
        {{ label.name }}
      </li>
      <li
        v-if="archiveChip"
        class="inline-flex items-center gap-1 rounded-full bg-black/[.07] px-2.5 py-[5px] text-xs leading-none text-text-secondary"
      >
        <AppIcon name="archive" :size="12" />
        آرشیو
      </li>
    </ul>

    <!-- Desktop actions (Board mockup): on hover or keyboard focus; the space is kept so cards do not jump. -->
    <div
      ref="actions"
      class="relative -ms-1.5 mt-1.5 hidden items-center gap-0.5 transition-opacity md:flex md:opacity-0 md:group-hover:opacity-100 md:group-focus-within:opacity-100"
      :class="popup ? 'md:opacity-100' : ''"
      @click.stop
      @keydown.enter.stop
    >
      <button
        type="button"
        aria-label="رنگ پس‌زمینه"
        title="رنگ پس‌زمینه"
        aria-haspopup="true"
        :aria-expanded="popup === 'color'"
        :disabled="busy"
        class="card-tool"
        @click="openPopup('color')"
      >
        <AppIcon name="palette" :size="18" />
      </button>
      <button type="button" aria-label="برچسب‌ها" title="برچسب‌ها" :disabled="busy" class="card-tool" @click="emit('labels')">
        <AppIcon name="tag" :size="18" />
      </button>
      <button
        type="button"
        :aria-label="archiveLabel"
        :title="archiveLabel"
        :disabled="busy"
        class="card-tool"
        @click="emit('archive')"
      >
        <AppIcon :name="archived ? 'unarchive' : 'archive'" :size="18" />
      </button>
      <button
        type="button"
        aria-label="گزینه‌های بیشتر"
        title="گزینه‌های بیشتر"
        aria-haspopup="menu"
        :aria-expanded="popup === 'more'"
        class="card-tool"
        @click="openPopup('more')"
      >
        <AppIcon name="more" :size="18" />
      </button>

      <div
        v-if="popup === 'color'"
        ref="popupEl"
        class="absolute start-0 z-30 w-[248px] cursor-default rounded-xl border border-border bg-surface p-3 shadow-[0_10px_30px_rgba(28,32,36,.18)]"
        :class="dropUp ? 'bottom-full mb-1' : 'top-full mt-1'"
      >
        <p class="mb-2 text-xs text-text-secondary">رنگ پس‌زمینه</p>
        <ColorPalette :value="note.color_code" :disabled="busy" @pick="pickColor" />
      </div>
      <ul
        v-if="popup === 'more'"
        role="menu"
        ref="popupEl"
        aria-label="گزینه‌های بیشتر"
        class="absolute start-0 z-30 min-w-44 rounded-menu border border-border bg-surface py-1.5 shadow-[0_10px_30px_rgba(28,32,36,.18)]"
        :class="dropUp ? 'bottom-full mb-1' : 'top-full mt-1'"
      >
        <li role="none">
          <button
            type="button"
            role="menuitem"
            class="flex h-11 w-full items-center gap-3 px-4 md:h-10 text-start text-sm text-text hover:bg-hover focus-visible:bg-hover focus-visible:outline-none"
            @click="copy"
          >
            <AppIcon name="copy" :size="18" class="text-text-secondary" />
            کپی کردن
          </button>
        </li>
        <li role="none">
          <button
            type="button"
            role="menuitem"
            :disabled="busy"
            class="flex h-11 w-full items-center gap-3 px-4 md:h-10 text-start text-sm text-text hover:bg-hover focus-visible:bg-hover focus-visible:outline-none disabled:opacity-40"
            @click="trash"
          >
            <AppIcon name="trash" :size="18" class="text-text-secondary" />
            انتقال به سطل زباله
          </button>
        </li>
      </ul>
    </div>

    <!-- Desktop pin button (Board mockup: top left, on hover). -->
    <button
      v-if="showPin"
      type="button"
      :aria-label="pinLabel"
      :title="pinLabel"
      :aria-pressed="note.is_pinned"
      :disabled="busy"
      class="absolute top-1.5 left-1.5 hidden size-9 items-center justify-center rounded-full text-text-secondary transition-opacity hover:bg-black/5 focus-visible:opacity-100 focus-visible:outline-2 focus-visible:outline-primary disabled:opacity-40 md:inline-flex md:opacity-0 md:group-hover:opacity-100 md:group-focus-within:opacity-100"
      @click.stop="emit('togglePin')"
    >
      <AppIcon name="pin" :size="18" :class="note.is_pinned ? 'fill-current' : ''" />
    </button>

    <!-- Mobile card menu (MBoard mockup: ⋮ at the top left). -->
    <button
      type="button"
      aria-label="گزینه‌های یادداشت"
      aria-haspopup="dialog"
      class="absolute top-0.5 left-0.5 inline-flex size-11 items-center justify-center rounded-full text-text-secondary focus-visible:outline-2 focus-visible:outline-primary md:hidden"
      @click.stop="emit('openMenu')"
    >
      <AppIcon name="more" :size="20" />
    </button>
  </article>
</template>

<style scoped>
.card-tool {
  display: inline-flex;
  width: 34px;
  height: 34px;
  align-items: center;
  justify-content: center;
  border-radius: 9999px;
  color: var(--color-text-secondary);
}
.card-tool:hover {
  background: rgb(0 0 0 / 0.05);
}
.card-tool:focus-visible {
  outline: 2px solid var(--color-primary);
}
.card-tool:disabled {
  opacity: 0.4;
}
/* Search match (Search mockup: #FFE28A, ui-design-review "هایلایت"). */
.search-hit,
.note-html :deep(mark) {
  border-radius: 3px;
  background: var(--color-highlight);
  color: inherit;
}
.note-html :deep(p) {
  min-height: 1lh;
}
.note-html :deep(h1) {
  font-size: 1.15rem;
  font-weight: 700;
  color: var(--color-text);
}
.note-html :deep(h2) {
  font-size: 1rem;
  font-weight: 700;
  color: var(--color-text);
}
</style>
