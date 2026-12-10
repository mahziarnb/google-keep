<script setup lang="ts">
// Registration (FR-001, FR-002, FR-003, UC-001; Auth mockup, cards 2 to 4).
// Three steps on one page:
//   form      name and exactly one contact (email or mobile)
//   otp       six-digit mock code; "edit name or number" goes back (FR-002)
//   password  password with the live checklist; creates the account
// Opening the page first asks GET /api/auth/register/current: a valid
// continuation cookie (OTP already verified, within 24 hours) goes straight
// to the password step (UC-001 step 3). The cookie itself is HttpOnly and
// never visible here. There is no "resend code" link (ADR-012).
import { computed, onMounted, ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import AuthHeading from '../../components/auth/AuthHeading.vue'
import ContactTabs from '../../components/auth/ContactTabs.vue'
import OtpInput from '../../components/auth/OtpInput.vue'
import PasswordRules from '../../components/auth/PasswordRules.vue'
import BaseButton from '../../components/base/BaseButton.vue'
import BaseInput from '../../components/base/BaseInput.vue'
import ErrorBanner from '../../components/base/ErrorBanner.vue'
import PageSpinner from '../../components/base/PageSpinner.vue'
import { ApiError, apiRequest } from '../../lib/api'
import { toLatinDigits } from '../../lib/digits'
import { errorMessage } from '../../lib/errors.fa'
import {
  type ContactType,
  displayContact,
  normalizeEmail,
  normalizeMobile,
  validateName,
  validatePassword,
} from '../../lib/validation'
import { useAuthStore } from '../../stores/auth'

interface Registration {
  registration_id: string
  name: string
  contact_type: ContactType
  contact_value: string
  status: 'PENDING_OTP' | 'OTP_VERIFIED'
  expires_at: string
  next: 'otp' | 'password'
}

type Step = 'checking' | 'form' | 'otp' | 'password'

const auth = useAuthStore()
const router = useRouter()

const step = ref<Step>('checking')
const registration = ref<Registration | null>(null)
const loading = ref(false)
const formError = ref<string | null>(null)
const accountExists = ref(false)

// Form step
const name = ref('')
const contactType = ref<ContactType>('PHONE')
const email = ref('')
const phone = ref('')
const nameError = ref<string | null>(null)
const contactError = ref<string | null>(null)
/** True when the form was opened from the OTP step to edit (PATCH). */
const editing = ref(false)

// OTP and password steps
const code = ref('')
const codeError = ref<string | null>(null)
const password = ref('')
const passwordError = ref<string | null>(null)

const contactLabel = computed(() => (contactType.value === 'EMAIL' ? 'ایمیل' : 'شماره موبایل'))
const shownContact = computed(() =>
  registration.value ? displayContact(registration.value.contact_type, registration.value.contact_value) : '',
)

function codeOf(err: unknown): string | null {
  return err instanceof ApiError ? err.code : null
}

function clearErrors(): void {
  formError.value = null
  accountExists.value = false
  nameError.value = null
  contactError.value = null
  codeError.value = null
  passwordError.value = null
}

function goTo(next: Step): void {
  step.value = next
  code.value = ''
  password.value = ''
}

/** Back to an empty start: the registration is gone or expired. */
function restart(message: string | null): void {
  registration.value = null
  editing.value = false
  goTo('form')
  formError.value = message
}

function applyRegistration(reg: Registration): void {
  registration.value = reg
  goTo(reg.next === 'password' ? 'password' : 'otp')
}

onMounted(async () => {
  try {
    applyRegistration({ ...(await apiRequest<Registration>('/auth/register/current')), next: 'password' })
  } catch {
    // No valid continuation cookie (the usual case): start with the form.
    goTo('form')
  }
})

// ---- Form step (FR-001, FR-002) ----

function readContact(): { ok: true; value: string } | { ok: false; code: string } {
  return contactType.value === 'EMAIL' ? normalizeEmail(email.value) : normalizeMobile(phone.value)
}

async function submitForm(): Promise<void> {
  clearErrors()
  if (loading.value) return
  const checkedName = validateName(name.value)
  const checkedContact = readContact()
  if (!checkedName.ok) nameError.value = errorMessage(checkedName.code)
  if (!checkedContact.ok) contactError.value = errorMessage(checkedContact.code)
  if (!checkedName.ok || !checkedContact.ok) return

  loading.value = true
  try {
    const current = registration.value
    if (editing.value && current) {
      // FR-002: send only what changed; nothing changed means back to the code.
      const changes: { name?: string; contact?: string } = {}
      if (checkedName.value !== current.name) changes.name = checkedName.value
      if (checkedContact.value !== current.contact_value) changes.contact = checkedContact.value
      if (!changes.name && !changes.contact) {
        editing.value = false
        goTo('otp')
        return
      }
      applyRegistration(
        await apiRequest<Registration>(`/auth/register/${current.registration_id}`, {
          method: 'PATCH',
          json: changes,
        }),
      )
    } else {
      applyRegistration(
        await apiRequest<Registration>('/auth/register', {
          json: { name: checkedName.value, contact: checkedContact.value },
        }),
      )
    }
    editing.value = false
  } catch (err) {
    showFormError(codeOf(err))
  } finally {
    loading.value = false
  }
}

function showFormError(code: string | null): void {
  if (code === 'INVALID_NAME') nameError.value = errorMessage(code)
  else if (code === 'INVALID_EMAIL' || code === 'INVALID_PHONE' || code === 'CONTACT_TAKEN') {
    contactError.value = errorMessage(code)
  } else if (code === 'ACCOUNT_EXISTS') {
    // FR-001: send the user to login or password recovery instead.
    accountExists.value = true
  } else if (code === 'REGISTRATION_NOT_FOUND') {
    restart(errorMessage(code))
  } else {
    formError.value = errorMessage(code)
  }
}

function editContact(): void {
  const reg = registration.value
  if (!reg) return
  clearErrors()
  name.value = reg.name
  contactType.value = reg.contact_type
  if (reg.contact_type === 'EMAIL') email.value = reg.contact_value
  else phone.value = '0' + reg.contact_value.slice(3)
  editing.value = true
  goTo('form')
}

function cancelEdit(): void {
  clearErrors()
  editing.value = false
  goTo('otp')
}

// ---- OTP step (FR-003) ----

async function submitCode(): Promise<void> {
  clearErrors()
  const reg = registration.value
  if (loading.value || !reg) return
  if (!/^[0-9]{6}$/.test(toLatinDigits(code.value))) {
    codeError.value = errorMessage('INVALID_OTP')
    return
  }
  loading.value = true
  try {
    registration.value = await apiRequest<Registration>(`/auth/register/${reg.registration_id}/otp`, {
      json: { code: code.value },
    })
    goTo('password')
  } catch (err) {
    const errCode = codeOf(err)
    if (errCode === 'INVALID_OTP') codeError.value = errorMessage(errCode)
    else if (errCode === 'REGISTRATION_NOT_FOUND') restart(errorMessage(errCode))
    else formError.value = errorMessage(errCode)
  } finally {
    loading.value = false
  }
}

// ---- Password step (FR-003, BR-002) ----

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
    const created = await apiRequest<{ contact_type: ContactType; contact_value: string }>(
      '/auth/register/password',
      { json: { password: password.value } },
    )
    // No session yet: the user logs in with the new account (FR-004).
    auth.notice = {
      message: 'حساب شما ساخته شد. اکنون وارد شوید.',
      contact:
        created.contact_type === 'EMAIL' ? created.contact_value : '0' + created.contact_value.slice(3),
    }
    await router.replace({ name: 'login' })
  } catch (err) {
    const errCode = codeOf(err)
    if (errCode === 'INVALID_PASSWORD') {
      passwordError.value = errorMessage(errCode)
    } else if (errCode === 'REGISTRATION_TOKEN_INVALID') {
      // The cookie is missing or expired: the code must be entered again.
      if (registration.value) {
        goTo('otp')
        formError.value = errorMessage(errCode)
      } else {
        restart(errorMessage(errCode))
      }
    } else if (errCode === 'CONTACT_TAKEN') {
      // Someone else finished first with this contact; the registration is gone.
      restart(errorMessage(errCode))
    } else {
      formError.value = errorMessage(errCode)
    }
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <PageSpinner v-if="step === 'checking'" />

  <!-- Step 1: name and contact -->
  <form v-else-if="step === 'form'" class="flex flex-col gap-4" novalidate @submit.prevent="submitForm">
    <AuthHeading
      :title="editing ? 'ویرایش نام یا شناسه' : 'ساخت حساب جدید'"
      subtitle="نام و یکی از ایمیل یا شماره موبایل را وارد کنید."
    />

    <ErrorBanner v-if="formError" :message="formError" :retryable="false" />
    <div v-if="accountExists" role="alert" class="rounded-control bg-error-bg px-4 py-3 text-sm text-error">
      <p>{{ errorMessage('ACCOUNT_EXISTS') }}</p>
      <p class="mt-2 flex gap-4 font-bold">
        <RouterLink :to="{ name: 'login' }" class="inline-flex min-h-11 items-center md:min-h-0 text-primary underline">ورود</RouterLink>
        <RouterLink :to="{ name: 'recovery' }" class="inline-flex min-h-11 items-center md:min-h-0 text-primary underline">بازیابی رمز عبور</RouterLink>
      </p>
    </div>

    <BaseInput
      v-model="name"
      label="نام"
      placeholder="مثلاً سارا محمدی"
      hint="۲ تا ۵۰ حرف، بدون عدد"
      autocomplete="name"
      :maxlength="50"
      :error="nameError"
      :disabled="loading"
    />
    <ContactTabs v-model="contactType" :disabled="loading" @update:model-value="contactError = null" />
    <BaseInput
      v-if="contactType === 'PHONE'"
      v-model="phone"
      :label="contactLabel"
      type="tel"
      placeholder="۰۹۱۲۳۴۵۶۷۸۹"
      inputmode="tel"
      autocomplete="tel"
      ltr
      :error="contactError"
      :disabled="loading"
    />
    <BaseInput
      v-else
      v-model="email"
      :label="contactLabel"
      type="email"
      placeholder="example@mail.com"
      inputmode="email"
      autocomplete="email"
      ltr
      :error="contactError"
      :disabled="loading"
    />

    <BaseButton type="submit" block :loading="loading">
      {{ editing ? 'ذخیره و ادامه' : 'دریافت کد تأیید' }}
    </BaseButton>

    <p v-if="!editing" class="text-center text-[13px] text-text-secondary">
      حساب دارید؟
      <RouterLink :to="{ name: 'login' }" class="inline-flex min-h-11 items-center md:min-h-0 font-bold text-primary hover:text-primary-dark">ورود</RouterLink>
    </p>
    <button
      v-else
      type="button"
      class="self-center text-[13px] font-medium text-primary underline hover:text-primary-dark"
      :disabled="loading"
      @click="cancelEdit"
    >
      انصراف و بازگشت به کد تأیید
    </button>
  </form>

  <!-- Step 2: six-digit code -->
  <form v-else-if="step === 'otp'" class="flex flex-col gap-4" novalidate @submit.prevent="submitCode">
    <AuthHeading title="کد تأیید را وارد کنید">
      کد ۶ رقمی ارسال‌شده به <bdi dir="ltr">{{ shownContact }}</bdi> را وارد کنید.
    </AuthHeading>
    <ErrorBanner v-if="formError" :message="formError" :retryable="false" />
    <OtpInput v-model="code" :error="codeError" :disabled="loading" />
    <BaseButton type="submit" block :loading="loading">تأیید</BaseButton>
    <button
      v-if="registration?.status === 'PENDING_OTP'"
      type="button"
      class="self-start text-[13px] font-medium text-primary underline hover:text-primary-dark"
      :disabled="loading"
      @click="editContact"
    >
      ویرایش نام یا شماره
    </button>
  </form>

  <!-- Step 3: password -->
  <form v-else class="flex flex-col gap-4" novalidate @submit.prevent="submitPassword">
    <AuthHeading
      title="رمز عبور را تعیین کنید"
      :subtitle="`${registration?.contact_type === 'EMAIL' ? 'ایمیل' : 'شماره'} شما تأیید شد. برای تکمیل ثبت‌نام یک رمز عبور انتخاب کنید.`"
    />
    <ErrorBanner v-if="formError" :message="formError" :retryable="false" />
    <BaseInput
      v-model="password"
      label="رمز عبور"
      type="password"
      placeholder="••••••••"
      autocomplete="new-password"
      :error="passwordError"
      :disabled="loading"
    />
    <PasswordRules :password="password" />
    <BaseButton type="submit" block :loading="loading">ساخت حساب</BaseButton>
  </form>
</template>
