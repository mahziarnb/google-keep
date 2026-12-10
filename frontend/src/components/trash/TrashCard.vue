<script setup lang="ts">
// Trash card (Trash mockup): the note read-only, with its labels, the days
// left before the purge (red chip) and two buttons that are always shown:
// restore and delete forever (FR-031). A click (or Enter) on the card opens
// the read-only preview (TrashPreview mockup).
import { computed } from 'vue'

import AppIcon from '../base/AppIcon.vue'
import CardImages from '../board/CardImages.vue'
import { NOTE_COLOR_BG_CLASS } from '../../lib/notePalette'
import type { Note } from '../../lib/notes'
import { safeNoteHtml } from '../../lib/richText'
import { daysLeftLabel } from '../../lib/trash'
import { toPersianDigits } from '../../lib/digits'

const props = withDefaults(defineProps<{ note: Note; busy?: boolean; now?: number }>(), {
  busy: false,
  now: undefined,
})
const emit = defineEmits<{ open: []; restore: []; delete: [] }>()

const MAX_OPEN_ITEMS = 6
const html = computed(() => safeNoteHtml(props.note.content_html))
const openItems = computed(() => props.note.items.filter((i) => !i.is_checked))
const shownItems = computed(() => openItems.value.slice(0, MAX_OPEN_ITEMS))
const doneCount = computed(() => props.note.items.length - openItems.value.length)
const images = computed(() => props.note.images ?? [])
const labels = computed(() => props.note.labels ?? [])
const colorClass = computed(() => NOTE_COLOR_BG_CLASS[props.note.color_code] ?? 'bg-note-default')
const left = computed(() => daysLeftLabel(props.note.trashed_at, props.now))
</script>

<template>
  <article
    tabindex="0"
    :aria-label="note.title || 'یادداشت بدون عنوان'"
    class="relative cursor-pointer rounded-card border px-3.5 pt-3 pb-1.5 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary md:px-4 md:pt-3.5"
    :class="[colorClass, note.color_code === 'DEFAULT' ? 'border-border' : 'border-black/[.06]']"
    @click="emit('open')"
    @keydown.enter.self="emit('open')"
  >
    <CardImages
      v-if="images.length"
      :note-id="note.id"
      :images="images"
      class="-mx-3.5 -mt-3 mb-3 w-[calc(100%+1.75rem)] max-w-none overflow-hidden rounded-t-[11px] md:-mx-4 md:-mt-3.5 md:w-[calc(100%+2rem)]"
    />
    <h3 v-if="note.title" class="note-text mb-1.5 line-clamp-3 text-[15px] leading-[1.6] font-bold break-words text-text md:text-base">
      {{ note.title }}
    </h3>
    <!-- v-html is safe here: safeNoteHtml keeps six tags and escapes all text. -->
    <div
      v-if="html"
      class="note-html line-clamp-6 text-sm leading-[1.85] break-words text-text-secondary md:line-clamp-[10]"
      v-html="html"
    />
    <template v-if="note.note_type === 'CHECKLIST'">
      <ul class="flex flex-col gap-1">
        <li v-for="item in shownItems" :key="item.id" class="flex items-start gap-2 text-sm leading-[1.7] text-text-secondary">
          <AppIcon name="square" :size="16" class="mt-1 text-text-muted" />
          <span class="note-text min-w-0 break-words">{{ item.text }}</span>
        </li>
      </ul>
      <p v-if="doneCount > 0" class="mt-1.5 text-xs text-text-muted">+ {{ toPersianDigits(doneCount) }} مورد انجام‌شده</p>
    </template>

    <ul class="mt-2.5 flex flex-wrap gap-1.5" aria-label="برچسب‌ها و زمان حذف">
      <li
        v-for="label in labels"
        :key="label.id"
        class="max-w-full truncate rounded-full bg-black/[.07] px-2.5 py-[5px] text-xs leading-none text-text-secondary"
      >
        {{ label.name }}
      </li>
      <li class="rounded-full bg-error-bg px-2.5 py-[5px] text-xs leading-none text-error">{{ left }}</li>
    </ul>

    <div class="-ms-2 mt-2 flex gap-0.5" @click.stop @keydown.enter.stop>
      <button type="button" aria-label="بازیابی" title="بازیابی" :disabled="busy" class="trash-tool" @click="emit('restore')">
        <AppIcon name="restore" :size="18" />
      </button>
      <button
        type="button"
        aria-label="حذف برای همیشه"
        title="حذف برای همیشه"
        :disabled="busy"
        class="trash-tool"
        @click="emit('delete')"
      >
        <AppIcon name="trash" :size="18" />
      </button>
    </div>
  </article>
</template>

<style scoped>
.trash-tool {
  display: inline-flex;
  width: 36px;
  height: 36px;
  align-items: center;
  justify-content: center;
  border-radius: 9999px;
  color: var(--color-text-secondary);
}
@media (max-width: 767px) {
  .trash-tool {
    width: 44px;
    height: 44px;
  }
}
.trash-tool:hover {
  background: rgb(0 0 0 / 0.05);
}
.trash-tool:focus-visible {
  outline: 2px solid var(--color-primary);
}
.trash-tool:disabled {
  opacity: 0.4;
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
