<script setup lang="ts">
// Checklist items in the editor (EditorChecklist and MEditor mockups;
// FR-023, BR-017, NFR-008).
//
// Two sections: the unticked items with "new item" under them, then a
// line and "N done" (folds open and shut) with the ticked items. Ticking
// moves an item to the done section; unticking puts it back at its old
// place (lib/checklist.ts). Each item: drag handle, checkbox, text, delete.
//
// Keys: Enter adds an item right after the current one; Backspace in an
// empty item deletes it and goes to the one before.
//
// Dragging uses the handle, in both sections, on desktop and touch
// screens; an item moves only inside its own section.
//
// The component holds no state of its own: every change goes out as the
// new whole list (`change`), with the key of the item typed in, so that
// typing in one item is one undo step (FR-019).
import Sortable from 'sortablejs'
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'

import AppIcon from '../base/AppIcon.vue'
import { toPersianDigits } from '../../lib/digits'
import { ITEM_MAX, ITEMS_MAX, isValid, moveInSection, newItem, type LocalItem } from '../../lib/checklist'

const props = defineProps<{ items: LocalItem[] }>()
const emit = defineEmits<{
  change: [items: LocalItem[], typingKey: string | null]
}>()

const open = computed(() => props.items.filter((i) => !i.checked))
const done = computed(() => props.items.filter((i) => i.checked))
const validCount = computed(() => props.items.filter(isValid).length)
const full = computed(() => validCount.value >= ITEMS_MAX)
const doneOpen = ref(true)
const newText = ref('')

const openList = ref<HTMLElement | null>(null)
const doneList = ref<HTMLElement | null>(null)
const fields = new Map<string, HTMLInputElement>()
const newField = ref<HTMLInputElement | null>(null)

function setField(key: string, el: unknown): void {
  if (el instanceof HTMLInputElement) fields.set(key, el)
  else fields.delete(key)
}

async function focusItem(key: string, at: 'start' | 'end' = 'end'): Promise<void> {
  await nextTick()
  const el = fields.get(key)
  if (!el) return
  el.focus()
  const pos = at === 'end' ? el.value.length : 0
  el.setSelectionRange(pos, pos)
}

function replace(key: string, patch: Partial<LocalItem>, typing = false): void {
  emit(
    'change',
    props.items.map((i) => (i.key === key ? { ...i, ...patch } : i)),
    typing ? key : null,
  )
}

function onText(item: LocalItem, event: Event): void {
  replace(item.key, { text: (event.target as HTMLInputElement).value }, true)
}

function toggle(item: LocalItem): void {
  replace(item.key, { checked: !item.checked })
}

function remove(item: LocalItem, focusPrevious = false): void {
  const section = item.checked ? done.value : open.value
  const at = section.indexOf(item)
  emit(
    'change',
    props.items.filter((i) => i.key !== item.key),
    null,
  )
  if (!focusPrevious) return
  const previous = section[at - 1]
  if (previous) void focusItem(previous.key)
  else void nextTick(() => newField.value?.focus())
}

/** Enter: a new unticked item right after this one. */
function onEnter(item: LocalItem, event: KeyboardEvent): void {
  if (event.isComposing) return
  event.preventDefault()
  if (full.value) return
  const added = newItem()
  const at = props.items.indexOf(item) + 1
  emit('change', [...props.items.slice(0, at), added, ...props.items.slice(at)], null)
  void focusItem(added.key)
}

function onBackspace(item: LocalItem, event: KeyboardEvent): void {
  if (item.text !== '') return
  event.preventDefault()
  remove(item, true)
}

/** Typing in "new item" adds an item at the end of the unticked ones. */
function onNewText(): void {
  const text = newText.value
  if (text.trim() === '' || full.value) return
  newText.value = ''
  const added = newItem(text)
  const last = open.value[open.value.length - 1]
  const at = last ? props.items.indexOf(last) + 1 : 0
  emit('change', [...props.items.slice(0, at), added, ...props.items.slice(at)], added.key)
  void focusItem(added.key)
}

// --- Dragging --------------------------------------------------------------

const sortables: Sortable[] = []

function sortable(el: HTMLElement, checked: boolean): Sortable {
  return Sortable.create(el, {
    handle: '.drag-handle',
    draggable: '.item',
    animation: 150,
    ghostClass: 'item-ghost',
    // The same drag on mouse and touch (the handle starts it at once).
    forceFallback: true,
    onEnd: (event) => {
      const { oldIndex, newIndex, item, from } = event
      if (oldIndex === undefined || newIndex === undefined || oldIndex === newIndex) return
      // Put the DOM back as Vue left it; Vue redraws from the new list.
      from.removeChild(item)
      from.insertBefore(item, from.children[oldIndex] ?? null)
      emit('change', moveInSection(props.items, checked, oldIndex, newIndex), null)
    },
  })
}

onMounted(() => {
  if (openList.value) sortables.push(sortable(openList.value, false))
  if (doneList.value) sortables.push(sortable(doneList.value, true))
})

onBeforeUnmount(() => {
  for (const s of sortables) s.destroy()
})

/** The editor asks for this when it opens or after converting. */
function focusStart(): void {
  const first = open.value[0]
  if (first) void focusItem(first.key)
  else newField.value?.focus()
}

defineExpose({ focusStart })
</script>

<template>
  <div>
    <ul ref="openList" class="flex flex-col" aria-label="موارد چک‌لیست">
      <li
        v-for="item in open"
        :key="item.key"
        class="item group flex min-h-11 items-center md:min-h-10 gap-1.5 rounded-lg ps-1 pe-2 focus-within:bg-black/5"
      >
        <span class="drag-handle inline-flex cursor-grab touch-none text-text-muted" title="کشیدن برای جابه‌جایی">
          <AppIcon name="drag" :size="18" />
        </span>
        <button
          type="button"
          role="checkbox"
          :aria-checked="false"
          :aria-label="item.text || 'مورد خالی'"
          class="inline-flex rounded-md p-3 text-text-secondary focus-visible:outline-2 focus-visible:outline-primary md:p-1.5"
          @click="toggle(item)"
        >
          <AppIcon name="square" :size="20" />
        </button>
        <input
          :ref="(el) => setField(item.key, el)"
          :value="item.text"
          :maxlength="ITEM_MAX"
          type="text"
          aria-label="متن مورد"
          class="note-text min-w-0 flex-1 bg-transparent py-1.5 text-base text-text outline-none md:text-[15px]"
          @input="onText(item, $event)"
          @keydown.enter="onEnter(item, $event)"
          @keydown.backspace="onBackspace(item, $event)"
        />
        <button
          type="button"
          aria-label="حذف مورد"
          title="حذف مورد"
          class="inline-flex size-11 shrink-0 items-center md:size-8 justify-center rounded-full text-text-muted hover:bg-black/5 focus-visible:outline-2 focus-visible:outline-primary"
          @click="remove(item)"
        >
          <AppIcon name="close" :size="18" />
        </button>
      </li>
    </ul>

    <!-- New item. -->
    <label class="flex min-h-11 items-center gap-2.5 ps-[46px] pe-2 md:min-h-10 md:ps-[34px] text-text-muted">
      <AppIcon name="plus" :size="20" />
      <input
        ref="newField"
        v-model="newText"
        type="text"
        :maxlength="ITEM_MAX"
        :disabled="full"
        placeholder="مورد جدید"
        aria-label="مورد جدید"
        class="note-text min-w-0 flex-1 bg-transparent py-1.5 text-base text-text outline-none placeholder:text-text-muted disabled:cursor-not-allowed md:text-[15px]"
        @input="onNewText"
      />
    </label>
    <p v-if="full" role="status" class="ps-[46px] text-xs md:ps-[34px] text-text-muted">
      چک‌لیست حداکثر {{ toPersianDigits(ITEMS_MAX) }} مورد دارد.
    </p>

    <!-- Done. -->
    <div v-show="done.length > 0">
      <div class="mx-2 mt-1.5 h-px bg-black/12" />
      <button
        type="button"
        :aria-expanded="doneOpen"
        class="mx-2 mt-2.5 mb-1 inline-flex min-h-11 items-center gap-2 rounded-md text-[13px] md:min-h-0 md:py-1.5 text-text-secondary focus-visible:outline-2 focus-visible:outline-primary"
        @click="doneOpen = !doneOpen"
      >
        <AppIcon name="chevron-down" :size="18" :class="doneOpen ? '' : 'rotate-90'" class="transition-transform" />
        {{ toPersianDigits(done.length) }} مورد انجام‌شده
      </button>
    </div>
    <ul v-show="doneOpen && done.length > 0" ref="doneList" class="flex flex-col" aria-label="موارد انجام‌شده">
      <li
        v-for="item in done"
        :key="item.key"
        class="item group flex min-h-11 items-center md:min-h-10 gap-1.5 rounded-lg ps-1 pe-2 focus-within:bg-black/5"
      >
        <span class="drag-handle inline-flex cursor-grab touch-none text-text-muted" title="کشیدن برای جابه‌جایی">
          <AppIcon name="drag" :size="18" />
        </span>
        <button
          type="button"
          role="checkbox"
          :aria-checked="true"
          :aria-label="item.text || 'مورد خالی'"
          class="inline-flex rounded-md p-3 text-primary focus-visible:outline-2 focus-visible:outline-primary md:p-1.5"
          @click="toggle(item)"
        >
          <AppIcon name="check-square" :size="20" />
        </button>
        <input
          :ref="(el) => setField(item.key, el)"
          :value="item.text"
          :maxlength="ITEM_MAX"
          type="text"
          aria-label="متن مورد"
          class="note-text min-w-0 flex-1 bg-transparent py-1.5 text-base text-text-muted line-through outline-none md:text-[15px]"
          @input="onText(item, $event)"
          @keydown.enter="onEnter(item, $event)"
          @keydown.backspace="onBackspace(item, $event)"
        />
        <button
          type="button"
          aria-label="حذف مورد"
          title="حذف مورد"
          class="inline-flex size-11 shrink-0 items-center md:size-8 justify-center rounded-full text-text-muted hover:bg-black/5 focus-visible:outline-2 focus-visible:outline-primary"
          @click="remove(item)"
        >
          <AppIcon name="close" :size="18" />
        </button>
      </li>
    </ul>
  </div>
</template>

<style scoped>
.item-ghost {
  opacity: 0.4;
}
</style>
