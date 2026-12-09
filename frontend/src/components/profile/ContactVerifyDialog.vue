<script setup lang="ts">
// Enter the code of a pending request (FR-010 step 4, FR-011; Dialogs mockup
// "تأیید ایمیل جدید"). OTP is a mock in the MVP (BR-006). On success the
// new contact replaces the old one in one step on the server.
// * CONTACT_TAKEN: another account took the value meanwhile; the server has
//   dropped the request and the profile stays as it was.
// * CONTACT_REQUEST_NOT_FOUND: the request expired or was cancelled.
// In both cases the page reloads the profile (`gone`).
import { computed, ref } from 'vue'

import { ApiError } from '../../lib/api'
import { toPersianDigits } from '../../lib/digits'
import { errorMessage } from '../../lib/errors.fa'
import { hoursLeft, verifyContactChange, type PendingContact, type Profile } from '../../lib/profile'
import { displayContact, type ContactType } from '../../lib/validation'
import OtpInput from '../auth/OtpInput.vue'
import BaseButton from '../base/BaseButton.vue'
import BaseDialog from '../base/BaseDialog.vue'
import ErrorBanner from '../base/ErrorBanner.vue'

const props = defineProps<{ type: ContactType; pending: PendingContact; hasCurrent: boolean }>()
const emit = defineEmits<{ close: []; verified: [profile: Profile]; gone: [message: string] }>()

const code = ref('')
const codeError = ref<string | null>(null)
const formError = ref<string | null>(null)
const loading = ref(false)

const isEmail = computed(() => props.type === 'EMAIL')
const shown = computed(() => displayContact(props.type, props.pending.value))
const hours = computed(() => hoursLeft(props.pending.expires_at))

async function submit(): Promise<void> {
  const value = code.value
  if (loading.value) return
  codeError.value = formError.value = null
  if (!/^[0-9]{6}$/.test(value)) {
    codeError.value = errorMessage('INVALID_OTP')
    return
  }
  loading.value = true
  try {
    emit('verified', await verifyContactChange(props.type, value))
  } catch (err) {
    const errCode = err instanceof ApiError ? err.code : null
    if (errCode === 'CONTACT_TAKEN' || errCode === 'CONTACT_REQUEST_NOT_FOUND') {
      emit('gone', errorMessage(errCode))
    } else if (errCode === 'INVALID_OTP') {
      codeError.value = errorMessage(errCode)
    } else {
      formError.value = errorMessage(errCode)
    }
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <BaseDialog
    :title="isEmail ? 'تأیید ایمیل جدید' : 'تأیید شماره موبایل جدید'"
    icon="check-square"
    :busy="loading"
    @close="emit('close')"
  >
    <form id="contact-verify" class="flex flex-col gap-4" novalidate @submit.prevent="submit">
      <p class="text-sm leading-[1.85] text-text-secondary">
        کد ۶ رقمی ارسال‌شده به <bdi dir="ltr" class="font-bold">{{ shown }}</bdi> را وارد کنید.
        <template v-if="hasCurrent">
          تا پیش از تأیید، {{ isEmail ? 'ایمیل' : 'شماره موبایل' }} فعلی شما معتبر می‌ماند.
        </template>
      </p>
      <ErrorBanner v-if="formError" :message="formError" :retryable="false" />
      <OtpInput v-model="code" :error="codeError" :disabled="loading" />
      <p class="text-xs text-text-muted">
        <template v-if="hours > 0">این درخواست تا {{ toPersianDigits(hours) }} ساعت دیگر معتبر است.</template>
        <template v-else>این درخواست کمتر از یک ساعت دیگر معتبر است.</template>
      </p>
    </form>
    <template #actions>
      <BaseButton variant="secondary" :disabled="loading" @click="emit('close')">انصراف</BaseButton>
      <BaseButton type="submit" form="contact-verify" :loading="loading">تأیید</BaseButton>
    </template>
  </BaseDialog>
</template>
