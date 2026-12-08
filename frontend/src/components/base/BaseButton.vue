<script setup lang="ts">
// Button (design review "Buttons and inputs"): height 44px, radius 10px,
// 14px/700 text. Four variants: primary, secondary, ghost (text), danger.
// `loading` shows a spinner, keeps the width and blocks clicks.
import { computed } from 'vue'

export type ButtonVariant = 'primary' | 'secondary' | 'ghost' | 'danger'

const props = withDefaults(
  defineProps<{
    variant?: ButtonVariant
    type?: 'button' | 'submit' | 'reset'
    disabled?: boolean
    loading?: boolean
    block?: boolean
  }>(),
  { variant: 'primary', type: 'button', disabled: false, loading: false, block: false },
)

const VARIANTS: Record<ButtonVariant, string> = {
  primary: 'bg-primary text-white hover:bg-primary-dark',
  secondary: 'border border-border bg-surface text-text hover:bg-hover',
  ghost: 'bg-transparent text-primary hover:bg-primary-soft',
  danger: 'bg-error text-white hover:bg-[#93201a]',
}

const inactive = computed(() => props.disabled || props.loading)
</script>

<template>
  <button
    :type="type"
    :disabled="inactive"
    :aria-busy="loading || undefined"
    class="relative inline-flex h-11 min-w-11 items-center justify-center gap-2 rounded-control px-5 text-sm font-bold transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary disabled:cursor-not-allowed disabled:opacity-50"
    :class="[VARIANTS[variant], block ? 'w-full' : '', loading ? 'disabled:opacity-80' : '']"
  >
    <span :class="loading ? 'invisible' : ''" class="inline-flex items-center gap-2">
      <slot />
    </span>
    <span v-if="loading" class="absolute inset-0 flex items-center justify-center">
      <span
        class="size-5 animate-spin rounded-full border-2 border-current border-t-transparent"
        aria-hidden="true"
      />
      <span class="sr-only">در حال انجام…</span>
    </span>
  </button>
</template>
