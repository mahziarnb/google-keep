<script setup lang="ts">
// Note card (Board, BoardList, MBoard mockups): colour, title, a preview of
// the text or of the open checklist items, and "+ N done". Desktop: the pin
// button shows on hover or keyboard focus. Mobile: the ⋮ button opens the
// card menu (MCardMenu). The first image, if any, sits edge to edge at
// the top (P6-T09, FR-025). Labels and the other card actions arrive with
// their phases (P6, P7). A click (or Enter) on the card opens the
// editor (P5-T11).
import { computed } from 'vue'

import AppIcon from '../base/AppIcon.vue'
import { toPersianDigits } from '../../lib/digits'
import { NOTE_COLOR_BG_CLASS } from '../../lib/notePalette'
import { imageUrl, type Note } from '../../lib/notes'
import { safeNoteHtml } from '../../lib/richText'

const props = withDefaults(defineProps<{ note: Note; busy?: boolean }>(), { busy: false })
const emit = defineEmits<{ togglePin: []; openMenu: []; open: [] }>()

/** Open items shown on the card; the rest only count. */
const MAX_OPEN_ITEMS = 6

const html = computed(() => safeNoteHtml(props.note.content_html))
const openItems = computed(() => props.note.items.filter((i) => !i.is_checked))
const shownItems = computed(() => openItems.value.slice(0, MAX_OPEN_ITEMS))
const moreOpen = computed(() => openItems.value.length - shownItems.value.length)
const doneCount = computed(() => props.note.items.length - openItems.value.length)
const pinLabel = computed(() => (props.note.is_pinned ? 'برداشتن پین' : 'پین کردن'))
const cover = computed(() => props.note.images?.[0] ?? null)
const colorClass = computed(() => NOTE_COLOR_BG_CLASS[props.note.color_code] ?? 'bg-note-default')
</script>

<template>
  <article
    tabindex="0"
    :aria-label="note.title || 'یادداشت بدون عنوان'"
    class="group relative cursor-pointer focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary rounded-card border px-3.5 pt-3 pb-2.5 transition-shadow md:px-4 md:pt-3.5 md:hover:shadow-[0_6px_18px_rgba(28,32,36,.14)] md:focus-within:shadow-[0_6px_18px_rgba(28,32,36,.14)]"
    :class="[colorClass, note.color_code === 'DEFAULT' ? 'border-border' : 'border-black/[.06]']"
    @click="emit('open')"
    @keydown.enter.self="emit('open')"
  >
    <img
      v-if="cover"
      :src="imageUrl(note.id, cover.id)"
      alt="تصویر یادداشت"
      loading="lazy"
      class="-mx-3.5 -mt-3 mb-3 block h-32 w-[calc(100%+1.75rem)] max-w-none rounded-t-[11px] object-cover md:-mx-4 md:-mt-3.5 md:w-[calc(100%+2rem)]"
    />
    <h3
      v-if="note.title"
      class="mb-1.5 pl-7 text-[15px] leading-[1.6] font-bold break-words text-text md:text-base"
    >
      {{ note.title }}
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
          <span class="min-w-0 break-words">{{ item.text }}</span>
        </li>
      </ul>
      <p v-if="moreOpen > 0" class="mt-1 text-xs text-text-muted">
        + {{ toPersianDigits(moreOpen) }} مورد دیگر
      </p>
      <p v-if="doneCount > 0" class="mt-1.5 text-xs text-text-muted">
        + {{ toPersianDigits(doneCount) }} مورد انجام‌شده
      </p>
    </template>

    <!-- Desktop pin button (Board mockup: top left, on hover). -->
    <button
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
