<script setup lang="ts">
// Mobile card menu (MCardMenu mockup): a bottom sheet with the note's
// title, the colour palette (FR-026; the sheet stays open so the new colour
// shows), then pin (FR-030), labels (FR-028), archive or «خروج از آرشیو»
// (FR-030), copy (FR-020) and move to the trash (FR-031, P7-T06). An
// archived note shows pin only with `inArchive` (the archive page).
// Escape or the backdrop closes it; focus moves into
// the sheet and back to the ⋮ button after.
import { nextTick, onBeforeUnmount, onMounted, ref } from 'vue'

import AppIcon from '../base/AppIcon.vue'
import ColorPalette from '../notes/ColorPalette.vue'
import type { NoteColor } from '../../lib/notePalette'
import type { Note } from '../../lib/notes'

const props = withDefaults(defineProps<{ note: Note; busy?: boolean; inArchive?: boolean }>(), {
  busy: false,
  inArchive: false,
})
const emit = defineEmits<{
  close: []
  togglePin: []
  color: [color: NoteColor]
  labels: []
  copy: []
  archive: []
  trash: []
}>()

const sheet = ref<HTMLElement | null>(null)
const opener = typeof document !== 'undefined' ? (document.activeElement as HTMLElement | null) : null

function onKey(e: KeyboardEvent): void {
  if (e.key === 'Escape') emit('close')
  if (e.key === 'Tab' && sheet.value) {
    const items = Array.from(sheet.value.querySelectorAll<HTMLElement>('button'))
    const first = items[0]
    const last = items[items.length - 1]
    if (!first || !last) return
    if (e.shiftKey && document.activeElement === first) {
      e.preventDefault()
      last.focus()
    } else if (!e.shiftKey && document.activeElement === last) {
      e.preventDefault()
      first.focus()
    }
  }
}

onMounted(async () => {
  document.addEventListener('keydown', onKey)
  await nextTick()
  sheet.value?.querySelector<HTMLElement>('button')?.focus()
})
onBeforeUnmount(() => {
  document.removeEventListener('keydown', onKey)
  opener?.focus()
})

function pin(): void {
  emit('togglePin')
  emit('close')
}

function labels(): void {
  emit('labels')
  emit('close')
}

function copy(): void {
  emit('copy')
  emit('close')
}

function archive(): void {
  emit('archive')
  emit('close')
}

function trash(): void {
  emit('trash')
  emit('close')
}
</script>

<template>
  <Teleport to="body">
    <div class="fixed inset-0 z-50">
      <div class="absolute inset-0 bg-[rgba(28,32,36,.45)]" aria-hidden="true" @click="emit('close')" />
      <div
        ref="sheet"
        role="dialog"
        aria-modal="true"
        aria-labelledby="card-menu-title"
        class="absolute inset-x-0 bottom-0 rounded-t-[20px] bg-surface pt-2 pb-5 shadow-[0_-8px_30px_rgba(28,32,36,.2)]"
      >
        <div class="mx-auto mt-1 mb-2.5 h-1 w-9 rounded-sm bg-input-border" aria-hidden="true" />
        <p id="card-menu-title" class="mx-5 mb-2.5 truncate text-[15px] font-bold">
          {{ props.note.title || 'یادداشت بدون عنوان' }}
        </p>
        <p class="mx-5 mb-2 text-xs text-text-secondary">رنگ پس‌زمینه</p>
        <ColorPalette
          class="px-5 pb-3"
          :value="props.note.color_code"
          :size="34"
          :disabled="busy"
          @pick="emit('color', $event)"
        />
        <button
          v-if="props.note.status !== 'ARCHIVED' || props.inArchive"
          type="button"
          class="sheet-item"
          @click="pin"
        >
          <AppIcon name="pin" :size="22" :class="props.note.is_pinned ? 'fill-current' : ''" />
          {{ props.note.is_pinned ? 'برداشتن پین' : 'پین کردن' }}
        </button>
        <button type="button" class="sheet-item" @click="labels">
          <AppIcon name="tag" :size="22" />
          برچسب‌ها
        </button>
        <button type="button" class="sheet-item" :disabled="busy" @click="archive">
          <AppIcon :name="props.note.status === 'ARCHIVED' ? 'unarchive' : 'archive'" :size="22" />
          {{ props.note.status === 'ARCHIVED' ? 'خروج از آرشیو' : 'آرشیو' }}
        </button>
        <button type="button" class="sheet-item" @click="copy">
          <AppIcon name="copy" :size="22" />
          کپی کردن
        </button>
        <button type="button" class="sheet-item" :disabled="busy" @click="trash">
          <AppIcon name="trash" :size="22" />
          انتقال به سطل زباله
        </button>
      </div>
    </div>
  </Teleport>
</template>

<style scoped>
.sheet-item {
  display: flex;
  height: 3.25rem;
  width: 100%;
  align-items: center;
  gap: 1rem;
  padding-inline: 1.5rem;
  font-size: 15px;
  color: var(--color-text);
}
.sheet-item:disabled {
  opacity: 0.4;
}
.sheet-item:hover,
.sheet-item:focus-visible {
  background: var(--color-hover);
  outline: none;
}
</style>
