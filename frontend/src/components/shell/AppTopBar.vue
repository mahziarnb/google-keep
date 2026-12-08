<script setup lang="ts">
// Top bar (Board, MBoard mockups): menu button, logo (hidden on mobile),
// search field, Grid/List toggle and the profile avatar. Search and the
// toggle get their behavior in later phases (FR-021, FR-029).
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import AppIcon from '../base/AppIcon.vue'
import IconButton from '../base/IconButton.vue'
import { useUiStore } from '../../stores/ui'
import BrandLogo from './BrandLogo.vue'

const emit = defineEmits<{ menu: [] }>()
const ui = useUiStore()
const router = useRouter()
const query = ref('')

// Short placeholder on phones (MBoard mockup), full text from 768px up.
const wideQuery = typeof window !== 'undefined' ? window.matchMedia('(min-width: 768px)') : null
const wide = ref(wideQuery?.matches ?? true)
const onWide = (e: MediaQueryListEvent): void => {
  wide.value = e.matches
}
onMounted(() => wideQuery?.addEventListener('change', onWide))
onBeforeUnmount(() => wideQuery?.removeEventListener('change', onWide))

function search(): void {
  const q = query.value.trim()
  void router.push({ name: 'search', query: q ? { q } : {} })
}
</script>

<template>
  <header
    class="sticky top-0 z-30 flex h-16 items-center gap-2 border-b border-border bg-surface px-2 md:gap-4 md:px-4"
  >
    <IconButton icon="menu" label="منو" @click="emit('menu')" />
    <RouterLink
      :to="{ name: 'notes' }"
      class="hidden shrink-0 rounded-control focus-visible:outline-2 focus-visible:outline-primary md:inline-flex"
      aria-label="برگ، صفحه اصلی"
    >
      <BrandLogo />
    </RouterLink>

    <form role="search" class="mx-auto min-w-0 flex-1 md:max-w-[720px]" @submit.prevent="search">
      <label class="relative block">
        <span class="sr-only">جست‌وجو در یادداشت‌ها</span>
        <AppIcon
          name="search"
          :size="20"
          class="pointer-events-none absolute top-1/2 right-4 -translate-y-1/2 text-text-muted"
        />
        <input
          v-model="query"
          type="search"
          :placeholder="wide ? 'جست‌وجو در یادداشت‌ها' : 'جست‌وجو'"
          class="h-12 w-full rounded-control bg-[#edece8] pe-4 ps-12 text-[15px] placeholder:text-text-muted focus-visible:bg-surface focus-visible:outline-2 focus-visible:outline-primary max-md:h-11 max-md:rounded-full"
        />
      </label>
    </form>

    <div class="flex shrink-0 items-center gap-1 md:gap-3">
      <!-- Desktop: two-button segmented toggle; mobile: one button that switches. -->
      <div class="hidden rounded-control border border-border p-0.5 md:flex" role="group" aria-label="نمای یادداشت‌ها">
        <IconButton icon="grid" label="نمای شبکه‌ای" size="sm" :pressed="ui.viewMode === 'grid'" @click="ui.viewMode = 'grid'" />
        <IconButton icon="list" label="نمای فهرستی" size="sm" :pressed="ui.viewMode === 'list'" @click="ui.viewMode = 'list'" />
      </div>
      <IconButton
        class="md:hidden"
        :icon="ui.viewMode === 'grid' ? 'list' : 'grid'"
        :label="ui.viewMode === 'grid' ? 'نمای فهرستی' : 'نمای شبکه‌ای'"
        @click="ui.toggleView()"
      />
      <RouterLink
        :to="{ name: 'profile' }"
        aria-label="پروفایل"
        class="flex size-11 items-center justify-center rounded-full focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
      >
        <span class="flex size-10 items-center justify-center rounded-full bg-avatar text-white">
          <AppIcon name="user" :size="20" />
        </span>
      </RouterLink>
    </div>
  </header>
</template>
