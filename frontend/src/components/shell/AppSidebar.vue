<script setup lang="ts">
// Side menu (Board mockup). `full`: 248px with labels (desktop, and inside
// the mobile drawer); `rail`: icons only (tablet 768–1024px, or desktop when
// collapsed). The active item has the soft primary background, rounded only
// on its left (inner) side.
//
// Labels (FR-027, FR-028; LabelView and MDrawer mockups): the user's
// labels sit between Notes and Archive, each opening its label view, then
// "Edit labels", which opens the dialog (hosted by AppLayout).
import { computed, onMounted } from 'vue'
import { RouterLink } from 'vue-router'

import AppIcon from '../base/AppIcon.vue'
import { useLabelsStore } from '../../stores/labels'
import { useUiStore } from '../../stores/ui'
import { BOTTOM_ITEMS, MAIN_ITEM, type NavItem } from './navItems'

const props = withDefaults(defineProps<{ variant?: 'full' | 'rail' }>(), { variant: 'full' })
const emit = defineEmits<{ navigate: [] }>()

function itemClass(isActive: boolean): string[] {
  const base =
    'flex h-11 items-center gap-4 text-sm transition-colors focus-visible:outline-2 focus-visible:outline-offset-[-2px] focus-visible:outline-primary'
  const shape =
    props.variant === 'rail'
      ? 'mx-auto w-11 justify-center rounded-full'
      : 'rounded-l-full ps-6 pe-4'
  const state = isActive ? 'bg-primary-soft font-bold text-primary' : 'text-text hover:bg-hover'
  return [base, shape, state]
}

const labels = useLabelsStore()
const ui = useUiStore()
onMounted(() => void labels.load())

const labelItems = computed<NavItem[]>(() =>
  labels.labels.map((l) => ({ key: `label-${l.id}`, label: l.name, icon: 'tag', to: { name: 'label', params: { labelId: l.id } } })),
)
const groups = computed<NavItem[][]>(() => [[MAIN_ITEM], labelItems.value, BOTTOM_ITEMS])

function editLabels(): void {
  ui.labelsDialogOpen = true
  emit('navigate')
}
</script>

<template>
  <nav aria-label="منوی اصلی" class="py-2" :class="variant === 'rail' ? 'w-[72px]' : 'w-[248px]'">
    <template v-for="(group, gi) in groups" :key="gi">
      <div v-if="gi > 0" class="my-2.5 border-t border-border" :class="variant === 'rail' ? 'mx-3' : 'ms-2 me-4'" />
      <p v-if="gi === 1 && variant === 'full'" class="ps-6 pb-1 text-xs font-bold text-text-muted">برچسب‌ها</p>
      <ul class="space-y-0.5" :aria-label="gi === 1 ? 'برچسب‌ها' : undefined">
        <li v-for="item in group" :key="item.key">
          <RouterLink v-slot="{ href, navigate, isExactActive }" :to="item.to" custom>
            <a
              :href="href"
              :class="itemClass(isExactActive)"
              :aria-current="isExactActive ? 'page' : undefined"
              :aria-label="variant === 'rail' ? item.label : undefined"
              :title="variant === 'rail' ? item.label : undefined"
              @click="(e) => { navigate(e); emit('navigate') }"
            >
              <AppIcon :name="item.icon" :size="20" />
              <span v-if="variant === 'full'" class="min-w-0 truncate">{{ item.label }}</span>
            </a>
          </RouterLink>
        </li>
        <li v-if="gi === 1">
          <button
            type="button"
            :class="itemClass(false)"
            class="w-full text-start"
            :aria-label="variant === 'rail' ? 'ویرایش برچسب‌ها' : undefined"
            :title="variant === 'rail' ? 'ویرایش برچسب‌ها' : undefined"
            @click="editLabels"
          >
            <AppIcon name="pencil" :size="20" />
            <span v-if="variant === 'full'">ویرایش برچسب‌ها</span>
          </button>
        </li>
      </ul>
    </template>
  </nav>
</template>
