<script setup lang="ts">
// Text field (design review): 13px label above, 46px box with #CFCCC5 border,
// 12px hint or error below. On error the border and text turn red.
// Emails and mobile numbers are typed left to right (`ltr`, ADR-012).
// A password field gets a show/hide button.
import { computed, ref, useId } from 'vue'

import AppIcon from './AppIcon.vue'
import FieldError from './FieldError.vue'

const props = withDefaults(
  defineProps<{
    label: string
    type?: 'text' | 'email' | 'tel' | 'password'
    placeholder?: string
    hint?: string
    error?: string | null
    disabled?: boolean
    required?: boolean
    ltr?: boolean
    autocomplete?: string
    inputmode?: 'text' | 'email' | 'tel' | 'numeric'
    maxlength?: number
  }>(),
  {
    type: 'text',
    placeholder: undefined,
    hint: undefined,
    error: null,
    disabled: false,
    required: false,
    ltr: false,
    autocomplete: undefined,
    inputmode: undefined,
    maxlength: undefined,
  },
)

const model = defineModel<string>({ default: '' })

const id = useId()
const hintId = `${id}-hint`
const errorId = `${id}-error`
const revealed = ref(false)

const inputType = computed(() =>
  props.type === 'password' && revealed.value ? 'text' : props.type,
)
const describedBy = computed(
  () => [props.error ? errorId : null, props.hint ? hintId : null].filter(Boolean).join(' ') || undefined,
)
</script>

<template>
  <div>
    <label :for="id" class="mb-1.5 block text-[13px] font-medium text-text">{{ label }}</label>
    <div class="relative">
      <input
        :id="id"
        v-model="model"
        :type="inputType"
        :placeholder="placeholder"
        :disabled="disabled"
        :required="required"
        :autocomplete="autocomplete"
        :inputmode="inputmode"
        :maxlength="maxlength"
        :dir="ltr || type === 'password' ? 'ltr' : undefined"
        :aria-invalid="error ? 'true' : undefined"
        :aria-describedby="describedBy"
        class="h-[46px] w-full rounded-control border bg-surface px-4 text-[15px] text-text placeholder:text-text-muted transition-colors focus-visible:outline-2 focus-visible:outline-offset-0 disabled:cursor-not-allowed disabled:bg-hover disabled:text-text-muted"
        :class="[
          error
            ? 'border-error focus-visible:outline-error'
            : 'border-input-border focus-visible:border-primary focus-visible:outline-primary',
          ltr ? 'text-left' : '',
          type === 'password' ? 'pl-12 text-right' : '',
        ]"
      />
      <button
        v-if="type === 'password'"
        type="button"
        :disabled="disabled"
        :aria-label="revealed ? 'پنهان کردن رمز عبور' : 'نمایش رمز عبور'"
        :aria-pressed="revealed"
        class="absolute top-1/2 left-1 inline-flex size-11 -translate-y-1/2 items-center justify-center rounded-full text-text-muted hover:text-text focus-visible:outline-2 focus-visible:outline-primary disabled:opacity-40"
        @click="revealed = !revealed"
      >
        <AppIcon :name="revealed ? 'eye-off' : 'eye'" :size="20" />
      </button>
    </div>
    <FieldError :id="errorId" :message="error" />
    <p v-if="hint && !error" :id="hintId" class="mt-1.5 text-xs text-text-muted">{{ hint }}</p>
  </div>
</template>
