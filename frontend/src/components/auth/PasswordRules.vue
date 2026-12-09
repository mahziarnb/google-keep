<script setup lang="ts">
// Live password checklist (Auth mockup, card 4; BR-002): 8 to 64 characters
// and at least one English letter. Same rules as validatePassword.
import { computed } from 'vue'

import { PASSWORD_MAX, PASSWORD_MIN } from '../../lib/validation'
import { toPersianDigits } from '../../lib/digits'
import AppIcon from '../base/AppIcon.vue'

const props = defineProps<{ password: string }>()

const rules = computed(() => {
  const length = [...props.password].length
  return [
    {
      label: `${toPersianDigits(PASSWORD_MIN)} تا ${toPersianDigits(PASSWORD_MAX)} کاراکتر`,
      ok: length >= PASSWORD_MIN && length <= PASSWORD_MAX,
    },
    { label: 'حداقل یک حرف انگلیسی', ok: /[A-Za-z]/.test(props.password) },
  ]
})
</script>

<template>
  <ul class="flex flex-col gap-2 text-[13px]" aria-label="قوانین رمز عبور">
    <li
      v-for="rule in rules"
      :key="rule.label"
      class="flex items-center gap-2"
      :class="rule.ok ? 'text-primary' : 'text-text-secondary'"
    >
      <AppIcon v-if="rule.ok" name="check" :size="16" />
      <span v-else class="mx-0.5 size-3 rounded-[3px] border border-text-muted" aria-hidden="true" />
      <span>{{ rule.label }}</span>
      <span class="sr-only">{{ rule.ok ? '(رعایت شده)' : '(رعایت نشده)' }}</span>
    </li>
  </ul>
</template>
