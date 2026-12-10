<script setup lang="ts">
// Email / mobile switch of the registration form (Auth mockup, card 2):
// exactly one contact is sent (FR-001). Arrow keys move between the two.
import type { ContactType } from '../../lib/validation'

const model = defineModel<ContactType>({ required: true })
defineProps<{ disabled?: boolean }>()

const TABS: { value: ContactType; label: string }[] = [
  { value: 'PHONE', label: 'شماره موبایل' },
  { value: 'EMAIL', label: 'ایمیل' },
]

function onKey(event: KeyboardEvent): void {
  if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') {
    event.preventDefault()
    model.value = model.value === 'PHONE' ? 'EMAIL' : 'PHONE'
    const target = (event.currentTarget as HTMLElement).parentElement?.querySelector<HTMLElement>(
      `[data-value="${model.value}"]`,
    )
    target?.focus()
  }
}
</script>

<template>
  <div role="radiogroup" aria-label="نوع شناسه" class="flex rounded-control bg-hover p-1">
    <button
      v-for="tab in TABS"
      :key="tab.value"
      type="button"
      role="radio"
      :data-value="tab.value"
      :aria-checked="model === tab.value"
      :tabindex="model === tab.value ? 0 : -1"
      :disabled="disabled"
      class="h-11 flex-1 rounded-[8px] md:h-10 text-sm transition-colors focus-visible:outline-2 focus-visible:outline-primary disabled:opacity-60"
      :class="model === tab.value ? 'bg-surface font-bold text-text shadow-sm' : 'text-text-secondary hover:text-text'"
      @click="model = tab.value"
      @keydown="onKey"
    >
      {{ tab.label }}
    </button>
  </div>
</template>
