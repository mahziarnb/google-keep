import type { RouteLocationRaw } from 'vue-router'

import type { IconName } from '../base/AppIcon.vue'

export interface NavItem {
  key: string
  label: string
  icon: IconName
  to: RouteLocationRaw
}

// Fixed menu items (Board, MDrawer mockups). User labels are listed between
// "Notes" and "Archive" once the labels API exists (P7).
export const MAIN_ITEM: NavItem = { key: 'notes', label: 'یادداشت‌ها', icon: 'note', to: { name: 'notes' } }

export const BOTTOM_ITEMS: NavItem[] = [
  { key: 'archive', label: 'آرشیو', icon: 'archive', to: { name: 'archive' } },
  { key: 'trash', label: 'سطل زباله', icon: 'trash', to: { name: 'trash' } },
]
