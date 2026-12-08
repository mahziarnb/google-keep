# ADR-011: کتابخانه‌های بک‌اند و فرانت‌اند

- وضعیت: پذیرفته‌شده
- تاریخ: 2026-12-08

## زمینه

SRS و سند طراحی FastAPI، SQLAlchemy 2 Async، Alembic، PostgreSQL و Vue.js را قطعی کرده‌اند. بقیه انتخاب‌ها با معیار «کمترین پیچیدگی» انجام شده‌اند.

## تصمیم

### زبان‌ها و Runtime

- Python **3.12** و Node **22 LTS**، هر دو با تگ دقیق در Dockerfile.

### بک‌اند

| نیاز | انتخاب | توضیح |
| --- | --- | --- |
| مدیریت وابستگی | `uv` | با `uv.lock` قفل می‌شود |
| وب‌فریم‌ورک | FastAPI + Uvicorn | قطعی در اسناد |
| ORM و Migration | SQLAlchemy 2 Async + Alembic | قطعی در اسناد |
| درایور دیتابیس | `asyncpg` | |
| هش رمز (Argon2id) | `argon2-cffi` | |
| JWT | `PyJWT` | |
| پاک‌سازی Rich Text (XSS) | `nh3` | فهرست مجاز تگ‌ها فقط `b`، `i`، `u`، `h1`، `h2`، `p`، بدون هیچ Attribute |
| پردازش تصویر | `Pillow` | طبق سند طراحی |
| تست | `pytest` + `httpx` | ADR-010 |
| Job زمان‌بندی‌شده | حلقه `asyncio` در سرویس `worker` | ADR-006؛ بدون Celery و Redis |
| ذخیره فایل | `LocalDiskStorage` پشت `StorageService` | ADR-005؛ بدون S3 و MinIO |
| OTP | Mock OTP | طبق SRS؛ OTP واقعی خارج از MVP |

### فرانت‌اند

| نیاز | انتخاب | توضیح |
| --- | --- | --- |
| ابزار ساخت و زبان | Vue 3 + Vite + TypeScript | |
| State و مسیریابی | Pinia + Vue Router | |
| استایل | Tailwind CSS، بدون کتابخانه کامپوننت سنگین | توکن‌های طراحی از Design System (ADR-012) |
| ویرایشگر Rich Text | TipTap | فقط افزونه‌های Bold، Italic، Underline، Heading 1 و 2. Undo و Redo با **Ctrl+Z و Ctrl+Y** (طبق FR-019). هیچ میانبر کیبورد دیگری اضافه نمی‌شود |
| Drag & Drop کارت‌ها | `vuedraggable` (SortableJS) | روی Grid ساده با ستون‌های هم‌عرض؛ در موبایل با لمس طولانی (ADR-012) |
| برش تصویر پروفایل | `vue-advanced-cropper` | |
| IndexedDB (پیش‌نویس محلی) | `idb-keyval` | |
| فونت | Vazirmatn (وزن‌های ۴۰۰، ۵۰۰، ۷۰۰) | Self-host داخل build، نه از CDN |
| تست E2E | Playwright | فقط جریان‌های UC-001 تا UC-006 |
| زبان رابط کاربری | فقط فارسی، بدون i18n | |

### زیرساخت

Docker و Docker Compose، Caddy، PostgreSQL 16.16، GitHub Actions (اختیاری)، monorepo با پوشه‌های `backend/`، `frontend/` و `docs/`.

### صراحتاً حذف‌شده از MVP

Kubernetes، Redis، Celery و هر صف پیام، S3 و MinIO، i18n، مانیتورینگ خارجی، کتابخانه کامپوننت UI سنگین.

## پیامدها

افزودن هر وابستگی جدیدی که در این فهرست نیست، نیاز به دلیل مشخص و تأیید مالک محصول دارد.
