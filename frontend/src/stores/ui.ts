import { defineStore } from 'pinia'
import { ref, watch } from 'vue'

// Shell UI state. The Grid/List choice is kept in localStorage, so it stays
// on this device after a refresh (FR-021 step 1).
export type ViewMode = 'grid' | 'list'

export const VIEW_MODE_KEY = 'barg.viewMode'

function savedViewMode(): ViewMode {
  try {
    return localStorage.getItem(VIEW_MODE_KEY) === 'list' ? 'list' : 'grid'
  } catch {
    return 'grid' // storage blocked (private mode): fall back quietly
  }
}

export const useUiStore = defineStore('ui', () => {
  const viewMode = ref<ViewMode>(savedViewMode())
  watch(viewMode, (mode) => {
    try {
      localStorage.setItem(VIEW_MODE_KEY, mode)
    } catch {
      // Not saved; the choice still applies until the page reloads.
    }
  })
  /** Desktop (>= 1024px): the hamburger shrinks the menu to an icon rail. */
  const sidebarCollapsed = ref(false)
  /** Tablet and mobile (< 1024px): the hamburger opens the drawer. */
  const drawerOpen = ref(false)
  /** The "edit labels" dialog (FR-027), opened from the side menu. */
  const labelsDialogOpen = ref(false)

  function toggleView(): void {
    viewMode.value = viewMode.value === 'grid' ? 'list' : 'grid'
  }

  return { viewMode, sidebarCollapsed, drawerOpen, labelsDialogOpen, toggleView }
})
