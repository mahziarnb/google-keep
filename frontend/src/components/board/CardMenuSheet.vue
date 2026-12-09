<script setup lang="ts">
// Mobile card menu (MCardMenu mockup): a bottom sheet with the note's title
// and its actions. In this phase only pin and unpin (FR-030); colour,
// labels, archive, copy and trash join in P6 and P7. Escape or the backdrop
// closes it; focus moves into the sheet and back to the ⋮ button after.
import { nextTick, onBeforeUnmount, onMounted, ref } from 'vue'

import AppIcon from '../base/AppIcon.vue'
import type { Note } from '../../lib/notes'

const props = defineProps<{ note: Note }>()
const emit = defineEmits<{ close: []; togglePin: [] }>()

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
        <button
          type="button"
          class="flex h-13 w-full items-center gap-4 px-6 text-[15px] text-text hover:bg-hover focus-visible:bg-hover focus-visible:outline-none"
          @click="pin"
        >
          <AppIcon name="pin" :size="22" :class="props.note.is_pinned ? 'fill-current' : ''" />
          {{ props.note.is_pinned ? 'برداشتن پین' : 'پین کردن' }}
        </button>
      </div>
    </div>
  </Teleport>
</template>
