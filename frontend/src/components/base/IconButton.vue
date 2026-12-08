<script setup lang="ts">
// Round icon-only button. `label` is required: it becomes the accessible name
// and the tooltip. Touch target is 44px on mobile; `size="sm"` shrinks it to
// 36px only from the md breakpoint up (ADR-012).
import AppIcon, { type IconName } from './AppIcon.vue'

withDefaults(
  defineProps<{
    icon: IconName
    label: string
    size?: 'sm' | 'md'
    disabled?: boolean
    pressed?: boolean
  }>(),
  { size: 'md', disabled: false, pressed: undefined },
)
</script>

<template>
  <button
    type="button"
    :aria-label="label"
    :title="label"
    :aria-pressed="pressed"
    :disabled="disabled"
    class="inline-flex size-11 items-center justify-center rounded-full text-text-secondary transition-colors hover:bg-hover hover:text-text focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary disabled:cursor-not-allowed disabled:opacity-40 disabled:hover:bg-transparent"
    :class="[size === 'sm' ? 'md:size-9' : '', pressed ? 'bg-primary-soft text-primary' : '']"
  >
    <AppIcon :name="icon" :size="20" />
  </button>
</template>
