<script setup lang="ts">
// Change password from inside the account (FR-007; Profile mockup card
// "تغییر رمز عبور"). The server checks the current password, revokes every
// other session and renews this one (P3-T08), so the user stays signed in
// here and is signed out everywhere else. Used as a card on desktop and
// inside a dialog on mobile (MProfile).
import { ref, useId } from 'vue'

import { ApiError, apiRequest } from '../../lib/api'
import { errorMessage } from '../../lib/errors.fa'
import { validatePassword } from '../../lib/validation'
import BaseButton from '../base/BaseButton.vue'
import BaseInput from '../base/BaseInput.vue'
import ErrorBanner from '../base/ErrorBanner.vue'

withDefaults(defineProps<{ stacked?: boolean }>(), { stacked: false })
const emit = defineEmits<{ changed: []; busy: [value: boolean] }>()

const formId = useId()
const current = ref('')
const next = ref('')
const currentError = ref<string | null>(null)
const nextError = ref<string | null>(null)
const formError = ref<string | null>(null)
const loading = ref(false)

function setLoading(value: boolean): void {
  loading.value = value
  emit('busy', value)
}

async function submit(): Promise<void> {
  if (loading.value) return
  currentError.value = nextError.value = formError.value = null
  if (!current.value) currentError.value = 'رمز عبور فعلی را وارد کنید.'
  const checked = validatePassword(next.value)
  if (!checked.ok) nextError.value = errorMessage(checked.code)
  if (!current.value || !checked.ok) return

  setLoading(true)
  try {
    await apiRequest('/auth/password', {
      json: { current_password: current.value, new_password: next.value },
    })
    current.value = next.value = ''
    emit('changed')
  } catch (err) {
    const code = err instanceof ApiError ? err.code : null
    if (code === 'WRONG_PASSWORD') {
      currentError.value = errorMessage(code)
      current.value = ''
    } else if (code === 'INVALID_PASSWORD') {
      nextError.value = errorMessage(code)
    } else {
      formError.value = errorMessage(code)
    }
  } finally {
    setLoading(false)
  }
}
</script>

<template>
  <form :id="formId" class="flex flex-col gap-4" novalidate @submit.prevent="submit">
    <ErrorBanner v-if="formError" :message="formError" :retryable="false" />
    <div class="grid gap-4" :class="stacked ? '' : 'md:grid-cols-2'">
      <BaseInput
        v-model="current"
        label="رمز عبور فعلی"
        type="password"
        placeholder="••••••••"
        :error="currentError"
        autocomplete="current-password"
      />
      <BaseInput
        v-model="next"
        label="رمز عبور جدید"
        type="password"
        placeholder="••••••••"
        hint="۸ تا ۶۴ کاراکتر، حداقل یک حرف انگلیسی"
        :error="nextError"
        autocomplete="new-password"
      />
    </div>
    <div class="flex flex-wrap gap-2" :class="stacked ? 'mt-1 justify-end' : ''">
      <slot name="cancel" :disabled="loading" />
      <BaseButton type="submit" :loading="loading">تغییر رمز عبور</BaseButton>
    </div>
  </form>
</template>
