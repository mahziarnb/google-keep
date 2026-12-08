import { defineStore } from 'pinia'
import { ref } from 'vue'

// Shell UI state. The Grid/List choice is kept here for the top bar toggle;
// saving it in localStorage (FR-021) arrives with the board (P5).
export type ViewMode = 'grid' | 'list'

export const useUiStore = defineStore('ui', () => {
  const viewMode = ref<ViewMode>('grid')
  /** Desktop (>= 1024px): the hamburger shrinks the menu to an icon rail. */
  const sidebarCollapsed = ref(false)
  /** Tablet and mobile (< 1024px): the hamburger opens the drawer. */
  const drawerOpen = ref(false)

  function toggleView(): void {
    viewMode.value = viewMode.value === 'grid' ? 'list' : 'grid'
  }

  return { viewMode, sidebarCollapsed, drawerOpen, toggleView }
})
