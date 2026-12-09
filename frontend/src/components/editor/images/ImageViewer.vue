<script setup lang="ts">
// One image full screen (Dialogs mockup "نمایش تمام‌صفحه تصویر", FR-025):
// a dark layer with close, "2 of 3" and delete at the top, and previous
// and next buttons at the sides (only between this note's images).
// Keys: Escape closes; the arrow keys move as they point on screen (in
// right-to-left order, the previous image is on the right).
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'

import AppIcon from '../../base/AppIcon.vue'
import { imageUrl, type NoteImage } from '../../../lib/notes'
import { toPersianDigits } from '../../../lib/digits'

const props = defineProps<{
  noteId: string
  images: NoteImage[]
  index: number
  busy?: boolean
}>()

const emit = defineEmits<{
  'update:index': [index: number]
  close: []
  remove: [imageId: string]
}>()

const root = ref<HTMLElement | null>(null)
const image = computed(() => props.images[props.index] ?? null)
const count = computed(() => props.images.length)

// The last image was deleted: nothing left to show.
watch(count, (n) => {
  if (n === 0) emit('close')
  else if (props.index >= n) emit('update:index', n - 1)
})

function go(step: number): void {
  const next = props.index + step
  if (next >= 0 && next < count.value) emit('update:index', next)
}

function onKeydown(event: KeyboardEvent): void {
  if (event.key === 'Escape') {
    event.preventDefault()
    event.stopPropagation()
    emit('close')
  } else if (event.key === 'ArrowRight') {
    event.preventDefault()
    go(-1)
  } else if (event.key === 'ArrowLeft') {
    event.preventDefault()
    go(1)
  }
}

let previousFocus: HTMLElement | null = null
onMounted(() => {
  previousFocus = document.activeElement as HTMLElement | null
  void nextTick(() => root.value?.focus())
})
onBeforeUnmount(() => previousFocus?.focus())
</script>

<template>
  <div
    ref="root"
    role="dialog"
    aria-modal="true"
    aria-label="نمایش تمام‌صفحه تصویر"
    tabindex="-1"
    class="fixed inset-0 z-[60] flex flex-col bg-[#121417] text-[#E8EAED] outline-none"
    @keydown="onKeydown"
  >
    <div class="flex items-center gap-1 px-2.5 py-2">
      <button type="button" aria-label="بستن" class="viewer-btn" @click="emit('close')">
        <AppIcon name="close" :size="22" />
      </button>
      <span class="flex-1 text-sm">{{ toPersianDigits(index + 1) }} از {{ toPersianDigits(count) }}</span>
      <button
        v-if="image"
        type="button"
        aria-label="حذف تصویر"
        title="حذف تصویر"
        class="viewer-btn"
        :disabled="busy"
        @click="emit('remove', image.id)"
      >
        <AppIcon name="trash" :size="22" />
      </button>
    </div>
    <div class="relative flex min-h-0 flex-1 items-center justify-center px-2 pb-4 md:px-16">
      <img
        v-if="image"
        :key="image.id"
        :src="imageUrl(noteId, image.id)"
        :alt="`تصویر ${toPersianDigits(index + 1)} از ${toPersianDigits(count)}`"
        class="max-h-full max-w-full rounded-md object-contain"
      />
      <button
        v-if="index > 0"
        type="button"
        aria-label="تصویر قبلی"
        class="viewer-btn absolute top-1/2 right-2 -mt-[22px] bg-white/8"
        @click="go(-1)"
      >
        <AppIcon name="chevron-right" :size="24" />
      </button>
      <button
        v-if="index < count - 1"
        type="button"
        aria-label="تصویر بعدی"
        class="viewer-btn absolute top-1/2 left-2 -mt-[22px] bg-white/8"
        @click="go(1)"
      >
        <AppIcon name="chevron-left" :size="24" />
      </button>
    </div>
  </div>
</template>

<style scoped>
.viewer-btn {
  display: inline-flex;
  width: 44px;
  height: 44px;
  align-items: center;
  justify-content: center;
  border-radius: 9999px;
}
.viewer-btn:hover {
  background: rgb(255 255 255 / 0.12);
}
.viewer-btn:focus-visible {
  outline: 2px solid #e8eaed;
}
.viewer-btn:disabled {
  opacity: 0.5;
}
</style>
