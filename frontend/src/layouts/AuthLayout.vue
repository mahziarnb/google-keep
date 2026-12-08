<script setup lang="ts">
// Layout for sign-in pages (Auth, MLogin mockups): one centered card on the
// page background. The forms arrive with P3-T11.
import { RouterView } from 'vue-router'
</script>

<template>
  <main class="flex min-h-screen items-start justify-center px-4 py-10 md:items-center">
    <div class="w-full max-w-[400px] rounded-dialog border border-border bg-surface p-6 md:p-8">
      <RouterView />
    </div>
  </main>
</template>
