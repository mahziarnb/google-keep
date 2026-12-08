<script setup lang="ts">
// Error text under a field: 12px, error color. Announced by screen readers.
defineProps<{ id?: string; message?: string | null }>()
</script>

<template>
  <p v-if="message" :id="id" class="mt-1.5 text-xs text-error" role="alert">{{ message }}</p>
</template>
