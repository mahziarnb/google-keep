<script setup lang="ts">
// Toast (Dialogs mockup): dark bar with message, optional action and close.
// Only the archive toast gets an action ("برگرداندن"); trash and restore
// toasts have none (ADR-012, FR-030). Closes itself after `duration` ms
// (0 = stays). Error toasts show a warning icon.
import { onBeforeUnmount, onMounted } from 'vue'

import AppIcon from './AppIcon.vue'

const props = withDefaults(
  defineProps<{
    message: string
    actionLabel?: string
    tone?: 'info' | 'error'
    duration?: number
  }>(),
  { actionLabel: undefined, tone: 'info', duration: 6000 },
)
const emit = defineEmits<{ action: []; close: [] }>()

let timer: ReturnType<typeof setTimeout> | undefined
onMounted(() => {
  if (props.duration > 0) timer = setTimeout(() => emit('close'), props.duration)
})
onBeforeUnmount(() => clearTimeout(timer))
</script>

<template>
  <div
    :role="tone === 'error' ? 'alert' : 'status'"
    class="flex min-h-12 w-fit max-w-full items-center sm:max-w-md gap-3 rounded-control bg-toast py-1.5 ps-4 pe-1.5 text-sm text-white shadow-dialog"
  >
    <AppIcon v-if="tone === 'error'" name="alert" :size="18" class="text-[#ffb4ab]" />
    <p class="flex-1">{{ message }}</p>
    <button
      v-if="actionLabel"
      type="button"
      class="inline-flex min-h-11 items-center rounded-control px-3 font-bold text-toast-action hover:bg-white/10 focus-visible:outline-2 focus-visible:outline-toast-action"
      @click="emit('action')"
    >
      {{ actionLabel }}
    </button>
    <button
      type="button"
      aria-label="بستن"
      class="inline-flex size-11 items-center justify-center rounded-full text-white/80 hover:bg-white/10 hover:text-white focus-visible:outline-2 focus-visible:outline-white"
      @click="emit('close')"
    >
      <AppIcon name="close" :size="18" />
    </button>
  </div>
</template>
