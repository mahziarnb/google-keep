import { mount, flushPromises } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import AppLayout from '../../../layouts/AppLayout.vue'
import { fakeServer, json } from '../../../pages/auth/__tests__/fakeServer'
import { useUiStore } from '../../../stores/ui'
import AppDrawer from '../AppDrawer.vue'
import AppSidebar from '../AppSidebar.vue'

const Blank = defineComponent({ render: () => h('div') })

function makeRouter(): Router {
  return createRouter({
    history: createMemoryHistory(),
    routes: [
      {
        path: '/',
        component: Blank,
        children: [
          { path: '', name: 'notes', component: Blank },
          { path: 'labels/:labelId', name: 'label', component: Blank },
          { path: 'archive', name: 'archive', component: Blank },
          { path: 'trash', name: 'trash', component: Blank },
          { path: 'search', name: 'search', component: Blank },
          { path: 'profile', name: 'profile', component: Blank },
        ],
      },
    ],
  })
}

let pinia: ReturnType<typeof createPinia>
beforeEach(() => {
  pinia = createPinia()
  setActivePinia(pinia)
})

async function mountAt(component: unknown, path: string, props: Record<string, unknown> = {}) {
  const router = makeRouter()
  await router.push(path)
  await router.isReady()
  const wrapper = mount(component as never, {
    props: props as never,
    global: { plugins: [router, pinia] },
    attachTo: document.body,
  })
  return { wrapper, router }
}

describe('AppSidebar', () => {
  it('test_fr028_lists_labels_between_notes_and_archive', async () => {
    fakeServer({
      'GET /api/labels': () =>
        json(200, [
          { id: 'l1', name: 'کار', created_at: '', updated_at: '' },
          { id: 'l2', name: 'سفر', created_at: '', updated_at: '' },
        ]),
    })
    const { wrapper } = await mountAt(AppSidebar, '/labels/l2')
    await flushPromises()
    expect(wrapper.findAll('a').map((a) => a.text())).toEqual(['یادداشت‌ها', 'کار', 'سفر', 'آرشیو', 'سطل زباله'])
    expect(wrapper.find('a[aria-current="page"]').text()).toBe('سفر')
    // "Edit labels" opens the dialog hosted by the layout.
    await wrapper.findAll('button').find((b) => b.text() === 'ویرایش برچسب‌ها')!.trigger('click')
    expect(useUiStore().labelsDialogOpen).toBe(true)
    wrapper.unmount()
  })

  it('lists the menu items in order', async () => {
    const { wrapper } = await mountAt(AppSidebar, '/')
    expect(wrapper.findAll('a').map((a) => a.text())).toEqual(['یادداشت‌ها', 'آرشیو', 'سطل زباله'])
    wrapper.unmount()
  })

  it('highlights only the current page', async () => {
    const { wrapper } = await mountAt(AppSidebar, '/archive')
    const current = wrapper.findAll('a[aria-current="page"]')
    expect(current).toHaveLength(1)
    expect(current[0]!.text()).toBe('آرشیو')
    expect(current[0]!.classes()).toContain('bg-primary-soft')
    wrapper.unmount()
  })

  it('rail shows icons with accessible names only', async () => {
    const { wrapper } = await mountAt(AppSidebar, '/', { variant: 'rail' })
    const links = wrapper.findAll('a')
    expect(links.map((a) => a.text())).toEqual(['', '', ''])
    expect(links.map((a) => a.attributes('aria-label'))).toEqual(['یادداشت‌ها', 'آرشیو', 'سطل زباله'])
    wrapper.unmount()
  })
})

describe('AppDrawer', () => {
  it('opens as a modal dialog, focuses the first link and closes on Esc', async () => {
    const { wrapper } = await mountAt(AppDrawer, '/', { open: true })
    await flushPromises()
    expect(wrapper.find('[role="dialog"]').attributes('aria-modal')).toBe('true')
    expect(document.activeElement?.textContent).toContain('یادداشت‌ها')
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }))
    expect(wrapper.emitted('close')).toHaveLength(1)
    wrapper.unmount()
  })

  it('closes on a tap outside and when an item is chosen', async () => {
    const { wrapper } = await mountAt(AppDrawer, '/', { open: true })
    await wrapper.get('[data-testid="drawer-overlay"]').trigger('click')
    expect(wrapper.emitted('close')).toHaveLength(1)
    await wrapper.findAll('a')[1]!.trigger('click')
    expect(wrapper.emitted('close')).toHaveLength(2)
    wrapper.unmount()
  })

  it('keeps Tab focus inside the drawer', async () => {
    const { wrapper } = await mountAt(AppDrawer, '/', { open: true })
    await flushPromises()
    const links = wrapper.findAll('a')
    ;(links[links.length - 1]!.element as HTMLElement).focus()
    const tab = new KeyboardEvent('keydown', { key: 'Tab', cancelable: true })
    document.dispatchEvent(tab)
    expect(tab.defaultPrevented).toBe(true)
    expect(document.activeElement).toBe(links[0]!.element)
    wrapper.unmount()
  })

  it('renders nothing when closed', async () => {
    const { wrapper } = await mountAt(AppDrawer, '/', { open: false })
    expect(wrapper.find('[role="dialog"]').exists()).toBe(false)
    wrapper.unmount()
  })
})

function setScreenWidth(width: number): void {
  vi.spyOn(window, 'matchMedia').mockImplementation((query: string) => {
    const min = Number(/min-width:\s*(\d+)px/.exec(query)?.[1] ?? 0)
    return {
      matches: width >= min,
      media: query,
      addEventListener: () => {},
      removeEventListener: () => {},
    } as unknown as MediaQueryList
  })
}

afterEach(() => {
  vi.restoreAllMocks()
})

describe('AppLayout', () => {
  it('menu button collapses the side menu to icons on desktop', async () => {
    setScreenWidth(1280)
    const { wrapper } = await mountAt(AppLayout, '/')
    const ui = useUiStore()
    await wrapper.get('button[aria-label="منو"]').trigger('click')
    expect(ui.sidebarCollapsed).toBe(true)
    expect(ui.drawerOpen).toBe(false)
    wrapper.unmount()
  })

  it('menu button opens the drawer below 1024px and closes it on navigation', async () => {
    setScreenWidth(390)
    const { wrapper, router } = await mountAt(AppLayout, '/')
    const ui = useUiStore()
    await wrapper.get('button[aria-label="منو"]').trigger('click')
    expect(ui.drawerOpen).toBe(true)
    await router.push('/trash')
    await flushPromises()
    expect(ui.drawerOpen).toBe(false)
    wrapper.unmount()
  })

  it('Grid/List toggle switches the view mode', async () => {
    const { wrapper } = await mountAt(AppLayout, '/')
    const ui = useUiStore()
    expect(ui.viewMode).toBe('grid')
    await wrapper.get('button[aria-label="نمای فهرستی"][aria-pressed="false"]').trigger('click')
    expect(ui.viewMode).toBe('list')
    wrapper.unmount()
  })

  it('search goes to the search page with the query', async () => {
    const { wrapper, router } = await mountAt(AppLayout, '/')
    await wrapper.get('input[type="search"]').setValue('  خرید  ')
    await wrapper.get('form[role="search"]').trigger('submit')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe('search')
    expect(router.currentRoute.value.query.q).toBe('خرید')
    wrapper.unmount()
  })
})
