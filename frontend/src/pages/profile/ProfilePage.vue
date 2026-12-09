<script setup lang="ts">
// Profile page (P4-T06: FR-009 to FR-013, UC-002; Profile and MProfile
// mockups). A page of its own with a back arrow and no side menu.
// * The name is saved with "ذخیره نام" (BR-001 is checked here first and
//   again on the server).
// * Each contact row offers change (or add) and remove. A change starts a
//   24-hour request; the current contact stays valid until the code is
//   entered, and the waiting request is shown apart in a yellow box with
//   "وارد کردن کد" and "لغو درخواست" (FR-010 to FR-013).
// * Removing the only verified contact is refused (BR-009).
// * The picture (FR-014, P4-T07): choose a JPEG or PNG, crop it to a square,
//   save; or remove it. The file is checked here first (type from its first
//   bytes, 5 MB, 4096 x 4096) and again on the server.
// * Password change (FR-007, P4-T07): a card on desktop, a dialog on mobile.
// * Logout ends only this device's session (FR-006).
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import AppIcon from '../../components/base/AppIcon.vue'
import AppToast from '../../components/base/AppToast.vue'
import BaseDialog from '../../components/base/BaseDialog.vue'
import BaseButton from '../../components/base/BaseButton.vue'
import BaseInput from '../../components/base/BaseInput.vue'
import ErrorBanner from '../../components/base/ErrorBanner.vue'
import PageSpinner from '../../components/base/PageSpinner.vue'
import AvatarCropDialog from '../../components/profile/AvatarCropDialog.vue'
import ContactChangeDialog from '../../components/profile/ContactChangeDialog.vue'
import ContactRemoveDialog from '../../components/profile/ContactRemoveDialog.vue'
import ContactVerifyDialog from '../../components/profile/ContactVerifyDialog.vue'
import PasswordChangeForm from '../../components/profile/PasswordChangeForm.vue'
import { ApiError } from '../../lib/api'
import { checkAvatarFile, deleteAvatar, type AvatarType } from '../../lib/avatarImage'
import { toPersianDigits } from '../../lib/digits'
import { errorMessage } from '../../lib/errors.fa'
import {
  cancelContactChange,
  currentContact,
  fetchProfile,
  hoursLeft,
  pendingContact,
  saveName,
  type Profile,
} from '../../lib/profile'
import { displayContact, validateName, type ContactType } from '../../lib/validation'
import { useAuthStore } from '../../stores/auth'

const CONTACT_TYPES: ContactType[] = ['EMAIL', 'PHONE']
const LABEL: Record<ContactType, string> = { EMAIL: 'ایمیل', PHONE: 'شماره موبایل' }

const auth = useAuthStore()
const router = useRouter()

const profile = ref<Profile | null>(null)
const loadError = ref<string | null>(null)
const loading = ref(false)

const name = ref('')
const nameError = ref<string | null>(null)
const savingName = ref(false)

const cancelling = ref<ContactType | null>(null)
const loggingOut = ref(false)
const logoutError = ref<string | null>(null)

type Dialog = { kind: 'change' | 'verify' | 'remove'; type: ContactType }
const dialog = ref<Dialog | null>(null)

const toast = ref<{ id: number; message: string; tone: 'info' | 'error' } | null>(null)
let toastId = 0

const avatarFailed = ref(false)
const fileInput = ref<HTMLInputElement | null>(null)
const crop = ref<{ src: string; type: AvatarType } | null>(null)
const avatarError = ref<string | null>(null)
const removingAvatar = ref(false)
const passwordDialog = ref(false)
const passwordBusy = ref(false)

/** Largest input side (BR-010); the server checks it too. */
const MAX_INPUT_SIDE = 4096
const initial = computed(() => [...(profile.value?.name.trim() ?? '')][0] ?? '')
const nameChanged = computed(() => profile.value !== null && name.value.trim() !== profile.value.name)

function showToast(message: string, tone: 'info' | 'error' = 'info'): void {
  toast.value = { id: ++toastId, message, tone }
}

/** Show a profile the server sent and keep the signed-in user in step. */
function apply(next: Profile): void {
  const nameEdited = profile.value !== null && name.value.trim() !== profile.value.name
  if (profile.value?.avatar_url !== next.avatar_url) avatarFailed.value = false
  profile.value = next
  if (!nameEdited) name.value = next.name
  auth.updateUser({ name: next.name, email: next.email, phone: next.phone })
}

async function load(): Promise<void> {
  loading.value = true
  loadError.value = null
  try {
    apply(await fetchProfile())
  } catch (err) {
    loadError.value = errorMessage(err instanceof ApiError ? err.code : null)
  } finally {
    loading.value = false
  }
}

async function submitName(): Promise<void> {
  if (savingName.value || !profile.value) return
  nameError.value = null
  const checked = validateName(name.value)
  if (!checked.ok) {
    nameError.value = errorMessage(checked.code)
    return
  }
  savingName.value = true
  try {
    const next = await saveName(checked.value)
    name.value = next.name
    apply(next)
    showToast('نام ذخیره شد.')
  } catch (err) {
    const code = err instanceof ApiError ? err.code : null
    if (code === 'INVALID_NAME') nameError.value = errorMessage(code)
    else showToast(errorMessage(code), 'error')
  } finally {
    savingName.value = false
  }
}

async function cancelRequest(type: ContactType): Promise<void> {
  if (cancelling.value) return
  cancelling.value = type
  try {
    apply(await cancelContactChange(type))
    showToast('درخواست لغو شد.')
  } catch (err) {
    const code = err instanceof ApiError ? err.code : null
    showToast(errorMessage(code), 'error')
    if (code === 'CONTACT_REQUEST_NOT_FOUND') await load()
  } finally {
    cancelling.value = null
  }
}

function onRequested(next: Profile): void {
  const type = dialog.value?.type ?? 'EMAIL'
  apply(next)
  // The code was "sent" (mock OTP, BR-006): ask for it right away.
  dialog.value = { kind: 'verify', type }
}

function onVerified(next: Profile): void {
  const type = dialog.value?.type
  apply(next)
  dialog.value = null
  showToast(type === 'PHONE' ? 'شماره موبایل جدید تأیید شد.' : 'ایمیل جدید تأیید شد.')
}

async function onGone(message: string): Promise<void> {
  dialog.value = null
  showToast(message, 'error')
  await load()
}

function onRemoved(next: Profile): void {
  const type = dialog.value?.type
  apply(next)
  dialog.value = null
  showToast(type === 'PHONE' ? 'شماره موبایل حذف شد.' : 'ایمیل حذف شد.')
}

/** BR-009: the other verified contact is what lets this one go. */
function isLastContact(type: ContactType): boolean {
  return !profile.value || !currentContact(profile.value, type === 'EMAIL' ? 'PHONE' : 'EMAIL')
}

function chooseFile(): void {
  avatarError.value = null
  fileInput.value?.click()
}

function imageSize(src: string): Promise<{ width: number; height: number }> {
  return new Promise((resolve, reject) => {
    const image = new Image()
    image.onload = () => resolve({ width: image.naturalWidth, height: image.naturalHeight })
    image.onerror = () => reject(new Error('not an image'))
    image.src = src
  })
}

function closeCrop(): void {
  if (crop.value) URL.revokeObjectURL(crop.value.src)
  crop.value = null
}

async function onFileChosen(event: Event): Promise<void> {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  input.value = '' // choosing the same file again fires change again
  if (!file) return
  const checked = await checkAvatarFile(file)
  if (!checked.ok) {
    avatarError.value = errorMessage(checked.code)
    return
  }
  const src = URL.createObjectURL(file)
  try {
    const { width, height } = await imageSize(src)
    if (width > MAX_INPUT_SIDE || height > MAX_INPUT_SIDE) {
      URL.revokeObjectURL(src)
      avatarError.value = errorMessage('IMAGE_DIMENSIONS_TOO_LARGE')
      return
    }
  } catch {
    URL.revokeObjectURL(src)
    avatarError.value = errorMessage('INVALID_IMAGE')
    return
  }
  crop.value = { src, type: checked.type }
}

function onAvatarSaved(next: Profile): void {
  apply(next)
  closeCrop()
  showToast('تصویر پروفایل ذخیره شد.')
}

async function removeAvatar(): Promise<void> {
  if (removingAvatar.value) return
  removingAvatar.value = true
  avatarError.value = null
  try {
    await deleteAvatar()
    if (profile.value) apply({ ...profile.value, avatar_url: null })
    showToast('تصویر پروفایل حذف شد.')
  } catch (err) {
    avatarError.value = errorMessage(err instanceof ApiError ? err.code : null)
  } finally {
    removingAvatar.value = false
  }
}

function onPasswordChanged(): void {
  passwordDialog.value = false
  showToast('رمز عبور تغییر کرد. از سایر دستگاه‌ها خارج شدید.')
}

async function logout(): Promise<void> {
  if (loggingOut.value) return
  loggingOut.value = true
  logoutError.value = null
  try {
    await auth.logout()
    await router.replace({ name: 'login' })
  } catch (err) {
    logoutError.value = errorMessage(err instanceof ApiError ? err.code : null)
  } finally {
    loggingOut.value = false
  }
}

onMounted(load)
onBeforeUnmount(closeCrop)
</script>

<template>
  <div class="min-h-screen bg-page">
    <header class="sticky top-0 z-10 flex h-[60px] items-center gap-3 border-b border-border bg-surface px-2 md:px-4">
      <RouterLink
        :to="{ name: 'notes' }"
        aria-label="بازگشت به یادداشت‌ها"
        class="inline-flex size-11 items-center justify-center rounded-full text-text-secondary hover:bg-hover focus-visible:outline-2 focus-visible:outline-primary"
      >
        <AppIcon name="arrow-back" :size="22" />
      </RouterLink>
      <h1 class="text-xl font-bold">پروفایل</h1>
    </header>

    <main class="mx-auto flex max-w-[760px] flex-col gap-4 px-4 pt-4 pb-16 md:gap-5 md:pt-8">
      <PageSpinner v-if="loading && !profile" />
      <ErrorBanner v-else-if="loadError && !profile" :message="loadError" :retrying="loading" @retry="load" />

      <template v-else-if="profile">
        <section class="rounded-dialog border border-border bg-surface p-5 md:p-6" aria-labelledby="account-heading">
          <h2 id="account-heading" class="mb-5 text-lg font-bold max-md:sr-only">اطلاعات حساب</h2>

          <div class="flex items-center gap-5">
            <span
              class="flex size-[72px] shrink-0 items-center justify-center overflow-hidden rounded-full bg-avatar text-[32px] font-bold text-white md:size-24 md:text-[40px]"
            >
              <img
                v-if="profile.avatar_url && !avatarFailed"
                :src="profile.avatar_url"
                alt="تصویر پروفایل"
                class="size-full object-cover"
                @error="avatarFailed = true"
              />
              <span v-else aria-hidden="true">{{ initial }}</span>
            </span>
            <div class="flex min-w-0 flex-col gap-2">
              <div class="flex flex-wrap gap-2">
                <BaseButton variant="secondary" :disabled="removingAvatar" @click="chooseFile">
                  تغییر تصویر
                </BaseButton>
                <BaseButton
                  v-if="profile.avatar_url"
                  variant="ghost"
                  :loading="removingAvatar"
                  @click="removeAvatar"
                >
                  حذف تصویر
                </BaseButton>
              </div>
              <span class="text-xs text-text-muted">
                <span class="max-md:hidden">مربع ۱:۱ | </span>JPG یا PNG | حداکثر ۵ مگابایت
              </span>
              <input
                ref="fileInput"
                type="file"
                accept="image/jpeg,image/png"
                class="hidden"
                data-avatar-input
                @change="onFileChosen"
              />
            </div>
          </div>
          <p v-if="avatarError" role="alert" class="mt-3 text-sm text-error">{{ avatarError }}</p>

          <form class="mt-5 flex flex-wrap items-start gap-3 pb-4" novalidate @submit.prevent="submitName">
            <BaseInput
              v-model="name"
              class="min-w-0 flex-[1_1_260px]"
              label="نام"
              :error="nameError"
              :maxlength="60"
              autocomplete="name"
            />
            <BaseButton type="submit" class="max-md:w-full md:mt-[26px]" :loading="savingName" :disabled="!nameChanged">
              ذخیره نام
            </BaseButton>
          </form>

          <template v-for="type in CONTACT_TYPES" :key="`pending-${type}`">
            <div
              v-if="pendingContact(profile, type)"
              class="mb-4 flex flex-wrap items-center gap-3 rounded-card bg-warning-bg px-4 py-3 text-warning"
              :data-pending="type"
            >
              <AppIcon name="alert" :size="18" class="max-md:hidden" />
              <p class="flex-[1_1_260px] text-sm leading-[1.8]">
                {{ LABEL[type] }} جدید
                <bdi dir="ltr" class="font-bold">{{ displayContact(type, pendingContact(profile, type)!.value) }}</bdi>
                در انتظار تأیید است
                <span class="max-md:hidden">
                  | تا {{ toPersianDigits(Math.max(1, hoursLeft(pendingContact(profile, type)!.expires_at))) }} ساعت دیگر معتبر
                </span>
              </p>
              <div class="flex gap-2">
                <BaseButton :disabled="cancelling !== null" @click="dialog = { kind: 'verify', type }">
                  وارد کردن کد
                </BaseButton>
                <BaseButton variant="ghost" :loading="cancelling === type" @click="cancelRequest(type)">
                  لغو درخواست
                </BaseButton>
              </div>
            </div>
          </template>

          <div
            v-for="type in CONTACT_TYPES"
            :key="type"
            class="flex items-center gap-3 border-t border-border py-4 last:pb-0 md:gap-4"
            :data-contact="type"
          >
            <div class="flex min-w-0 flex-1 flex-col gap-1 md:flex-row md:items-center md:gap-4">
              <span class="shrink-0 text-[13px] text-text-muted md:w-[120px]">{{ LABEL[type] }}</span>
              <span
                v-if="currentContact(profile, type)"
                dir="ltr"
                class="min-w-0 flex-1 text-right text-[15px] break-all"
              >
                {{ displayContact(type, currentContact(profile, type)!) }}
              </span>
              <span v-else class="min-w-0 flex-1 text-sm text-text-muted">ثبت نشده</span>
            </div>
            <div class="flex shrink-0 gap-1 md:gap-2">
              <BaseButton variant="secondary" @click="dialog = { kind: 'change', type }">
                {{ currentContact(profile, type) ? 'تغییر' : 'افزودن' }}
              </BaseButton>
              <BaseButton
                v-if="currentContact(profile, type)"
                variant="ghost"
                class="max-md:px-3"
                @click="dialog = { kind: 'remove', type }"
              >
                حذف
              </BaseButton>
            </div>
          </div>
        </section>

        <section
          class="rounded-dialog border border-border bg-surface p-6 max-md:hidden"
          aria-labelledby="password-heading"
        >
          <h2 id="password-heading" class="mb-1 text-lg font-bold">تغییر رمز عبور</h2>
          <p class="mb-4 text-[13px] text-text-muted">پس از تغییر رمز، از سایر دستگاه‌ها خارج می‌شوید.</p>
          <PasswordChangeForm @changed="onPasswordChanged" />
        </section>

        <BaseButton variant="secondary" block class="md:hidden" @click="passwordDialog = true">
          تغییر رمز عبور
        </BaseButton>

        <section class="flex flex-wrap items-center gap-4 rounded-dialog border border-border bg-surface px-5 py-4 md:px-6 md:py-5">
          <span class="flex-1 text-sm text-text-secondary max-md:hidden">خروج فقط از همین دستگاه انجام می‌شود.</span>
          <ErrorBanner v-if="logoutError" class="w-full" :message="logoutError" :retryable="false" />
          <BaseButton variant="secondary" class="max-md:w-full" :loading="loggingOut" @click="logout">
            <AppIcon name="logout" :size="18" />
            خروج از حساب
          </BaseButton>
        </section>
      </template>
    </main>

    <AvatarCropDialog
      v-if="crop"
      :src="crop.src"
      :type="crop.type"
      @close="closeCrop"
      @saved="onAvatarSaved"
    />

    <BaseDialog
      v-if="passwordDialog"
      title="تغییر رمز عبور"
      icon="pencil"
      :busy="passwordBusy"
      @close="passwordDialog = false"
    >
      <p class="mb-4 text-[13px] text-text-muted">پس از تغییر رمز، از سایر دستگاه‌ها خارج می‌شوید.</p>
      <PasswordChangeForm stacked @changed="onPasswordChanged" @busy="passwordBusy = $event">
        <template #cancel="{ disabled }">
          <BaseButton variant="secondary" :disabled="disabled" @click="passwordDialog = false">انصراف</BaseButton>
        </template>
      </PasswordChangeForm>
    </BaseDialog>

    <template v-if="dialog && profile">
      <ContactChangeDialog
        v-if="dialog.kind === 'change'"
        :type="dialog.type"
        :current="currentContact(profile, dialog.type)"
        @close="dialog = null"
        @requested="onRequested"
      />
      <ContactVerifyDialog
        v-else-if="dialog.kind === 'verify' && pendingContact(profile, dialog.type)"
        :type="dialog.type"
        :pending="pendingContact(profile, dialog.type)!"
        :has-current="currentContact(profile, dialog.type) !== null"
        @close="dialog = null"
        @verified="onVerified"
        @gone="onGone"
      />
      <ContactRemoveDialog
        v-else-if="dialog.kind === 'remove' && currentContact(profile, dialog.type)"
        :type="dialog.type"
        :value="currentContact(profile, dialog.type)!"
        :is-last="isLastContact(dialog.type)"
        @close="dialog = null"
        @removed="onRemoved"
      />
    </template>

    <div class="pointer-events-none fixed inset-x-4 bottom-4 z-40 flex justify-center" aria-live="polite">
      <AppToast
        v-if="toast"
        :key="toast.id"
        class="pointer-events-auto"
        :message="toast.message"
        :tone="toast.tone"
        @close="toast = null"
      />
    </div>
  </div>
</template>
