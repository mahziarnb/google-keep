<script setup lang="ts">
// Add or change an email or mobile number (FR-010, FR-011; Dialogs mockup
// "تغییر ایمیل" and "تغییر شماره موبایل"). The current password confirms
// it is the account owner. The server starts a 24-hour request and the
// current contact keeps working until the code is entered (UC-002); the
// page then opens the code dialog.
import { computed, ref } from 'vue'

import { ApiError } from '../../lib/api'
import { errorMessage } from '../../lib/errors.fa'
import { errorField, requestContactChange, type Profile } from '../../lib/profile'
import { normalizeEmail, normalizeMobile, type ContactType } from '../../lib/validation'
import BaseButton from '../base/BaseButton.vue'
import BaseDialog from '../base/BaseDialog.vue'
import BaseInput from '../base/BaseInput.vue'
import ErrorBanner from '../base/ErrorBanner.vue'

const props = defineProps<{ type: ContactType; current: string | null }>()
const emit = defineEmits<{ close: []; requested: [profile: Profile] }>()

const value = ref('')
const password = ref('')
const valueError = ref<string | null>(null)
const passwordError = ref<string | null>(null)
const formError = ref<string | null>(null)
const loading = ref(false)

const isEmail = computed(() => props.type === 'EMAIL')
const title = computed(() => {
  const what = isEmail.value ? 'ایمیل' : 'شماره موبایل'
  return props.current ? `تغییر ${what}` : `افزودن ${what}`
})

async function submit(): Promise<void> {
  if (loading.value) return
  valueError.value = passwordError.value = formError.value = null
  const checked = isEmail.value ? normalizeEmail(value.value) : normalizeMobile(value.value)
  if (!checked.ok) valueError.value = errorMessage(checked.code)
  if (!password.value) passwordError.value = 'رمز عبور فعلی را وارد کنید.'
  if (!checked.ok || !password.value) return

  loading.value = true
  try {
    emit('requested', await requestContactChange(props.type, checked.value, password.value))
  } catch (err) {
    const code = err instanceof ApiError ? err.code : null
    const field = err instanceof ApiError ? errorField(err.detail) : null
    if (field === 'current_password') {
      passwordError.value = errorMessage(code)
      password.value = ''
    } else if (field === 'value') {
      valueError.value = errorMessage(code)
    } else {
      formError.value = errorMessage(code)
    }
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <BaseDialog :title="title" icon="pencil" :busy="loading" @close="emit('close')">
    <form id="contact-change" class="flex flex-col gap-4" novalidate @submit.prevent="submit">
      <ErrorBanner v-if="formError" :message="formError" :retryable="false" />
      <BaseInput
        v-model="value"
        :label="isEmail ? 'ایمیل جدید' : 'شماره موبایل جدید'"
        :type="isEmail ? 'email' : 'tel'"
        :inputmode="isEmail ? 'email' : 'tel'"
        :placeholder="isEmail ? 'name@example.com' : '۰۹۱۲۳۴۵۶۷۸۹'"
        :hint="isEmail ? undefined : 'فقط موبایل ایران، با ۰۹ یا ‎+۹۸۹'"
        :error="valueError"
        :autocomplete="isEmail ? 'email' : 'tel'"
        ltr
      />
      <BaseInput
        v-model="password"
        label="رمز عبور فعلی"
        type="password"
        placeholder="••••••••"
        hint="برای تأیید هویت شما"
        :error="passwordError"
        autocomplete="current-password"
      />
    </form>
    <template #actions>
      <BaseButton variant="secondary" :disabled="loading" @click="emit('close')">انصراف</BaseButton>
      <BaseButton type="submit" form="contact-change" :loading="loading">ارسال کد تأیید</BaseButton>
    </template>
  </BaseDialog>
</template>
