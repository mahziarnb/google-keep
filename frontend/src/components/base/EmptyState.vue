<script setup lang="ts">
// Empty view (pattern of the empty Archive mockup): icon in a soft circle,
// title and a short description.
import AppIcon, { type IconName } from './AppIcon.vue'

defineProps<{ icon: IconName; title: string; description?: string }>()
</script>

<template>
  <section class="flex flex-col items-center px-6 py-16 text-center">
    <div class="flex size-28 items-center justify-center rounded-full bg-hover text-text-muted">
      <AppIcon :name="icon" :size="48" />
    </div>
    <h2 class="mt-4 text-lg font-bold text-text-secondary">{{ title }}</h2>
    <p v-if="description" class="mt-2 max-w-md text-sm text-text-muted">{{ description }}</p>
    <div v-if="$slots.default" class="mt-6"><slot /></div>
  </section>
</template>
