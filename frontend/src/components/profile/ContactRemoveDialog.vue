<script setup lang="ts">
// Remove an email or mobile number with the current password (FR-012;
// Dialogs mockup "حذف ایمیل از حساب"). When it is the only verified
// contact (BR-009) the dialog shows "حذف ... ممکن نیست" instead, with no
// password field: a pending request does not count as a second contact.
// The page knows this beforehand (`isLast`); if the server says
// LAST_CONTACT anyway (another tab removed the other one), the dialog
// switches to the same message.
import { computed, ref } from 'vue'

import { ApiError } from '../../lib/api'
import { errorMessage } from '../../lib/errors.fa'
import { errorField, removeContact, type Profile } from '../../lib/profile'
import { displayContact, type ContactType } from '../../lib/validation'
import AppIcon from '../base/AppIcon.vue'
import BaseButton from '../base/BaseButton.vue'
import BaseDialog from '../base/BaseDialog.vue'
import BaseInput from '../base/BaseInput.vue'
import ErrorBanner from '../base/ErrorBanner.vue'

const props = defineProps<{ type: ContactType; value: string; isLast: boolean }>()
const emit = defineEmits<{ close: []; removed: [profile: Profile] }>()

const password = ref('')
const passwordError = ref<string | null>(null)
const formError = ref<string | null>(null)
const loading = ref(false)
const blocked = ref(props.isLast)

const what = computed(() => (props.type === 'EMAIL' ? 'ایمیل' : 'شماره موبایل'))
const shown = computed(() => displayContact(props.type, props.value))

async function submit(): Promise<void> {
  if (loading.value) return
  passwordError.value = formError.value = null
  if (!password.value) {
    passwordError.value = 'رمز عبور فعلی را وارد کنید.'
    return
  }
  loading.value = true
  try {
    emit('removed', await removeContact(props.type, password.value))
  } catch (err) {
    const code = err instanceof ApiError ? err.code : null
    if (code === 'LAST_CONTACT') {
      blocked.value = true
    } else if (err instanceof ApiError && errorField(err.detail) === 'current_password') {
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
  <BaseDialog v-if="blocked" :title="`حذف ${what} ممکن نیست`" icon="alert" tone="danger" @close="emit('close')">
    <div role="alert" class="flex gap-2.5 rounded-control bg-error-bg px-3.5 py-3 text-sm leading-[1.8] text-error">
      <AppIcon name="alert" :size="20" />
      <span>
        حساب شما باید حداقل یک ایمیل یا شماره موبایل تأییدشده داشته باشد. {{ what }} تنها شناسه
        تأییدشده شماست؛ درخواست در انتظار تأیید هم جای آن را نمی‌گیرد.
      </span>
    </div>
    <template #actions>
      <BaseButton @click="emit('close')">متوجه شدم</BaseButton>
    </template>
  </BaseDialog>

  <BaseDialog v-else :title="`حذف ${what} از حساب`" icon="trash" tone="danger" :busy="loading" @close="emit('close')">
    <form id="contact-remove" class="flex flex-col gap-4" novalidate @submit.prevent="submit">
      <p class="text-sm leading-[1.85] text-text-secondary">
        {{ what }} <bdi dir="ltr" class="font-bold">{{ shown }}</bdi> از حساب حذف می‌شود و دیگر برای ورود یا بازیابی رمز
        قابل استفاده نیست.
      </p>
      <ErrorBanner v-if="formError" :message="formError" :retryable="false" />
      <BaseInput
        v-model="password"
        label="رمز عبور فعلی"
        type="password"
        placeholder="••••••••"
        :error="passwordError"
        autocomplete="current-password"
      />
    </form>
    <template #actions>
      <BaseButton variant="secondary" :disabled="loading" @click="emit('close')">انصراف</BaseButton>
      <BaseButton type="submit" form="contact-remove" variant="danger" :loading="loading">حذف {{ what }}</BaseButton>
    </template>
  </BaseDialog>
</template>
