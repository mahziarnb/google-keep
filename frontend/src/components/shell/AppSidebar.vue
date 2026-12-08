<script setup lang="ts">
// Side menu (Board mockup). `full`: 248px with labels (desktop, and inside
// the mobile drawer); `rail`: icons only (tablet 768–1024px, or desktop when
// collapsed). The active item has the soft primary background, rounded only
// on its left (inner) side.
import { RouterLink } from 'vue-router'

import AppIcon from '../base/AppIcon.vue'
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

const groups: NavItem[][] = [[MAIN_ITEM], BOTTOM_ITEMS]
</script>

<template>
  <nav aria-label="منوی اصلی" class="py-2" :class="variant === 'rail' ? 'w-[72px]' : 'w-[248px]'">
    <template v-for="(group, gi) in groups" :key="gi">
      <div v-if="gi > 0" class="my-2.5 border-t border-border" :class="variant === 'rail' ? 'mx-3' : 'ms-2 me-4'" />
      <ul class="space-y-0.5">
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
              <span v-if="variant === 'full'">{{ item.label }}</span>
            </a>
          </RouterLink>
        </li>
      </ul>
    </template>
  </nav>
</template>
