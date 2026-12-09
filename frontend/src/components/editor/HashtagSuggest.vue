<script setup lang="ts">
// Label suggestions for "#" in the text editor (FR-028; EditorText mockup).
//
// When the text just before the cursor is "#" plus a word (no space), a
// list opens under it: the user's labels that contain the word, and
// "Create label «word»" when no label has exactly that name. Choosing one
// writes "#name " in place of what was typed and asks the editor to link
// that label. Typing "#word" and going on without choosing is plain text
// and links nothing. Arrow keys move, Enter or Tab chooses, Escape closes.
import type { Editor } from '@tiptap/vue-3'
import { computed, onBeforeUnmount, ref, watch } from 'vue'

import AppIcon from '../base/AppIcon.vue'
import { findLabel, matchLabels, MAX_LABEL_NAME, type Label } from '../../lib/labels'
import { useLabelsStore } from '../../stores/labels'

const props = defineProps<{ editor: Editor | undefined }>()
const emit = defineEmits<{ choose: [choice: { label: Label | null; name: string }] }>()

const store = useLabelsStore()
/** The "#word" before the cursor: its place in the document and the word. */
const tag = ref<{ from: number; to: number; query: string } | null>(null)
/** Escape closes the list until the word changes. */
const dismissed = ref<string | null>(null)
const active = ref(0)
const position = ref<{ top: number; right: number }>({ top: 0, right: 0 })

/** At most this many labels in the list. */
const MAX_SHOWN = 6

const shown = computed(() => (tag.value ? matchLabels(store.labels, tag.value.query).slice(0, MAX_SHOWN) : []))
const createName = computed(() => {
  const q = tag.value?.query ?? ''
  return q !== '' && !findLabel(store.labels, q) ? q : null
})
const options = computed<{ label: Label | null; name: string }[]>(() => [
  ...shown.value.map((label) => ({ label, name: label.name })),
  ...(createName.value ? [{ label: null, name: createName.value }] : []),
])
const open = computed(() => tag.value !== null && dismissed.value !== tag.value.query && options.value.length > 0)

function find(): void {
  const ed = props.editor
  tag.value = null
  // Runs only on typing or moving the cursor (the editor's events); a blur closes the list.
  if (!ed) return
  const { selection } = ed.state
  if (!selection.empty) return
  const $pos = selection.$from
  const before = $pos.parent.textBetween(0, $pos.parentOffset, undefined, '\ufffc')
  const match = /(?:^|\s)#([^\s#]{0,50})$/.exec(before)
  if (!match) return
  const query = match[1] ?? ''
  if (query.length > MAX_LABEL_NAME) return
  void store.load()
  tag.value = { from: $pos.pos - query.length - 1, to: $pos.pos, query }
  if (dismissed.value !== null && dismissed.value !== query) dismissed.value = null
  // Fixed, under the "#", aligned to its right edge (right-to-left text).
  try {
    const at = ed.view.coordsAtPos(tag.value.from)
    position.value = { top: at.bottom + 6, right: Math.max(8, window.innerWidth - at.right - 8) }
  } catch {
    // No layout (tests): keep the last place.
  }
}

watch(
  () => tag.value?.query,
  () => (active.value = 0),
)

let bound: Editor | undefined
function bind(ed: Editor | undefined): void {
  bound?.off('update', find)
  bound?.off('selectionUpdate', find)
  bound?.off('blur', onBlur)
  bound = ed
  ed?.on('update', find)
  ed?.on('selectionUpdate', find)
  ed?.on('blur', onBlur)
}
watch(() => props.editor, bind, { immediate: true })
onBeforeUnmount(() => bind(undefined))

function onBlur(): void {
  tag.value = null
}

function choose(index: number): void {
  const ed = props.editor
  const option = options.value[index]
  const current = tag.value
  if (!ed || !option || !current) return
  // A text node, not HTML: the name is shown exactly as typed.
  ed.chain().focus().deleteRange({ from: current.from, to: current.to }).insertContent({ type: 'text', text: `#${option.name} ` }).run()
  tag.value = null
  emit('choose', option)
}

/** Called by the editor's key handler first; true when the key was used here. */
function onKey(event: KeyboardEvent): boolean {
  if (!open.value) return false
  const count = options.value.length
  if (event.key === 'ArrowDown') active.value = (active.value + 1) % count
  else if (event.key === 'ArrowUp') active.value = (active.value - 1 + count) % count
  else if (event.key === 'Enter' || event.key === 'Tab') choose(active.value)
  else if (event.key === 'Escape') dismissed.value = tag.value?.query ?? null
  else return false
  event.preventDefault()
  event.stopPropagation()
  return true
}

defineExpose({ onKey, isOpen: open })
</script>

<template>
  <Teleport to="body">
    <div
      v-if="open"
      role="listbox"
      aria-label="پیشنهاد برچسب"
      class="fixed z-[70] w-60 rounded-[10px] border border-border bg-surface py-1.5 shadow-[0_10px_30px_rgba(28,32,36,.18)]"
      :style="{ top: `${position.top}px`, right: `${position.right}px` }"
    >
      <p class="px-3.5 py-1.5 text-xs text-text-secondary">برچسب‌ها</p>
      <button
        v-for="(option, i) in options"
        :key="option.label?.id ?? 'new'"
        type="button"
        role="option"
        :aria-selected="i === active"
        class="flex h-[38px] w-full items-center gap-2.5 px-3.5 text-start text-sm"
        :class="[i === active ? 'bg-hover' : '', option.label ? 'text-text' : 'font-bold text-primary-dark']"
        @mousedown.prevent
        @mouseenter="active = i"
        @click="choose(i)"
      >
        <AppIcon :name="option.label ? 'tag' : 'plus'" :size="18" class="shrink-0" />
        <span class="min-w-0 truncate">{{ option.label ? option.name : `ایجاد برچسب «${option.name}»` }}</span>
      </button>
    </div>
  </Teleport>
</template>
