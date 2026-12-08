<script setup lang="ts">
// Placeholder for app pages until their phase builds them. Title and empty
// state come from the route's meta.
import { computed } from 'vue'
import { useRoute } from 'vue-router'

import EmptyState from '../../components/base/EmptyState.vue'

const route = useRoute()
const meta = computed(() => route.meta)
</script>

<template>
  <section>
    <h1 class="sr-only">{{ meta.title }}</h1>
    <EmptyState
      :icon="meta.icon ?? 'note'"
      :title="meta.emptyTitle ?? meta.title ?? ''"
      :description="meta.emptyDescription"
    />
  </section>
</template>
