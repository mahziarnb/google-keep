<script setup lang="ts">
// Password recovery (FR-008; Auth mockup, card 5) in three steps:
//   contact   email or mobile
//   otp       six-digit mock code
//   password  new password; every session on every device ends (BR-007)
// The server answers the same way for a contact with or without an account
// (A-27), so this page never says whether an account exists; an unknown
// contact only fails at the last step with RESET_TOKEN_INVALID. The reset
// token is an HttpOnly cookie and never visible here.
import { ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import AuthHeading from '../../components/auth/AuthHeading.vue'
import OtpInput from '../../components/auth/OtpInput.vue'
import PasswordRules from '../../components/auth/PasswordRules.vue'
import BaseButton from '../../components/base/BaseButton.vue'
import BaseInput from '../../components/base/BaseInput.vue'
import ErrorBanner from '../../components/base/ErrorBanner.vue'
import { ApiError, apiRequest } from '../../lib/api'
import { toLatinDigits, toPersianDigits } from '../../lib/digits'
import { errorMessage } from '../../lib/errors.fa'
import { type ContactType, displayContact, normalizeContact, validatePassword } from '../../lib/validation'
import { useAuthStore } from '../../stores/auth'

type Step = 'contact' | 'otp' | 'password'

interface ResetStep {
  contact_type: ContactType
  contact_value: string
  next: 'otp' | 'password'
}

const STEPS: { key: Step; label: string }[] = [
  { key: 'contact', label: 'شناسه' },
  { key: 'otp', label: 'کد تأیید' },
  { key: 'password', label: 'رمز جدید' },
]

const auth = useAuthStore()
const router = useRouter()

const step = ref<Step>('contact')
const loading = ref(false)
const formError = ref<string | null>(null)

const contact = ref('')
const contactError = ref<string | null>(null)
/** The normalized contact the server answered with; sent again with the code. */
const target = ref<ResetStep | null>(null)
const code = ref('')
const codeError = ref<string | null>(null)
const password = ref('')
const passwordError = ref<string | null>(null)

function codeOf(err: unknown): string | null {
  return err instanceof ApiError ? err.code : null
}

function clearErrors(): void {
  formError.value = null
  contactError.value = null
  codeError.value = null
  passwordError.value = null
}

function stepIndex(key: Step): number {
  return STEPS.findIndex((s) => s.key === key)
}

/** The reset expired or was refused: start again from the contact. */
function restart(message: string): void {
  target.value = null
  code.value = ''
  password.value = ''
  step.value = 'contact'
  formError.value = message
}

async function submitContact(): Promise<void> {
  clearErrors()
  if (loading.value) return
  const checked = normalizeContact(contact.value)
  if (!contact.value.trim()) {
    contactError.value = 'ایمیل یا شماره موبایل را وارد کنید.'
    return
  }
  if (!checked.ok) {
    contactError.value = errorMessage(checked.code)
    return
  }
  loading.value = true
  try {
    target.value = await apiRequest<ResetStep>('/auth/password-reset', { json: { contact: checked.value } })
    code.value = ''
    step.value = 'otp'
  } catch (err) {
    const errCode = codeOf(err)
    if (errCode === 'INVALID_EMAIL' || errCode === 'INVALID_PHONE') contactError.value = errorMessage(errCode)
    else formError.value = errorMessage(errCode)
  } finally {
    loading.value = false
  }
}

async function submitCode(): Promise<void> {
  clearErrors()
  if (loading.value || !target.value) return
  if (!/^[0-9]{6}$/.test(toLatinDigits(code.value))) {
    codeError.value = errorMessage('INVALID_OTP')
    return
  }
  loading.value = true
  try {
    target.value = await apiRequest<ResetStep>('/auth/password-reset/otp', {
      json: { contact: target.value.contact_value, code: code.value },
    })
    password.value = ''
    step.value = 'password'
  } catch (err) {
    const errCode = codeOf(err)
    if (errCode === 'INVALID_OTP') codeError.value = errorMessage(errCode)
    else formError.value = errorMessage(errCode)
  } finally {
    loading.value = false
  }
}

async function submitPassword(): Promise<void> {
  clearErrors()
  if (loading.value) return
  const checked = validatePassword(password.value)
  if (!checked.ok) {
    passwordError.value = errorMessage(checked.code)
    return
  }
  loading.value = true
  try {
    await apiRequest('/auth/password-reset/password', { json: { password: password.value } })
    const reset = target.value
    auth.markSignedOut()
    auth.notice = {
      message: 'رمز عبور تغییر کرد و از همه دستگاه‌ها خارج شدید. با رمز جدید وارد شوید.',
      contact: reset
        ? reset.contact_type === 'EMAIL'
          ? reset.contact_value
          : '0' + reset.contact_value.slice(3)
        : undefined,
    }
    await router.replace({ name: 'login' })
  } catch (err) {
    const errCode = codeOf(err)
    if (errCode === 'INVALID_PASSWORD') passwordError.value = errorMessage(errCode)
    else if (errCode === 'RESET_TOKEN_INVALID') restart(errorMessage(errCode))
    else formError.value = errorMessage(errCode)
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="flex flex-col gap-4">
    <AuthHeading title="بازیابی رمز عبور">
      <template v-if="step === 'contact'">ایمیل یا شماره موبایل تأییدشده حساب خود را وارد کنید.</template>
      <template v-else-if="step === 'otp'">
        کد ۶ رقمی ارسال‌شده به <bdi dir="ltr">{{ target && displayContact(target.contact_type, target.contact_value) }}</bdi> را وارد کنید.
      </template>
      <template v-else>رمز عبور جدید را انتخاب کنید.</template>
    </AuthHeading>

    <ol class="flex items-center gap-4 text-[13px]" aria-label="مراحل بازیابی">
      <li
        v-for="(s, i) in STEPS"
        :key="s.key"
        class="flex items-center gap-1.5"
        :class="s.key === step ? 'font-bold text-primary' : 'text-text-secondary'"
        :aria-current="s.key === step ? 'step' : undefined"
      >
        <span
          class="flex size-[22px] items-center justify-center rounded-full text-xs"
          :class="stepIndex(s.key) <= stepIndex(step) ? 'bg-primary text-white' : 'bg-hover text-text-secondary'"
        >
          {{ toPersianDigits(i + 1) }}
        </span>
        {{ s.label }}
      </li>
    </ol>

    <ErrorBanner v-if="formError" :message="formError" :retryable="false" />

    <form v-if="step === 'contact'" class="flex flex-col gap-4" novalidate @submit.prevent="submitContact">
      <BaseInput
        v-model="contact"
        label="ایمیل یا شماره موبایل"
        placeholder="example@mail.com"
        autocomplete="username"
        inputmode="email"
        ltr
        :error="contactError"
        :disabled="loading"
      />
      <BaseButton type="submit" block :loading="loading">ادامه</BaseButton>
    </form>

    <form v-else-if="step === 'otp'" class="flex flex-col gap-4" novalidate @submit.prevent="submitCode">
      <OtpInput v-model="code" :error="codeError" :disabled="loading" />
      <BaseButton type="submit" block :loading="loading">تأیید</BaseButton>
    </form>

    <form v-else class="flex flex-col gap-4" novalidate @submit.prevent="submitPassword">
      <BaseInput
        v-model="password"
        label="رمز عبور جدید"
        type="password"
        placeholder="••••••••"
        autocomplete="new-password"
        :error="passwordError"
        :disabled="loading"
      />
      <PasswordRules :password="password" />
      <BaseButton type="submit" block :loading="loading">ذخیره رمز جدید</BaseButton>
    </form>

    <p class="text-[13px] text-text-secondary">پس از تعیین رمز جدید، از همه دستگاه‌ها خارج می‌شوید.</p>
    <RouterLink :to="{ name: 'login' }" class="inline-flex min-h-11 items-center md:min-h-0 self-center text-[13px] font-bold text-primary underline hover:text-primary-dark">
      بازگشت به ورود
    </RouterLink>
  </div>
</template>
