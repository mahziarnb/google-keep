<script setup lang="ts">
// "برگ" logo: green rounded square with a note icon, and the name.
import AppIcon from '../base/AppIcon.vue'

withDefaults(defineProps<{ showName?: boolean }>(), { showName: true })
</script>

<template>
  <span class="inline-flex items-center gap-2.5">
    <span class="flex size-8 items-center justify-center rounded-[9px] bg-primary text-white">
      <AppIcon name="note" :size="18" />
    </span>
    <span v-if="showName" class="text-xl font-bold text-text">برگ</span>
  </span>
</template>
