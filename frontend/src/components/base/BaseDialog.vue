<script setup lang="ts">
// Dialog (Dialogs mockup): white 16px-radius panel, 24px padding, icon and
// 18px/700 title, content, then the actions at the end. The parent shows it
// with v-if. While open:
// * focus moves into the panel and Tab stays inside it; when it closes,
//   focus returns to the control that opened it;
// * Escape or a click on the dim backdrop closes it, unless `busy`;
// * the page behind does not scroll.
import { onBeforeUnmount, onMounted, ref, useId } from 'vue'

import AppIcon, { type IconName } from './AppIcon.vue'

const props = withDefaults(
  defineProps<{
    title: string
    icon?: IconName
    tone?: 'default' | 'danger'
    /** A request is running: the dialog cannot be closed. */
    busy?: boolean
    width?: number
  }>(),
  { icon: undefined, tone: 'default', busy: false, width: 400 },
)
const emit = defineEmits<{ close: [] }>()

const titleId = useId()
const panel = ref<HTMLElement | null>(null)
let opener: HTMLElement | null = null

const FOCUSABLE =
  'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'

function focusables(): HTMLElement[] {
  return panel.value ? [...panel.value.querySelectorAll<HTMLElement>(FOCUSABLE)] : []
}

function requestClose(): void {
  if (!props.busy) emit('close')
}

function onKeydown(event: KeyboardEvent): void {
  if (event.key === 'Escape') {
    event.stopPropagation()
    requestClose()
    return
  }
  if (event.key !== 'Tab') return
  const items = focusables()
  if (items.length === 0) {
    event.preventDefault()
    return
  }
  const first = items[0]!
  const last = items[items.length - 1]!
  if (event.shiftKey && document.activeElement === first) {
    event.preventDefault()
    last.focus()
  } else if (!event.shiftKey && document.activeElement === last) {
    event.preventDefault()
    first.focus()
  }
}

onMounted(() => {
  opener = document.activeElement instanceof HTMLElement ? document.activeElement : null
  document.documentElement.classList.add('overflow-hidden')
  // The first field, or else the first button, gets the focus.
  const first = panel.value?.querySelector<HTMLElement>('input:not([disabled])') ?? focusables()[0]
  ;(first ?? panel.value)?.focus()
})

onBeforeUnmount(() => {
  document.documentElement.classList.remove('overflow-hidden')
  opener?.focus()
})
</script>

<template>
  <div class="fixed inset-0 z-50 flex items-center justify-center bg-[rgba(28,32,36,0.45)] p-4" @click.self="requestClose">
    <div
      ref="panel"
      role="dialog"
      aria-modal="true"
      :aria-labelledby="titleId"
      tabindex="-1"
      class="max-h-[calc(100vh-2rem)] w-full overflow-y-auto rounded-dialog border border-border bg-surface p-6 shadow-dialog focus:outline-none"
      :style="{ maxWidth: `${width}px` }"
      @keydown="onKeydown"
    >
      <div class="mb-3 flex items-center gap-2.5">
        <AppIcon v-if="icon" :name="icon" :size="24" :class="tone === 'danger' ? 'text-error' : 'text-text-secondary'" />
        <h2 :id="titleId" class="text-lg font-bold">{{ title }}</h2>
      </div>
      <slot />
      <div v-if="$slots.actions" class="mt-5 flex flex-wrap justify-end gap-2">
        <slot name="actions" />
      </div>
    </div>
  </div>
</template>
