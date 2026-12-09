import type { RouteRecordRaw } from 'vue-router'

import type { IconName } from '../components/base/AppIcon.vue'

declare module 'vue-router' {
  interface RouteMeta {
    /** Page title, also used for document.title. */
    title?: string
    /** Only for signed-in users (default for app pages). */
    requiresAuth?: boolean
    /** Only for guests: signed-in users are sent to the notes page. */
    guestOnly?: boolean
    icon?: IconName
    emptyTitle?: string
    emptyDescription?: string
  }
}

const ShellPlaceholder = () => import('../pages/app/ShellPlaceholderPage.vue')
const AuthPlaceholder = () => import('../pages/auth/AuthPlaceholderPage.vue')

// Pages are placeholders until their phase (P3-T13 registration and
// recovery, P4 profile, P5 board, P7 archive, trash, labels and search).
export const routes: RouteRecordRaw[] = [
  {
    path: '/',
    component: () => import('../layouts/AppLayout.vue'),
    meta: { requiresAuth: true },
    children: [
      {
        path: '',
        name: 'notes',
        component: ShellPlaceholder,
        meta: { title: 'یادداشت‌ها', icon: 'note', emptyTitle: 'یادداشت‌هایی که اضافه می‌کنید اینجا نمایش داده می‌شوند' },
      },
      {
        path: 'labels/:labelId',
        name: 'label',
        component: ShellPlaceholder,
        meta: { title: 'برچسب', icon: 'tag', emptyTitle: 'یادداشتی با این برچسب وجود ندارد' },
      },
      {
        path: 'archive',
        name: 'archive',
        component: ShellPlaceholder,
        meta: {
          title: 'آرشیو',
          icon: 'archive',
          emptyTitle: 'یادداشت‌های آرشیوشده اینجا نمایش داده می‌شوند',
          emptyDescription: 'آرشیو کردن یادداشت آن را از صفحه اصلی پنهان می‌کند، ولی در جست‌وجو و برچسب‌ها پیدا می‌شود.',
        },
      },
      {
        path: 'trash',
        name: 'trash',
        component: ShellPlaceholder,
        meta: { title: 'سطل زباله', icon: 'trash', emptyTitle: 'سطل زباله خالی است' },
      },
      {
        path: 'search',
        name: 'search',
        component: ShellPlaceholder,
        meta: { title: 'جست‌وجو', icon: 'search', emptyTitle: 'نتیجه‌ای پیدا نشد' },
      },
      {
        path: 'profile',
        name: 'profile',
        component: () => import('../pages/app/ProfilePlaceholderPage.vue'),
        meta: { title: 'پروفایل', icon: 'user' },
      },
    ],
  },
  {
    path: '/',
    component: () => import('../layouts/AuthLayout.vue'),
    meta: { guestOnly: true },
    children: [
      { path: 'login', name: 'login', component: () => import('../pages/auth/LoginPage.vue'), meta: { title: 'ورود به حساب' } },
      { path: 'register', name: 'register', component: AuthPlaceholder, meta: { title: 'ساخت حساب جدید' } },
      { path: 'recovery', name: 'recovery', component: AuthPlaceholder, meta: { title: 'بازیابی رمز عبور' } },
    ],
  },
  {
    path: '/:pathMatch(.*)*',
    redirect: { name: 'notes' },
  },
]
