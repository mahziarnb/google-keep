<script setup lang="ts">
// Phones: where the image comes from (Dialogs mockup "افزودن تصویر در
// موبایل", FR-025): the camera or the gallery. The camera input asks the
// phone for its camera app (`capture`); a desktop browser ignores it.
import { nextTick, onMounted, ref } from 'vue'

import AppIcon from '../../base/AppIcon.vue'

const emit = defineEmits<{
  pick: [files: File[]]
  close: []
}>()

const camera = ref<HTMLInputElement | null>(null)
const gallery = ref<HTMLInputElement | null>(null)
const first = ref<HTMLButtonElement | null>(null)

function onFiles(event: Event): void {
  const input = event.target as HTMLInputElement
  const files = [...(input.files ?? [])]
  input.value = ''
  if (files.length > 0) emit('pick', files)
}

onMounted(() => void nextTick(() => first.value?.focus()))
</script>

<template>
  <div class="fixed inset-0 z-[55] flex items-end bg-black/40" @click.self="emit('close')" @keydown.esc.stop="emit('close')">
    <div
      role="dialog"
      aria-modal="true"
      aria-label="افزودن تصویر"
      class="w-full rounded-t-2xl border border-border bg-surface pt-2 pb-4 shadow-[0_-8px_30px_rgba(28,32,36,.16)]"
    >
      <div class="mx-auto mt-1 mb-2.5 h-1 w-9 rounded-full bg-[#CFCCC5]" aria-hidden="true" />
      <button
        ref="first"
        type="button"
        class="flex h-[52px] w-full items-center gap-4 px-6 text-[15px] text-text hover:bg-hover focus-visible:bg-hover focus-visible:outline-none"
        @click="camera?.click()"
      >
        <AppIcon name="camera" :size="22" class="text-text-secondary" />
        گرفتن عکس با دوربین
      </button>
      <button
        type="button"
        class="flex h-[52px] w-full items-center gap-4 px-6 text-[15px] text-text hover:bg-hover focus-visible:bg-hover focus-visible:outline-none"
        @click="gallery?.click()"
      >
        <AppIcon name="image" :size="22" class="text-text-secondary" />
        انتخاب از گالری
      </button>
      <p class="mx-6 mt-1.5 text-xs text-text-muted">تا ۵ تصویر | هر تصویر حداکثر ۵ مگابایت | مجموع ۲۰ مگابایت</p>
      <input
        ref="camera"
        type="file"
        accept="image/jpeg,image/png,image/webp"
        capture="environment"
        class="hidden"
        data-testid="camera-input"
        @change="onFiles"
      />
      <input
        ref="gallery"
        type="file"
        accept="image/jpeg,image/png,image/webp"
        multiple
        class="hidden"
        data-testid="gallery-input"
        @change="onFiles"
      />
    </div>
  </div>
</template>
