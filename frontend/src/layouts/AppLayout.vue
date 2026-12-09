<script setup lang="ts">
// Signed-in layout (ADR-012 breakpoints):
//   >= 1024px  full side menu (the menu button collapses it to icons)
//   768–1023px icon rail; the menu button opens the drawer
//   < 768px    no side menu; the menu button opens the drawer
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { RouterView, useRoute } from 'vue-router'

import LabelsDialog from '../components/labels/LabelsDialog.vue'
import AppDrawer from '../components/shell/AppDrawer.vue'
import AppSidebar from '../components/shell/AppSidebar.vue'
import AppTopBar from '../components/shell/AppTopBar.vue'
import { useUiStore } from '../stores/ui'

const ui = useUiStore()
const route = useRoute()

const desktopQuery = typeof window !== 'undefined' ? window.matchMedia('(min-width: 1024px)') : null
const isDesktop = ref(desktopQuery?.matches ?? true)
function onMedia(e: MediaQueryListEvent): void {
  isDesktop.value = e.matches
  if (e.matches) ui.drawerOpen = false
}
onMounted(() => desktopQuery?.addEventListener('change', onMedia))
onBeforeUnmount(() => desktopQuery?.removeEventListener('change', onMedia))

function onMenu(): void {
  if (isDesktop.value) ui.sidebarCollapsed = !ui.sidebarCollapsed
  else ui.drawerOpen = true
}

watch(() => route.fullPath, () => (ui.drawerOpen = false))
</script>

<template>
  <div class="min-h-screen">
    <AppTopBar @menu="onMenu" />
    <div class="flex">
      <aside class="sticky top-16 hidden h-[calc(100vh-4rem)] shrink-0 overflow-y-auto md:block">
        <AppSidebar class="lg:hidden" variant="rail" />
        <AppSidebar class="max-lg:hidden" :variant="ui.sidebarCollapsed ? 'rail' : 'full'" />
      </aside>
      <main class="min-w-0 flex-1 px-3 py-4 md:px-6 md:py-6">
        <RouterView />
      </main>
    </div>
    <AppDrawer :open="ui.drawerOpen" @close="ui.drawerOpen = false" />
    <LabelsDialog v-if="ui.labelsDialogOpen" @close="ui.labelsDialogOpen = false" />
  </div>
</template>
