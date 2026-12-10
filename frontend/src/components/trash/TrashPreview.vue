<script setup lang="ts">
// Read-only preview of a trashed note (TrashPreview mockup, FR-031: notes
// in the trash cannot be edited). A banner says so with the days left; the
// footer has restore, delete forever, the last edit and close. Escape or the
// backdrop closes it; focus stays inside while it is open.
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'

import AppIcon from '../base/AppIcon.vue'
import BaseButton from '../base/BaseButton.vue'
import CardImages from '../board/CardImages.vue'
import { formatDateTime } from '../../lib/date'
import { NOTE_COLOR_BG_CLASS } from '../../lib/notePalette'
import type { Note } from '../../lib/notes'
import { safeNoteHtml } from '../../lib/richText'
import { daysLeftLabel } from '../../lib/trash'

const props = withDefaults(defineProps<{ note: Note; busy?: boolean }>(), { busy: false })
const emit = defineEmits<{ close: []; restore: []; delete: [] }>()

const panel = ref<HTMLElement | null>(null)
let opener: HTMLElement | null = null
const html = computed(() => safeNoteHtml(props.note.content_html))
const images = computed(() => props.note.images ?? [])
const labels = computed(() => props.note.labels ?? [])
const colorClass = computed(() => NOTE_COLOR_BG_CLASS[props.note.color_code] ?? 'bg-note-default')
const left = computed(() => daysLeftLabel(props.note.trashed_at))

function onKeydown(event: KeyboardEvent): void {
  if (event.key === 'Escape') {
    event.stopPropagation()
    if (!props.busy) emit('close')
    return
  }
  if (event.key !== 'Tab' || !panel.value) return
  const items = [...panel.value.querySelectorAll<HTMLElement>('button:not([disabled])')]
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

onMounted(() => {
  opener = document.activeElement instanceof HTMLElement ? document.activeElement : null
  document.documentElement.classList.add('overflow-hidden')
  panel.value?.focus()
})
onBeforeUnmount(() => {
  document.documentElement.classList.remove('overflow-hidden')
  opener?.focus()
})
</script>

<template>
  <div
    class="fixed inset-0 z-50 flex items-end justify-center bg-[rgba(28,32,36,0.45)] md:items-start md:px-4 md:pt-[72px]"
    @click.self="!busy && emit('close')"
  >
    <div
      ref="panel"
      role="dialog"
      aria-modal="true"
      aria-label="پیش‌نمایش یادداشت سطل زباله"
      tabindex="-1"
      class="flex max-h-[calc(100vh-2rem)] w-full max-w-[600px] flex-col overflow-hidden rounded-t-dialog shadow-dialog focus:outline-none md:max-h-[calc(100vh-96px)] md:rounded-dialog"
      :class="colorClass"
      @keydown="onKeydown"
    >
      <p class="flex items-center gap-2.5 bg-black/[.08] px-5 py-2.5 text-[13px] text-text">
        <AppIcon name="trash" :size="16" />
        <span class="flex-1">این یادداشت در سطل زباله است و قابل ویرایش نیست. | {{ left }}</span>
      </p>
      <div class="min-h-0 flex-1 overflow-y-auto">
        <CardImages v-if="images.length" :note-id="note.id" :images="images" class="w-full overflow-hidden" />
        <div class="px-5 pt-4 pb-2">
          <h2 v-if="note.title" class="note-text mb-2 text-xl leading-[1.6] font-bold break-words">{{ note.title }}</h2>
          <!-- v-html is safe here: safeNoteHtml keeps six tags and escapes all text. -->
          <div v-if="html" class="note-html text-[15px] leading-[1.85] break-words text-text" v-html="html" />
          <ul v-if="note.note_type === 'CHECKLIST'" class="flex flex-col">
            <li v-for="item in note.items" :key="item.id" class="flex min-h-9 items-start gap-2.5 text-[15px] text-text">
              <AppIcon :name="item.is_checked ? 'check-square' : 'square'" :size="18" class="mt-1.5 text-text-muted" />
              <span class="note-text min-w-0 break-words pt-1" :class="item.is_checked ? 'text-text-muted line-through' : ''">
                {{ item.text }}
              </span>
            </li>
          </ul>
          <ul v-if="labels.length" class="mt-3.5 flex flex-wrap gap-1.5" aria-label="برچسب‌ها">
            <li
              v-for="label in labels"
              :key="label.id"
              class="max-w-full truncate rounded-full bg-black/[.07] px-2.5 py-[5px] text-xs leading-none text-text-secondary"
            >
              {{ label.name }}
            </li>
          </ul>
        </div>
      </div>
      <div class="flex flex-wrap items-center gap-2 px-4 pt-2.5 pb-3.5">
        <BaseButton variant="secondary" :disabled="busy" @click="emit('restore')">
          <AppIcon name="restore" :size="18" />
          بازیابی
        </BaseButton>
        <BaseButton variant="danger" :disabled="busy" @click="emit('delete')">
          <AppIcon name="trash" :size="18" />
          حذف برای همیشه
        </BaseButton>
        <span class="flex-1" />
        <span class="text-xs text-text-muted">ویرایش: {{ formatDateTime(note.updated_at) }}</span>
        <BaseButton variant="ghost" :disabled="busy" @click="emit('close')">بستن</BaseButton>
      </div>
    </div>
  </div>
</template>

<style scoped>
.note-html :deep(p) {
  min-height: 1lh;
}
.note-html :deep(h1) {
  font-size: 1.25rem;
  font-weight: 700;
}
.note-html :deep(h2) {
  font-size: 1.1rem;
  font-weight: 700;
}
</style>
