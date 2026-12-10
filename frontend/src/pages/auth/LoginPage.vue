<script setup lang="ts">
// Login (FR-004; Auth and MLogin mockups, card 1). One message for a wrong
// contact or password, so the form never tells whether an account exists.
// Persian digits in a mobile number are converted before sending.
import { ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'

import BaseButton from '../../components/base/BaseButton.vue'
import BaseInput from '../../components/base/BaseInput.vue'
import ErrorBanner from '../../components/base/ErrorBanner.vue'
import BrandLogo from '../../components/shell/BrandLogo.vue'
import { ApiError } from '../../lib/api'
import { errorMessage } from '../../lib/errors.fa'
import { safeRedirect } from '../../router/guard'
import { useAuthStore } from '../../stores/auth'

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()

// After registration or password recovery: a success note and the contact.
const notice = auth.takeNotice()
const contact = ref(notice?.contact ?? '')
const password = ref('')
const contactError = ref<string | null>(null)
const passwordError = ref<string | null>(null)
const formError = ref<string | null>(null)
const loading = ref(false)

function validate(): boolean {
  contactError.value = contact.value.trim() ? null : 'ایمیل یا شماره موبایل را وارد کنید.'
  passwordError.value = password.value ? null : 'رمز عبور را وارد کنید.'
  return !contactError.value && !passwordError.value
}

async function submit(): Promise<void> {
  formError.value = null
  if (loading.value || !validate()) return
  loading.value = true
  try {
    await auth.login(contact.value, password.value)
    await router.replace(safeRedirect(route.query.redirect))
  } catch (err) {
    const code = err instanceof ApiError ? err.code : null
    if (code === 'INVALID_CREDENTIALS') {
      passwordError.value = errorMessage(code)
      password.value = ''
    } else {
      formError.value = errorMessage(code)
    }
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <form class="flex flex-col gap-4" novalidate @submit.prevent="submit">
    <BrandLogo />
    <div>
      <h1 class="text-xl font-bold">ورود به حساب</h1>
      <p class="mt-1 text-[13px] leading-7 text-text-secondary">با ایمیل یا شماره موبایل خود وارد شوید.</p>
    </div>

    <p v-if="notice" role="status" class="rounded-control bg-primary-soft px-4 py-3 text-sm text-primary-dark">
      {{ notice.message }}
    </p>
    <ErrorBanner v-if="formError" :message="formError" :retryable="false" />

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
    <BaseInput
      v-model="password"
      label="رمز عبور"
      type="password"
      placeholder="••••••••"
      autocomplete="current-password"
      :error="passwordError"
      :disabled="loading"
    />

    <RouterLink :to="{ name: 'recovery' }" class="inline-flex min-h-11 items-center self-start text-[13px] md:min-h-0 font-medium text-primary hover:text-primary-dark">
      رمز عبور را فراموش کرده‌اید؟
    </RouterLink>

    <BaseButton type="submit" block :loading="loading">ورود</BaseButton>

    <p class="text-center text-[13px] text-text-secondary">
      حساب ندارید؟
      <RouterLink :to="{ name: 'register' }" class="inline-flex min-h-11 items-center md:min-h-0 font-bold text-primary hover:text-primary-dark">ثبت‌نام</RouterLink>
    </p>
  </form>
</template>
