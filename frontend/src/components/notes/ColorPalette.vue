<script setup lang="ts">
// The 12-colour palette (FR-026; EditorText and MCardMenu mockups): six
// round swatches per row, the chosen one with a primary ring and a check.
import AppIcon from '../base/AppIcon.vue'
import { NOTE_COLOR_BG_CLASS, NOTE_COLOR_NAMES, NOTE_COLORS, type NoteColor } from '../../lib/notePalette'

withDefaults(defineProps<{ value: NoteColor; disabled?: boolean; size?: number }>(), { disabled: false, size: 32 })
const emit = defineEmits<{ pick: [color: NoteColor] }>()
</script>

<template>
  <div role="group" aria-label="رنگ پس‌زمینه" class="grid grid-cols-6 justify-items-center gap-2">
    <button
      v-for="color in NOTE_COLORS"
      :key="color"
      type="button"
      :aria-label="NOTE_COLOR_NAMES[color]"
      :title="NOTE_COLOR_NAMES[color]"
      :aria-pressed="value === color"
      :disabled="disabled"
      class="inline-flex items-center justify-center rounded-full text-primary-dark focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary disabled:cursor-default disabled:opacity-50"
      :class="[NOTE_COLOR_BG_CLASS[color], value === color ? 'border-2 border-primary' : 'border border-black/[.18]']"
      :style="{ width: `${size}px`, height: `${size}px` }"
      @click="emit('pick', color)"
    >
      <AppIcon v-if="value === color" name="check" :size="16" />
    </button>
  </div>
</template>
