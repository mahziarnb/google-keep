import type { RouteLocationRaw } from 'vue-router'

import type { IconName } from '../base/AppIcon.vue'

export interface NavItem {
  key: string
  label: string
  icon: IconName
  to: RouteLocationRaw
}

// Fixed menu items (Board, MDrawer mockups). The user's labels are listed
// between "Notes" and "Archive" (AppSidebar, P6-T10).
export const MAIN_ITEM: NavItem = { key: 'notes', label: 'یادداشت‌ها', icon: 'note', to: { name: 'notes' } }

export const BOTTOM_ITEMS: NavItem[] = [
  { key: 'archive', label: 'آرشیو', icon: 'archive', to: { name: 'archive' } },
  { key: 'trash', label: 'سطل زباله', icon: 'trash', to: { name: 'trash' } },
]
