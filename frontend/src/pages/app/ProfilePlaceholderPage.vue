<script setup lang="ts">
// Profile page placeholder (P4-T05 builds the page). For now it shows the
// signed-in user's name and the logout box of the Profile mockup (FR-006):
// logout ends only this device's session.
import { ref } from 'vue'
import { useRouter } from 'vue-router'

import BaseButton from '../../components/base/BaseButton.vue'
import ErrorBanner from '../../components/base/ErrorBanner.vue'
import { ApiError } from '../../lib/api'
import { errorMessage } from '../../lib/errors.fa'
import { useAuthStore } from '../../stores/auth'

const auth = useAuthStore()
const router = useRouter()
const loading = ref(false)
const error = ref<string | null>(null)

async function logout(): Promise<void> {
  if (loading.value) return
  loading.value = true
  error.value = null
  try {
    await auth.logout()
    await router.replace({ name: 'login' })
  } catch (err) {
    error.value = errorMessage(err instanceof ApiError ? err.code : null)
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <section class="mx-auto flex max-w-[640px] flex-col gap-4">
    <h1 class="text-[22px] font-bold">پروفایل</h1>
    <p v-if="auth.user" class="text-sm text-text-secondary">{{ auth.user.name }}</p>
    <ErrorBanner v-if="error" :message="error" :retryable="false" />
    <div class="flex flex-wrap items-center gap-4 rounded-dialog border border-border bg-surface px-6 py-5">
      <span class="flex-1 text-sm text-text-secondary">خروج فقط از همین دستگاه انجام می‌شود.</span>
      <BaseButton variant="secondary" :loading="loading" @click="logout">خروج از حساب</BaseButton>
    </div>
  </section>
</template>
