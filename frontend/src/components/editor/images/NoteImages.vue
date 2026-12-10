<script setup lang="ts">
// The note's images at the top of the editor (EditorText mockup, FR-025):
// edge to edge, side by side with equal widths, each with a delete button
// in its corner. A click opens the image full screen. While files are
// being sent, one placeholder per file shows that something is coming.
import AppIcon from '../../base/AppIcon.vue'
import { imageUrl, type NoteImage } from '../../../lib/notes'
import { toPersianDigits } from '../../../lib/digits'

defineProps<{
  noteId: string | null
  images: NoteImage[]
  /** Files still being sent. */
  uploading: number
  /** No delete while another change is under way. */
  busy?: boolean
}>()

const emit = defineEmits<{
  open: [index: number]
  remove: [imageId: string]
}>()
</script>

<template>
  <div v-if="(noteId && images.length > 0) || uploading > 0" class="flex gap-1 overflow-hidden" aria-label="تصاویر یادداشت">
    <div v-for="(image, n) in noteId ? images : []" :key="image.id" class="relative h-[150px] min-w-0 flex-1 bg-black/5">
      <button
        type="button"
        :aria-label="`نمایش تمام‌صفحه تصویر ${toPersianDigits(n + 1)}`"
        class="block size-full focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-primary"
        @click="emit('open', n)"
      >
        <img :src="imageUrl(noteId!, image.id)" :alt="`تصویر ${toPersianDigits(n + 1)}`" class="size-full object-cover" />
      </button>
      <button
        type="button"
        aria-label="حذف تصویر"
        title="حذف تصویر"
        :disabled="busy"
        class="absolute top-2 left-2 inline-flex size-11 items-center justify-center rounded-lg md:size-8 bg-[rgba(28,32,36,.6)] text-white hover:bg-[rgba(28,32,36,.75)] focus-visible:outline-2 focus-visible:outline-white disabled:opacity-50"
        @click="emit('remove', image.id)"
      >
        <AppIcon name="trash" :size="18" />
      </button>
    </div>
    <div
      v-for="n in uploading"
      :key="`up${n}`"
      role="status"
      class="flex h-[150px] min-w-0 flex-1 items-center justify-center gap-2 bg-black/5 text-xs text-text-secondary"
    >
      <span class="size-5 animate-spin rounded-full border-2 border-primary-soft border-t-primary" aria-hidden="true" />
      <span class="sr-only md:not-sr-only">در حال ارسال تصویر…</span>
    </div>
  </div>
</template>
