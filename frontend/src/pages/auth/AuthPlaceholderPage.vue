<script setup lang="ts">
// Placeholder for sign-in pages until P3-T13 builds the forms.
import { RouterLink, useRoute } from 'vue-router'

import BrandLogo from '../../components/shell/BrandLogo.vue'

const route = useRoute()
</script>

<template>
  <div>
    <BrandLogo />
    <h1 class="mt-6 text-[22px] font-bold">{{ route.meta.title }}</h1>
    <p class="mt-2 text-sm text-text-muted">این صفحه در مرحله احراز هویت ساخته می‌شود.</p>
    <RouterLink :to="{ name: 'login' }" class="mt-6 inline-block text-sm font-bold text-primary underline">
      بازگشت به ورود
    </RouterLink>
  </div>
</template>
