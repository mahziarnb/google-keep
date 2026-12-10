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
const SearchPage = () => import('../pages/search/SearchPage.vue')

// Archive and trash are placeholders until P7-T06.
export const routes: RouteRecordRaw[] = [
  {
    path: '/',
    component: () => import('../layouts/AppLayout.vue'),
    meta: { requiresAuth: true },
    children: [
      {
        path: '',
        name: 'notes',
        component: () => import('../pages/board/BoardPage.vue'),
        meta: { title: 'یادداشت‌ها', icon: 'note', emptyTitle: 'یادداشت‌هایی که اضافه می‌کنید اینجا نمایش داده می‌شوند' },
      },
      {
        path: 'labels/:labelId',
        name: 'label',
        component: () => import('../pages/labels/LabelPage.vue'),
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
        component: SearchPage,
        meta: { title: 'جست‌وجو', icon: 'search', emptyTitle: 'نتیجه‌ای پیدا نشد' },
      },
    ],
  },
  {
    // A page of its own with a back arrow, no side menu (Profile mockup).
    path: '/profile',
    name: 'profile',
    component: () => import('../pages/profile/ProfilePage.vue'),
    meta: { requiresAuth: true, title: 'پروفایل', icon: 'user' },
  },
  {
    path: '/',
    component: () => import('../layouts/AuthLayout.vue'),
    meta: { guestOnly: true },
    children: [
      { path: 'login', name: 'login', component: () => import('../pages/auth/LoginPage.vue'), meta: { title: 'ورود به حساب' } },
      { path: 'register', name: 'register', component: () => import('../pages/auth/RegisterPage.vue'), meta: { title: 'ساخت حساب جدید' } },
      { path: 'recovery', name: 'recovery', component: () => import('../pages/auth/RecoveryPage.vue'), meta: { title: 'بازیابی رمز عبور' } },
    ],
  },
  {
    path: '/:pathMatch(.*)*',
    redirect: { name: 'notes' },
  },
]
