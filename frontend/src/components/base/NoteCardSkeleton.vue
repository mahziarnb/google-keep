<script setup lang="ts">
// Placeholder card while notes load: same box as a note card (radius 12px,
// 1px border, padding 14x16) with pulsing bars for title, text and labels.
withDefaults(defineProps<{ lines?: number }>(), { lines: 3 })
</script>

<template>
  <div
    class="rounded-card border border-border bg-surface px-4 py-3.5 motion-safe:animate-pulse"
    aria-hidden="true"
  >
    <div class="h-4 w-2/3 rounded bg-hover" />
    <div class="mt-4 space-y-2.5">
      <div
        v-for="i in lines"
        :key="i"
        class="h-3 rounded bg-hover"
        :class="i === lines ? 'w-1/2' : 'w-full'"
      />
    </div>
    <div class="mt-4 flex gap-2">
      <div class="h-6 w-12 rounded-full bg-hover" />
      <div class="h-6 w-14 rounded-full bg-hover" />
    </div>
  </div>
</template>
