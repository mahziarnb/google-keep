<script setup lang="ts">
// Page or section error (Dialogs mockup, "save error"): soft red box, warning
// icon, message and an optional "try again" button.
import AppIcon from './AppIcon.vue'

withDefaults(defineProps<{ message: string; retryable?: boolean; retrying?: boolean }>(), {
  retryable: true,
  retrying: false,
})
defineEmits<{ retry: [] }>()
</script>

<template>
  <div
    role="alert"
    class="flex items-start gap-3 rounded-control bg-error-bg px-4 py-3 text-sm text-error"
  >
    <AppIcon name="alert" :size="20" class="mt-0.5" />
    <p class="flex-1">{{ message }}</p>
    <button
      v-if="retryable"
      type="button"
      :disabled="retrying"
      class="-my-1.5 inline-flex min-h-11 shrink-0 items-center gap-1.5 rounded-control px-2 font-bold hover:bg-error/10 focus-visible:outline-2 focus-visible:outline-error disabled:opacity-60"
      @click="$emit('retry')"
    >
      <AppIcon name="refresh" :size="16" :class="retrying ? 'animate-spin' : ''" />
      تلاش دوباره
    </button>
  </div>
</template>
