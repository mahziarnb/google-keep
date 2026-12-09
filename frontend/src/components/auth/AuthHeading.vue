<script setup lang="ts">
// Top of every sign-in card (Auth mockup): logo, title and one line of help.
import BrandLogo from '../shell/BrandLogo.vue'

defineProps<{ title: string; subtitle?: string }>()
</script>

<template>
  <div class="flex flex-col gap-4">
    <BrandLogo />
    <div>
      <h1 class="text-xl font-bold">{{ title }}</h1>
      <p v-if="subtitle || $slots.default" class="mt-1 text-[13px] leading-7 text-text-secondary">
        <slot>{{ subtitle }}</slot>
      </p>
    </div>
  </div>
</template>
