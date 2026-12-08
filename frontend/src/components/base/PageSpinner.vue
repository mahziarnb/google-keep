<script setup lang="ts">
// Loading indicator for a whole page or panel.
withDefaults(defineProps<{ label?: string }>(), { label: 'در حال بارگذاری…' })
</script>

<template>
  <div role="status" class="flex flex-col items-center justify-center gap-3 py-16 text-text-muted">
    <span
      class="size-8 animate-spin rounded-full border-[3px] border-primary-soft border-t-primary"
      aria-hidden="true"
    />
    <span class="text-sm">{{ label }}</span>
  </div>
</template>
