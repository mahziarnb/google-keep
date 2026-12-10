<script setup lang="ts">
// Images on a note card (FR-025; owner's request, A-38). One image fills
// the top edge to edge, as in the Board mockup. More images form tidy rows
// of equal height, every row full width:
//   2 → 2   3 → 3   4 → 2 + 2   5 → 2 + 3
// Each image is cropped to fill its cell (object-cover), with a thin gap.
import { computed } from 'vue'

import { imageUrl, type NoteImage } from '../../lib/notes'

const props = defineProps<{ noteId: string; images: NoteImage[] }>()

/** Images per row for each count (at most 5 images, BR-018). */
const ROWS: Record<number, number[]> = { 1: [1], 2: [2], 3: [3], 4: [2, 2], 5: [2, 3] }

const rows = computed<NoteImage[][]>(() => {
  const shown = props.images.slice(0, 5)
  const sizes = ROWS[shown.length] ?? []
  let at = 0
  return sizes.map((size) => shown.slice(at, (at += size)))
})
/** One image is taller (the mockup's 128px); rows of a grid are lower. */
const rowHeight = computed(() => (props.images.length === 1 ? 'h-32' : rows.value.length > 1 ? 'h-20 md:h-24' : 'h-24 md:h-28'))
</script>

<template>
  <div class="flex flex-col gap-0.5" data-testid="card-images">
    <div v-for="(row, r) in rows" :key="r" class="flex gap-0.5" :class="rowHeight">
      <img
        v-for="image in row"
        :key="image.id"
        :src="imageUrl(noteId, image.id)"
        alt="تصویر یادداشت"
        loading="lazy"
        class="block h-full min-w-0 flex-1 object-cover"
      />
    </div>
  </div>
</template>
