<script setup lang="ts">
// Six-box code input (Auth mockup, card 3; FR-003, FR-008). Boxes run left
// to right like the code itself. Persian and Arabic digits are accepted and
// shown as Persian; the model holds Latin digits only (ADR-013). Typing
// moves to the next box, Backspace on an empty box goes back, and pasting
// (or autofilling) a whole code fills every box.
import { nextTick, ref, useId } from 'vue'

import { toLatinDigits, toPersianDigits } from '../../lib/digits'
import FieldError from '../base/FieldError.vue'

const LENGTH = 6

const props = withDefaults(defineProps<{ error?: string | null; disabled?: boolean; label?: string }>(), {
  error: null,
  disabled: false,
  label: 'کد تأیید',
})
const emit = defineEmits<{ complete: [code: string] }>()
const model = defineModel<string>({ default: '' })

const id = useId()
const boxes = ref<HTMLInputElement[]>([])

function digitsOf(text: string): string {
  return toLatinDigits(text).replace(/[^0-9]/g, '')
}

/** Set the code and return it (the model prop updates only on the next render). */
function setCode(raw: string): string {
  const code = raw.slice(0, LENGTH)
  model.value = code
  if (code.length === LENGTH) emit('complete', code)
  return code
}

function focusBox(index: number): void {
  void nextTick(() => boxes.value[Math.min(Math.max(index, 0), LENGTH - 1)]?.focus())
}

function onInput(index: number, event: Event): void {
  const input = event.target as HTMLInputElement
  const typed = digitsOf(input.value)
  // The code has no gaps: a digit typed past the end goes to the first empty
  // box, and clearing a box drops it and the digits after it.
  const start = Math.min(index, model.value.length)
  const code = typed ? model.value.slice(0, start) + typed : model.value.slice(0, index)
  const next = setCode(code)
  input.value = toPersianDigits(next[index] ?? '')
  if (typed) focusBox(next.length)
}

function onKeydown(index: number, event: KeyboardEvent): void {
  if (event.key === 'Backspace' && !model.value[index] && index > 0) {
    event.preventDefault()
    setCode(model.value.slice(0, index - 1))
    focusBox(index - 1)
  } else if (event.key === 'ArrowLeft') {
    focusBox(index - 1)
  } else if (event.key === 'ArrowRight') {
    focusBox(index + 1)
  }
}

function onPaste(event: ClipboardEvent): void {
  const pasted = digitsOf(event.clipboardData?.getData('text') ?? '')
  if (!pasted) return
  event.preventDefault()
  focusBox(setCode(pasted).length)
}

defineExpose({ focus: () => focusBox(Math.min(model.value.length, LENGTH - 1)) })
</script>

<template>
  <div>
    <span :id="`${id}-label`" class="sr-only">{{ props.label }}</span>
    <div dir="ltr" role="group" :aria-labelledby="`${id}-label`" class="flex justify-between gap-2">
      <input
        v-for="index in LENGTH"
        :key="index"
        ref="boxes"
        :value="toPersianDigits(model[index - 1] ?? '')"
        type="text"
        inputmode="numeric"
        :autocomplete="index === 1 ? 'one-time-code' : 'off'"
        :aria-label="`رقم ${toPersianDigits(index)}`"
        :aria-invalid="error ? 'true' : undefined"
        :aria-describedby="error ? `${id}-error` : undefined"
        :disabled="disabled"
        class="h-[52px] w-full min-w-0 max-w-[52px] rounded-control border bg-surface text-center text-xl font-bold text-text transition-colors focus-visible:outline-2 focus-visible:outline-offset-0 disabled:bg-hover"
        :class="
          error
            ? 'border-error focus-visible:outline-error'
            : 'border-input-border focus-visible:border-primary focus-visible:outline-primary'
        "
        @input="onInput(index - 1, $event)"
        @keydown="onKeydown(index - 1, $event)"
        @paste="onPaste"
        @focus="($event.target as HTMLInputElement).select()"
      />
    </div>
    <FieldError :id="`${id}-error`" :message="error" />
  </div>
</template>
