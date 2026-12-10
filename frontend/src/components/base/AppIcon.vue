<script setup lang="ts">
// Small set of outline icons drawn for Barg (24x24, 1.75px stroke, like the
// mockups). No icon library (ADR-011). Decorative by default: the control that
// holds the icon carries the accessible name.
import { computed } from 'vue'

export type IconName =
  | 'alert'
  | 'camera'
  | 'archive'
  | 'arrow-back'
  | 'check'
  | 'check-square'
  | 'chevron-down'
  | 'chevron-left'
  | 'chevron-right'
  | 'cloud-check'
  | 'close'
  | 'copy'
  | 'crop'
  | 'download'
  | 'drag'
  | 'eye'
  | 'eye-off'
  | 'filter'
  | 'grid'
  | 'history'
  | 'image'
  | 'list'
  | 'logout'
  | 'menu'
  | 'more'
  | 'palette'
  | 'pencil'
  | 'pin'
  | 'plus'
  | 'redo'
  | 'user'
  | 'note'
  | 'refresh'
  | 'restore'
  | 'search'
  | 'square'
  | 'tag'
  | 'text'
  | 'trash'
  | 'unarchive'
  | 'undo'

const props = withDefaults(defineProps<{ name: IconName; size?: number }>(), { size: 20 })

const PATHS: Record<IconName, string[]> = {
  alert: ['M12 3.5 2.8 19.5h18.4L12 3.5Z', 'M12 10v4.5', 'M12 17.2v.1'],
  camera: ['M4 8h3l2-2.5h6L17 8h3v11H4z', 'M12 10.5a3.25 3.25 0 1 0 0 6.5 3.25 3.25 0 0 0 0-6.5Z'],
  archive: ['M3.5 4.5h17v4h-17z', 'M5 8.5v11h14v-11', 'M10 12.5h4'],
  'arrow-back': ['M5 12h14', 'M13 6l6 6-6 6'],
  check: ['m5 12.5 4.5 4.5L19 7.5'],
  'check-square': ['M4 4h16v16H4z', 'm8.5 12 2.5 2.5 4.5-5'],
  'chevron-down': ['m6 9 6 6 6-6'],
  'chevron-left': ['m15 6-6 6 6 6'],
  'chevron-right': ['m9 6 6 6-6 6'],
  close: ['M6 6l12 12', 'M18 6 6 18'],
  'cloud-check': ['M7 18h10a4 4 0 0 0 .5-8A6 6 0 0 0 6 9.5 4.3 4.3 0 0 0 7 18z', 'M9.5 13.5l2 2 3.5-4'],
  crop: ['M6 2.5V18h15.5', 'M2.5 6H18v15.5'],
  eye: [
    'M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12Z',
    'M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6Z',
  ],
  'eye-off': [
    'M4 4l16 16',
    'M9.9 5.8A9.6 9.6 0 0 1 12 5.5c6 0 9.5 6.5 9.5 6.5a16 16 0 0 1-2.6 3.4',
    'M6.4 7.4A16 16 0 0 0 2.5 12S6 18.5 12 18.5a9 9 0 0 0 4.3-1.1',
    'M9.9 9.9a3 3 0 0 0 4.2 4.2',
  ],
  filter: ['M4 5h16l-6 8v6l-4-2v-4z'],
  grid: ['M4.5 4.5h6v6h-6z', 'M13.5 4.5h6v6h-6z', 'M4.5 13.5h6v6h-6z', 'M13.5 13.5h6v6h-6z'],
  list: ['M4.5 5h15v5h-15z', 'M4.5 14h15v5h-15z'],
  logout: ['M15 4h4v16h-4', 'M10 8l-4 4 4 4', 'M6 12h10'],
  menu: ['M4 7h16', 'M4 12h16', 'M4 17h16'],
  // Copy (MCardMenu mockup): two overlapping sheets.
  copy: ['M10 8h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2h-8a2 2 0 0 1-2-2v-8a2 2 0 0 1 2-2z', 'M16 8V5a1 1 0 0 0-1-1H5a1 1 0 0 0-1 1v10a1 1 0 0 0 1 1h3'],
  // Background colour (EditorText mockup).
  palette: [
    'M12 3a9 9 0 1 0 0 18c1.2 0 1.8-.8 1.8-1.7 0-1.3-1-1.6-1-2.6 0-.9.7-1.7 1.8-1.7H17a4 4 0 0 0 4-4c0-4.4-4-8-9-8z',
    'M6.4 11a1.1 1.1 0 1 0 2.2 0a1.1 1.1 0 1 0-2.2 0',
    'M8.9 7a1.1 1.1 0 1 0 2.2 0a1.1 1.1 0 1 0-2.2 0',
    'M13.9 7.5a1.1 1.1 0 1 0 2.2 0a1.1 1.1 0 1 0-2.2 0',
  ],
  pencil: ['M15.5 4.5l4 4L9 19H5v-4z', 'M13 7l4 4'],
  pin: ['M9 4h6l-1 6 3 3H7l3-3z', 'M12 13v7'],
  plus: ['M12 5v14', 'M5 12h14'],
  // Undo and redo as drawn for right-to-left (EditorText mockup).
  redo: ['M9 14L4 9l5-5', 'M4 9h10a6 6 0 0 1 0 12h-3'],
  user: ['M12 4a4 4 0 1 0 0 8 4 4 0 0 0 0-8Z', 'M4.5 20a7.5 7.5 0 0 1 15 0'],
  more: ['M12 5.5v.1', 'M12 12v.1', 'M12 18.5v.1'],
  history: ['M3.5 12a8.5 8.5 0 1 0 2.8-6.3', 'M3.5 4v5h5', 'M12 8v4l3 2'],
  image: ['M4 5h16v14H4z', 'M9 10.5a1.5 1.5 0 1 0 0-.1', 'm4 17 5-5 4 4 2.5-2.5L20 17'],
  download: ['M12 4v11', 'M7.5 10.5 12 15l4.5-4.5', 'M5 19.5h14'],
  // Six dots: the handle for dragging a checklist item (EditorChecklist mockup).
  drag: ['M9 6v.1', 'M15 6v.1', 'M9 12v.1', 'M15 12v.1', 'M9 18v.1', 'M15 18v.1'],
  note: ['M6 3.5h8l4 4v13H6z', 'M14 3.5v4h4', 'M9 12h6', 'M9 15.5h6'],
  refresh: ['M19.5 12a7.5 7.5 0 1 1-2.2-5.3', 'M19.5 4.5v4h-4'],
  restore: ['M4.5 12a7.5 7.5 0 1 0 2.2-5.3', 'M4.5 4.5v4h4'],
  unarchive: ['M3.5 4.5h17v4h-17z', 'M5 8.5v11h14v-11', 'M12 17v-5.5', 'm9.5 14 2.5-2.5 2.5 2.5'],
  search: ['M11 4.5a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13Z', 'm16 16 4 4'],
  square: ['M7 4h10a3 3 0 0 1 3 3v10a3 3 0 0 1-3 3H7a3 3 0 0 1-3-3V7a3 3 0 0 1 3-3Z'],
  tag: ['M3.5 3.5h8l9 9-8 8-9-9z', 'M8 8v.1'],
  // "T": convert to a text note.
  text: ['M5 5.5h14', 'M12 5.5V19'],
  undo: ['M15 14l5-5-5-5', 'M20 9H10a6 6 0 0 0 0 12h3'],
  trash: ['M4.5 6.5h15', 'M9 6.5V4h6v2.5', 'M6.5 6.5l1 13.5h9l1-13.5', 'M10 10.5v6', 'M14 10.5v6'],
}

const paths = computed(() => PATHS[props.name])
</script>

<template>
  <svg
    :width="size"
    :height="size"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    stroke-width="1.75"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
    focusable="false"
    class="shrink-0"
  >
    <path v-for="(d, i) in paths" :key="i" :d="d" />
  </svg>
</template>
