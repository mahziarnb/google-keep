<script setup lang="ts">
// Development-only page for visual review of the shared components (P1-T10).
// The route exists only when import.meta.env.DEV is true, so production
// builds do not contain it.
import { ref } from 'vue'

import AppToast from '../../components/base/AppToast.vue'
import BaseButton from '../../components/base/BaseButton.vue'
import BaseInput from '../../components/base/BaseInput.vue'
import EmptyState from '../../components/base/EmptyState.vue'
import ErrorBanner from '../../components/base/ErrorBanner.vue'
import FieldError from '../../components/base/FieldError.vue'
import IconButton from '../../components/base/IconButton.vue'
import NoteCardSkeleton from '../../components/base/NoteCardSkeleton.vue'
import PageSpinner from '../../components/base/PageSpinner.vue'
import { formatDate, formatDateTime } from '../../lib/date'
import { toLatinDigits, toPersianDigits } from '../../lib/digits'
import { errorMessage } from '../../lib/errors.fa'

const email = ref('')
const password = ref('12345678')
const mobile = ref('۰۹۱۲۳۴۵۶۷۸۹')
const name = ref('')
const pinned = ref(false)
const retrying = ref(false)
const showArchiveToast = ref(true)
const showTrashToast = ref(true)
const showErrorToast = ref(true)
const sample = '2026-12-08T06:54:00Z'

function retry(): void {
  retrying.value = true
  setTimeout(() => (retrying.value = false), 1500)
}
</script>

<template>
  <main class="mx-auto max-w-5xl space-y-8 px-4 py-8 md:px-8">
    <header>
      <h1 class="text-[22px] font-bold">برگ | کامپوننت‌های مشترک</h1>
      <p class="mt-1 text-sm text-text-muted">
        این صفحه فقط برای بازبینی ظاهر است و در نسخه نهایی برنامه وجود ندارد.
      </p>
    </header>

    <section class="rounded-dialog border border-border bg-surface p-6">
      <h2 class="mb-4 text-lg font-bold">دکمه‌ها</h2>
      <div class="flex flex-wrap items-center gap-3">
        <BaseButton>ورود</BaseButton>
        <BaseButton variant="secondary">انصراف</BaseButton>
        <BaseButton variant="ghost">برگرداندن</BaseButton>
        <BaseButton variant="danger">حذف برای همیشه</BaseButton>
      </div>
      <div class="mt-4 flex flex-wrap items-center gap-3">
        <BaseButton loading>ورود</BaseButton>
        <BaseButton variant="secondary" loading>انصراف</BaseButton>
        <BaseButton disabled>ورود</BaseButton>
        <BaseButton variant="secondary" disabled>انصراف</BaseButton>
        <BaseButton variant="danger" disabled>حذف ایمیل</BaseButton>
      </div>
      <div class="mt-4 max-w-sm"><BaseButton block>دریافت کد تأیید</BaseButton></div>

      <h3 class="mt-6 mb-3 text-sm font-bold text-text-secondary">دکمه‌های آیکنی</h3>
      <div class="flex flex-wrap items-center gap-2">
        <IconButton icon="archive" label="آرشیو" />
        <IconButton icon="tag" label="برچسب‌ها" />
        <IconButton icon="trash" label="انتقال به سطل زباله" />
        <IconButton icon="more" label="گزینه‌های بیشتر" />
        <IconButton icon="search" label="جست‌وجو" size="sm" />
        <IconButton icon="note" label="یادداشت‌ها" :pressed="pinned" @click="pinned = !pinned" />
        <IconButton icon="archive" label="آرشیو (غیرفعال)" disabled />
      </div>
    </section>

    <section class="rounded-dialog border border-border bg-surface p-6">
      <h2 class="mb-4 text-lg font-bold">فیلدها</h2>
      <div class="grid gap-5 md:grid-cols-2">
        <BaseInput
          v-model="email"
          label="ایمیل یا شماره موبایل"
          placeholder="example@mail.com"
          ltr
          autocomplete="username"
        />
        <BaseInput
          v-model="password"
          label="رمز عبور"
          type="password"
          error="ایمیل/موبایل یا رمز عبور نادرست است."
        />
        <BaseInput v-model="name" label="نام" placeholder="مثلاً سارا محمدی" hint="۲ تا ۵۰ حرف، بدون عدد" />
        <BaseInput
          v-model="mobile"
          label="شماره موبایل"
          type="tel"
          inputmode="tel"
          ltr
          hint="فقط موبایل ایران، با ۰۹ یا ۹۸۹+"
        />
        <BaseInput label="ایمیل (غیرفعال)" model-value="sara@example.com" ltr disabled />
        <div>
          <p class="mb-1.5 text-[13px] font-medium">خطای زیر فیلد (FieldError)</p>
          <FieldError message="رمز عبور باید حداقل یک حرف انگلیسی داشته باشد." />
        </div>
      </div>
      <p class="mt-4 text-xs text-text-muted" dir="ltr">
        toLatinDigits("{{ mobile }}") = "{{ toLatinDigits(mobile) }}"
      </p>
    </section>

    <section class="rounded-dialog border border-border bg-surface p-6">
      <h2 class="mb-4 text-lg font-bold">خطا، اعلان و بارگذاری</h2>
      <ErrorBanner :message="errorMessage('NETWORK_ERROR')" :retrying="retrying" @retry="retry" />
      <div class="mt-3">
        <ErrorBanner :message="errorMessage('NOTE_EXPIRED')" :retryable="false" />
      </div>

      <div class="mt-6 flex flex-col items-start gap-3">
        <AppToast
          v-if="showArchiveToast"
          message="یادداشت آرشیو شد"
          action-label="برگرداندن"
          :duration="0"
          @close="showArchiveToast = false"
        />
        <AppToast
          v-if="showTrashToast"
          message="یادداشت به سطل زباله منتقل شد"
          :duration="0"
          @close="showTrashToast = false"
        />
        <AppToast
          v-if="showErrorToast"
          tone="error"
          message="حداکثر ۵ تصویر برای هر یادداشت مجاز است."
          :duration="0"
          @close="showErrorToast = false"
        />
      </div>

      <div class="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <NoteCardSkeleton />
        <NoteCardSkeleton :lines="2" />
        <NoteCardSkeleton :lines="4" />
      </div>
      <PageSpinner />
    </section>

    <section class="rounded-dialog border border-border bg-surface">
      <EmptyState
        icon="archive"
        title="یادداشت‌های آرشیوشده اینجا نمایش داده می‌شوند"
        description="آرشیو کردن یادداشت آن را از صفحه اصلی پنهان می‌کند، ولی در جست‌وجو و برچسب‌ها پیدا می‌شود."
      />
    </section>

    <section class="rounded-dialog border border-border bg-surface p-6 text-sm">
      <h2 class="mb-3 text-lg font-bold">تاریخ و ارقام</h2>
      <p>تاریخ: {{ formatDate(sample) }}</p>
      <p>تاریخ و ساعت: {{ formatDateTime(sample) }}</p>
      <p>ارقام: {{ toPersianDigits('2 مورد انجام‌شده | 5 از 50 برچسب') }}</p>
    </section>
  </main>
</template>
