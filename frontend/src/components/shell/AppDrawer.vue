<script setup lang="ts">
// Slide-in menu for screens under 1024px (MDrawer mockup): opens from the
// right edge over a dimmed page. Esc, a tap outside or choosing an item
// closes it; focus stays inside while open and returns to the menu button.
import { nextTick, onBeforeUnmount, ref, watch } from 'vue'

import AppSidebar from './AppSidebar.vue'
import BrandLogo from './BrandLogo.vue'

const props = defineProps<{ open: boolean }>()
const emit = defineEmits<{ close: [] }>()

const panel = ref<HTMLElement | null>(null)
let returnFocus: HTMLElement | null = null

function focusables(): HTMLElement[] {
  return Array.from(
    panel.value?.querySelectorAll<HTMLElement>('a[href], button:not([disabled])') ?? [],
  )
}

function onKeydown(event: KeyboardEvent): void {
  if (!props.open) return
  if (event.key === 'Escape') {
    event.preventDefault()
    emit('close')
    return
  }
  if (event.key !== 'Tab') return
  const items = focusables()
  if (items.length === 0) return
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

watch(
  () => props.open,
  async (open) => {
    if (open) {
      returnFocus = document.activeElement as HTMLElement | null
      document.addEventListener('keydown', onKeydown)
      await nextTick()
      focusables()[0]?.focus()
    } else {
      document.removeEventListener('keydown', onKeydown)
      returnFocus?.focus()
      returnFocus = null
    }
  },
  { immediate: true },
)

onBeforeUnmount(() => document.removeEventListener('keydown', onKeydown))
</script>

<template>
  <div v-if="open" class="fixed inset-0 z-40 lg:hidden">
    <div class="absolute inset-0 bg-black/40" data-testid="drawer-overlay" @click="emit('close')" />
    <div
      ref="panel"
      role="dialog"
      aria-modal="true"
      aria-label="منو"
      class="absolute inset-y-0 right-0 flex w-[300px] max-w-[85vw] flex-col overflow-y-auto bg-surface shadow-dialog"
    >
      <div class="flex h-16 shrink-0 items-center px-5">
        <BrandLogo />
      </div>
      <AppSidebar variant="full" class="!w-full pe-3" @navigate="emit('close')" />
    </div>
  </div>
</template>
