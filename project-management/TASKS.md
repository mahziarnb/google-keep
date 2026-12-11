# TASKS — تنها منبع وضعیت تسک‌ها

> این فایل **تنها منبع معتبر وضعیت** تسک‌هاست. وضعیت فقط طبق قوانین `PROJECT-CONTROL.md` تغییر می‌کند. `APPROVED` را فقط مالک محصول پس از بازبینی و Merge ثبت می‌کند.

**وضعیت‌ها:** `NOT STARTED` · `IN PROGRESS` · `BLOCKED` · `REVIEW REQUIRED` · `APPROVED` · `REJECTED` · `CANCELLED`  
**اندازه:** S، M، L (بدون تخمین زمانی؛ هر L پیش از شروع برای تقسیم بررسی می‌شود)  
**مسئول پیش‌فرض:** اجرا: Claude | بازبینی، تأیید و Merge: Abbas

## خلاصه وضعیت

| شناسه | عنوان | فاز | اولویت | اندازه | وضعیت | وابستگی‌ها |
| --- | --- | --- | --- | --- | --- | --- |
| P0-T01 | سیستم کنترل پروژه، نقشه راه و اسکیل کار | P0 | بالا | M | `APPROVED` | — |
| P0-T02 | یکسان‌سازی پایان خط با `.gitattributes` | P0 | متوسط | S | `APPROVED` | P0-T01 |
| P0-T03 | نسخه Markdown فقط‌خواندنی از SRS | P0 | پایین | S | `APPROVED` | P0-T01 |
| P1-T01 | اسکلت بک‌اند FastAPI | P1 | بالا | M | `APPROVED` | P0-T01 |
| P1-T02 | اسکلت فرانت‌اند Vue | P1 | بالا | M | `APPROVED` | P0-T01 |
| P1-T03 | Docker Compose پایه و Development | P1 | بالا | M | `APPROVED` | P1-T01، P1-T02 |
| P1-T04 | Caddy و راهنمای Development | P1 | بالا | S | `APPROVED` | P1-T03 |
| P1-T05 | هسته مشترک بک‌اند: خطا، CSRF و نرمال‌سازی | P1 | بالا | M | `APPROVED` | P1-T01 |
| P1-T06 | زیرساخت تست بک‌اند | P1 | بالا | S | `APPROVED` | P1-T03 |
| P1-T07 | Rate Limiter درون‌حافظه‌ای | P1 | متوسط | S | `APPROVED` | P1-T05 |
| P1-T08 | StorageService | P1 | بالا | S | `APPROVED` | P1-T01 |
| P1-T09 | اسکلت Worker | P1 | بالا | M | `APPROVED` | P1-T03 |
| P1-T10 | کامپوننت‌های مشترک و الگوهای حالت | P1 | بالا | M | `APPROVED` | P1-T02 |
| P1-T11 | پوسته برنامه (AppShell) | P1 | متوسط | M | `APPROVED` | P1-T10 |
| P1-T12 | Compose Production و ایمیج Caddy با فرانت‌اند | P1 | متوسط | S | `APPROVED` | P1-T04، P1-T11 |
| P1-T13 | CI در GitHub Actions | P1 | متوسط | S | `APPROVED` | P1-T06، P1-T02 |
| P2-T01 | Migration اولیه از DDL | P2 | بالا | M | `APPROVED` | P1-T03، P1-T06 |
| P2-T02 | تست انطباق اسکیمای دیتابیس | P2 | بالا | S | `APPROVED` | P2-T01 |
| P2-T03 | مدل‌های SQLAlchemy | P2 | بالا | S | `APPROVED` | P2-T01 |
| P3-T01 | قوانین اعتبارسنجی و نرمال‌سازی شناسه‌ها | P3 | بالا | S | `APPROVED` | P2-T03 |
| P3-T02 | هش رمز، JWT و کوکی‌ها | P3 | بالا | S | `APPROVED` | P1-T05 |
| P3-T03 | شروع و ویرایش ثبت‌نام موقت (API) | P3 | بالا | M | `APPROVED` | P3-T01 |
| P3-T04 | تأیید Mock OTP و تعیین رمز (API) | P3 | بالا | M | `APPROVED` | P3-T03، P3-T02 |
| P3-T05 | ورود و ساخت نشست (API) | P3 | بالا | M | `APPROVED` | P3-T04 |
| P3-T06 | اعتبارسنجی نشست در هر درخواست | P3 | بالا | S | `APPROVED` | P3-T05 |
| P3-T07 | چرخش Refresh Token و تشخیص استفاده مجدد | P3 | بالا | M | `APPROVED` | P3-T06 |
| P3-T08 | خروج و تغییر رمز (API) | P3 | بالا | S | `APPROVED` | P3-T07 |
| P3-T09 | بازیابی رمز عبور (API) | P3 | بالا | S | `APPROVED` | P3-T07 |
| P3-T10 | اعمال Rate Limit روی Endpointهای حساس | P3 | بالا | S | `APPROVED` | P1-T07، P3-T09 |
| P3-T11 | صفحات احراز هویت (فرانت‌اند) — تقسیم‌شده به P3-T12 و P3-T13 | P3 | بالا | L | `CANCELLED` | P3-T10، P1-T11 |
| P3-T12 | نشست، ورود و خروج (فرانت‌اند) | P3 | بالا | M | `APPROVED` | P3-T10، P1-T11 |
| P3-T13 | ثبت‌نام و بازیابی رمز (فرانت‌اند) | P3 | بالا | M | `APPROVED` | P3-T12 |
| P4-T01 | مشاهده پروفایل و ویرایش نام (API) | P4 | بالا | S | `APPROVED` | P3-T06 |
| P4-T02 | درخواست تغییر ایمیل و موبایل (API) | P4 | بالا | M | `APPROVED` | P4-T01 |
| P4-T03 | حذف ایمیل یا موبایل (API) | P4 | بالا | S | `APPROVED` | P4-T02 |
| P4-T04 | تصویر پروفایل (API) | P4 | بالا | M | `APPROVED` | P4-T01، P1-T08 |
| P4-T05 | صفحه پروفایل و دیالوگ‌ها (فرانت‌اند) — تقسیم‌شده به P4-T06 و P4-T07 | P4 | بالا | L | `CANCELLED` | P4-T03، P4-T04، P3-T13 |
| P4-T06 | صفحه پروفایل، نام و شناسه‌های تماس (فرانت‌اند) | P4 | بالا | M | `APPROVED` | P4-T03، P3-T13 |
| P4-T07 | تصویر پروفایل و تغییر رمز (فرانت‌اند) | P4 | بالا | M | `APPROVED` | P4-T04، P4-T06 |
| P5-T01 | ایجاد، خواندن و فهرست یادداشت‌ها (API) | P5 | بالا | M | `APPROVED` | P3-T06 |
| P5-T02 | ویرایش با Optimistic Locking و ماتریس ۴.۶ | P5 | بالا | M | `APPROVED` | P5-T01 |
| P5-T03 | پاک‌سازی Rich Text | P5 | بالا | S | `APPROVED` | P5-T01 |
| P5-T04 | تاریخچه نسخه‌ها (API) | P5 | متوسط | M | `APPROVED` | P5-T02 |
| P5-T05 | ترتیب دستی، پین و برداشتن پین (API) | P5 | بالا | S | `APPROVED` | P5-T02 |
| P5-T06 | بورد یادداشت‌ها (فرانت‌اند) | P5 | بالا | L | `CANCELLED` | P5-T05، P1-T11 |
| P5-T07 | ویرایشگر متنی، ذخیره خودکار و تعارض (فرانت‌اند) | P5 | بالا | L | `CANCELLED` | P5-T03، P5-T02، P1-T10 |
| P5-T08 | دیالوگ تاریخچه نسخه‌ها (فرانت‌اند) | P5 | متوسط | S | `APPROVED` | P5-T04، P5-T11 |
| P5-T09 | بورد و کارت‌ها (فرانت‌اند) | P5 | بالا | M | `APPROVED` | P5-T05، P1-T11 |
| P5-T10 | جابه‌جایی کارت‌ها (فرانت‌اند) | P5 | بالا | M | `APPROVED` | P5-T09 |
| P5-T11 | ویرایشگر متنی و ذخیره خودکار (فرانت‌اند) | P5 | بالا | M | `APPROVED` | P5-T09، P5-T02، P5-T03، P1-T10 |
| P5-T12 | پیش‌نویس آفلاین و تعارض (فرانت‌اند) | P5 | بالا | M | `APPROVED` | P5-T11 |
| P6-T01 | چک‌لیست (API) | P6 | بالا | M | `APPROVED` | P5-T02 |
| P6-T02 | تبدیل نوع یادداشت (API) | P6 | بالا | S | `APPROVED` | P6-T01 |
| P6-T03 | تصاویر یادداشت (API) | P6 | بالا | M | `APPROVED` | P5-T02، P1-T08 |
| P6-T04 | رنگ یادداشت (API) | P6 | متوسط | S | `APPROVED` | P5-T02 |
| P6-T05 | برچسب‌ها (API) | P6 | بالا | S | `APPROVED` | P3-T06 |
| P6-T06 | تخصیص برچسب و هشتگ (API) | P6 | بالا | S | `APPROVED` | P6-T05، P5-T01 |
| P6-T07 | کپی یادداشت (API) | P6 | متوسط | S | `APPROVED` | P6-T01، P6-T03، P6-T06 |
| P6-T08 | ویرایشگر چک‌لیست و تبدیل (فرانت‌اند) | P6 | بالا | M | `APPROVED` | P6-T02، P5-T11 |
| P6-T09 | تصاویر یادداشت (فرانت‌اند) | P6 | بالا | M | `APPROVED` | P6-T03، P5-T11 |
| P6-T10 | رنگ، برچسب‌ها، هشتگ و نمای برچسب (فرانت‌اند) | P6 | بالا | M | `APPROVED` | P6-T06، P6-T04، P6-T07، P5-T09 |
| P6-T11 | چیدمان شبکه‌ای تصاویر روی کارت (فرانت‌اند) | P6 | متوسط | S | `APPROVED` | P6-T09 |
| P7-T01 | جست‌وجو و فیلتر (API) | P7 | بالا | M | `APPROVED` | P6-T06 |
| P7-T02 | آرشیو و خروج از آرشیو (API) | P7 | بالا | S | `APPROVED` | P5-T05 |
| P7-T03 | سطل زباله، بازیابی و حذف دائمی (API) | P7 | بالا | M | `APPROVED` | P7-T02، P6-T03 |
| P7-T04 | Jobهای Worker | P7 | بالا | M | `APPROVED` | P7-T03، P1-T09 |
| P7-T05 | صفحه جست‌وجو و فیلترها (فرانت‌اند) | P7 | بالا | M | `APPROVED` | P7-T01، P6-T10 |
| P7-T06 | آرشیو و سطل زباله (فرانت‌اند) | P7 | بالا | M | `APPROVED` | P7-T03، P5-T09 |
| P8-T01 | تست‌های End-to-End | P8 | بالا | M | `APPROVED` | P7-T06، P7-T05، P4-T07 |
| P8-T02 | بررسی امنیت | P8 | بالا | M | `APPROVED` | P8-T01 |
| P8-T03 | Responsive، مرورگرها و دسترس‌پذیری پایه | P8 | بالا | M | `APPROVED` | P8-T01 |
| P8-T04 | تکمیل ماتریس ردیابی و رفع نواقص | P8 | بالا | M | `APPROVED` | P8-T02، P8-T03 |
| P8-T05 | داده نمونه برای دمو | P8 | پایین | S | `APPROVED` | P8-T04 |
| P9-T01 | اسکریپت‌های Backup و Restore | P9 | بالا | M | `APPROVED` | P8-T04، P1-T12 |
| P9-T02 | آزمون Production روی کامپیوتر شخصی | P9 | بالا | S | `APPROVED` | P9-T01 |
| P9-T03 | Runbook استقرار روی VPS | P9 | متوسط | S | `APPROVED` | P9-T02 |
| P9-T04 | انتشار MVP | P9 | بالا | S | `APPROVED` | P9-T03 |
| UI-T01 | رفع مشکلات ظاهری و Responsive پس از MVP | پس از MVP | متوسط | S | `APPROVED` | P9-T04 |
| DOC-T01 | README ریشه مخزن | پس از MVP | متوسط | S | `REVIEW REQUIRED` | P9-T04 |
| BUG-T01 | برچسب‌های حساب قبلی پس از تعویض حساب در همان مرورگر | پس از MVP | بالا | S | `REVIEW REQUIRED` | P9-T04 |

## فاز P0: مستندات و کنترل پروژه

### P0-T01: سیستم کنترل پروژه، نقشه راه و اسکیل کار

- **وضعیت:** `APPROVED`
- **یادداشت وضعیت:** با PR شماره ۱ (Merge commit `96a90ec`) وارد `main` شد.
- **توضیح:** نوشتن فایل‌های `project-management/`، اسکیل `keep-project-workflow` و افزودن خط الزامی به ابتدای `CLAUDE.md`.
- **فاز:** P0، مستندات و کنترل پروژه
- **اولویت:** بالا | **اندازه:** M
- **وابستگی‌ها:** —
- **نیازمندی‌های مرتبط:** —
- **فایل‌های مرتبط:** project-management/*، `.claude/skills/keep-project-workflow/SKILL.md`، `CLAUDE.md`
- **معیار پذیرش:**
  - همه فایل‌های بند ۸ پرامپت ساخته شده‌اند
  - هر FR، BR و NFR حداقل به یک تسک نگاشت شده
  - اسکیل قوانین بندهای ۳ تا ۷ را پوشش می‌دهد
- **تست‌ها:**
  - بازبینی دستی توسط مالک محصول
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge + تأیید محتوا
- **تاریخچه:**
  - 2026-12-08 — `NOT STARTED` → `REVIEW REQUIRED` — پیش‌نویس‌ها و اصلاحات بازبینی مالک محصول آماده شد.
  - 2026-12-08 — `REVIEW REQUIRED` → `APPROVED` — مالک محصول PR شماره ۱ را Merge و تأیید کرد (ثبت به دستور مالک محصول).

### P0-T02: یکسان‌سازی پایان خط با `.gitattributes`

- **وضعیت:** `APPROVED`
- **توضیح:** افزودن `.gitattributes` با `* text=auto eol=lf` (و استثنای فایل‌های باینری) تا اختلاف CRLF و LF بین ویندوز و محیط لینوکسی از بین برود.
- **فاز:** P0، مستندات و کنترل پروژه
- **اولویت:** متوسط | **اندازه:** S
- **وابستگی‌ها:** P0-T01
- **نیازمندی‌های مرتبط:** —
- **فایل‌های مرتبط:** `.gitattributes`
- **معیار پذیرش:**
  - `git status` روی ویندوز و لینوکس فایل تغییریافته کاذب نشان ندهد
- **تست‌ها:**
  - بررسی دستی `git status` در دو محیط
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-08 — `NOT STARTED` → `IN PROGRESS` — شروع با اجازه مالک محصول.
  - 2026-12-08 — `IN PROGRESS` → `REVIEW REQUIRED` — فایل `.gitattributes` اضافه و Renormalize انجام شد.
  - 2026-12-08 — `REVIEW REQUIRED` → `APPROVED` — مالک محصول PR شماره ۲ را Merge کرد (Merge commit `5f91a07`، ثبت به دستور مالک محصول).

### P0-T03: نسخه Markdown فقط‌خواندنی از SRS

- **وضعیت:** `APPROVED`
- **توضیح:** تبدیل SRS به `docs/srs/NoteApp_MVP_SRS_v1.2.md` بدون تغییر متن، برای ارجاع دقیق به شماره بندها. فایل Word مرجع اصلی می‌ماند.
- **فاز:** P0، مستندات و کنترل پروژه
- **اولویت:** پایین | **اندازه:** S
- **وابستگی‌ها:** P0-T01
- **نیازمندی‌های مرتبط:** —
- **فایل‌های مرتبط:** `docs/srs/`
- **معیار پذیرش:**
  - همه FR، NFR، BR و UCها در فایل Markdown هست
  - در سرآیند فایل ذکر شده که مرجع اصلی فایل Word است
- **تست‌ها:**
  - مقایسه شمارش FR/BR/NFR/UC با فایل Word
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge + تصمیم D-04 (اگر گزینه «ب» انتخاب شود، مالک محصول تسک را `CANCELLED` می‌کند)
- **تاریخچه:**
  - 2026-12-08 — `NOT STARTED` → `IN PROGRESS` — تصمیم D-04 گزینه «الف» (A-20) و اجازه مالک محصول.
  - 2026-12-08 — `IN PROGRESS` → `REVIEW REQUIRED` — `docs/srs/NoteApp_MVP_SRS_v1.2.md` ساخته شد؛ شمارش ۳۳ FR، ۱۱ NFR، ۲۵ BR و ۶ UC با فایل Word یکی است.
  - 2026-12-08 — `REVIEW REQUIRED` → `APPROVED` — مالک محصول PR شماره ۳ را Merge و تأیید کرد (Merge commit `1f2423c`، ثبت به دستور مالک محصول).

## فاز P1: زیرساخت و اسکلت

### P1-T01: اسکلت بک‌اند FastAPI

- **وضعیت:** `APPROVED`
- **توضیح:** پروژه `uv` با Python 3.12، App Factory، تنظیمات از Environment Variables با Fail-fast برای Secretها، روتر `/api`، Endpoint `/api/health` با `SELECT 1`، Dockerfile چندمرحله‌ای.
- **فاز:** P1، زیرساخت و اسکلت
- **اولویت:** بالا | **اندازه:** M
- **وابستگی‌ها:** P0-T01
- **نیازمندی‌های مرتبط:** NFR-002، ADR-001، ADR-002، ADR-008
- **فایل‌های مرتبط:** `backend/`
- **معیار پذیرش:**
  - `/api/health` در صورت سالم بودن دیتابیس ۲۰۰ و در غیر این صورت ۵۰۳ می‌دهد
  - با Secret خالی یا پیش‌فرض در حالت Production برنامه بالا نمی‌آید
  - `/api/docs` فقط در Development فعال است
- **تست‌ها:**
  - `test_health_ok`، `test_health_db_down`
  - `test_settings_fail_fast_prod`
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-08 — `NOT STARTED` → `IN PROGRESS` — عبور از دروازه G0 و شروع فاز P1 با تأیید مالک محصول.
  - 2026-12-08 — `IN PROGRESS` → `REVIEW REQUIRED` — اسکلت `backend/` با App Factory، تنظیمات Fail-fast، `/api/health` و Dockerfile ساخته شد؛ ۲۶ تست روی PostgreSQL 16.16 سبز است.
  - 2026-12-08 — `REVIEW REQUIRED` → `APPROVED` — مالک محصول PR شماره ۴ را Merge کرد (Merge commit `9417798`، ثبت به دستور مالک محصول).

### P1-T02: اسکلت فرانت‌اند Vue

- **وضعیت:** `APPROVED`
- **توضیح:** Vue 3 + Vite + TypeScript + Pinia + Vue Router + Tailwind، چیدمان `dir=rtl`، فونت Vazirmatn به‌صورت Self-host، توکن‌های رنگ و پالت ۱۲ رنگ در پیکربندی Tailwind.
- **فاز:** P1، زیرساخت و اسکلت
- **اولویت:** بالا | **اندازه:** M
- **وابستگی‌ها:** P0-T01
- **نیازمندی‌های مرتبط:** NFR-008، ADR-011، ADR-012
- **فایل‌های مرتبط:** `frontend/`
- **معیار پذیرش:**
  - `vite build` و `vue-tsc` بدون خطا
  - صفحه خالی RTL با فونت Vazirmatn و بدون درخواست به CDN بارگذاری می‌شود
- **تست‌ها:**
  - `vue-tsc --noEmit`
  - `vite build`
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-08 — `NOT STARTED` → `IN PROGRESS` — شروع با اجازه مالک محصول پس از Merge شدن P1-T01.
  - 2026-12-08 — `IN PROGRESS` → `REVIEW REQUIRED` — اسکلت `frontend/` ساخته شد؛ `vue-tsc --noEmit` و `vite build` روی Node 22 بدون خطا، صفحه RTL با Vazirmatn محلی و بدون درخواست به میزبان دیگر بارگذاری شد.
  - 2026-12-08 — `REVIEW REQUIRED` → `APPROVED` — مالک محصول PR شماره ۵ را Merge کرد (Merge commit `8f07bd5`، ثبت به دستور مالک محصول).

### P1-T03: Docker Compose پایه و Development

- **وضعیت:** `APPROVED`
- **توضیح:** `compose.yaml` و `compose.dev.yaml` با سرویس‌های db (`postgres:16.16` و اسکریپت init نقش بدون Superuser)، api، worker، migrate، web و proxy؛ Volumeها، Healthcheckها و ترتیب `depends_on`؛ `.env.example`.
- **فاز:** P1، زیرساخت و اسکلت
- **اولویت:** بالا | **اندازه:** M
- **وابستگی‌ها:** P1-T01، P1-T02
- **نیازمندی‌های مرتبط:** ADR-001، ADR-002، ADR-004، ADR-008
- **فایل‌های مرتبط:** `compose.yaml`، `compose.dev.yaml`، `.env.example`، `docker/db/init/`
- **معیار پذیرش:**
  - `docker compose up` همه سرویس‌ها را Healthy بالا می‌آورد
  - شکست عمدی migrate مانع بالا آمدن api و worker می‌شود
  - api با نقش بدون Superuser وصل می‌شود
- **تست‌ها:**
  - اجرای دستی Compose و چک‌لیست ثبت‌شده در گزارش
  - `test_db_role_not_superuser`
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-08 — `NOT STARTED` → `IN PROGRESS` — شروع با اجازه مالک محصول پس از Merge شدن P1-T02؛ پورت میزبان دیتابیس طبق انتخاب مالک محصول قابل تنظیم شد (A-22، ADR-014).
  - 2026-12-08 — `IN PROGRESS` → `REVIEW REQUIRED` — همه سرویس‌ها Healthy یا Completed بالا آمدند؛ `/api/health` از پشت Caddy ۲۰۰ داد؛ شکست عمدی migrate مانع بالا آمدن api و worker شد؛ `test_db_role_not_superuser` و ۲۷ تست بک‌اند سبز. migrate و worker تا P2-T01 و P1-T09 جایگزین موقت دارند.
  - 2026-12-08 — `REVIEW REQUIRED` → `APPROVED` — مالک محصول PR شماره ۶ را Merge کرد (Merge commit `f5c5020`، ثبت به دستور مالک محصول).

### P1-T04: Caddy و راهنمای Development

- **وضعیت:** `APPROVED`
- **توضیح:** Caddyfile با `handle /api/*` بدون حذف پیشوند، HTTPS محلی، Volumeهای `/data` و `/config`، هدرهای امنیتی، پاسخ ۵۰۳ نگهداری؛ نوشتن `docs/dev-setup.md` شامل روش Trust کردن گواهی محلی در ویندوز، macOS و Firefox.
- **فاز:** P1، زیرساخت و اسکلت
- **اولویت:** بالا | **اندازه:** S
- **وابستگی‌ها:** P1-T03
- **نیازمندی‌های مرتبط:** NFR-002، ADR-003
- **فایل‌های مرتبط:** `docker/caddy/`، `docs/dev-setup.md`
- **معیار پذیرش:**
  - `https://localhost` بدون هشدار گواهی (پس از Trust) باز می‌شود
  - `/api/health` از پشت Caddy با همان مسیر به FastAPI می‌رسد
  - هیچ مسیری فایل‌های Storage را سرو نمی‌کند
- **تست‌ها:**
  - اجرای دستی و ثبت در گزارش
  - `curl` هدرهای امنیتی
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-08 — `NOT STARTED` → `IN PROGRESS` — شروع با اجازه مالک محصول پس از Merge شدن P1-T03.
  - 2026-12-08 — `IN PROGRESS` → `REVIEW REQUIRED` — Caddyfile با `handle /api/*`، هدرهای امنیتی، پاسخ ۵۰۳ نگهداری و `--proxy-headers` با آدرس ثابت proxy؛ `docs/dev-setup.md` نوشته شد. گواهی با CA محلی معتبر است؛ Trust کردن آن در مرورگر کار دستی مالک محصول است.
  - 2026-12-08 — بررسی دستی مالک محصول: https://localhost پس از نصب گواهی بدون هشدار باز شد.
  - 2026-12-08 — `REVIEW REQUIRED` → `APPROVED` — مالک محصول PR شماره ۷ را Merge کرد (Merge commit `38809b7`، ثبت به دستور مالک محصول).

### P1-T05: هسته مشترک بک‌اند: خطا، CSRF و نرمال‌سازی

- **وضعیت:** `APPROVED`
- **توضیح:** قالب خطای `{code, detail}`، بررسی هدر `Origin` و `Content-Type` برای درخواست‌های تغییردهنده (سند طراحی ۳.۲)، تبدیل ارقام فارسی و عربی به لاتین، Session دیتابیس Async.
- **فاز:** P1، زیرساخت و اسکلت
- **اولویت:** بالا | **اندازه:** M
- **وابستگی‌ها:** P1-T01
- **نیازمندی‌های مرتبط:** ADR-013، NFR-002
- **فایل‌های مرتبط:** `backend/app/core/`
- **معیار پذیرش:**
  - درخواست POST بدون Origin یا با Origin متفاوت ← `403 ORIGIN_MISMATCH`
  - Content-Type نامجاز ← `415`
  - همه خطاها قالب یکسان دارند
- **تست‌ها:**
  - `test_origin_mismatch_403`
  - `test_content_type_415`
  - `test_error_format`
  - `test_normalize_digits`
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-08 — `NOT STARTED` → `IN PROGRESS` — شروع با اجازه مالک محصول پس از Merge شدن P1-T04.
  - 2026-12-08 — `IN PROGRESS` → `REVIEW REQUIRED` — `backend/app/core/` (قالب خطا، بررسی Origin و Content-Type، تبدیل ارقام) و Session دیتابیس Async؛ ۵۶ تست بک‌اند روی PostgreSQL 16.16 سبز؛ در Compose از پشت Caddy پاسخ‌های ۴۰۳ و ۴۱۵ بررسی شد.
  - 2026-12-08 — `REVIEW REQUIRED` → `APPROVED` — مالک محصول PR شماره ۸ را Merge کرد (Merge commit `9851c02`، ثبت به دستور مالک محصول).

### P1-T06: زیرساخت تست بک‌اند

- **وضعیت:** `APPROVED`
- **توضیح:** `pytest` + `httpx` روی PostgreSQL واقعی `16.16`، Fixture دیتابیس تمیز برای هر تست، اسکریپت `make check` (یا معادل) برای lint، Type check و تست.
- **فاز:** P1، زیرساخت و اسکلت
- **اولویت:** بالا | **اندازه:** S
- **وابستگی‌ها:** P1-T03
- **نیازمندی‌های مرتبط:** ADR-010
- **فایل‌های مرتبط:** `backend/tests/conftest.py`، `Makefile` یا `scripts/check`
- **معیار پذیرش:**
  - یک دستور همه بررسی‌ها را اجرا می‌کند
  - تست‌ها روی SQLite اجرا نمی‌شوند
- **تست‌ها:**
  - `test_smoke_db_connection`
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-08 — `NOT STARTED` → `IN PROGRESS` — شروع با اجازه مالک محصول پس از Merge شدن P1-T05؛ افزودن `ruff` و `mypy` با تأیید مالک محصول (A-23، A-24).
  - 2026-12-08 — `IN PROGRESS` → `REVIEW REQUIRED` — `scripts/check` همه بررسی‌ها را با یک دستور اجرا می‌کند: ruff، mypy، pytest روی PostgreSQL 16.16 موقت و جدا، و vue-tsc و build فرانت‌اند. هر تست در تراکنشی اجرا می‌شود که در پایان برگردانده می‌شود.
  - 2026-12-08 — `REVIEW REQUIRED` → `APPROVED` — Merge با PR شماره ۹ (کامیت Merge `e88dd17`).

### P1-T07: Rate Limiter درون‌حافظه‌ای

- **وضعیت:** `APPROVED`
- **توضیح:** ماژول Rate Limit با Bucketهای IP، IP+شناسه و شناسه، HMAC شناسه، پاسخ ۴۲۹ با `Retry-After`، مقادیر از `RATE_LIMIT_*`. هنوز به Endpointی وصل نمی‌شود.
- **فاز:** P1، زیرساخت و اسکلت
- **اولویت:** متوسط | **اندازه:** S
- **وابستگی‌ها:** P1-T05
- **نیازمندی‌های مرتبط:** NFR-011، ADR-007
- **فایل‌های مرتبط:** `backend/app/core/ratelimit.py`
- **معیار پذیرش:**
  - عبور از آستانه ← ۴۲۹ با `Retry-After`
  - مقادیر از `.env` قابل تنظیم‌اند
- **تست‌ها:**
  - `test_ratelimit_threshold`
  - `test_ratelimit_config`
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-08 — `NOT STARTED` → `IN PROGRESS` — شروع با اجازه مالک محصول پس از Merge شدن P1-T06.
  - 2026-12-08 — `IN PROGRESS` → `REVIEW REQUIRED` — ماژول `backend/app/core/ratelimit.py`: پنجره لغزان درون‌حافظه‌ای با Bucketهای IP، IP+شناسه و شناسه برای ورود، ثبت‌نام، OTP و بازیابی؛ شناسه به‌صورت HMAC-SHA256 با `SERVER_RATELIMIT_SECRET`؛ پاسخ `429 RATE_LIMITED` با `Retry-After` (ثانیه)؛ مقادیر از `RATE_LIMIT_*` با پیش‌فرض‌های سند طراحی ۳.۳ و Fail-fast برای مقدار نامعتبر؛ پاک‌سازی دوره‌ای Bucketهای قدیمی. یک نمونه در `app.state.rate_limiter` ساخته می‌شود ولی هنوز به Endpointی وصل نیست (P3-T10).
  - 2026-12-08 — `REVIEW REQUIRED` → `APPROVED` — Merge با PR شماره ۱۰ (کامیت Merge `9718d36`)؛ تصمیم A-25 هم در همین PR ثبت شد.

### P1-T08: StorageService

- **وضعیت:** `APPROVED`
- **توضیح:** رابط `StorageService` و پیاده‌سازی `LocalDiskStorage` با `save`، `open`، `delete` (Idempotent) و `list_older_than`، رد کلیدهای خارج از ریشه، Volume مشترک `/app/storage`.
- **فاز:** P1، زیرساخت و اسکلت
- **اولویت:** بالا | **اندازه:** S
- **وابستگی‌ها:** P1-T01
- **نیازمندی‌های مرتبط:** ADR-005
- **فایل‌های مرتبط:** `backend/app/storage/`
- **معیار پذیرش:**
  - حذف فایل ناموجود موفق است
  - کلید شامل `..` رد می‌شود
  - فقط کلید نسبی برگردانده می‌شود
- **تست‌ها:**
  - `test_storage_roundtrip`
  - `test_storage_delete_idempotent`
  - `test_storage_path_traversal`
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-08 — `NOT STARTED` → `IN PROGRESS` — شروع با اجازه مالک محصول پس از Merge شدن P1-T07.
  - 2026-12-08 — `IN PROGRESS` → `REVIEW REQUIRED` — پوشه `backend/app/storage/`: رابط `StorageService` و `LocalDiskStorage` با `save` (نوشتن اتمی با فایل موقت و rename)، `open` (خواندن جریانی)، `delete` (Idempotent) و `list_older_than` (برای جاروی فایل‌های یتیم)؛ ساخت کلید با `make_key` به شکل `notes/<uuid>.<ext>` یا `avatars/<uuid>.<ext>`؛ رد کلیدهای مطلق، `..`، بک‌اسلش، کاراکترهای غیرمجاز و Symlink بیرون از ریشه؛ ریشه از `STORAGE_ROOT` (پیش‌فرض `/app/storage`). یک نمونه در `app.state.storage` ساخته می‌شود ولی هنوز Endpointی از آن استفاده نمی‌کند.
  - 2026-12-08 — `REVIEW REQUIRED` → `APPROVED` — Merge با PR شماره ۱۱ (کامیت Merge `3d9c44b`).

### P1-T09: اسکلت Worker

- **وضعیت:** `APPROVED`
- **توضیح:** حلقه `asyncio` با بازه قابل تنظیم، `pg_try_advisory_lock` Session-level روی Connection اختصاصی، آزادسازی در `finally`، فایل Heartbeat و اسکریپت Healthcheck. بدون Job واقعی.
- **فاز:** P1، زیرساخت و اسکلت
- **اولویت:** بالا | **اندازه:** M
- **وابستگی‌ها:** P1-T03
- **نیازمندی‌های مرتبط:** ADR-006، ADR-008
- **فایل‌های مرتبط:** `backend/app/worker/`
- **معیار پذیرش:**
  - دو Worker هم‌زمان: فقط یکی دور را اجرا می‌کند
  - Heartbeat کهنه ← Healthcheck ناموفق
- **تست‌ها:**
  - `test_worker_single_lock`
  - `test_worker_lock_released_on_error`
  - `test_worker_healthcheck_stale`
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-08 — `NOT STARTED` → `IN PROGRESS` — شروع با اجازه مالک محصول پس از Merge شدن P1-T08.
  - 2026-12-08 — `IN PROGRESS` → `REVIEW REQUIRED` — پوشه `backend/app/worker/`: اجرا با `python -m app.worker`؛ هر دور با `pg_try_advisory_lock` Session-level روی Connection اختصاصی بدون Pool شروع می‌شود و اگر قفل دست Worker دیگری باشد رد و لاگ می‌شود؛ آزادسازی قفل در `finally`؛ شکست یک Job بقیه را متوقف نمی‌کند؛ بازه از `WORKER_INTERVAL_SECONDS` (پیش‌فرض ۹۰۰)؛ توقف مرتب با SIGTERM؛ فایل Heartbeat `/tmp/worker-heartbeat.json` و Healthcheck `python -m app.worker.healthcheck` با آستانه `2 × بازه + ۶۰ ثانیه`. هیچ Job واقعی ثبت نشده است (فاز P7). جایگزین موقت worker در `compose.yaml` با دستور واقعی و Healthcheck عوض شد.
  - 2026-12-08 — `REVIEW REQUIRED` → `APPROVED` — Merge با PR شماره ۱۲ (کامیت Merge `83074b7`).

### P1-T10: کامپوننت‌های مشترک و الگوهای حالت

- **وضعیت:** `APPROVED`
- **توضیح:** `BaseButton`، `BaseInput`، `IconButton`، `EmptyState`، `ErrorBanner`، `FieldError`، `AppToast`، `PageSpinner`، `NoteCardSkeleton`، `errors.fa.ts`، کلاینت API با تمدید Single-flight (اسکلت)، ابزار تاریخ شمسی و ارقام.
- **فاز:** P1، زیرساخت و اسکلت
- **اولویت:** بالا | **اندازه:** M
- **وابستگی‌ها:** P1-T02
- **نیازمندی‌های مرتبط:** NFR-008، ADR-012، ADR-013
- **فایل‌های مرتبط:** `frontend/src/components/base/`، `frontend/src/lib/`
- **معیار پذیرش:**
  - همه کامپوننت‌ها حالت‌های Focus و Disabled دارند
  - هدف لمسی موبایل حداقل ۴۴ پیکسل
  - تاریخ با `Intl` شمسی نمایش داده می‌شود
- **تست‌ها:**
  - تست واحد کامپوننت‌ها و `lib` با Vitest
  - بازبینی تصویری با صفحه نمونه
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge + تأیید ظاهر
- **تاریخچه:**
  - 2026-12-08 — `NOT STARTED` → `IN PROGRESS` — شروع با اجازه مالک محصول پس از Merge شدن P1-T09. کامپوننت‌های `BaseButton`، `BaseInput`، `IconButton`، `EmptyState`، `ErrorBanner`، `FieldError`، `AppToast`، `PageSpinner`، `NoteCardSkeleton` و `AppIcon`؛ `lib/errors.fa.ts`، `lib/api.ts` (تمدید Single-flight)، `lib/date.ts` و `lib/digits.ts`؛ صفحه نمونه `/_dev/components` فقط در Development. منتظر تأیید ظاهر و تصمیم مالک محصول درباره افزودن Vitest (خارج از ADR-011) برای تست‌های واحد.
  - 2026-12-08 — `IN PROGRESS` → `REVIEW REQUIRED` — ظاهر توسط مالک محصول تأیید شد (2026-12-08). افزودن `vitest`، `@vue/test-utils` و `happy-dom` با تأیید مالک محصول (A-26)؛ ۳۶ تست واحد برای کامپوننت‌ها، پیام‌های خطا، تاریخ شمسی، ارقام و تمدید Single-flight؛ `npm test` به `scripts/check` اضافه شد.
  - 2026-12-08 — `REVIEW REQUIRED` → `APPROVED` — Merge با PR شماره ۱۳ (کامیت Merge `61738ef`).

### P1-T11: پوسته برنامه (AppShell)

- **وضعیت:** `APPROVED`
- **توضیح:** نوار بالا، منوی کناری و منوی کشویی موبایل با Breakpointهای ADR-012، مسیرهای خالی برای صفحات، محافظ مسیر (اسکلت).
- **فاز:** P1، زیرساخت و اسکلت
- **اولویت:** متوسط | **اندازه:** M
- **وابستگی‌ها:** P1-T10
- **نیازمندی‌های مرتبط:** NFR-008، ADR-012
- **فایل‌های مرتبط:** `frontend/src/layouts/`، `frontend/src/router/`
- **معیار پذیرش:**
  - بالای ۱۰۲۴ منوی کامل، ۷۶۸ تا ۱۰۲۴ نوار آیکنی، زیر ۷۶۸ منوی کشویی
  - مطابقت با ماکاپ Board و MDrawer
- **تست‌ها:**
  - Vitest برای Router
  - تصویر در سه عرض
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge + تأیید ظاهر
- **تاریخچه:**
  - 2026-12-08 — `NOT STARTED` → `IN PROGRESS` — شروع با اجازه مالک محصول پس از Merge شدن P1-T10.
  - 2026-12-08 — `IN PROGRESS` → `REVIEW REQUIRED` — ظاهر توسط مالک محصول تأیید شد (2026-12-08). `layouts/AppLayout.vue` و `AuthLayout.vue`؛ نوار بالا (منو، لوگو، جست‌وجو، Grid/List، آواتار)، منوی کناری (یادداشت‌ها، آرشیو، سطل زباله)، نوار آیکنی ۷۶۸ تا ۱۰۲۴ و منوی کشویی زیر ۱۰۲۴ با Esc، کلیک بیرون و نگه‌داشتن Focus؛ مسیرهای خالی برای صفحات و صفحات ورود؛ محافظ مسیر (اسکلت) که تا ساخته شدن API ورود در P3 کاربر را واردشده فرض می‌کند؛ ۱۷ تست Vitest تازه برای Router و پوسته.
  - 2026-12-09 — `REVIEW REQUIRED` → `APPROVED` — Merge با PR شماره ۱۴ (کامیت Merge `4b59ff1`).

### P1-T12: Compose Production و ایمیج Caddy با فرانت‌اند

- **وضعیت:** `APPROVED`
- **توضیح:** `compose.prod.yaml`: build چندمرحله‌ای فرانت‌اند داخل ایمیج Caddy، بدون Mount، `restart: unless-stopped`، محدودیت لاگ، یک نمونه api با `--workers 1`.
- **فاز:** P1، زیرساخت و اسکلت
- **اولویت:** متوسط | **اندازه:** S
- **وابستگی‌ها:** P1-T04، P1-T11
- **نیازمندی‌های مرتبط:** ADR-001، ADR-002، ADR-007
- **فایل‌های مرتبط:** `compose.prod.yaml`، `docker/caddy/Dockerfile`
- **معیار پذیرش:**
  - اجرای Prod روی localhost با `SITE_ADDRESS=localhost` موفق است
  - سرویس `web` در Prod وجود ندارد
- **تست‌ها:**
  - اجرای دستی و ثبت در گزارش
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-09 — `NOT STARTED` → `IN PROGRESS` — شروع با اجازه مالک محصول پس از Merge شدن P1-T13.
  - 2026-12-09 — `IN PROGRESS` → `REVIEW REQUIRED` — `compose.prod.yaml` (بدون سرویس `web`، بدون Mount کد و پورت دیتابیس، `restart: unless-stopped` به‌جز `migrate`، لاگ `json-file` با `max-size` ده مگابایت و سه فایل)؛ `docker/caddy/Dockerfile` چندمرحله‌ای که فرانت‌اند را با Node 22 build می‌کند و داخل ایمیج Caddy می‌گذارد؛ `docker/caddy/Caddyfile.prod` با HSTS، CSP بدون `unsafe-inline`، کش طولانی برای Assetهای هش‌دار و `no-cache` برای صفحه، و بازگشت مسیرهای ناشناخته به `index.html`. api همان یک نمونه با `--workers 1` از `compose.yaml` است. اجرای دستی روی `localhost` با `SITE_ADDRESS=localhost` و `APP_ENV=production`: همه سرویس‌ها Healthy، `migrate` با کد ۰ خارج شد، `/` و `/archive` پاسخ ۲۰۰، `/api/health` پاسخ ۲۰۰، `/api/docs` پاسخ ۴۰۴، http به https با ۳۰۸ هدایت شد، و فقط پورت‌های 80 و 443 باز بودند. CI یک Job تازه برای ساخت ایمیج proxy و بررسی Caddyfile دارد. راهنمای اجرای محلی Production در `docs/dev-setup.md` بخش ۵.
  - 2026-12-09 — `REVIEW REQUIRED` → `APPROVED` — Merge با PR شماره ۱۶ (کامیت Merge `7b24dc4`)؛ CI روی PR و `main` سبز.

### P1-T13: CI در GitHub Actions

- **وضعیت:** `APPROVED`
- **توضیح:** Workflow با سرویس PostgreSQL `16.16`، اجرای Migration، lint و تست بک‌اند، Type check و build فرانت‌اند.
- **فاز:** P1، زیرساخت و اسکلت
- **اولویت:** متوسط | **اندازه:** S
- **وابستگی‌ها:** P1-T06، P1-T02
- **نیازمندی‌های مرتبط:** ADR-010
- **فایل‌های مرتبط:** `.github/workflows/ci.yml`
- **معیار پذیرش:**
  - CI روی PR اجرا و سبز می‌شود
  - تگ PostgreSQL با Compose یکی است
- **تست‌ها:**
  - اجرای CI روی PR همین تسک
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge (روال A-17)
- **تاریخچه:**
  - 2026-12-09 — `NOT STARTED` → `IN PROGRESS` — شروع با اجازه مالک محصول پس از Merge شدن P1-T11؛ به پیشنهاد هماهنگ‌کننده پیش از P1-T12 انجام شد تا PRهای بعدی CI داشته باشند.
  - 2026-12-09 — `IN PROGRESS` → `REVIEW REQUIRED` — `.github/workflows/ci.yml` روی هر PR و Push به `main` با سه Job: بک‌اند (ruff، mypy، pytest روی همان ایمیج `postgres:16.16` با Digest و همان اسکریپت ساخت نقش برنامه)، فرانت‌اند (Vitest، vue-tsc و build با Node 22) و ساخت ایمیج بک‌اند بدون Push. یک گام CI یکی بودن ایمیج PostgreSQL با `compose.yaml` را بررسی می‌کند. Actionها با SHA کامل پین شده‌اند و دسترسی فقط `contents: read` است. گام `alembic upgrade head` با اولین Migration در P2-T01 اضافه می‌شود. بررسی با actionlint و `scripts/check` سبز؛ اجرای واقعی CI روی PR همین تسک دیده می‌شود.
  - 2026-12-09 — `REVIEW REQUIRED` → `APPROVED` — Merge با PR شماره ۱۵ (کامیت Merge `bdc10cf`)؛ CI روی همان PR سبز شد.

## فاز P2: Migrationها و مدل داده

### P2-T01: Migration اولیه از DDL

- **وضعیت:** `APPROVED`
- **توضیح:** Alembic Async، و اولین Migration که محتوای DDL را بدون تغییر اجرا می‌کند (شامل `CREATE EXTENSION IF NOT EXISTS pg_trgm` و تابع `normalize_persian_search`). فایل DDL ویرایش نمی‌شود.
- **فاز:** P2، Migrationها و مدل داده
- **اولویت:** بالا | **اندازه:** M
- **وابستگی‌ها:** P1-T03، P1-T06
- **نیازمندی‌های مرتبط:** ADR-004
- **فایل‌های مرتبط:** `backend/alembic/`
- **معیار پذیرش:**
  - `alembic upgrade head` روی دیتابیس خالی PG16 موفق است
  - `downgrade` به خالی موفق است
- **تست‌ها:**
  - `test_migration_upgrade_downgrade`
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-09 — `NOT STARTED` → `IN PROGRESS` — شروع با اجازه مالک محصول پس از عبور از دروازه G1، در batch `batch/P2-schema` همراه P2-T01 تا P2-T03 (A-25).
  - 2026-12-09 — `IN PROGRESS` → `REVIEW REQUIRED` — `alembic` (در ADR-011) به وابستگی‌ها اضافه شد. `backend/alembic.ini` و `backend/alembic/env.py` (Async، آدرس از `DATABASE_URL`). Migration `0001`: فایل `0001_initial_schema.sql` کپی بایت‌به‌بایت DDL است (یک تست این را بررسی می‌کند) و دستورهایش به ترتیب، در یک تراکنش، اجرا می‌شوند. چون asyncpg در هر بار فقط یک دستور می‌پذیرد، `app/sqlscript.py` اسکریپت را با رعایت رشته‌ها، `$$` و توضیحات به ۳۰ دستور تقسیم می‌کند. Downgrade همه جدول‌ها، تابع و `pg_trgm` را حذف می‌کند. سرویس `migrate` حالا `alembic upgrade head` را اجرا می‌کند و ایمیج بک‌اند پوشه Migration را دارد. CI و `scripts/check` پیش از pytest Migration را روی دیتابیس خالی اجرا می‌کنند. Migration روی دیتابیس Development هم اجرا شد (نسخه `0001`). تست‌ها: `test_migration_upgrade_downgrade`، `test_migration_sql_is_the_reference_ddl`، `test_migration_ddl_statement_count`، `test_migration_runs_as_app_role_without_superuser` و تست‌های `test_sqlscript.py`.
  - 2026-12-09 — `REVIEW REQUIRED` → `APPROVED` — Merge با PR شماره ۱۷ (batch `batch/P2-schema`، کامیت Merge `9fe3678`)؛ CI روی PR سبز.

### P2-T02: تست انطباق اسکیمای دیتابیس

- **وضعیت:** `APPROVED`
- **توضیح:** تست خودکار چک‌لیست بخش ۶ سند طراحی: ۱۱ جدول، ۳۵ قید CHECK، ایندکس‌های GIN `pg_trgm`، ایندکس‌های جزئی و قید `DEFERRABLE INITIALLY DEFERRED`.
- **فاز:** P2، Migrationها و مدل داده
- **اولویت:** بالا | **اندازه:** S
- **وابستگی‌ها:** P2-T01
- **نیازمندی‌های مرتبط:** ADR-004، ADR-010
- **فایل‌های مرتبط:** `backend/tests/test_schema.py`
- **معیار پذیرش:**
  - همه موارد چک‌لیست بخش ۶ (بند ۱ و ۲) خودکار بررسی می‌شوند
- **تست‌ها:**
  - `test_schema_tables`
  - `test_schema_check_constraints_35`
  - `test_schema_indexes`
  - `test_check_trim_rules`
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-09 — `NOT STARTED` → `IN PROGRESS` — شروع با اجازه مالک محصول پس از عبور از دروازه G1، در batch `batch/P2-schema` همراه P2-T01 تا P2-T03 (A-25).
  - 2026-12-09 — `IN PROGRESS` → `REVIEW REQUIRED` — `tests/test_schema.py`: ۱۱ جدول، ۳۵ قید CHECK با نام دقیق هر جدول (سند طراحی ۲.۹)، سه ایندکس GIN `pg_trgm`، پنج ایندکس جزئی با شرطشان، قیدهای یکتای نام‌دار و اینکه فقط `uq_checklist_note_sort_order` قید `DEFERRABLE INITIALLY DEFERRED` است؛ بند ۲: رد فاصله ابتدا و انتها در `name`، `title`، `text` و نام برچسب، رد `content_html` بدون `content_plain_text`، رد یادداشت بدون `sort_order`، و بررسی تکراری بودن ترتیب آیتم‌ها فقط هنگام Commit. نکته: `btrim` در DDL فقط فاصله را حذف می‌کند؛ Tab و سایر فاصله‌های سفید کار لایه سرویس است (سند طراحی ۲.۲).
  - 2026-12-09 — `REVIEW REQUIRED` → `APPROVED` — Merge با PR شماره ۱۷ (batch `batch/P2-schema`، کامیت Merge `9fe3678`)؛ CI روی PR سبز.

### P2-T03: مدل‌های SQLAlchemy

- **وضعیت:** `APPROVED`
- **توضیح:** مدل‌های ORM منطبق با اسکیمای Migration، بدون ستون یا جدول اضافه.
- **فاز:** P2، Migrationها و مدل داده
- **اولویت:** بالا | **اندازه:** S
- **وابستگی‌ها:** P2-T01
- **نیازمندی‌های مرتبط:** ADR-004
- **فایل‌های مرتبط:** `backend/app/models/`
- **معیار پذیرش:**
  - مقایسه خودکار مدل‌ها با دیتابیس هیچ تفاوتی نشان نمی‌دهد
- **تست‌ها:**
  - `test_models_match_schema` (Alembic autogenerate بدون تغییر)
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-09 — `NOT STARTED` → `IN PROGRESS` — شروع با اجازه مالک محصول پس از عبور از دروازه G1، در batch `batch/P2-schema` همراه P2-T01 تا P2-T03 (A-25).
  - 2026-12-09 — `IN PROGRESS` → `REVIEW REQUIRED` — `app/models/`: ۱۱ مدل با همان ستون‌ها، نوع‌ها، کلیدهای خارجی، قیدهای یکتا و ایندکس‌ها (شامل ایندکس‌های جزئی و GIN). قیدهای CHECK فقط در دیتابیس هستند و تکرار نشده‌اند. مدل‌ها فقط برای کوئری هستند و اسکیما را نمی‌سازند. `test_models_match_schema` با Alembic autogenerate هیچ تفاوتی پیدا نمی‌کند (با یک تغییر عمدی آزمایشی تفاوت را گزارش کرد).
  - 2026-12-09 — `REVIEW REQUIRED` → `APPROVED` — Merge با PR شماره ۱۷ (batch `batch/P2-schema`، کامیت Merge `9fe3678`)؛ CI روی PR سبز.

## فاز P3: احراز هویت و نشست‌ها

### P3-T01: قوانین اعتبارسنجی و نرمال‌سازی شناسه‌ها

- **وضعیت:** `APPROVED`
- **توضیح:** اعتبارسنجی نام (BR-001)، رمز عبور (BR-002)، نرمال‌سازی ایمیل (BR-003) و موبایل ایران به E.164 (BR-004) در بک‌اند، و همان قوانین در فرانت‌اند برای پیام زودهنگام.
- **فاز:** P3، احراز هویت و نشست‌ها
- **اولویت:** بالا | **اندازه:** S
- **وابستگی‌ها:** P2-T03
- **نیازمندی‌های مرتبط:** BR-001، BR-002، BR-003، BR-004
- **فایل‌های مرتبط:** `backend/app/domain/validation.py`، `frontend/src/lib/validation.ts`
- **معیار پذیرش:**
  - همه نمونه‌های مجاز و غیرمجاز SRS درست تشخیص داده می‌شوند
- **تست‌ها:**
  - `test_br001_name_rules`
  - `test_br002_password_policy`
  - `test_br003_email_normalization`
  - `test_br004_mobile_e164`
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-09 — `NOT STARTED` → `IN PROGRESS` — شروع با اجازه مالک محصول پس از عبور از دروازه G2، در batch `batch/P3-foundation` همراه P3-T01 و P3-T02 (A-25).
  - 2026-12-09 — `IN PROGRESS` → `REVIEW REQUIRED` — `backend/app/domain/validation.py`: `validate_name` (NFC، Trim، ۲ تا ۵۰ کاراکتر از مجموعه مجاز سند طراحی ۲.۳)، `validate_password` (۸ تا ۶۴ کاراکتر، حداقل یک حرف A-Z یا a-z، بدون Trim)، `normalize_email` (Trim، حروف کوچک، الگوی سند طراحی ۲.۶، حداکثر ۲۵۴)، `normalize_mobile` (فقط `09...` یا `+989...` با هر نوع رقم، خروجی `+989...`) و `normalize_contact` برای فیلد «ایمیل یا موبایل». خطاها `422` با کدهای `INVALID_NAME`، `INVALID_PASSWORD`، `INVALID_EMAIL` و `INVALID_PHONE`. همان قوانین در `frontend/src/lib/validation.ts` و پیام‌های فارسی در `errors.fa.ts`. تست‌ها: `test_br001_name_rules`، `test_br002_password_policy`، `test_br003_email_normalization`، `test_br004_mobile_e164` و نمونه‌های رد در بک‌اند، و همان نمونه‌ها در Vitest.
  - 2026-12-09 — `REVIEW REQUIRED` → `APPROVED` — Merge با PR شماره ۱۸ (batch `batch/P3-foundation`، کامیت Merge `c5ee1ef`)؛ CI روی PR سبز. نام و مسیر کوکی‌ها با تأیید مالک محصول.

### P3-T02: هش رمز، JWT و کوکی‌ها

- **وضعیت:** `APPROVED`
- **توضیح:** Argon2id با `argon2-cffi`، ساخت و بررسی Access Token حاوی `session_id` با `PyJWT`، تنظیم کوکی‌های `HttpOnly; Secure; SameSite=Strict`.
- **فاز:** P3، احراز هویت و نشست‌ها
- **اولویت:** بالا | **اندازه:** S
- **وابستگی‌ها:** P1-T05
- **نیازمندی‌های مرتبط:** NFR-001، NFR-002، BR-007
- **فایل‌های مرتبط:** `backend/app/security/`
- **معیار پذیرش:**
  - رمز متن ساده هیچ‌جا ذخیره یا لاگ نمی‌شود
  - کوکی‌ها هر سه ویژگی امنیتی را دارند
- **تست‌ها:**
  - `test_nfr001_argon2id`
  - `test_nfr002_cookie_flags`
  - `test_jwt_contains_session_id`
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-09 — `NOT STARTED` → `IN PROGRESS` — شروع با اجازه مالک محصول پس از عبور از دروازه G2، در batch `batch/P3-foundation` همراه P3-T01 و P3-T02 (A-25).
  - 2026-12-09 — `IN PROGRESS` → `REVIEW REQUIRED` — `argon2-cffi` و `PyJWT` (در ADR-011) اضافه شدند. `app/security/passwords.py`: Argon2id با پیش‌فرض RFC 9106 و Salt تصادفی، نسخه‌های Async در Thread جدا. `app/security/tokens.py`: Access Token با HS256، عمر ۱۵ دقیقه و ادعاهای `sub` و `sid`، فقط الگوریتم HS256 پذیرفته می‌شود، کلید امضا با HMAC از `SERVER_JWT_SECRET` مشتق می‌شود؛ توکن‌های Opaque تصادفی ۲۵۶ بیتی که فقط هش SHA-256 آن‌ها ذخیره می‌شود. `app/security/cookies.py`: همه کوکی‌ها `HttpOnly; Secure; SameSite=Strict` با Path محدود: `access_token` روی `/api`، `refresh_token` روی `/api/auth`، `registration_token` روی `/api/auth/register` و `reset_token` روی `/api/auth/password-reset`. تست‌ها: `test_nfr001_argon2id`، `test_nfr002_cookie_flags`، `test_jwt_contains_session_id` و تست‌های انقضا، دست‌کاری، `alg: none` و نوع توکن.
  - 2026-12-09 — `REVIEW REQUIRED` → `APPROVED` — Merge با PR شماره ۱۸ (batch `batch/P3-foundation`، کامیت Merge `c5ee1ef`)؛ CI روی PR سبز. نام و مسیر کوکی‌ها با تأیید مالک محصول.

### P3-T03: شروع و ویرایش ثبت‌نام موقت (API)

- **وضعیت:** `APPROVED`
- **توضیح:** Endpointهای شروع ثبت‌نام و ویرایش نام یا شناسه پیش از OTP، با یکتایی در برابر حساب‌های ACTIVE و ثبت‌نام‌های منقضی‌نشده و مهلت ثابت ۲۴ ساعته.
- **فاز:** P3، احراز هویت و نشست‌ها
- **اولویت:** بالا | **اندازه:** M
- **وابستگی‌ها:** P3-T01
- **نیازمندی‌های مرتبط:** FR-001، FR-002، BR-005، UC-001
- **فایل‌های مرتبط:** `backend/app/api/auth_register.py`
- **معیار پذیرش:**
  - همه جریان‌های اصلی و جایگزین FR-001 و FR-002
  - تغییر شناسه مهلت را تمدید نمی‌کند
  - UC-001 گام ۱: رکورد `PENDING_OTP` با شماره نرمال‌شده `+989123456789` و انقضای ۲۴ ساعته ساخته می‌شود
- **تست‌ها:**
  - `test_fr001_*`
  - `test_fr002_*`
  - `test_br005_no_extension`
  - `test_uc001_pending_registration`
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-09 — `NOT STARTED` → `IN PROGRESS` — شروع با اجازه مالک محصول پس از Merge شدن batch `batch/P3-foundation`.
  - 2026-12-09 — `IN PROGRESS` → `REVIEW REQUIRED` — `app/services/registration.py` و `app/api/auth_register.py`. `POST /api/auth/register` با `{name, contact}` (یک فیلد ایمیل یا موبایل): اعتبارسنجی BR-001، BR-003 و BR-004؛ حساب ACTIVE با همان شناسه ← `409 ACCOUNT_EXISTS` بدون ساخت رکورد؛ ثبت‌نام موقت منقضی‌نشده با همان شناسه ← `200` با همان رکورد و نام قبلی، و `next` برابر `password` فقط در وضعیت `OTP_VERIFIED` با کوکی ادامه معتبر، وگرنه `otp`؛ رکورد منقضی همان شناسه در همان تراکنش حذف و رکورد تازه با `201` ساخته می‌شود. در درخواست هم‌زمان، خطای قید یکتا با یک تلاش دوباره به ادامه همان رکورد تبدیل می‌شود. `PATCH /api/auth/register/{registration_id}` با `{name?, contact?}`: فقط در وضعیت `PENDING_OTP` (پس از تأیید OTP ← `409 REGISTRATION_ALREADY_VERIFIED`، با تصمیم مالک محصول بر پایه پیش‌شرط FR-002)؛ تغییر نام، یا تغییر شناسه با بررسی یکتایی در برابر حساب‌ها و ثبت‌نام‌های منقضی‌نشده دیگر (`409 CONTACT_TAKEN`) و آزاد شدن شناسه قبلی؛ رکورد ناموجود یا منقضی ← `404 REGISTRATION_NOT_FOUND`. هیچ عملیاتی `expires_at` را تغییر نمی‌دهد. پاسخ شامل `registration_id` است که گام OTP (P3-T04) و ویرایش از آن استفاده می‌کنند؛ هیچ توکنی در بدنه پاسخ نیست. پیام‌های فارسی کدهای تازه در `errors.fa.ts`. نشست آزمایشی تست‌ها حالا مثل برنامه `expire_on_commit=False` دارد. تست‌ها: `test_uc001_pending_registration`، `test_fr001_*` (۱۲ تست شامل درخواست هم‌زمان واقعی)، `test_fr002_*` (۹ تست، شامل `test_fr002_no_edit_after_otp_verified`) و `test_br005_no_extension`.
  - 2026-12-09 — `REVIEW REQUIRED` → `APPROVED` — Merge با PR شماره ۱۹ (کامیت Merge `908b3ff`).

### P3-T04: تأیید Mock OTP و تعیین رمز (API)

- **وضعیت:** `APPROVED`
- **توضیح:** پذیرش هر کد ۶ رقمی، وضعیت OTP_VERIFIED، کوکی ادامه ثبت‌نام با اعتبار باقی‌مانده، تعیین رمز و ساخت اتمیک حساب ACTIVE.
- **فاز:** P3، احراز هویت و نشست‌ها
- **اولویت:** بالا | **اندازه:** M
- **وابستگی‌ها:** P3-T03، P3-T02
- **نیازمندی‌های مرتبط:** FR-003، BR-005، BR-006، NFR-007، UC-001
- **فایل‌های مرتبط:** `backend/app/api/auth_register.py`
- **معیار پذیرش:**
  - بازگشت با کوکی معتبر مستقیم به تعیین رمز
  - انقضای ۲۴ ساعته کوکی و رکورد را باطل می‌کند
  - ساخت حساب و حذف رکورد موقت در یک تراکنش؛ اگر هر بخش شکست بخورد، هیچ حسابی ساخته نمی‌شود و رکورد موقت باقی می‌ماند
  - UC-001 گام‌های ۲ تا ۴: پس از ساخت حساب، رکورد موقت و کوکی ادامه ثبت‌نام حذف می‌شوند
- **تست‌ها:**
  - `test_fr003_*`
  - `test_br006_mock_otp`
  - `test_uc001_flow`
  - `test_nfr007_register_atomic`
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-09 — `NOT STARTED` → `IN PROGRESS` — شروع با اجازه مالک محصول پس از Merge شدن P3-T03.
  - 2026-12-09 — `IN PROGRESS` → `REVIEW REQUIRED` — در `app/services/registration.py` و `app/api/auth_register.py`. `POST /api/auth/register/{registration_id}/otp` با `{code}`: هر کد ۶ رقمی (با ارقام فارسی یا عربی هم) پذیرفته می‌شود، وگرنه `422 INVALID_OTP`؛ رکورد ناموجود یا منقضی ← `404 REGISTRATION_NOT_FOUND`؛ وضعیت `OTP_VERIFIED` می‌شود و کوکی `registration_token` (مسیر `/api/auth/register`) با `Max-Age` برابر زمان باقی‌مانده تا `expires_at` صادر می‌شود؛ فقط هش SHA-256 توکن ذخیره می‌شود. تأیید دوباره توکن تازه می‌دهد و کوکی قبلی باطل می‌شود؛ `expires_at` هرگز تغییر نمی‌کند. `GET /api/auth/register/current` با کوکی معتبر رکورد را با `next` برابر `password` برمی‌گرداند (UC-001 گام ۳)، وگرنه `401 REGISTRATION_TOKEN_INVALID` و پاک شدن کوکی. `POST /api/auth/register/password` با `{password}`: بررسی کوکی، سپس BR-002 (`422 INVALID_PASSWORD`)، هش Argon2id در Thread جدا و بیرون از تراکنش، سپس در یک تراکنش با قفل `FOR UPDATE` روی رکورد: ساخت حساب ACTIVE و حذف رکورد موقت؛ پاسخ `201` با `next` برابر `login` و پاک شدن کوکی. اگر شناسه در این فاصله حساب دیگری شده باشد ← `409 CONTACT_TAKEN` و حذف رکورد موقت (سند طراحی ۳.۴). این گام نشست نمی‌سازد؛ ورود در P3-T05 است. پیام‌های فارسی `INVALID_OTP` و `REGISTRATION_TOKEN_INVALID` در `errors.fa.ts`. تست‌ها در `tests/test_auth_register_complete.py`: `test_br006_mock_otp`، `test_fr003_*`، `test_br005_expiry_invalidates_cookie_and_record`، `test_uc001_flow`، `test_nfr007_register_atomic` و `test_nfr007_concurrent_password_creates_one_account` (درخواست هم‌زمان واقعی). `scripts/check` سبز: ۲۷۴ تست بک‌اند و ۱۰۸ تست فرانت‌اند.
  - 2026-12-09 — `REVIEW REQUIRED` → `APPROVED` — Merge با PR شماره ۲۰ (کامیت Merge `813d1fb`)؛ CI روی `main` سبز.

### P3-T05: ورود و ساخت نشست (API)

- **وضعیت:** `APPROVED`
- **توضیح:** ورود با ایمیل یا موبایل تأییدشده، نشست با سقف مطلق ۳۰ روز، Access Token ۱۵ دقیقه و Refresh Token ۷ روز. گام صفر شدن محدودیت OTP به‌صورت نقطه خالی مستند می‌شود (BR-006).
- **فاز:** P3، احراز هویت و نشست‌ها
- **اولویت:** بالا | **اندازه:** M
- **وابستگی‌ها:** P3-T04
- **نیازمندی‌های مرتبط:** FR-004، BR-007
- **فایل‌های مرتبط:** `backend/app/api/auth_session.py`
- **معیار پذیرش:**
  - ورود ناموفق نشست نمی‌سازد
  - مقادیر انقضا دقیقاً طبق BR-007
- **تست‌ها:**
  - `test_fr004_*`
  - `test_br007_expiry_values`
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-09 — `NOT STARTED` → `IN PROGRESS` — شروع با اجازه مالک محصول پس از Merge شدن P3-T04.
  - 2026-12-09 — `IN PROGRESS` → `REVIEW REQUIRED` — `app/services/auth_session.py` و `app/api/auth_session.py`. `POST /api/auth/login` با `{contact, password}` (یک فیلد ایمیل یا موبایل، با همان نرمال‌سازی ثبت‌نام؛ شکل نادرست ← `422 INVALID_EMAIL` یا `INVALID_PHONE`). شناسه ناموجود و رمز اشتباه هر دو `401 INVALID_CREDENTIALS` با پاسخ یکسان، بدون ساخت نشست و بدون کوکی؛ برای شناسه ناموجود هم یک هش ساختگی بررسی می‌شود تا از زمان پاسخ نتوان وجود حساب را فهمید. ورود موفق در یک تراکنش یک نشست مستقل (`absolute_expires_at = created_at + 30 days`، `user_agent` تا ۵۱۲ کاراکتر) و اولین Refresh Token (`expires_at = min(now + 7 days, absolute_expires_at)`، فقط هش SHA-256) می‌سازد؛ Access Token پانزده‌دقیقه‌ای با `sid` همان نشست. کوکی‌های `access_token` (مسیر `/api`) و `refresh_token` (مسیر `/api/auth`)؛ بدنه پاسخ فقط نام، ایمیل و موبایل کاربر است. گام ۴ FR-004 (صفر شدن محدودیت‌های OTP) در MVP کاری ندارد، چون OTP ساختگی است و شمارنده ندارد (BR-006)؛ در کد مستند شد. Rate Limit در P3-T10. پیام فارسی `INVALID_CREDENTIALS` در `errors.fa.ts`. تست‌ها در `tests/test_auth_login.py`: `test_fr004_*` (۱۵ تست، شامل ورود پس از ثبت‌نام کامل) و `test_br007_expiry_values`. `scripts/check` سبز: ۲۹۰ تست بک‌اند و ۱۰۸ تست فرانت‌اند.
  - 2026-12-09 — `REVIEW REQUIRED` → `APPROVED` — Merge با PR شماره ۲۱ (کامیت Merge `bad82f1`)؛ CI روی `main` سبز.

### P3-T06: اعتبارسنجی نشست در هر درخواست

- **وضعیت:** `APPROVED`
- **توضیح:** Dependency احراز هویت: بررسی امضا، نوع و انقضای JWT و استعلام نشست از دیتابیس (باطل، منقضی، مالکیت و ACTIVE بودن حساب).
- **فاز:** P3، احراز هویت و نشست‌ها
- **اولویت:** بالا | **اندازه:** S
- **وابستگی‌ها:** P3-T05
- **نیازمندی‌های مرتبط:** FR-005، NFR-003، NFR-010
- **فایل‌های مرتبط:** `backend/app/security/deps.py`
- **معیار پذیرش:**
  - نشست باطل حتی با JWT معتبر ← ۴۰۱
- **تست‌ها:**
  - `test_fr005_revoked_session_401`
  - `test_nfr003_expired_session_401`
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-09 — `NOT STARTED` → `IN PROGRESS` — شروع با اجازه مالک محصول پس از Merge شدن P3-T05؛ در batch `batch/P3-sessions` همراه با P3-T07 (A-25).
  - 2026-12-09 — `IN PROGRESS` → `REVIEW REQUIRED` — `app/security/deps.py`: Dependency `current_user` برای همه Endpointهای محافظت‌شده. کوکی `access_token` باید JWT معتبر HS256 از نوع `access` و منقضی‌نشده باشد؛ سپس در هر درخواست از دیتابیس بررسی می‌شود که نشست وجود دارد، مال همان کاربر توکن است، باطل نشده، از سقف ۳۰ روز نگذشته و حساب ACTIVE است (ADR-006، بدون اتکا به Worker). هر شکست ← `401 UNAUTHORIZED` (کلاینت یک‌بار تمدید را امتحان می‌کند). `GET /api/auth/me` (نام، ایمیل و موبایل) که سند طراحی ۳.۱ برای Probe کلاینت پیش از تمدید نام برده، اولین Endpoint محافظت‌شده است. تست‌ها در `tests/test_auth_sessions.py`: `test_fr005_revoked_session_401`، `test_nfr003_expired_session_401`، `test_nfr010_session_of_another_user_401` و `test_fr005_*` برای توکن ناموجود، خراب، با کلید دیگر، منقضی، نشست ناشناخته و چند دستگاه.
  - 2026-12-09 — `REVIEW REQUIRED` → `APPROVED` — Merge با PR شماره ۲۲ (batch `batch/P3-sessions`، کامیت Merge `05fe491`)؛ CI روی `main` سبز.

### P3-T07: چرخش Refresh Token و تشخیص استفاده مجدد

- **وضعیت:** `APPROVED`
- **توضیح:** تمدید اتمیک طبق سند طراحی ۳.۱، انقضای متحرک بدون عبور از سقف ۳۰ روز، ابطال کل نشست در استفاده مجدد، مدیریت درخواست‌های هم‌زمان.
- **فاز:** P3، احراز هویت و نشست‌ها
- **اولویت:** بالا | **اندازه:** M
- **وابستگی‌ها:** P3-T06
- **نیازمندی‌های مرتبط:** FR-005، NFR-004، NFR-007، BR-007، UC-004
- **فایل‌های مرتبط:** `backend/app/api/auth_session.py`
- **معیار پذیرش:**
  - استفاده مجدد از توکن مصرف‌شده کل نشست را باطل می‌کند و همه درخواست‌های بعدی آن نشست، حتی با Access Token معتبر، `401` می‌گیرند (UC-004)
  - دو تمدید هم‌زمان حداکثر یک توکن فعال می‌سازند
  - صدور توکن جدید و باطل کردن توکن قبلی در یک تراکنش انجام می‌شود
  - پس از ۳۰ روز تمدید ممنوع است
- **تست‌ها:**
  - `test_fr005_rotation`
  - `test_uc004_reuse_detection`
  - `test_nfr004_concurrent_refresh`
  - `test_nfr007_rotation_atomic`
  - `test_fr005_absolute_30d`
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-09 — `NOT STARTED` → `IN PROGRESS` — شروع با اجازه مالک محصول پس از Merge شدن P3-T05؛ در batch `batch/P3-sessions` همراه با P3-T06 (A-25).
  - 2026-12-09 — `IN PROGRESS` → `REVIEW REQUIRED` — `POST /api/auth/refresh` در `app/api/auth_session.py` و `refresh_session` در `app/services/auth_session.py`، دقیقاً به ترتیب سند طراحی ۳.۱: ۱) فقط `session_id` توکن پیدا می‌شود؛ ۲) ردیف `user_sessions` با `FOR UPDATE` قفل می‌شود و نشست باطل، منقضی (بعد از ۳۰ روز) یا حساب غیر ACTIVE ← `401 LOGIN_REQUIRED`؛ ۳) پس از قفل، توکن دوباره با `FOR UPDATE` خوانده می‌شود: مصرف‌شده یا باطل ← استفاده مجدد (UC-004): کل نشست و همه توکن‌های فعالش باطل و Commit می‌شوند، سپس `401 LOGIN_REQUIRED`؛ مصرف‌نشده ولی منقضی ← `401 REFRESH_EXPIRED` بدون ابطال نشست؛ معتبر ← `rotated_at` توکن قبلی، درج توکن جدید با `expires_at = min(now + 7 days, absolute_expires_at)`، به‌روزرسانی `last_used_at` و Access Token جدید، همه در یک تراکنش؛ پاسخ `204` با کوکی‌های تازه. در هر شکست هر دو کوکی پاک می‌شوند. دو تمدید هم‌زمان با یک توکن پشت سر هم اجرا می‌شوند: اولی چرخش می‌دهد و دومی استفاده مجدد حساب می‌شود (سیاست سخت‌گیرانه بدون مهلت، سند طراحی ۳.۱)؛ هرگز بیش از یک توکن فعال ساخته نمی‌شود. تست‌ها: `test_fr005_rotation`، `test_uc004_reuse_detection`، `test_nfr004_concurrent_refresh` (درخواست هم‌زمان واقعی)، `test_nfr007_rotation_atomic`، `test_fr005_absolute_30d`، `test_br007_refresh_never_past_session_end` و تست‌های توکن منقضی، ناموجود و نشست باطل. `scripts/check` سه بار پشت سر هم سبز: ۳۱۳ تست بک‌اند و ۱۰۸ تست فرانت‌اند.
  - 2026-12-09 — `REVIEW REQUIRED` → `APPROVED` — Merge با PR شماره ۲۲ (batch `batch/P3-sessions`، کامیت Merge `05fe491`)؛ CI روی `main` سبز.

### P3-T08: خروج و تغییر رمز (API)

- **وضعیت:** `APPROVED`
- **توضیح:** خروج فقط نشست جاری؛ تغییر رمز با ابطال سایر نشست‌ها و صدور دوباره توکن‌های نشست فعلی.
- **فاز:** P3، احراز هویت و نشست‌ها
- **اولویت:** بالا | **اندازه:** S
- **وابستگی‌ها:** P3-T07
- **نیازمندی‌های مرتبط:** FR-006، FR-007، BR-007
- **فایل‌های مرتبط:** `backend/app/api/auth_session.py`
- **معیار پذیرش:**
  - سایر نشست‌ها پس از خروج سالم می‌مانند
  - تغییر رمز سایر نشست‌ها را فوراً باطل می‌کند
- **تست‌ها:**
  - `test_fr006_*`
  - `test_fr007_*`
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-09 — `NOT STARTED` → `IN PROGRESS` — شروع با اجازه مالک محصول پس از Merge شدن batch `batch/P3-sessions`؛ در batch `batch/P3-account-security` همراه با P3-T09 و P3-T10 (A-25).
  - 2026-12-09 — `IN PROGRESS` → `REVIEW REQUIRED` — در `app/api/auth_session.py` و `app/services/auth_session.py`. `POST /api/auth/logout` (نیازمند نشست معتبر): فقط نشست جاری و توکن فعالش باطل و Commit می‌شوند، سپس هر دو کوکی پاک می‌شوند؛ پاسخ `204`؛ نشست‌های دستگاه‌های دیگر دست نمی‌خورند. `POST /api/auth/password` با `{current_password, new_password}`: رمز فعلی اشتباه ← `422 WRONG_PASSWORD`؛ رمز جدید طبق BR-002 (`422 INVALID_PASSWORD`)؛ هش در Thread جدا؛ سپس در یک تراکنش طبق سند طراحی ۳.۱ و ترتیب قفل ۴.۱: `users FOR NO KEY UPDATE` (با بررسی اینکه هش در این فاصله عوض نشده)، قفل نشست‌های فعال به ترتیب `session_id`، ذخیره هش جدید، ابطال همه نشست‌های دیگر و توکن‌هایشان، و چرخش Refresh Token نشست جاری؛ پاسخ `204` با کوکی‌های تازه. تست‌ها در `tests/test_auth_logout_password.py`: `test_fr006_*` (۴ تست) و `test_fr007_*` (۶ تست). `scripts/check` سبز: ۳۴۲ تست بک‌اند و ۱۰۸ تست فرانت‌اند.
  - 2026-12-09 — `REVIEW REQUIRED` → `APPROVED` — Merge با PR شماره ۲۳ (batch `batch/P3-account-security`، کامیت Merge `9c1ba62`)؛ CI روی `main` سبز.

### P3-T09: بازیابی رمز عبور (API)

- **وضعیت:** `APPROVED`
- **توضیح:** شناسه تأییدشده، Mock OTP، کوکی Reset، تعیین رمز جدید و ابطال همه نشست‌ها.
- **فاز:** P3، احراز هویت و نشست‌ها
- **اولویت:** بالا | **اندازه:** S
- **وابستگی‌ها:** P3-T07
- **نیازمندی‌های مرتبط:** FR-008، BR-006، BR-007
- **فایل‌های مرتبط:** `backend/app/api/auth_recovery.py`
- **معیار پذیرش:**
  - شناسه ناموجود یا تأییدنشده اجازه ادامه نمی‌دهد
  - همه نشست‌ها باطل می‌شوند
- **تست‌ها:**
  - `test_fr008_*`
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-09 — `NOT STARTED` → `IN PROGRESS` — شروع با اجازه مالک محصول پس از Merge شدن batch `batch/P3-sessions`؛ در batch `batch/P3-account-security` همراه با P3-T08 و P3-T10 (A-25).
  - 2026-12-09 — `IN PROGRESS` → `REVIEW REQUIRED` — `app/api/auth_recovery.py` و `app/services/password_reset.py`، بدون جدول (سند طراحی ۳.۱). پاسخ‌ها وجود حساب را لو نمی‌دهند (تصمیم مالک محصول A-27): `POST /api/auth/password-reset` با `{contact}` فقط شناسه را نرمال می‌کند و برای هر شناسه خوش‌فرم یک پاسخ یکسان می‌دهد. `POST /api/auth/password-reset/otp` با `{contact, code}`: Mock OTP شش‌رقمی (`422 INVALID_OTP`)، سپس برای حساب ACTIVE توکن HS256 ده‌دقیقه‌ای با کلید `HMAC-SHA256(SERVER_RESET_SECRET, user_id ‖ password_hash ‖ contact_value)` در کوکی `reset_token` (مسیر `/api/auth/password-reset`)؛ برای شناسه ناموجود یا تأییدنشده (از جمله شناسه‌ای که فقط ثبت‌نام موقت دارد) توکنی با همان شکل، همان کوکی و همان پاسخ، ولی امضاشده با کلید تصادفی دورریخته که هرگز پذیرفته نمی‌شود؛ پس هیچ مجوز ادامه‌ای صادر نمی‌شود (FR-008). `POST /api/auth/password-reset/password` با `{password}`: بررسی توکن (نامعتبر، منقضی یا جعلی ← `401 RESET_TOKEN_INVALID` و پاک شدن کوکی)، BR-002، هش بیرون از تراکنش، سپس `users FOR NO KEY UPDATE` با بررسی ثابت ماندن هش و شناسه (یک‌بارمصرف بودن توکن)، ذخیره هش و ابطال همه نشست‌ها؛ پاسخ `200` با `next` برابر `login`، پاک شدن کوکی Reset، و پاک شدن کوکی‌های Auth فقط اگر مال همان کاربر باشند. تست‌ها در `tests/test_auth_recovery.py`: `test_fr008_*` (۱۳ تست، شامل `test_fr008_unknown_contact_same_answer_no_permission` که یکسان بودن Status، بدنه و کوکی را برای شناسه موجود و ناموجود بررسی می‌کند). `scripts/check` سبز: ۳۴۲ تست بک‌اند و ۱۰۸ تست فرانت‌اند.
  - 2026-12-09 — `REVIEW REQUIRED` → `APPROVED` — Merge با PR شماره ۲۳ (batch `batch/P3-account-security`، کامیت Merge `9c1ba62`)؛ CI روی `main` سبز.

### P3-T10: اعمال Rate Limit روی Endpointهای حساس

- **وضعیت:** `APPROVED`
- **توضیح:** اتصال Rate Limiter به ثبت‌نام، ورود، درخواست و تأیید OTP و بازیابی رمز با Bucketهای جدول سند طراحی ۳.۳.
- **فاز:** P3، احراز هویت و نشست‌ها
- **اولویت:** بالا | **اندازه:** S
- **وابستگی‌ها:** P1-T07، P3-T09
- **نیازمندی‌های مرتبط:** NFR-011
- **فایل‌های مرتبط:** `backend/app/api/`
- **معیار پذیرش:**
  - هر Endpoint حساس پس از آستانه ۴۲۹ می‌دهد
- **تست‌ها:**
  - `test_nfr011_login_limits`
  - `test_nfr011_register_limits`
  - `test_nfr011_recovery_limits`
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-09 — `NOT STARTED` → `IN PROGRESS` — شروع با اجازه مالک محصول پس از Merge شدن batch `batch/P3-sessions`؛ در batch `batch/P3-account-security` همراه با P3-T08 و P3-T09 (A-25).
  - 2026-12-09 — `IN PROGRESS` → `REVIEW REQUIRED` — Rate Limiter درون‌حافظه‌ای P1-T07 به Endpointها وصل شد، با Bucketهای جدول سند طراحی ۳.۳: ورود (`login`: IP، IP+شناسه، شناسه)؛ شروع، ویرایش و تعیین رمز ثبت‌نام (`register`)؛ تأیید OTP ثبت‌نام و بازیابی (`otp`)؛ شروع و تعیین رمز بازیابی (`recovery`). شناسه پیش از شمارش نرمال می‌شود؛ شناسه با شکل نادرست فقط در Bucket IP شمرده می‌شود. عبور از آستانه ← `429 RATE_LIMITED` با `Retry-After`. تست‌ها در `tests/test_auth_ratelimits.py`: `test_nfr011_login_limits`، `test_nfr011_login_ip_limit`، `test_nfr011_register_limits`، `test_nfr011_registration_otp_limits`، `test_nfr011_recovery_limits` و `test_nfr011_limits_are_configurable`. `scripts/check` سبز: ۳۴۲ تست بک‌اند و ۱۰۸ تست فرانت‌اند.
  - 2026-12-09 — `REVIEW REQUIRED` → `APPROVED` — Merge با PR شماره ۲۳ (batch `batch/P3-account-security`، کامیت Merge `9c1ba62`)؛ CI روی `main` سبز.

### P3-T11: صفحات احراز هویت (فرانت‌اند)

- **وضعیت:** `CANCELLED`
- **توضیح:** ورود، ثبت‌نام، تأیید کد، تعیین رمز و بازیابی رمز مطابق ماکاپ Auth و MLogin؛ محافظ مسیر؛ تمدید Single-flight؛ همه حالت‌های Loading، Error و Validation؛ بدون لینک ارسال دوباره کد.
- **فاز:** P3، احراز هویت و نشست‌ها
- **اولویت:** بالا | **اندازه:** L
- **وابستگی‌ها:** P3-T10، P1-T11
- **نیازمندی‌های مرتبط:** FR-001، FR-002، FR-003، FR-004، FR-006، FR-008، NFR-002، NFR-008، UC-001
- **فایل‌های مرتبط:** `frontend/src/pages/auth/`
- **معیار پذیرش:**
  - جریان UC-001 در مرورگر کامل اجرا می‌شود
  - هیچ توکنی در localStorage نیست
  - ارقام فارسی در موبایل و OTP پذیرفته می‌شوند
- **تست‌ها:**
  - Vitest فرم‌ها
  - سناریوی E2E UC-001 (پیش‌نویس)
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge + تأیید ظاهر (پیش از شروع به دو تسک تقسیم شود)
- **تاریخچه:**
  - 2026-12-09 — بدون تغییر وضعیت — با تأیید مالک محصول به P3-T12 و P3-T13 تقسیم شد (PROJECT-CONTROL بخش ۳). ثبت `CANCELLED` برای این ردیف با مالک محصول است.
  - 2026-12-09 — `NOT STARTED` → `CANCELLED` — با تأیید مالک محصول هنگام تأیید دروازه G3؛ کار آن در P3-T12 و P3-T13 انجام شد.

### P3-T12: نشست، ورود و خروج (فرانت‌اند)

- **وضعیت:** `APPROVED`
- **توضیح:** وضعیت ورود از `GET /api/auth/me` به‌جای فرض موقت P1-T11؛ محافظ مسیر واقعی (کاربر واردنشده به ورود، کاربر واردشده دور از صفحات ورود و ثبت‌نام، بازگشت به مسیر قبلی پس از ورود)؛ صفحه ورود مطابق ماکاپ Auth و MLogin با حالت‌های Loading، Error و Validation؛ خروج از منوی کاربر؛ تمدید Single-flight موجود در `lib/api.ts`.
- **فاز:** P3، احراز هویت و نشست‌ها
- **اولویت:** بالا | **اندازه:** M
- **وابستگی‌ها:** P3-T10، P1-T11
- **نیازمندی‌های مرتبط:** FR-004، FR-006، NFR-002، NFR-008
- **فایل‌های مرتبط:** `frontend/src/pages/auth/`، `frontend/src/stores/auth.ts`، `frontend/src/router/`
- **معیار پذیرش:**
  - هیچ توکنی در localStorage یا sessionStorage نیست
  - کاربر واردنشده به صفحه ورود هدایت می‌شود و پس از ورود به مسیر قبلی برمی‌گردد
  - خروج فقط نشست جاری را می‌بندد و کاربر به صفحه ورود می‌رود
  - ارقام فارسی در موبایل پذیرفته می‌شوند
- **تست‌ها:**
  - Vitest صفحه ورود، Store احراز هویت و محافظ مسیر
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge + تأیید ظاهر
- **تاریخچه:**
  - 2026-12-09 — `NOT STARTED` → `IN PROGRESS` — ساخته‌شده از تقسیم P3-T11 با تأیید مالک محصول؛ شروع پس از Merge شدن batch `batch/P3-account-security`.
  - 2026-12-09 — `IN PROGRESS` → `REVIEW REQUIRED` — Store احراز هویت (`stores/auth.ts`) وضعیت را یک بار از `GET /api/auth/me` می‌گیرد و فقط نام و شناسه‌های کاربر را در حافظه نگه می‌دارد؛ هیچ چیز در localStorage نوشته نمی‌شود. محافظ مسیر واقعی شد و `safeRedirect` فقط مسیرهای داخل برنامه را برای بازگشت پس از ورود می‌پذیرد. صفحه ورود (`pages/auth/LoginPage.vue`) با پیام یکسان برای شناسه یا رمز نادرست، پاک شدن رمز پس از خطا، بنر برای Rate Limit و قطع شبکه، و جلوگیری از ارسال دوباره. خروج فعلاً در صفحه موقت پروفایل است (جای نهایی آن در P4-T05). اگر تمدید نشست شکست بخورد، `setOnLoginRequired` کاربر را از صفحه محافظت‌شده به ورود می‌برد. تست‌ها: `stores/__tests__/auth.test.ts`، `pages/auth/__tests__/LoginPage.test.ts`، تست‌های `safeRedirect` و `test_nfr002_*` در `api.test.ts`. جریان ورود، خطا، بازگشت به `/archive`، خروج و هدایت مهمان در مرورگر روی Development بررسی شد.
  - 2026-12-09 — `REVIEW REQUIRED` → `APPROVED` — Merge با PR شماره ۲۴ (کامیت Merge `951c2c3`).

### P3-T13: ثبت‌نام و بازیابی رمز (فرانت‌اند)

- **وضعیت:** `APPROVED`
- **توضیح:** صفحه ثبت‌نام با زبانه ایمیل و موبایل، صفحه کد تأیید شش‌خانه‌ای با لینک «ویرایش نام یا شماره» و بدون لینک ارسال دوباره کد، صفحه تعیین رمز با چک‌لیست زنده قوانین رمز و بازگشت مستقیم با کوکی ادامه (UC-001 گام ۳)، و بازیابی رمز سه‌مرحله‌ای؛ مطابق ماکاپ Auth و MLogin با همه حالت‌های Loading، Error و Validation.
- **فاز:** P3، احراز هویت و نشست‌ها
- **اولویت:** بالا | **اندازه:** M
- **وابستگی‌ها:** P3-T12
- **نیازمندی‌های مرتبط:** FR-001، FR-002، FR-003، FR-008، NFR-008، UC-001
- **فایل‌های مرتبط:** `frontend/src/pages/auth/`
- **معیار پذیرش:**
  - جریان UC-001 در مرورگر کامل اجرا می‌شود
  - ارقام فارسی در موبایل و OTP پذیرفته می‌شوند
  - لینک ارسال دوباره کد وجود ندارد (ADR-012)
- **تست‌ها:**
  - Vitest فرم‌ها
  - سناریوی UC-001 به‌صورت گام‌های دستی (پیش‌نویس)؛ فایل خودکار `e2e/uc001.spec.ts` در P8-T01
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge + تأیید ظاهر
- **تاریخچه:**
  - 2026-12-09 — ساخته‌شده از تقسیم P3-T11 با تأیید مالک محصول.
  - 2026-12-09 — `NOT STARTED` → `IN PROGRESS` — شروع با تأیید مالک محصول پس از Merge شدن P3-T12.
  - 2026-12-09 — `IN PROGRESS` → `REVIEW REQUIRED` — صفحه ثبت‌نام (`pages/auth/RegisterPage.vue`) در سه مرحله: فرم با زبانه ایمیل و موبایل، کد شش‌خانه‌ای با «ویرایش نام یا شماره» (PATCH فقط با فیلدهای تغییرکرده) و بدون لینک ارسال دوباره، و تعیین رمز با چک‌لیست زنده؛ باز کردن صفحه با کوکی ادامه معتبر مستقیم به مرحله رمز می‌رود (UC-001 گام ۳). `ACCOUNT_EXISTS` با لینک ورود و بازیابی نشان داده می‌شود. صفحه بازیابی (`pages/auth/RecoveryPage.vue`) سه‌مرحله‌ای با نشانگر مراحل؛ هیچ پیامی وجود یا نبود حساب را نشان نمی‌دهد (A-27). پس از ساخت حساب یا تغییر رمز، صفحه ورود پیام موفقیت و شناسه را نشان می‌دهد (فقط در حافظه، نه در URL). کامپوننت‌های `OtpInput`، `PasswordRules`، `ContactTabs` و `AuthHeading`. `lib/api.ts` برای مسیرهای ثبت‌نام و بازیابی دیگر تمدید نشست را امتحان نمی‌کند، تا خطای ۴۰۱ آن‌ها به `LOGIN_REQUIRED` تبدیل نشود. سناریوی دستی UC-001 در `frontend/e2e/UC-001.md`. `pages/auth/AuthPlaceholderPage.vue` که دیگر استفاده نمی‌شد با اجازه مالک محصول حذف شد. جریان UC-001 و بازیابی رمز در مرورگر روی Development کامل اجرا شد.
  - 2026-12-09 — `REVIEW REQUIRED` → `APPROVED` — Merge با PR شماره ۲۵ (کامیت Merge `7545b9c`)؛ ظاهر صفحات و دروازه G3 تأیید شد.

## فاز P4: پروفایل کاربر

### P4-T01: مشاهده پروفایل و ویرایش نام (API)

- **وضعیت:** `APPROVED`
- **توضیح:** خواندن پروفایل با نمایش جداگانه درخواست در انتظار، و ویرایش نام طبق BR-001.
- **فاز:** P4، پروفایل کاربر
- **اولویت:** بالا | **اندازه:** S
- **وابستگی‌ها:** P3-T06
- **نیازمندی‌های مرتبط:** FR-009، BR-001
- **فایل‌های مرتبط:** `backend/app/api/profile.py`
- **معیار پذیرش:**
  - نام نامعتبر رد و نام معتبر Trim و ذخیره می‌شود
- **تست‌ها:**
  - `test_fr009_*`
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-09 — `NOT STARTED` → `IN PROGRESS` — در batch `batch/P4-profile-contacts` همراه P4-T01، P4-T02 و P4-T03؛ شروع با تأیید مالک محصول پس از G3 و تصمیم A-29.
  - 2026-12-09 — `IN PROGRESS` → `REVIEW REQUIRED` — `GET /api/profile` نام، ایمیل، موبایل و درخواست‌های در انتظار (`pending_email`، `pending_phone`) را جدا برمی‌گرداند؛ `PATCH /api/profile` نام را طبق BR-001 ذخیره می‌کند. پیش از هر خواندن، درخواست‌های منقضی کاربر حذف می‌شوند (سند طراحی ۳.۴). تست‌ها: `test_fr009_*`، `test_br001_rename_rejects_invalid_names`، `test_fr033_expired_request_is_not_shown`.
  - 2026-12-09 — `REVIEW REQUIRED` → `APPROVED` — Merge با PR شماره ۲۶ (کامیت Merge `9997d9e`).

### P4-T02: درخواست تغییر ایمیل و موبایل (API)

- **وضعیت:** `APPROVED`
- **توضیح:** افزودن یا تغییر ایمیل و موبایل با رمز فعلی، درخواست ۲۴ ساعته بدون رزرو انحصاری، جایگزینی درخواست هم‌نوع، تأیید با Mock OTP و یکتایی اتمیک، لغو درخواست.
- **فاز:** P4، پروفایل کاربر
- **اولویت:** بالا | **اندازه:** M
- **وابستگی‌ها:** P4-T01
- **نیازمندی‌های مرتبط:** FR-010، FR-011، FR-013، BR-008، NFR-007، UC-002
- **فایل‌های مرتبط:** `backend/app/api/profile_contacts.py`
- **معیار پذیرش:**
  - دو کاربر می‌توانند هم‌زمان یک ایمیل را درخواست کنند و فقط اولین تأیید موفق می‌شود
  - درخواست جدید هم‌نوع قبلی را جایگزین می‌کند
  - جایگزینی شناسه و حذف درخواست در یک تراکنش انجام می‌شود؛ در شکست، شناسه قبلی دست‌نخورده می‌ماند
- **تست‌ها:**
  - `test_fr010_*`
  - `test_fr011_*`
  - `test_fr013_*`
  - `test_uc002_atomic_confirm`
  - `test_nfr007_contact_replace_atomic`
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-09 — `NOT STARTED` → `IN PROGRESS` — در batch `batch/P4-profile-contacts` همراه P4-T01، P4-T02 و P4-T03؛ شروع با تأیید مالک محصول پس از G3 و تصمیم A-29.
  - 2026-12-09 — `IN PROGRESS` → `REVIEW REQUIRED` — `POST /api/profile/contacts/{email|phone}` با رمز فعلی (Argon2 در Thread، سپس بررسی دوباره Hash زیر قفل `users FOR NO KEY UPDATE`)، رد `SAME_CONTACT` و `CONTACT_TAKEN`، و `INSERT ... ON CONFLICT` با پنجره ۲۴ ساعته تازه. `POST .../verify` با Mock OTP زیر `users FOR UPDATE` شناسه را جایگزین می‌کند؛ تضاد UNIQUE در Savepoint گرفته می‌شود، پروفایل بدون تغییر می‌ماند، درخواست حذف و `409 CONTACT_TAKEN` برمی‌گردد. `DELETE .../request` درخواست را لغو می‌کند (FR-013). شروع و تأیید زیر Rate Limit دامنه `otp` هستند. تست‌ها: `test_fr010_*`، `test_fr011_*`، `test_fr013_*`، `test_br008_*`، `test_uc002_*`، و تست هم‌زمانی دو حساب با یک ایمیل.
  - 2026-12-09 — `REVIEW REQUIRED` → `APPROVED` — Merge با PR شماره ۲۶ (کامیت Merge `9997d9e`).

### P4-T03: حذف ایمیل یا موبایل (API)

- **وضعیت:** `APPROVED`
- **توضیح:** حذف با رمز عبور و تضمین باقی ماندن حداقل یک شناسه تأییدشده.
- **فاز:** P4، پروفایل کاربر
- **اولویت:** بالا | **اندازه:** S
- **وابستگی‌ها:** P4-T02
- **نیازمندی‌های مرتبط:** FR-012، BR-009، NFR-007
- **فایل‌های مرتبط:** `backend/app/api/profile_contacts.py`
- **معیار پذیرش:**
  - حذف آخرین شناسه حتی با درخواست در انتظار رد می‌شود
  - بررسی «حداقل یک شناسه» و حذف در یک تراکنش انجام می‌شود تا دو حذف هم‌زمان هر دو شناسه را پاک نکنند
- **تست‌ها:**
  - `test_fr012_*`
  - `test_br009_keep_one_contact`
  - `test_nfr007_contact_delete_atomic`
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-09 — `NOT STARTED` → `IN PROGRESS` — در batch `batch/P4-profile-contacts` همراه P4-T01، P4-T02 و P4-T03؛ شروع با تأیید مالک محصول پس از G3 و تصمیم A-29.
  - 2026-12-09 — `IN PROGRESS` → `REVIEW REQUIRED` — `POST /api/profile/contacts/{email|phone}/remove` با رمز فعلی زیر `users FOR UPDATE`؛ اگر شناسه دیگری نباشد `409 LAST_CONTACT` (درخواست در انتظار حساب نمی‌شود)، اگر شناسه ثبت نشده باشد `404 CONTACT_NOT_SET`. تست‌ها: `test_fr012_*`، `test_br009_last_contact_cannot_be_removed`.
  - 2026-12-09 — `REVIEW REQUIRED` → `APPROVED` — Merge با PR شماره ۲۶ (کامیت Merge `9997d9e`).

### P4-T04: تصویر پروفایل (API)

- **وضعیت:** `APPROVED`
- **توضیح:** آپلود مربع برش‌خورده، بررسی Magic Bytes، فقط JPEG و PNG، سقف ۵ مگابایت و ۴۰۹۶ پیکسل پیش از Decode، کوچک‌سازی به ۵۱۲ و حذف EXIF، جایگزینی و حذف، Endpoint احرازشده سرو فایل.
- **فاز:** P4، پروفایل کاربر
- **اولویت:** بالا | **اندازه:** M
- **وابستگی‌ها:** P4-T01، P1-T08
- **نیازمندی‌های مرتبط:** FR-014، BR-010، NFR-005، NFR-010
- **فایل‌های مرتبط:** `backend/app/api/profile_avatar.py`، `backend/app/images/`
- **معیار پذیرش:**
  - WebP، GIF، SVG و فایل جعلی رد می‌شوند
  - خروجی هیچ EXIFی ندارد
  - کاربر دیگر به فایل دسترسی ندارد
- **تست‌ها:**
  - `test_fr014_*`
  - `test_br010_*`
  - `test_nfr005_magic_bytes`
  - `test_nfr010_avatar_idor`
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-09 — `NOT STARTED` → `IN PROGRESS` — شروع با تأیید مالک محصول، همراه تأیید وابستگی `python-multipart` (A-30).
  - 2026-12-09 — `IN PROGRESS` → `REVIEW REQUIRED` — `POST /api/profile/avatar` (فیلد `file`)، `GET` برای سرو تصویر خود کاربر و `DELETE`. ترتیب بررسی طبق سند طراحی ۴.۱۰: سقف حجم بدنه هنگام دریافت در `BodyLimitMiddleware` (`413 FILE_TOO_LARGE`)، نوع واقعی از Magic Bytes (`422 UNSUPPORTED_IMAGE_TYPE` برای WebP، GIF، SVG و بقیه)، باز کردن با Pillow بدون Decode (`422 INVALID_IMAGE`)، ابعاد از هدر (`422 IMAGE_DIMENSIONS_TOO_LARGE`) و مربع بودن (`422 IMAGE_NOT_SQUARE`). خروجی به حداکثر ۵۱۲×۵۱۲ کوچک و با همان فرمت و فقط با پیکسل‌ها ذخیره می‌شود (بدون EXIF). جایگزینی طبق ۴.۸: اول فایل جدید، بعد تراکنش، بعد حذف فایل قبلی. `GET /api/profile` حالا `avatar_url` (مسیر Endpoint با نسخه) را برمی‌گرداند و کلید ذخیره‌سازی هرگز به کلاینت نمی‌رسد. تست‌ها: `test_fr014_*`، `test_br010_*`، `test_nfr005_*`، `test_nfr010_avatar_idor`.
  - 2026-12-09 — `REVIEW REQUIRED` → `APPROVED` — Merge با PR شماره ۲۷ (کامیت Merge `3e5ab8b`).

### P4-T05: صفحه پروفایل و دیالوگ‌ها (فرانت‌اند) — تقسیم‌شده به P4-T06 و P4-T07

- **وضعیت:** `CANCELLED`
- **توضیح:** صفحه پروفایل دسکتاپ و موبایل، دیالوگ‌های تغییر ایمیل و موبایل، وارد کردن کد درخواست در انتظار، حذف شناسه با خطای حداقل یک شناسه، تغییر رمز، برش آواتار با `vue-advanced-cropper`.
- **فاز:** P4، پروفایل کاربر
- **اولویت:** بالا | **اندازه:** L
- **وابستگی‌ها:** P4-T03، P4-T04، P3-T13
- **نیازمندی‌های مرتبط:** FR-007، FR-009، FR-010، FR-011، FR-012، FR-013، FR-014، NFR-008
- **فایل‌های مرتبط:** `frontend/src/pages/profile/`
- **معیار پذیرش:**
  - مطابق ماکاپ Profile، MProfile و Dialogs
  - همه حالت‌های Loading، Error و Validation
- **تست‌ها:**
  - Vitest دیالوگ‌ها
  - سناریوی E2E UC-002 (پیش‌نویس)
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge + تأیید ظاهر (پیش از شروع به دو تسک تقسیم شود)
- **تاریخچه:**
  - 2026-12-09 — `NOT STARTED` → `CANCELLED` — با تأیید مالک محصول به P4-T06 و P4-T07 تقسیم شد.

### P4-T06: صفحه پروفایل، نام و شناسه‌های تماس (فرانت‌اند)

- **وضعیت:** `APPROVED`
- **توضیح:** صفحه پروفایل دسکتاپ و موبایل، ویرایش نام، خروج، دیالوگ‌های افزودن و تغییر ایمیل و موبایل، وارد کردن کد درخواست در انتظار، لغو درخواست، حذف شناسه با پیام حداقل یک شناسه.
- **فاز:** P4، پروفایل کاربر
- **اولویت:** بالا | **اندازه:** M
- **وابستگی‌ها:** P4-T03، P3-T13
- **نیازمندی‌های مرتبط:** FR-009، FR-010، FR-011، FR-012، FR-013، NFR-008
- **فایل‌های مرتبط:** `frontend/src/pages/profile/`، `frontend/src/components/profile/`
- **معیار پذیرش:**
  - مطابق ماکاپ Profile، MProfile و Dialogs (بخش‌های نام و شناسه‌ها)
  - همه حالت‌های Loading، Error و Validation
  - شناسه قبلی تا تأیید کد نمایش داده می‌شود و درخواست در انتظار جدا نشان داده می‌شود
- **تست‌ها:**
  - Vitest صفحه و دیالوگ‌ها
  - سناریوی E2E UC-002 (پیش‌نویس)
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge + تأیید ظاهر
- **تاریخچه:**
  - 2026-12-09 — `NOT STARTED` → `IN PROGRESS` — ساخته‌شده از تقسیم P4-T05 با تأیید مالک محصول؛ شروع پس از Merge شدن P4-T04.
  - 2026-12-09 — `IN PROGRESS` → `REVIEW REQUIRED` — صفحه مستقل `/profile` (`pages/profile/ProfilePage.vue`) با پیکان بازگشت و بدون منوی کناری، مطابق ماکاپ Profile و MProfile: ویرایش نام (BR-001 پیش از ارسال)، ردیف ایمیل و موبایل با «تغییر» یا «افزودن» و «حذف»، کادر زرد درخواست در انتظار با «وارد کردن کد» و «لغو درخواست» و ساعت باقی‌مانده، و خروج. دیالوگ‌ها در `components/profile/`: تغییر یا افزودن با رمز فعلی، وارد کردن کد (اگر در این فاصله شناسه گرفته شده یا درخواست منقضی شده باشد، دیالوگ بسته و پروفایل دوباره خوانده می‌شود)، و حذف با رمز فعلی؛ اگر شناسه دیگری نباشد پیام «حذف ... ممکن نیست» بدون فیلد رمز نشان داده می‌شود (BR-009). کامپوننت مشترک `BaseDialog` (نگه داشتن فوکوس داخل دیالوگ، Escape، بازگشت فوکوس). تست‌ها: `pages/profile/__tests__/ProfilePage.test.ts` (۱۶ تست). سناریوی دستی `frontend/e2e/UC-002.md`. صفحه موقت `ProfilePlaceholderPage.vue` با اجازه مالک محصول حذف شد. در مرورگر روی Development در دسکتاپ و موبایل بررسی شد.
  - 2026-12-09 — `REVIEW REQUIRED` → `APPROVED` — ظاهر تأیید و با PR شماره ۲۸ Merge شد (کامیت Merge `9819ad2`).

### P4-T07: تصویر پروفایل و تغییر رمز (فرانت‌اند)

- **وضعیت:** `APPROVED`
- **توضیح:** انتخاب و برش ۱:۱ تصویر با `vue-advanced-cropper`، آپلود، جایگزینی و حذف تصویر با پیام‌های خطای نوع، حجم و ابعاد، و دیالوگ تغییر رمز با Endpoint موجود P3-T08.
- **فاز:** P4، پروفایل کاربر
- **اولویت:** بالا | **اندازه:** M
- **وابستگی‌ها:** P4-T04، P4-T06
- **نیازمندی‌های مرتبط:** FR-007، FR-014، NFR-008
- **فایل‌های مرتبط:** `frontend/src/pages/profile/`، `frontend/src/components/profile/`
- **معیار پذیرش:**
  - مطابق ماکاپ Profile، MProfile و Dialogs (بخش‌های تصویر و رمز)
  - همه حالت‌های Loading، Error و Validation
  - فقط تصویر برش‌خورده مربع فرستاده می‌شود
- **تست‌ها:**
  - Vitest دیالوگ تصویر و تغییر رمز
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge + تأیید ظاهر
- **تاریخچه:**
  - 2026-12-09 — ساخته‌شده از تقسیم P4-T05 با تأیید مالک محصول.
  - 2026-12-09 — `NOT STARTED` → `IN PROGRESS` — شروع با دستور مالک محصول پس از Merge شدن P4-T06.
  - 2026-12-09 — `IN PROGRESS` → `REVIEW REQUIRED` — «تغییر تصویر» فایل را انتخاب می‌کند؛ پیش از باز شدن دیالوگ برش، نوع واقعی از بایت‌های ابتدای فایل (فقط JPEG و PNG)، حجم ۵ مگابایت و ابعاد ۴۰۹۶×۴۰۹۶ بررسی می‌شود. دیالوگ برش با `vue-advanced-cropper` (ADR-011) و نوار بزرگ‌نمایی، فقط مربع برش‌خورده را با همان فرمت و حداکثر ۱۰۲۴ پیکسل می‌فرستد؛ خطای سرور در همان دیالوگ نشان داده می‌شود. «حذف تصویر» تصویر را حذف می‌کند. تغییر رمز در دسکتاپ کارت و در موبایل دیالوگ است (`PasswordChangeForm`) و پس از موفقیت پیام «از سایر دستگاه‌ها خارج شدید» می‌آید. بررسی جهت تصویر (EXIF) در Cropper خاموش است، چون آدرس `blob:` را با fetch می‌خواند و CSP آن را می‌بندد؛ مرورگر خودش جهت را اعمال می‌کند. تست‌ها: `pages/profile/__tests__/ProfileAvatarPassword.test.ts` (۱۵ تست). در مرورگر روی Development در دسکتاپ و موبایل بررسی شد.
  - 2026-12-09 — `REVIEW REQUIRED` → `APPROVED` — ظاهر تأیید و با PR شماره ۲۹ Merge شد (کامیت Merge `3e1579e`)؛ دروازه G4 تأیید شد.

## فاز P5: هسته یادداشت و Optimistic Locking

### P5-T01: ایجاد، خواندن و فهرست یادداشت‌ها (API)

- **وضعیت:** `APPROVED`
- **توضیح:** ساخت یادداشت با تشخیص یادداشت خالی، خواندن تکی با `ETag`، فهرست بورد (پین‌شده و سایر) بدون صفحه‌بندی، ایزوله‌سازی بر اساس `user_id`، Mutex بورد.
- **فاز:** P5، هسته یادداشت و Optimistic Locking
- **اولویت:** بالا | **اندازه:** M
- **وابستگی‌ها:** P3-T06
- **نیازمندی‌های مرتبط:** FR-015، BR-011، BR-012، NFR-010
- **فایل‌های مرتبط:** `backend/app/api/notes.py`، `backend/app/services/notes.py`، `backend/app/services/board.py`، `backend/app/domain/notes.py`
- **معیار پذیرش:**
  - یادداشت خالی ساخته نمی‌شود
  - کاربر دیگر ← ۴۰۴
- **تست‌ها:**
  - `test_fr015_*`
  - `test_br011_empty_detection`
  - `test_br012_limits`
  - `test_nfr010_notes_idor`
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-09 — `NOT STARTED` → `IN PROGRESS` — شروع با دستور مالک محصول پس از عبور از G4؛ همراه P5-T03 در یک batch، تا متن یادداشت هیچ‌وقت بدون پاک‌سازی ذخیره نشود.
  - 2026-12-09 — `IN PROGRESS` → `REVIEW REQUIRED` — `POST /api/notes` (یادداشت متنی یا چک‌لیستی، نسخه ۱، بالای Others زیر Mutex بورد، ۲۰۱ با `ETag`)، `GET /api/notes/{id}` با `ETag` (یادداشت سطل زباله هم قابل مشاهده است) و `GET /api/notes` (Pinned و Others بدون صفحه‌بندی). یادداشت خالی ← `422 NOTE_EMPTY`؛ عنوان بیش از ۲۰۰ ← `TITLE_TOO_LONG`؛ متن بیش از ۲۰٬۰۰۰ کاراکتر قابل مشاهده ← `CONTENT_TOO_LONG`؛ سقف‌های چک‌لیست BR-017 هنگام ساخت؛ متن و آیتم با هم ← `BODY_AND_ITEMS`؛ یادداشت کاربر دیگر ← `404 NOTE_NOT_FOUND`. بازشماری بخش نزدیک سقف `sort_order` (سند طراحی ۴.۲) هم پیاده شد. ساخت یادداشت فقط‌تصویری به P6-T03 می‌ماند. تست‌ها: `tests/test_notes.py` (۲۳ تست، شامل ساخت هم‌زمان).
  - 2026-12-09 — `REVIEW REQUIRED` → `APPROVED` — با PR شماره ۳۰ Merge شد (کامیت Merge `b5c3f0d`، batch همراه P5-T03).

### P5-T02: ویرایش با Optimistic Locking و ماتریس ۴.۶

- **وضعیت:** `APPROVED`
- **توضیح:** PATCH با `If-Match`، افزایش `version` و `updated_at` دقیقاً طبق ماتریس بخش ۴.۶ SRS، ۴۰۹ با پاسخ استاندارد، خالی شدن یادداشت و انتقال به سطل زباله هنگام خروج (سند طراحی ۴.۵).
- **فاز:** P5، هسته یادداشت و Optimistic Locking
- **اولویت:** بالا | **اندازه:** M
- **وابستگی‌ها:** P5-T01
- **نیازمندی‌های مرتبط:** FR-015، FR-017، BR-011، BR-013، BR-023، NFR-007، UC-003
- **فایل‌های مرتبط:** `backend/app/services/notes.py`، `backend/app/services/versions.py`، `backend/app/api/notes.py`
- **معیار پذیرش:**
  - ویرایش هم‌زمان دوم ← `409 VERSION_CONFLICT`
  - مقایسه و افزایش `version` در یک دستور اتمیک انجام می‌شود
  - عنوان و متن بدنه: `version` و `updated_at` به‌روز و Snapshot طبق BR-016 ثبت می‌شود
  - تغییر قالب‌بندی Rich Text: `version` و `updated_at` به‌روز، بدون Snapshot
- **تست‌ها:**
  - `test_fr017_version_conflict`
  - `test_nfr007_version_update_atomic`
  - `test_matrix_46_title_body`
  - `test_matrix_46_formatting`
  - `test_uc003_two_devices`
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-09 — `NOT STARTED` → `IN PROGRESS` — شروع پس از Merge شدن P5-T01 و P5-T03.
  - 2026-12-09 — `IN PROGRESS` → `REVIEW REQUIRED` — `PATCH /api/notes/{id}` با `If-Match`: نبود هدر ← `428 PRECONDITION_REQUIRED`، فرمت نامعتبر ← `400 INVALID_IF_MATCH_HEADER`، نسخه مغایر ← `409 VERSION_CONFLICT` با `current_version` در `detail` (قالب یکسان ADR-013). ردیف قفل می‌شود و خود `UPDATE` هم شرط `version = :expected` دارد، پس مقایسه و افزایش در یک دستور اتمیک است. عنوان و متن: `version` و `updated_at` و Snapshot حالت پیش از تغییر طبق قواعد ۱ و ۲ سند طراحی ۴.۴ (اولین ذخیره جلسه، ۵ دقیقه، بدون تکرار، سقف ۳۰)؛ قالب‌بندی تنها: بدون Snapshot؛ ذخیره بدون تغییر نسخه را بالا نمی‌برد. ذخیره‌ای که یادداشت را خالی کند ← `422 NOTE_EMPTY`؛ `finalize_empty_to_trash` زیر Mutex بورد یادداشت را با آخرین محتوا به سطل زباله می‌برد (`version + 1`، بدون `updated_at` و Snapshot). یادداشت سطل زباله ← `409 NOTE_IS_TRASHED`. `flush`، فهرست و دانلود تاریخچه به P5-T04 می‌ماند. تست‌ها: `tests/test_notes_edit.py` (۲۵ تست، شامل ۵ ذخیره هم‌زمان).
  - 2026-12-09 — `REVIEW REQUIRED` → `APPROVED` — با PR شماره ۳۱ Merge شد (کامیت Merge `2c0eae2`).

### P5-T03: پاک‌سازی Rich Text

- **وضعیت:** `APPROVED`
- **توضیح:** پاک‌سازی `content_html` با `nh3` و فهرست مجاز ADR-011، ساخت `content_plain_text` و شمارش ۲۰٬۰۰۰ کاراکتر قابل مشاهده.
- **فاز:** P5، هسته یادداشت و Optimistic Locking
- **اولویت:** بالا | **اندازه:** S
- **وابستگی‌ها:** P5-T01
- **نیازمندی‌های مرتبط:** FR-018، BR-014، NFR-006، BR-012
- **فایل‌های مرتبط:** `backend/app/domain/rich_text.py`
- **معیار پذیرش:**
  - اسکریپت، لینک و Attributeها حذف می‌شوند
  - URLها متن ساده می‌مانند
- **تست‌ها:**
  - `test_nfr006_*`
  - `test_br014_*`
  - `test_fr018_*`
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge (D-03 با A-31 گرفته شد)
- **تاریخچه:**
  - 2026-12-09 — `NOT STARTED` → `IN PROGRESS` — همراه P5-T01 در یک batch.
  - 2026-12-09 — `IN PROGRESS` → `REVIEW REQUIRED` — `nh3` فقط `b`، `i`، `u`، `h1`، `h2` و `p` را بدون هیچ Attribute نگه می‌دارد (ADR-011، A-31)؛ اسکریپت و استایل با محتوا حذف می‌شوند، تگ‌های دیگر (از جمله لینک، `strong`، `em` و `br`) حذف و متنشان حفظ می‌شود. متن ساده با یک خط برای هر بلوک ساخته و برای سقف ۲۰٬۰۰۰ شمرده می‌شود؛ متن فقط‌فاصله بدنه حساب نمی‌شود. تست‌ها: `tests/test_rich_text.py` (۱۵ تست).
  - 2026-12-09 — `REVIEW REQUIRED` → `APPROVED` — با PR شماره ۳۰ Merge شد (کامیت Merge `b5c3f0d`، batch همراه P5-T01).

### P5-T04: تاریخچه نسخه‌ها (API)

- **وضعیت:** `APPROVED`
- **توضیح:** Snapshot متنی پیش از اولین تغییر جلسه، حداکثر هر ۵ دقیقه و هنگام خروج، بدون تکرار، سقف ۳۰ نسخه، فهرست و دانلود `.txt`.
- **فاز:** P5، هسته یادداشت و Optimistic Locking
- **اولویت:** متوسط | **اندازه:** M
- **وابستگی‌ها:** P5-T02
- **نیازمندی‌های مرتبط:** FR-022، BR-016، UC-006
- **فایل‌های مرتبط:** `backend/app/services/versions.py`
- **معیار پذیرش:**
  - نسخه سی‌ویکم قدیمی‌ترین را حذف می‌کند
  - Snapshot تکراری ساخته نمی‌شود
  - UC-006 گام ۴: دانلود `.txt` یک نسخه قدیمی یادداشت جاری را تغییر نمی‌دهد
- **تست‌ها:**
  - `test_fr022_*`
  - `test_br016_*`
  - `test_uc006_download_txt`
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-09 — `NOT STARTED` → `IN PROGRESS` — شروع پس از Merge شدن P5-T02، همراه P5-T05 در batch `batch/P5-history-order`.
  - 2026-12-09 — `IN PROGRESS` → `REVIEW REQUIRED` — Snapshot هنگام ذخیره در P5-T02 پیاده شده بود؛ این تسک قاعده ۳ را اضافه کرد: `POST /api/notes/{id}/versions/flush` (بدون `If-Match`، بدون تغییر `version` و `updated_at`، فقط اگر با آخرین Snapshot فرق کند؛ یادداشت سطل زباله ← `409 NOTE_IS_TRASHED`). `GET /api/notes/{id}/versions` فهرست را از جدید به قدیم با زمان ثبت برمی‌گرداند (برای یادداشت سطل زباله هم مجاز). `GET /api/notes/{id}/versions/{version_id}` فایل `.txt` را طبق سند طراحی ۲.۷ می‌دهد (UTF-8 با BOM، پایان خط CRLF، `[x]` و `[ ]` برای چک‌لیست) و یادداشت جاری را تغییر نمی‌دهد. نسخه یادداشت دیگر ← `404 VERSION_NOT_FOUND`. تست‌ها: `tests/test_notes_history.py` (۱۲ تست).
  - 2026-12-09 — `REVIEW REQUIRED` → `APPROVED` — با PR شماره ۳۲ Merge شد (کامیت Merge `59684ac`، batch همراه P5-T05).

### P5-T05: ترتیب دستی، پین و برداشتن پین (API)

- **وضعیت:** `APPROVED`
- **توضیح:** جابه‌جایی `sort_order` داخل هر بخش (بدون تغییر version و updated_at)، پین و Unpin با قواعد BR-024.
- **فاز:** P5، هسته یادداشت و Optimistic Locking
- **اولویت:** بالا | **اندازه:** S
- **وابستگی‌ها:** P5-T02
- **نیازمندی‌های مرتبط:** FR-021، FR-030، BR-024، BR-013، BR-023، UC-006
- **فایل‌های مرتبط:** `backend/app/api/notes.py`
- **معیار پذیرش:**
  - جابه‌جایی بین بخش پین‌شده و سایر مجاز نیست
  - Unpin یادداشت را به بالای بخش مقصد می‌برد (UC-006 گام ۱)
  - Pin و Unpin: `version` بررسی و یک واحد افزایش می‌یابد، `updated_at` تغییر نمی‌کند، Snapshot ساخته نمی‌شود
  - جابه‌جایی `sort_order`: `version`، `updated_at` و تاریخچه تغییر نمی‌کنند
- **تست‌ها:**
  - `test_fr021_reorder`
  - `test_fr030_pin_unpin`
  - `test_br024_*`
  - `test_matrix_46_pin_unpin`
  - `test_matrix_46_sort_order`
  - `test_uc006_unpin_to_top`
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-09 — `NOT STARTED` → `IN PROGRESS` — همراه P5-T04 در یک batch.
  - 2026-12-09 — `IN PROGRESS` → `REVIEW REQUIRED` — `POST /api/notes/{id}/pin` و `/unpin` با `If-Match` زیر Mutex بورد: پین به بالای Pinned (یادداشت آرشیوشده `ACTIVE` می‌شود)، Unpin به بالای Others؛ `version + 1`، بدون `updated_at` و Snapshot؛ درخواست وضعیت فعلی چیزی را تغییر نمی‌دهد. `POST /api/notes/{id}/move` با `{previous_id}` کارت را درست بعد از کارت داده‌شده (یا اول بخش) می‌گذارد: میانه دو همسایه، و بازشماری بخش وقتی جا نباشد یا مقدار از بازه خارج شود؛ بدون `If-Match` و بدون تغییر `version`، `updated_at` و تاریخچه. جابه‌جایی بین Pinned و Others ← `422 MOVE_ACROSS_SECTIONS`؛ آرشیو ← `422 MOVE_NOT_ALLOWED`. تست‌ها: `tests/test_notes_order.py` (۱۵ تست).
  - 2026-12-09 — `REVIEW REQUIRED` → `APPROVED` — با PR شماره ۳۲ Merge شد (کامیت Merge `59684ac`، batch همراه P5-T04).

### P5-T06: بورد یادداشت‌ها (فرانت‌اند)

- **وضعیت:** `CANCELLED`
- **توضیح:** Grid هم‌عرض و List با ذخیره در localStorage، کارت‌ها، بخش پین‌شده و سایر، Drag & Drop با `vuedraggable` در دسکتاپ و لمس طولانی در موبایل، منوی ⋮ موبایل، Skeleton، Empty و Error.
- **فاز:** P5، هسته یادداشت و Optimistic Locking
- **اولویت:** بالا | **اندازه:** L
- **وابستگی‌ها:** P5-T05، P1-T11
- **نیازمندی‌های مرتبط:** FR-021، FR-030، NFR-008
- **فایل‌های مرتبط:** `frontend/src/pages/board/`
- **معیار پذیرش:**
  - مطابق ماکاپ Board، BoardList، MBoard و MCardMenu
  - تغییر ترتیب پس از Refresh حفظ می‌شود
- **تست‌ها:**
  - Vitest Store بورد
  - سناریوی E2E جابه‌جایی
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge + تأیید ظاهر (پیش از شروع به دو تسک تقسیم شود)
- **تاریخچه:**
  - 2026-12-09 — `NOT STARTED` → `CANCELLED` — با تأیید مالک محصول به P5-T09 و P5-T10 تقسیم شد.

### P5-T07: ویرایشگر متنی، ذخیره خودکار و تعارض (فرانت‌اند)

- **وضعیت:** `CANCELLED`
- **توضیح:** TipTap با Bold، Italic، Underline، H1 و H2، Undo و Redo با Ctrl+Z و Ctrl+Y، ذخیره خودکار (۱ ثانیه و حداکثر هر ۵ ثانیه)، وضعیت ذخیره سه‌حالته، پیش‌نویس IndexedDB، دیالوگ تعارض ۴۰۹ و ذخیره به‌عنوان یادداشت مستقل.
- **فاز:** P5، هسته یادداشت و Optimistic Locking
- **اولویت:** بالا | **اندازه:** L
- **وابستگی‌ها:** P5-T03، P5-T02، P1-T10
- **نیازمندی‌های مرتبط:** FR-015، FR-016، FR-017، FR-018، FR-019، NFR-009، UC-003
- **فایل‌های مرتبط:** `frontend/src/components/editor/`
- **معیار پذیرش:**
  - قطع شبکه تغییرات را در IndexedDB نگه می‌دارد و پس از اتصال بازیابی می‌کند
  - تعارض پیام FR-017 را نشان می‌دهد
- **تست‌ها:**
  - Vitest منطق ذخیره خودکار
  - سناریوی E2E UC-003
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge + تأیید ظاهر (پیش از شروع به دو تسک تقسیم شود)
- **تاریخچه:**
  - 2026-12-09 — `NOT STARTED` → `CANCELLED` — با تأیید مالک محصول به P5-T11 و P5-T12 تقسیم شد.

### P5-T08: دیالوگ تاریخچه نسخه‌ها (فرانت‌اند)

- **وضعیت:** `APPROVED`
- **توضیح:** فهرست نسخه‌ها و دانلود `.txt`، بدون Restore (FR-022).
- **فاز:** P5، هسته یادداشت و Optimistic Locking
- **اولویت:** متوسط | **اندازه:** S
- **وابستگی‌ها:** P5-T04، P5-T11
- **نیازمندی‌های مرتبط:** FR-022
- **فایل‌های مرتبط:** `frontend/src/components/editor/VersionHistory.vue`، `frontend/src/components/editor/NoteEditor.vue`، `frontend/src/lib/notes.ts`، `frontend/src/lib/api.ts`
- **معیار پذیرش:**
  - مطابق دیالوگ تاریخچه در ماکاپ Dialogs
- **تست‌ها:**
  - `components/editor/__tests__/VersionHistory.test.ts` (`test_fr022_*`)
  - `components/editor/__tests__/NoteEditor.test.ts` (`test_fr022_more_menu_*`، `test_fr022_no_history_*`)
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge + تأیید ظاهر
- **تاریخچه:**
  - 2026-12-09 — `NOT STARTED` → `IN PROGRESS` — شروع پس از Merge P5-T12 با دستور مالک محصول.
  - 2026-12-09 — `IN PROGRESS` → `REVIEW REQUIRED` — منوی ⋮ «گزینه‌های بیشتر» در ویرایشگر (پایین دیالوگ در دسکتاپ و نوار پایین در موبایل، طبق ماکاپ‌های EditorText و MEditor) با گزینه «تاریخچه نسخه‌ها»؛ گزینه‌های دیگر این منو (تبدیل، کپی، سطل زباله) با تسک‌های خودشان می‌آیند. دیالوگ تاریخچه طبق ماکاپ Dialogs: ردیف «نسخه فعلی» با زمان آخرین ویرایش، سپس حداکثر ۳۰ نسخه از جدید به قدیم، هر کدام با «دانلود .txt» (فایل با نام سرور، بدون تغییر یادداشت). حالت‌های بارگذاری، خالی («هنوز نسخه قبلی‌ای ذخیره نشده است.») و خطا با «تلاش دوباره»، و خطای دانلود. Escape فقط دیالوگ را می‌بندد. «پیش‌نمایش متن» که در توضیح این تسک آمده بود ساخته نشد، چون در FR-022 و ماکاپ نیست (SRS بالاتر است)؛ با تأیید مالک محصول توضیح تسک با SRS یکی شد. بدون Restore (FR-022). تست‌ها: ۹ تست Vitest؛ در مرورگر در دسکتاپ و موبایل و محتوای فایل دانلودی بررسی شد.
  - 2026-12-09 — `REVIEW REQUIRED` → `APPROVED` — ظاهر و رفتار تأیید شد و مالک محصول PR #37 را Merge کرد (merge `b226a93`). آزمون دروازه G5 (UC-003 با دو پنجره هم‌زمان) قبول شد و مالک محصول شروع P6 را تأیید کرد.

### P5-T09: بورد و کارت‌ها (فرانت‌اند)

- **وضعیت:** `APPROVED`
- **توضیح:** صفحه اصلی با بخش‌های پین‌شده و سایر، Grid هم‌عرض و List با ذخیره در localStorage، کارت‌ها با پیش‌نمایش متن و چک‌لیست، پین و Unpin (دکمه کارت در دسکتاپ، منوی ⋮ در موبایل)، Skeleton، Empty و Error.
- **فاز:** P5، هسته یادداشت و Optimistic Locking
- **اولویت:** بالا | **اندازه:** M
- **وابستگی‌ها:** P5-T05، P1-T11
- **نیازمندی‌های مرتبط:** FR-021، FR-030، NFR-008
- **فایل‌های مرتبط:** `frontend/src/pages/board/`، `frontend/src/stores/board.ts`
- **معیار پذیرش:**
  - مطابق ماکاپ Board، BoardList، MBoard و MCardMenu
  - نمای Grid یا List پس از Refresh حفظ می‌شود
  - پین و Unpin کارت را به بالای بخش مقصد می‌برد
- **تست‌ها:**
  - `pages/board/__tests__/BoardPage.test.ts` (`test_fr021_*`، `test_fr030_*`، `test_nfr006_*`، `test_nfr008_*`)
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge + تأیید ظاهر
- **تاریخچه:**
  - 2026-12-09 — `NOT STARTED` → `IN PROGRESS` — از تقسیم P5-T06 با تأیید مالک محصول ساخته شد. شروع با دستور مالک محصول.
  - 2026-12-09 — `IN PROGRESS` → `REVIEW REQUIRED` — صفحه اصلی جای Placeholder را گرفت: Store بورد (`stores/board.ts`)، کارت با رنگ، عنوان، پیش‌نمایش متن غنی و آیتم‌های باز چک‌لیست با «+ N مورد انجام‌شده»؛ بخش‌های «پین‌شده» و «سایر یادداشت‌ها» (سرتیترها فقط وقتی یادداشت پین‌شده هست)؛ Grid هم‌عرض (دو ستون در موبایل، ستون‌های ۲۴۰ پیکسلی به بالا) و List با حداکثر ۶۴۰ پیکسل؛ انتخاب نما در localStorage. پین و Unpin با `If-Match`: دکمه سنجاق روی کارت در دسکتاپ (هنگام Hover یا فوکوس) و Bottom Sheet منوی ⋮ در موبایل؛ تعارض نسخه بورد را دوباره بارگذاری و پیام خطا نشان می‌دهد. HTML کارت پیش از `v-html` در کلاینت هم پاک‌سازی می‌شود (`lib/richText.ts`، NFR-006). Skeleton، Empty و Error با تلاش دوباره. سایر دکمه‌های کارت (رنگ، تصویر، برچسب، آرشیو) و باز کردن ویرایشگر با فازهای خودشان می‌آیند. تست‌ها: ۱۴ تست Vitest؛ در مرورگر روی Development در دسکتاپ و موبایل بررسی شد.
  - 2026-12-09 — `REVIEW REQUIRED` → `APPROVED` — ظاهر تأیید شد و مالک محصول PR #33 را Merge کرد (merge `9521645`).

### P5-T10: جابه‌جایی کارت‌ها (فرانت‌اند)

- **وضعیت:** `APPROVED`
- **توضیح:** Drag & Drop با `vuedraggable` در دسکتاپ و لمس طولانی در موبایل، فقط داخل هر بخش، فراخوانی `move` و برگرداندن کارت در صورت خطا.
- **فاز:** P5، هسته یادداشت و Optimistic Locking
- **اولویت:** بالا | **اندازه:** M
- **وابستگی‌ها:** P5-T09
- **نیازمندی‌های مرتبط:** FR-021، NFR-008
- **فایل‌های مرتبط:** `frontend/src/pages/board/`، `frontend/src/stores/board.ts`، `frontend/src/lib/notes.ts`، `frontend/src/lib/sortableRtlGrid.ts`
- **معیار پذیرش:**
  - تغییر ترتیب پس از Refresh حفظ می‌شود
  - جابه‌جایی بین پین‌شده و سایر ممکن نیست
  - خطای سرور کارت را به جای قبلی برمی‌گرداند
- **تست‌ها:**
  - `pages/board/__tests__/BoardPage.test.ts` (`test_fr021_drag_*`، `test_fr021_failed_move_*`، `test_fr021_refused_move_*`، `test_fr021_sections_*`)
  - `lib/__tests__/sortableRtlGrid.test.ts` (`test_fr021_card_*`)
  - سناریوی دستی جابه‌جایی در دسکتاپ و موبایل
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge + تأیید ظاهر
- **تاریخچه:**
  - 2026-12-09 — از تقسیم P5-T06 با تأیید مالک محصول ساخته شد.
  - 2026-12-09 — `NOT STARTED` → `IN PROGRESS` — شروع پس از Merge P5-T09 با دستور مالک محصول.
  - 2026-12-09 — `IN PROGRESS` → `REVIEW REQUIRED` — Drag & Drop با `vuedraggable` (فهرست‌شده در ADR-011): هر بخش یک فهرست جدا است، پس کارت از «پین‌شده» به «سایر» یا برعکس نمی‌رود. ماوس بی‌درنگ می‌کشد و لمس ۳۰۰ میلی‌ثانیه نگه داشتن لازم دارد تا اسکرول موبایل خراب نشود. محل رها کردن با کادر خط‌چین سبز (ماکاپ Board) نشان داده می‌شود. کارت فوراً جابه‌جا می‌شود و `POST /notes/{id}/move` با شناسه کارت قبلی فرستاده می‌شود؛ اگر شبکه یا سرور خطا بدهد کارت‌ها به ترتیب قبلی برمی‌گردند و پیام خطا نمایش داده می‌شود؛ اگر سرور جابه‌جایی را رد کند (مثلاً یادداشت در دستگاه دیگری تغییر کرده) بورد دوباره بارگذاری می‌شود. تست‌ها: ۵ تست Vitest؛ در مرورگر حفظ ترتیب پس از Refresh و ممنوع بودن کشیدن بین بخش‌ها بررسی شد.
  - 2026-12-09 — `REVIEW REQUIRED` (اصلاح پس از بازبینی) — مالک محصول گزارش داد جابه‌جایی در دسکتاپ دقیق نیست. علت: SortableJS برای تشخیص «بعد از آخرین کارت» و «قبل از اولین کارت» لبه‌های چپ و راست را مثل Grid چپ‌به‌راست مقایسه می‌کند؛ در Grid راست‌به‌چپ این شرط روی بیشتر کارت‌های ردیف اول و آخر درست می‌شد و کارت به اول یا آخر بخش می‌پرید. راه‌حل: افزونه کوچک `lib/sortableRtlGrid.ts` که جای کارت را فقط از کارت زیر اشاره‌گر و ترتیب آن‌ها تعیین می‌کند (مستقل از جهت نوشتن، بدون پرش روی فاصله بین کارت‌ها، با حاشیه ۱۵٪ برای جلوگیری از لرزش کارت‌های با ارتفاع متفاوت)؛ حالت Fallback برای رفتار یکسان ماوس و لمس؛ دکمه‌های کارت کشیدن را شروع نمی‌کنند؛ متن کارت هنگام لمس طولانی انتخاب نمی‌شود. `sortablejs` (همان کتابخانه داخل `vuedraggable`، ADR-011) مستقیم در `package.json` آمد چون افزونه آن را import می‌کند. بررسی در مرورگر با رویدادهای واقعی اشاره‌گر: ۶۲ جابه‌جایی تصادفی در Grid و List دسکتاپ و ۱۵ جابه‌جایی لمسی در موبایل، همه با ترتیب درست و برابر با سرور؛ کشیدن بین بخش‌ها، رها کردن روی فضای خالی، کلیک دکمه پین، منوی ⋮، کشیدن سریع انگشت بدون لمس طولانی و اسکرول خودکار هنگام کشیدن هم بررسی شد.
  - 2026-12-09 — `REVIEW REQUIRED` → `APPROVED` — مالک محصول PR #34 را Merge کرد (merge `ec0ebb9`).

### P5-T11: ویرایشگر متنی و ذخیره خودکار (فرانت‌اند)

- **وضعیت:** `APPROVED`
- **توضیح:** ساخت و باز کردن یادداشت (دیالوگ دسکتاپ، تمام‌صفحه موبایل)، TipTap طبق A-31 با Bold، Italic، Underline، H1، H2، Normal Text و Remove Formatting، Undo و Redo با Ctrl+Z و Ctrl+Y، ذخیره خودکار (۱ ثانیه و حداکثر هر ۵ ثانیه) با وضعیت سه‌حالته، و رفتار خروج (ساخت یادداشت جدید، `flush`، انتقال یادداشت خالی‌شده به سطل زباله).
- **فاز:** P5، هسته یادداشت و Optimistic Locking
- **اولویت:** بالا | **اندازه:** M
- **وابستگی‌ها:** P5-T09، P5-T02، P5-T03، P1-T10
- **نیازمندی‌های مرتبط:** FR-015، FR-016، FR-018، FR-019، NFR-008
- **فایل‌های مرتبط:** `frontend/src/components/editor/`، `frontend/src/lib/noteSession.ts`، `frontend/src/lib/editorExtensions.ts`، `frontend/src/lib/notes.ts`، `frontend/src/pages/board/BoardPage.vue`، `frontend/src/stores/board.ts`
- **معیار پذیرش:**
  - مطابق ماکاپ EditorText و MEditor
  - یادداشت جدید خالی ساخته نمی‌شود
  - TipTap فقط تگ‌های A-31 را تولید می‌کند
- **تست‌ها:**
  - `lib/__tests__/noteSession.test.ts` (`test_fr016_*`، `test_fr015_*`، `test_br011_*`، `test_br016_*`)
  - `components/editor/__tests__/NoteEditor.test.ts` (`test_fr018_*`، `test_a31_*`، `test_fr019_*`، `test_fr015_*`، `test_fr016_*`)
  - `pages/board/__tests__/BoardPage.test.ts` (بخش «editor on the board»)
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge + تأیید ظاهر
- **تاریخچه:**
  - 2026-12-09 — از تقسیم P5-T07 با تأیید مالک محصول ساخته شد.
  - 2026-12-09 — `NOT STARTED` → `IN PROGRESS` — شروع پس از Merge P5-T10 با دستور مالک محصول.
  - 2026-12-09 — `IN PROGRESS` → `REVIEW REQUIRED` — ویرایشگر با TipTap (ADR-011، نسخه 3.35.2): فقط تگ‌های b، i، u، h1، h2 و p تولید می‌شوند (Paste هم به همین‌ها کاهش می‌یابد) و فقط Ctrl+Z و Ctrl+Y کلید میانبر دارند (A-31). دسکتاپ دیالوگ ۶۴۰ پیکسلی روی بورد و موبایل تمام‌صفحه، هر دو به رنگ یادداشت؛ نوار قالب‌بندی، واگرد و انجام دوباره، پین، «ویرایش: زمان» و وضعیت «در حال ذخیره… / ذخیره شد / خطا در ذخیره» با دکمه «تلاش دوباره». ذخیره خودکار ۱ ثانیه پس از توقف تایپ و حداکثر هر ۵ ثانیه، یک درخواست در هر لحظه با نسخه تازه، `first_save_in_session` فقط بار اول. یادداشت جدید با اولین محتوای معتبر ساخته می‌شود و یادداشت جدید خالی ساخته نمی‌شود. خروج: ذخیره باقی‌مانده، سپس `flush`، یا انتقال یادداشت خالی‌شده به سطل زباله با پیام؛ اگر ذخیره آخر خطا بدهد ویرایشگر باز می‌ماند تا چیزی از دست نرود. بستن تب با `keepalive`. کادر «یادداشت بنویسید…» در دسکتاپ و دکمه + در موبایل؛ کلیک یا Enter روی کارت ویرایشگر را باز می‌کند (کلیک پایان کشیدن کارت را باز نمی‌کند). نشانی `?note=<id>` باعث می‌شود دکمه بازگشت موبایل ویرایشگر را ببندد و Refresh آن را دوباره باز کند. ویرایش آیتم‌های چک‌لیست (P6-T08)، رنگ، تصویر، برچسب، آرشیو، تاریخچه (P5-T08) و پیش‌نویس آفلاین و تعارض (P5-T12) با تسک‌های خودشان می‌آیند؛ آیتم‌های چک‌لیست فعلاً فقط نمایش داده می‌شوند. تست‌ها: ۳۳ تست Vitest جدید؛ در مرورگر روی Development در دسکتاپ و موبایل بررسی شد (از جمله قطع API و «تلاش دوباره»).
  - 2026-12-09 — `REVIEW REQUIRED` → `APPROVED` — ظاهر و رفتار تأیید شد و مالک محصول PR #35 را Merge کرد (merge `2653a10`).

### P5-T12: پیش‌نویس آفلاین و تعارض (فرانت‌اند)

- **وضعیت:** `APPROVED`
- **توضیح:** پیش‌نویس IndexedDB با `idb-keyval` (کلید با `user_id`، پاک شدن هنگام Logout)، دیالوگ تعارض ۴۰۹ با بارگذاری نسخه جدید یا ذخیره به‌عنوان یادداشت مستقل، تشخیص تعارض کاذب پس از گم شدن پاسخ و رفتار ۴۰۴ و `NOTE_IS_TRASHED` (سند طراحی ۴.۶).
- **فاز:** P5، هسته یادداشت و Optimistic Locking
- **اولویت:** بالا | **اندازه:** M
- **وابستگی‌ها:** P5-T11
- **نیازمندی‌های مرتبط:** FR-016، FR-017، NFR-009، UC-003
- **فایل‌های مرتبط:** `frontend/src/components/editor/`، `frontend/src/lib/drafts.ts`، `frontend/src/lib/draftSync.ts`، `frontend/src/lib/noteSession.ts`، `frontend/src/pages/board/BoardPage.vue`، `frontend/src/stores/auth.ts`، `backend/app/api/auth_session.py`
- **معیار پذیرش:**
  - قطع شبکه تغییرات را در IndexedDB نگه می‌دارد و پس از اتصال بازیابی می‌کند
  - تعارض پیام FR-017 را نشان می‌دهد
- **تست‌ها:**
  - `lib/__tests__/drafts.test.ts`، `lib/__tests__/draftSync.test.ts`، `lib/__tests__/noteSession.test.ts` (`test_fr016_*`، `test_fr017_*`، `test_nfr009_*`)
  - `components/editor/__tests__/NoteEditor.test.ts` (`test_uc003_*`، `test_fr016_*`، `test_fr017_*`)
  - `pages/board/__tests__/BoardPage.test.ts` (بخش «drafts on the board»)، `stores/__tests__/auth.test.ts` (`test_fr016_logout_removes_this_users_drafts`)
  - بک‌اند: `test_fr004_login_with_mobile` و `test_fr005_me_with_valid_session` با فیلد `id`
  - سناریوی دستی UC-003 و قطع API در مرورگر
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge + تأیید ظاهر
- **تاریخچه:**
  - 2026-12-09 — از تقسیم P5-T07 با تأیید مالک محصول ساخته شد.
  - 2026-12-09 — `NOT STARTED` → `IN PROGRESS` — شروع پس از Merge P5-T11 با دستور مالک محصول.
  - 2026-12-09 — `IN PROGRESS` → `REVIEW REQUIRED` — پیش‌نویس با `idb-keyval` (ADR-011): وقتی ذخیره به خطای شبکه یا سرور (۰، ۴۲۹، ۵xx) می‌خورد، متن در ویرایشگر می‌ماند و در IndexedDB با کلید `user_id` نگه داشته می‌شود؛ بنر خطای ذخیره طبق ماکاپ Dialogs. ویرایشگر را می‌توان بست و پیش‌نویس هنگام بارگذاری صفحه، وصل شدن اینترنت (`online`) و بستن ویرایشگر روی همان نسخه پایه (`If-Match`) فرستاده و پس از موفقیت پاک می‌شود. تعارض ۴۰۹: اگر سرور همین متن را داشته باشد (پاسخ قبلی گم شده) ذخیره موفق حساب می‌شود؛ وگرنه ذخیره خودکار متوقف و دیالوگ «این یادداشت در دستگاه دیگری تغییر کرده است» با «بارگذاری نسخه جدید» و «ذخیره تغییرات من به‌عنوان یادداشت جدید» نمایش داده می‌شود (Escape آن را رد نمی‌کند). یادداشت حذف‌شده (۴۰۴) یا در سطل زباله: دیالوگ با «ذخیره به‌عنوان یادداشت جدید» و «بعداً» (پیش‌نویس می‌ماند). پیش‌نویس‌هایی که منتظر تصمیم کاربرند در یک نوار زرد بالای یادداشت‌ها با دکمه «بررسی» فهرست می‌شوند (ماکاپ ندارد؛ چون ADR-012 دکمه Toast را فقط برای آرشیو مجاز می‌داند). Logout پیش‌نویس‌های همان کاربر را پاک می‌کند. بک‌اند: فیلد `id` به پاسخ ورود و `/api/auth/me` اضافه شد (گزینه الف، تصمیم A-32 با تأیید مالک محصول). تست‌ها: ۳۷ تست Vitest جدید و ۲ تست بک‌اند به‌روزشده؛ در مرورگر قطع و وصل API، بستن ویرایشگر در قطعی و ارسال پس از وصل، هر دو گزینه UC-003، و Refresh با دیالوگ باز بررسی شد.
  - 2026-12-09 — `REVIEW REQUIRED` → `APPROVED` — ظاهر و رفتار تأیید شد و مالک محصول PR #36 را Merge کرد (merge `88ddcff`).

## فاز P6: چک‌لیست، تصویر، رنگ و برچسب

### P6-T01: چک‌لیست (API)

- **وضعیت:** `APPROVED`
- **توضیح:** افزودن، ویرایش، تیک، جابه‌جایی و حذف آیتم‌ها، حذف تیک‌خورده‌ها و برداشتن همه تیک‌ها، سقف ۲۰۰ آیتم، ۵۰۰ و ۲۰٬۰۰۰ کاراکتر.
- **فاز:** P6، چک‌لیست، تصویر، رنگ و برچسب
- **اولویت:** بالا | **اندازه:** M
- **وابستگی‌ها:** P5-T02
- **نیازمندی‌های مرتبط:** FR-023، BR-017، BR-013
- **فایل‌های مرتبط:** `backend/app/api/notes.py`، `backend/app/services/notes.py`، `backend/app/domain/notes.py` (طبق A-33 در همان PATCH یادداشت، نه فایل `checklist.py` جدا)
- **معیار پذیرش:**
  - عبور از هر سقف ← ۴۲۲
  - افزودن، حذف، ویرایش، تیک و جابه‌جایی آیتم: `version` و `updated_at` به‌روز و Snapshot طبق BR-016 ثبت می‌شود
- **تست‌ها:**
  - `test_fr023_*`
  - `test_br017_limits`
  - `test_matrix_46_checklist`
  - همه در `backend/tests/test_notes_checklist.py`
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-09 — `NOT STARTED` → `IN PROGRESS` — شروع فاز P6 با دستور مالک محصول پس از عبور از دروازه G5.
  - 2026-12-09 — `IN PROGRESS` → `REVIEW REQUIRED` — فیلد `items` (فهرست کامل به ترتیب `sort_order`) در `PATCH /api/notes/{id}` طبق A-33 (گزینه الف، تأییدشده توسط مالک محصول). افزودن، ویرایش، تیک، جابه‌جایی، حذف، «برداشتن تیک همه» و «حذف تیک‌خورده‌ها» با یک `version + 1`، `updated_at` و Snapshot طبق BR-016؛ سقف‌های ۲۰۰ آیتم، ۵۰۰ و ۲۰٬۰۰۰ کاراکتر با ۴۲۲؛ آیتم خالی شمرده نمی‌شود؛ برداشتن تیک `sort_order` را نگه می‌دارد. تست‌ها: ۱۷ تست در `test_notes_checklist.py`.
  - 2026-12-09 — `REVIEW REQUIRED` → `APPROVED` — مالک محصول PR #38 را Merge کرد (merge `669098d`).

### P6-T02: تبدیل نوع یادداشت (API)

- **وضعیت:** `APPROVED`
- **توضیح:** تبدیل متن به چک‌لیست با Newline و برعکس با حفظ ترتیب و حذف تیک، طبق سند طراحی ۲.۸.
- **فاز:** P6، چک‌لیست، تصویر، رنگ و برچسب
- **اولویت:** بالا | **اندازه:** S
- **وابستگی‌ها:** P6-T01
- **نیازمندی‌های مرتبط:** FR-024، BR-017، BR-013، UC-005
- **فایل‌های مرتبط:** `backend/app/services/convert.py`، `backend/app/api/notes.py`، `backend/app/services/versions.py`
- **معیار پذیرش:**
  - تبدیل رفت و برگشت محتوا را از دست نمی‌دهد
  - تبدیل نوع: `version` یک واحد افزایش، `updated_at` به‌روز و یک Snapshot ثبت می‌شود
  - تبدیل با `version` قدیمی ← `409 VERSION_CONFLICT`
- **تست‌ها:**
  - `test_fr024_*`
  - `test_uc005_convert`
  - `test_matrix_46_convert`
  - همه در `backend/tests/test_notes_convert.py`
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-09 — `NOT STARTED` → `IN PROGRESS` — شروع پس از Merge P6-T01 با دستور مالک محصول.
  - 2026-12-09 — `IN PROGRESS` → `REVIEW REQUIRED` — `POST /api/notes/{id}/convert` با `{to_type}` و If-Match طبق سند طراحی ۲.۸ و A-34 (تأییدشده توسط مالک محصول). متن ← چک‌لیست: خطوط غیرخالی پس از Trim، به ترتیب و تیک‌نخورده؛ سقف ۲۰۰ آیتم و ۵۰۰ کاراکتر با ۴۲۲ و بدون تغییر. چک‌لیست ← متن: ترتیب نمایش (تیک‌خورده‌ها در انتها)، بدون تیک، هر آیتم یک پاراگراف؛ بیش از ۲۰٬۰۰۰ کاراکتر ← ۴۲۲. عنوان و تصاویر حفظ می‌شوند؛ `version + 1`، `updated_at` و ثبت وضعیت پیش از تبدیل در تاریخچه. تست‌ها: ۱۴ تست در `test_notes_convert.py`.
  - 2026-12-09 — `REVIEW REQUIRED` → `APPROVED` — مالک محصول PR #39 را Merge کرد (merge `ca4ed99`).

### P6-T03: تصاویر یادداشت (API)

- **وضعیت:** `APPROVED`
- **توضیح:** آپلود با Magic Bytes (JPG، PNG، WebP)، سقف ۵ تصویر، ۵ و ۲۰ مگابایت، اولین تصویر روی یادداشت جدید، ترتیب «اول فایل، بعد تراکنش»، Endpoint احرازشده سرو، حذف.
- **فاز:** P6، چک‌لیست، تصویر، رنگ و برچسب
- **اولویت:** بالا | **اندازه:** M
- **وابستگی‌ها:** P5-T02، P1-T08
- **نیازمندی‌های مرتبط:** FR-025، BR-018، NFR-005، NFR-010، BR-011، BR-013
- **فایل‌های مرتبط:** `backend/app/services/note_images.py`، `backend/app/api/notes.py` (مسیرهای `/api/notes/{id}/images` کنار بقیه مسیرهای یادداشت)، `backend/app/core/body_limit.py`، `backend/app/services/notes.py`
- **معیار پذیرش:**
  - فایل جعلی و عبور از سقف رد می‌شوند
  - کاربر دیگر به تصویر دسترسی ندارد
  - افزودن یا حذف تصویر: `version` یک واحد افزایش و `updated_at` به‌روز می‌شود، Snapshot ساخته نمی‌شود
- **تست‌ها:**
  - `test_fr025_*`
  - `test_br018_*`
  - `test_nfr010_image_idor`
  - `test_matrix_46_image`
  - همه در `backend/tests/test_note_images.py`
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-09 — `NOT STARTED` → `IN PROGRESS` — شروع پس از Merge P6-T02 با دستور مالک محصول.
  - 2026-12-09 — `IN PROGRESS` → `REVIEW REQUIRED` — `POST /api/notes/{id}/images` (با If-Match)، `GET` و `DELETE /api/notes/{id}/images/{image_id}`، و `POST /api/notes` با multipart برای یادداشت جدید با اولین تصویر (سند طراحی ۴.۷). اعتبارسنجی ۴.۱۰ (Magic Bytes، JPEG/PNG/WebP، ۵ مگابایت با ۴۱۳)، سقف ۵ تصویر و ۲۰ مگابایت کل با ۴۲۲. «اول فایل، بعد تراکنش» و حذف فایل در صورت شکست؛ حذف تصویر «اول ردیف، بعد فایل». افزودن و حذف: `version + 1` و `updated_at`، بدون Snapshot. تصویر فقط به مالک سرو می‌شود (کاربر دیگر ← ۴۰۴). پاسخ یادداشت فیلد `images` دارد. پیام فارسی کدهای جدید در فرانت‌اند. تست‌ها: ۲۲ تست در `test_note_images.py`.
  - 2026-12-09 — `REVIEW REQUIRED` → `APPROVED` — مالک محصول PR #40 را Merge کرد (merge `c09393d`، CI سبز).

### P6-T04: رنگ یادداشت (API)

- **وضعیت:** `APPROVED`
- **توضیح:** تغییر `color_code` فقط به یکی از ۱۲ مقدار ثابت با افزایش version.
- **فاز:** P6، چک‌لیست، تصویر، رنگ و برچسب
- **اولویت:** متوسط | **اندازه:** S
- **وابستگی‌ها:** P5-T02
- **نیازمندی‌های مرتبط:** FR-026، BR-019، BR-013
- **فایل‌های مرتبط:** `backend/app/api/notes.py`، `backend/app/services/notes.py`، `backend/app/domain/notes.py`
- **معیار پذیرش:**
  - مقدار خارج از پالت ← ۴۲۲
  - تغییر رنگ: `version` یک واحد افزایش و `updated_at` به‌روز می‌شود، Snapshot ساخته نمی‌شود
- **تست‌ها:**
  - `test_fr026_*`
  - `test_br019_palette`
  - `test_matrix_46_color`
  - همه در `backend/tests/test_notes_color.py`
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-09 — `NOT STARTED` → `IN PROGRESS` — شروع پس از Merge P6-T03 با دستور مالک محصول.
  - 2026-12-09 — `IN PROGRESS` → `REVIEW REQUIRED` — `POST /api/notes/{id}/color` با `{color_code}` و If-Match (شکل API طبق A-35، D-11 گزینه الف، تأییدشده توسط مالک محصول). فقط ۱۲ مقدار BR-019 پذیرفته می‌شود، وگرنه `422 VALIDATION_ERROR` بدون تغییر. تغییر رنگ: `version + 1` و `updated_at`، بدون Snapshot (SRS ۴.۶)؛ همان رنگ فعلی هیچ چیز را تغییر نمی‌دهد. یادداشت آرشیوشده رنگ می‌گیرد و آرشیو می‌ماند؛ یادداشت سطل زباله ← `409 NOTE_IS_TRASHED`؛ یادداشت کاربر دیگر ← ۴۰۴. تست‌ها: ۹ تست در `test_notes_color.py`.
  - 2026-12-09 — `REVIEW REQUIRED` → `APPROVED` — مالک محصول PR #41 را Merge کرد (merge `6ff24a0`، CI سبز).

### P6-T05: برچسب‌ها (API)

- **وضعیت:** `APPROVED`
- **توضیح:** ایجاد، تغییر نام و حذف برچسب، سقف ۵۰، طول ۱ تا ۵۰، یکتایی با نرمال‌سازی.
- **فاز:** P6، چک‌لیست، تصویر، رنگ و برچسب
- **اولویت:** بالا | **اندازه:** S
- **وابستگی‌ها:** P3-T06
- **نیازمندی‌های مرتبط:** FR-027، BR-020، BR-021، NFR-010
- **فایل‌های مرتبط:** `backend/app/api/labels.py`، `backend/app/services/labels.py`، `backend/app/domain/labels.py`
- **معیار پذیرش:**
  - برچسب تکراری با ي/ك متفاوت رد می‌شود
- **تست‌ها:**
  - `test_fr027_*`
  - `test_br020_*`
  - `test_br021_normalization`
  - `test_nfr010_label_idor`
  - همه در `backend/tests/test_labels.py`
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-09 — `NOT STARTED` → `IN PROGRESS` — شروع پس از Merge P6-T04 با دستور مالک محصول.
  - 2026-12-09 — `IN PROGRESS` → `REVIEW REQUIRED` — `GET /api/labels` (قدیمی‌ترین اول)، `POST /api/labels` با `{name}` (۲۰۱)، `PATCH /api/labels/{id}` با `{name}` و `DELETE /api/labels/{id}` (۲۰۴). نام پس از NFC و Trim ۱ تا ۵۰ کاراکتر با نیم‌فاصله (`422 INVALID_LABEL_NAME`)؛ یکتایی با `normalize_label_name` طبق سند طراحی ۲.۴ (ي/ك ← ی/ک و حروف کوچک انگلیسی؛ `409 LABEL_EXISTS`)؛ سقف ۵۰ برچسب زیر Mutex بورد (`422 LABEL_LIMIT_REACHED`). تغییر نام فقط `labels.updated_at` را عوض می‌کند. حذف: یادداشت‌های متصل به ترتیب id قفل و `updated_at` آن‌ها بدون تغییر `version` به‌روز می‌شود؛ یادداشت‌ها و متنشان می‌مانند (سند طراحی ۴.۳). برچسب کاربر دیگر ← ۴۰۴. پیام فارسی کدهای جدید در `errors.fa.ts`. تست‌ها: ۲۰ تست در `test_labels.py` (شامل دو ایجاد هم‌زمان در حالت ۴۹ برچسب).
  - 2026-12-09 — `REVIEW REQUIRED` → `APPROVED` — مالک محصول PR #42 را Merge کرد (merge `640e19d`، CI سبز).

### P6-T06: تخصیص برچسب و هشتگ (API)

- **وضعیت:** `APPROVED`
- **توضیح:** اتصال و قطع برچسب (بدون تغییر version)، پیشنهاد برچسب برای `#` و ساخت برچسب از پیشنهاد، فیلتر بر اساس برچسب.
- **فاز:** P6، چک‌لیست، تصویر، رنگ و برچسب
- **اولویت:** بالا | **اندازه:** S
- **وابستگی‌ها:** P6-T05، P5-T01
- **نیازمندی‌های مرتبط:** FR-028، BR-021، BR-013، BR-023، UC-005
- **فایل‌های مرتبط:** `backend/app/api/note_labels.py`، `backend/app/services/note_labels.py`، `backend/app/services/notes.py`، `backend/app/api/notes.py`
- **معیار پذیرش:**
  - تایپ `#` بدون انتخاب ارتباطی نمی‌سازد
  - اتصال یا قطع برچسب: `updated_at` به‌روز می‌شود، `version` تغییر نمی‌کند و بررسی نمی‌شود (۴۰۹ نمی‌دهد)، Snapshot ساخته نمی‌شود
- **تست‌ها:**
  - `test_fr028_*`
  - `test_uc005_hashtag`
  - `test_matrix_46_label`
  - `test_br013_label_no_version`
  - `test_nfr010_note_label_idor`
  - همه در `backend/tests/test_note_labels.py`
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-09 — `NOT STARTED` → `IN PROGRESS` — شروع پس از Merge P6-T05 با دستور مالک محصول.
  - 2026-12-09 — `IN PROGRESS` → `REVIEW REQUIRED` — `PUT` و `DELETE /api/notes/{id}/labels/{label_id}` بدون If-Match (پاسخ: یادداشت)، و نمای برچسب `GET /api/labels/{id}/notes` با `{pinned, others, archived}` (شکل API طبق A-36، D-12 گزینه الف، تأییدشده توسط مالک محصول). اتصال یا قطع: `updated_at` به‌روز، `version` بدون بررسی و تغییر (۴۰۹ نمی‌دهد)، بدون Snapshot؛ اتصال تکراری یا قطع برچسب ناموجود هیچ چیز را تغییر نمی‌دهد. یادداشت سطل زباله ← `409 NOTE_IS_TRASHED`؛ یادداشت یا برچسب کاربر دیگر ← ۴۰۴. نمای برچسب فقط یادداشت‌های فعال و آرشیوشده را به ترتیب بورد (سند طراحی ۴.۲) نشان می‌دهد. پاسخ یادداشت حالا فیلد `labels` (شناسه و نام) دارد. هشتگ: پیشنهادها از `GET /api/labels` و ساخت با `POST /api/labels` سپس اتصال؛ متن `#نام` در محتوا هیچ ارتباطی نمی‌سازد و حذفش ارتباط را قطع نمی‌کند. تست‌ها: ۱۴ تست در `test_note_labels.py`.
  - 2026-12-09 — `REVIEW REQUIRED` → `APPROVED` — مالک محصول PR #43 را Merge کرد (merge `92be5ce`، CI سبز).

### P6-T07: کپی یادداشت (API)

- **وضعیت:** `APPROVED`
- **توضیح:** کپی با وضعیت ACTIVE، بدون پین و تاریخچه، با کپی مستقل تصاویر، چک‌لیست و برچسب‌ها.
- **فاز:** P6، چک‌لیست، تصویر، رنگ و برچسب
- **اولویت:** متوسط | **اندازه:** S
- **وابستگی‌ها:** P6-T01، P6-T03، P6-T06
- **نیازمندی‌های مرتبط:** FR-020، BR-015
- **فایل‌های مرتبط:** `backend/app/services/copy_note.py` (جدا از `notes.py`، چون به StorageService نیاز دارد)، `backend/app/api/notes.py`
- **معیار پذیرش:**
  - تصاویر کپی فایل مستقل دارند
- **تست‌ها:**
  - `test_fr020_*`
  - `test_br015_*`
  - `test_nfr010_copy_other_users_note`
  - همه در `backend/tests/test_notes_copy.py`
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-09 — `NOT STARTED` → `IN PROGRESS` — شروع پس از Merge P6-T06 با دستور مالک محصول.
  - 2026-12-09 — `IN PROGRESS` → `REVIEW REQUIRED` — `POST /api/notes/{id}/copy` (۲۰۱، بدون If-Match چون یادداشت مبدأ تغییر نمی‌کند). کپی: شناسه و زمان‌های جدید، `ACTIVE`، بدون پین، `version` برابر ۱، بالای Others؛ عنوان، متن و قالب‌بندی، چک‌لیست با تیک و ترتیب، رنگ و برچسب‌ها منتقل می‌شوند؛ هر تصویر فایل مستقل با کلید جدید دارد و ترتیب نمایش حفظ می‌شود. تاریخچه نسخه‌ها کپی نمی‌شود (BR-015) و یادداشت مبدأ دست نمی‌خورد. ترتیب «اول فایل، بعد تراکنش» (سند طراحی ۴.۷): اگر تراکنش شکست بخورد فایل‌های کپی‌شده حذف می‌شوند. یادداشت سطل زباله ← `409 NOTE_IS_TRASHED`؛ یادداشت کاربر دیگر ← ۴۰۴. تست‌ها: ۱۱ تست در `test_notes_copy.py`.
  - 2026-12-10 — `REVIEW REQUIRED` → `APPROVED` — مالک محصول PR #44 را Merge کرد (merge `2026c0d`، CI سبز).

### P6-T08: ویرایشگر چک‌لیست و تبدیل (فرانت‌اند)

- **وضعیت:** `APPROVED`
- **توضیح:** آیتم‌ها، جابه‌جایی، بخش انجام‌شده، منوی «بیشتر» و تبدیل نوع، مطابق ماکاپ EditorChecklist.
- **فاز:** P6، چک‌لیست، تصویر، رنگ و برچسب
- **اولویت:** بالا | **اندازه:** M
- **وابستگی‌ها:** P6-T02، P5-T11
- **نیازمندی‌های مرتبط:** FR-023، FR-024، NFR-008
- **فایل‌های مرتبط:** `frontend/src/components/editor/`
- **معیار پذیرش:**
  - مطابق ماکاپ
  - همه حالت‌های خطا و سقف‌ها پیام دارند
- **تست‌ها:**
  - Vitest
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge + تأیید ظاهر
- **تاریخچه:**
  - 2026-12-10 — `NOT STARTED` → `IN PROGRESS` — شروع پس از Merge P6-T07 با دستور مالک محصول.
  - 2026-12-10 — `IN PROGRESS` → `REVIEW REQUIRED` — ویرایشگر چک‌لیست مطابق ماکاپ EditorChecklist و MEditor: هر مورد با دستگیره کشیدن، چک‌باکس، متن قابل ویرایش و دکمه ×؛ ردیف «+ مورد جدید»؛ تیک زدن مورد را با خط‌خوردگی به بخش «N مورد انجام‌شده» می‌برد (باز و بسته می‌شود) و برداشتن تیک آن را به جای قبلی‌اش برمی‌گرداند. Enter مورد تازه بعد از مورد فعلی می‌سازد و Backspace در مورد خالی آن را حذف می‌کند. جابه‌جایی با دستگیره، با موس و لمس، داخل هر بخش. منوی «بیشتر»: «برداشتن تیک همه»، «حذف موارد تیک‌خورده»، «تبدیل به یادداشت متنی» یا «تبدیل به چک‌لیست» و «تاریخچه نسخه‌ها» (کپی و سطل زباله با تسک‌های خودشان). واگرد و انجام دوباره برای چک‌لیست (FR-019؛ تایپ در یک مورد یک گام است). ذخیره خودکار فهرست کامل را با If-Match می‌فرستد (A-33) و موارد جدید پس از ذخیره شناسه سرور را می‌گیرند؛ موارد خالی فرستاده نمی‌شوند. پیش‌نویس آفلاین آیتم‌ها را هم نگه می‌دارد. تبدیل با `POST /convert` (A-34)، پس از ذخیره تغییرات باقی‌مانده. دکمه «چک‌لیست جدید» در کادر «یادداشت بنویسید…» دسکتاپ و دکمه «افزودن تصویر یا چک‌لیست» (+) در نوار پایین موبایل (فعلاً فقط «چک‌لیست»؛ تصویر با P6-T09). سقف‌ها: ۵۰۰ کاراکتر هر مورد (`maxlength`)، ۲۰۰ مورد (ردیف مورد جدید غیرفعال با پیام) و ۲۰٬۰۰۰ کاراکتر کل (پیام)؛ خطاهای سرور با پیام فارسی `errors.fa.ts`. تست‌ها: ۳۶ تست Vitest جدید؛ در مرورگر روی Development در دسکتاپ و موبایل بررسی شد.
  - 2026-12-10 — `REVIEW REQUIRED` → `APPROVED` — مالک محصول ظاهر را تأیید و PR #45 را Merge کرد (merge `06ca476`، CI سبز).

### P6-T09: تصاویر یادداشت (فرانت‌اند)

- **وضعیت:** `APPROVED`
- **توضیح:** آپلود از کامپیوتر، گالری و دوربین موبایل (`capture`)، ارسال یکی‌یکی با `If-Match`، نمایش تمام‌صفحه و حذف.
- **فاز:** P6، چک‌لیست، تصویر، رنگ و برچسب
- **اولویت:** بالا | **اندازه:** M
- **وابستگی‌ها:** P6-T03، P5-T11
- **نیازمندی‌های مرتبط:** FR-025، NFR-008
- **فایل‌های مرتبط:** `frontend/src/components/editor/images/`
- **معیار پذیرش:**
  - نتیجه هر فایل جداگانه نمایش داده می‌شود
- **تست‌ها:**
  - Vitest
  - آزمون دستی دوربین (تصمیم D-08؛ به P8-T03 منتقل شد، A-37)
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge + تأیید ظاهر
- **تاریخچه:**
  - 2026-12-10 — `NOT STARTED` → `IN PROGRESS` — شروع پس از Merge P6-T08 با دستور مالک محصول.
  - 2026-12-10 — `IN PROGRESS` → `REVIEW REQUIRED` — تصاویر بالای ویرایشگر لبه‌به‌لبه و هم‌عرض (ماکاپ EditorText)، هر کدام با دکمه حذف؛ کلیک، نمایش تمام‌صفحه با «۲ از ۳»، حذف، قبلی و بعدی (و کلیدهای جهت و Escape) را باز می‌کند (ماکاپ Dialogs). دسکتاپ: دکمه «افزودن تصویر» در نوار پایین ویرایشگر و «یادداشت با تصویر» در کادر بورد (چند فایل با هم). موبایل: + ← «تصویر» ← برگه «گرفتن عکس با دوربین» (`capture="environment"`) یا «انتخاب از گالری». فایل‌ها یکی‌یکی با If-Match فرستاده می‌شوند و در این مدت یک جای خالی با Spinner برای هر فایل دیده می‌شود؛ برای هر فایل ردشده نام فایل و دلیل فارسی نمایش داده می‌شود. یادداشت جدید با اولین تصویر ساخته می‌شود (multipart، سند طراحی ۴.۷) و یادداشتی که فقط تصویر دارد با بستن ویرایشگر به سطل زباله نمی‌رود. دکمه افزودن در ۵ تصویر غیرفعال است. کارت بورد اولین تصویر را لبه‌به‌لبه بالای کارت نشان می‌دهد. راهنمای آزمون با گوشی واقعی به `docs/dev-setup.md` بخش ۶ اضافه شد. تست‌ها: ۱۵ تست Vitest جدید؛ در مرورگر روی Development در دسکتاپ و موبایل بررسی شد. آزمون دستی دوربین روی گوشی واقعی به دستور مالک محصول به استقرار روی سرور (P8-T03) منتقل شد (A-37).
  - 2026-12-10 — `REVIEW REQUIRED` → `APPROVED` — مالک محصول ظاهر را تأیید و PR #46 را Merge کرد (merge `042563c`، CI سبز). آزمون دوربین طبق A-37 در P8-T03.

### P6-T10: رنگ، برچسب‌ها، هشتگ و نمای برچسب (فرانت‌اند)

- **وضعیت:** `APPROVED`
- **توضیح:** پالت رنگ، دیالوگ ویرایش برچسب‌ها، پیشنهاد `#`، انتخاب برچسب، نمای برچسب و منوی کناری برچسب‌ها، کپی یادداشت.
- **فاز:** P6، چک‌لیست، تصویر، رنگ و برچسب
- **اولویت:** بالا | **اندازه:** M
- **وابستگی‌ها:** P6-T06، P6-T04، P6-T07، P5-T09
- **نیازمندی‌های مرتبط:** FR-020، FR-026، FR-027، FR-028، NFR-008
- **فایل‌های مرتبط:** `frontend/src/`
- **معیار پذیرش:**
  - مطابق ماکاپ EditorText، LabelView و Dialogs
- **تست‌ها:**
  - Vitest
  - سناریوی E2E UC-005 (پیش‌نویس)
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge + تأیید ظاهر
- **تاریخچه:**
  - 2026-12-10 — `NOT STARTED` → `IN PROGRESS` — شروع پس از Merge P6-T09 با دستور مالک محصول.
  - 2026-12-10 — `IN PROGRESS` → `REVIEW REQUIRED` — **رنگ (FR-026):** پالت ۱۲ رنگ با نام فارسی هر رنگ؛ در ویرایشگر (دکمه «رنگ پس‌زمینه» در نوار پایین دسکتاپ و «رنگ» در نوار پایین موبایل)، در نوار کارت دسکتاپ و بالای منوی کارت موبایل (ماکاپ MCardMenu). **برچسب‌ها (FR-027):** فهرست برچسب‌ها در منوی کناری بین «یادداشت‌ها» و «آرشیو»، و دیالوگ «ویرایش برچسب‌ها» (ساخت، تغییر نام، حذف؛ خطای نام تکراری و سقف ۵۰ زیر همان فیلد). حذف برچسب فقط اتصال را برمی‌دارد و برچسب روی کارت‌ها فوراً حذف می‌شود. **برچسب‌گذاری (FR-028):** دیالوگ «برچسب‌گذاری یادداشت» با فیلتر نام و تیک هر برچسب (از ویرایشگر، نوار کارت دسکتاپ و منوی کارت موبایل)، و ساخت برچسب تازه از همان‌جا. برچسب‌ها زیر متن یادداشت و روی کارت دیده می‌شوند؛ در ویرایشگر × اتصال را برمی‌دارد. **هشتگ:** در متن یادداشت متنی، با تایپ `#کلمه` فهرست برچسب‌های هم‌نام و «ایجاد برچسب «کلمه»» باز می‌شود؛ انتخاب، `#نام` را در متن می‌گذارد و برچسب را وصل می‌کند؛ ادامه تایپ بدون انتخاب فقط متن است. یکسان بودن نام با قاعده سرور (ي/ك و حروف کوچک) سنجیده می‌شود. **نمای برچسب:** یادداشت‌های فعال و آرشیوشده با آن برچسب به ترتیب بورد (A-36)، کارت آرشیوشده با «آرشیو»، بدون جابه‌جایی؛ باز کردن ویرایشگر، رنگ، برچسب، کپی و پین مثل بورد. **کپی (FR-020):** «کپی کردن» در منوی «گزینه‌های بیشتر» کارت دسکتاپ و منوی کارت موبایل؛ کپی بالای «سایر یادداشت‌ها» می‌نشیند. رنگ و برچسب در ویرایشگر تا وقتی یادداشت تازه روی سرور ساخته نشده غیرفعال‌اند. طبق قاعده «چیزی خارج از SRS نه»، کادر «یادداشت بنویسید…» در نمای برچسب و دکمه «افزودن تصویر» روی کارت (که در ماکاپ هستند) اضافه نشدند. تست‌ها: ۲۶ تست Vitest جدید؛ در مرورگر روی Development در دسکتاپ و موبایل بررسی شد.
  - 2026-12-10 — `REVIEW REQUIRED` → `APPROVED` — مالک محصول PR #47 را Merge کرد (merge `c7fe014`، CI سبز).

### P6-T11: چیدمان شبکه‌ای تصاویر روی کارت (فرانت‌اند)

- **وضعیت:** `APPROVED`
- **توضیح:** به درخواست مالک محصول (A-38): وقتی یادداشت بیش از یک تصویر دارد، همه تصاویر (حداکثر ۵) به‌صورت ردیف‌های مرتب و هم‌ارتفاع بالای کارت دیده شوند، نه فقط اولی.
- **فاز:** P6، چک‌لیست، تصویر، رنگ و برچسب
- **اولویت:** متوسط | **اندازه:** S
- **وابستگی‌ها:** P6-T09
- **نیازمندی‌های مرتبط:** FR-025، NFR-008
- **فایل‌های مرتبط:** `frontend/src/components/board/CardImages.vue`، `NoteCard.vue`
- **معیار پذیرش:**
  - ۱ تصویر: لبه‌به‌لبه با ارتفاع ۱۲۸ پیکسل (ماکاپ Board)
  - ۲ ← یک ردیف ۲تایی؛ ۳ ← یک ردیف ۳تایی؛ ۴ ← ۲ + ۲؛ ۵ ← ۲ + ۳؛ هر ردیف تمام‌عرض، تصاویر بریده‌شده برای پر کردن خانه
- **تست‌ها:**
  - Vitest
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge + تأیید ظاهر
- **تاریخچه:**
  - 2026-12-10 — ساخته شد و `NOT STARTED` → `IN PROGRESS` — درخواست مالک محصول در گفتگو با نمونه تصویر.
  - 2026-12-10 — `IN PROGRESS` → `REVIEW REQUIRED` — کامپوننت `CardImages` چیدمان بالا را می‌سازد و NoteCard به‌جای تصویر اول از آن استفاده می‌کند. تست‌ها: `test_fr025_card_shows_one_image_edge_to_edge` و `test_fr025_card_shows_all_images_in_tidy_rows`؛ در مرورگر با ۳، ۴ و ۵ تصویر در دسکتاپ و موبایل بررسی شد.
  - 2026-12-10 — `REVIEW REQUIRED` → `APPROVED` — مالک محصول PR #48 را Merge کرد (merge `12f0dad`، CI سبز).

## فاز P7: جست‌وجو، فیلتر، آرشیو، سطل زباله و Worker

### P7-T01: جست‌وجو و فیلتر (API)

- **وضعیت:** `APPROVED`
- **توضیح:** جست‌وجوی Partial Match با نرمال‌سازی ي/ك روی عنوان، متن و چک‌لیست (بدون Trash)، فیلتر نوع، برچسب، رنگ و لینک، ترکیب AND و OR، مرتب‌سازی با `updated_at` نزولی.
- **فاز:** P7، جست‌وجو، فیلتر، آرشیو، سطل زباله و Worker
- **اولویت:** بالا | **اندازه:** M
- **وابستگی‌ها:** P6-T06
- **نیازمندی‌های مرتبط:** FR-029، BR-022، BR-023، UC-005
- **فایل‌های مرتبط:** `backend/app/api/search.py`، `backend/app/services/search.py`
- **معیار پذیرش:**
  - همه ترکیب‌های فیلتر طبق BR-023
  - یادداشت‌های سطل زباله در نتایج نیستند
- **تست‌ها:**
  - `test_fr029_*`
  - `test_br022_*`
  - `test_br023_*`
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-10 — `NOT STARTED` → `IN PROGRESS` — شروع پس از تأیید G6 و اجازه مالک محصول در گفتگو.
  - 2026-12-10 — `IN PROGRESS` → `REVIEW REQUIRED` — `GET /api/search` با پارامترهای `q`، `type` (CHECKLIST، IMAGE، LINK)، `label_id` و `color` (A-39)؛ سرویس `backend/app/services/search.py`. متن با `normalize_persian_search` دو طرف و Escape کردن `% _ \`؛ فیلتر لینک با الگوی `(https?://|www\.)` روی عنوان، متن ساده و آیتم‌ها؛ AND بین دسته‌ها و OR درون هر دسته؛ فقط ACTIVE و ARCHIVED؛ ترتیب `updated_at` و `id` نزولی؛ بدون صفحه‌بندی. ۱۴ تست در `backend/tests/test_search.py`؛ `scripts/check` سبز.
  - 2026-12-10 — `REVIEW REQUIRED` → `APPROVED` — مالک محصول PR #49 را Merge کرد (merge `322a853`، CI سبز؛ یک تست تصویر پس از رد شدن در CI اصلاح شد).

### P7-T02: آرشیو و خروج از آرشیو (API)

- **وضعیت:** `APPROVED`
- **توضیح:** آرشیو با `is_pinned=false`، خروج از آرشیو به بالای بخش، پین یادداشت آرشیوشده.
- **فاز:** P7، جست‌وجو، فیلتر، آرشیو، سطل زباله و Worker
- **اولویت:** بالا | **اندازه:** S
- **وابستگی‌ها:** P5-T05
- **نیازمندی‌های مرتبط:** FR-030، BR-024، BR-013، BR-023، UC-006
- **فایل‌های مرتبط:** `backend/app/api/notes.py`، `backend/app/services/notes.py`
- **معیار پذیرش:**
  - همه قواعد BR-024
  - آرشیو و خروج از آرشیو: `version` بررسی و یک واحد افزایش می‌یابد، `updated_at` تغییر نمی‌کند، Snapshot ساخته نمی‌شود
- **تست‌ها:**
  - `test_fr030_archive_*`
  - `test_br024_pin_archived`
  - `test_matrix_46_archive`
  - `test_uc006_archive_unpins`
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-10 — `NOT STARTED` → `IN PROGRESS` — شروع پس از Merge P7-T01 با دستور مالک محصول.
  - 2026-12-10 — `IN PROGRESS` → `REVIEW REQUIRED` — `POST /api/notes/{id}/archive` و `/unarchive` با `If-Match` (هم‌شکل pin و unpin)؛ سرویس `set_archived`. آرشیو: `ARCHIVED` و `is_pinned=false` و بالای بخش آرشیو؛ خروج از آرشیو: `ACTIVE` و `is_pinned=false` و بالای Others؛ `version` یکی زیاد می‌شود، `updated_at` ثابت می‌ماند و Snapshot ساخته نمی‌شود؛ حالت تکراری هیچ تغییری نمی‌دهد؛ یادداشت سطل زباله `409 NOTE_IS_TRASHED`؛ یادداشت کاربر دیگر `404`. فهرست آرشیو `GET /api/notes/archived` (A-40) با پاسخ `{notes}` و ترتیب `sort_order`، `created_at`، `id` نزولی (سند طراحی ۴.۲). ۱۵ تست در `backend/tests/test_notes_archive.py`؛ `scripts/check` سبز.
  - 2026-12-10 — `REVIEW REQUIRED` → `APPROVED` — مالک محصول PR #50 را Merge کرد (merge `915b4d9`).

### P7-T03: سطل زباله، بازیابی و حذف دائمی (API)

- **وضعیت:** `APPROVED`
- **توضیح:** انتقال به سطل با `previous_status`، فقط‌خواندنی بودن، بازیابی تا ۷ روز (`410 NOTE_EXPIRED` پس از آن)، حذف دائمی تکی و خالی کردن سطل («اول ردیف، بعد فایل»).
- **فاز:** P7، جست‌وجو، فیلتر، آرشیو، سطل زباله و Worker
- **اولویت:** بالا | **اندازه:** M
- **وابستگی‌ها:** P7-T02، P6-T03
- **نیازمندی‌های مرتبط:** FR-031، BR-025، BR-013، BR-023، UC-006
- **فایل‌های مرتبط:** `backend/app/api/trash.py`، `backend/app/services/trash.py`
- **معیار پذیرش:**
  - بازیابی همان وضعیت قبلی را برمی‌گرداند (UC-006: یادداشت آرشیوشده با `ARCHIVED` و `is_pinned=false` برمی‌گردد)
  - ویرایش یادداشت سطل زباله رد می‌شود
  - انتقال به سطل و بازیابی: `version` بررسی و یک واحد افزایش می‌یابد، `updated_at` تغییر نمی‌کند، Snapshot ساخته نمی‌شود
- **تست‌ها:**
  - `test_fr031_*`
  - `test_br025_*`
  - `test_matrix_46_trash`
  - `test_uc006_restore_archived`
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-10 — `NOT STARTED` → `IN PROGRESS` — شروع پس از Merge P7-T02 با دستور مالک محصول.
  - 2026-12-10 — `IN PROGRESS` → `REVIEW REQUIRED` — API طبق A-41: `POST /api/notes/{id}/trash` و `/restore` با `If-Match`، `DELETE /api/notes/{id}` (فقط یادداشت سطل، وگرنه `409 NOTE_NOT_TRASHED`)، `GET /api/trash` (جدیدترین حذف اول) و `DELETE /api/trash` (`{deleted}`)؛ فیلد `trashed_at` در پاسخ همه یادداشت‌ها. انتقال: `previous_status`، `is_pinned=false`، `trashed_at`؛ بازیابی به وضعیت قبلی و بالای همان بخش، پس از ۱۶۸ ساعت `410 NOTE_EXPIRED`؛ هر دو `version` را یکی زیاد می‌کنند، `updated_at` ثابت و بدون Snapshot. حذف دائمی «اول ردیف، بعد فایل» (سند طراحی ۵.۳). کد خطای تازه در `errors.fa.ts`. ۲۰ تست در `backend/tests/test_trash.py`؛ `scripts/check` سبز.
  - 2026-12-10 — `REVIEW REQUIRED` → `APPROVED` — مالک محصول PR #51 را Merge کرد (merge `af9c3cb`، CI سبز).

### P7-T04: Jobهای Worker

- **وضعیت:** `APPROVED`
- **توضیح:** `purge_trash` (اول فایل، بعد ردیف)، `purge_pending_registrations`، `purge_contact_change_requests`، `purge_expired_sessions` و `sweep_orphan_files`، همه Idempotent و Batchدار.
- **فاز:** P7، جست‌وجو، فیلتر، آرشیو، سطل زباله و Worker
- **اولویت:** بالا | **اندازه:** M
- **وابستگی‌ها:** P7-T03، P1-T09
- **نیازمندی‌های مرتبط:** FR-032، FR-033، BR-005، BR-025، ADR-005، ADR-006
- **فایل‌های مرتبط:** `backend/app/worker/purge.py`، `backend/app/worker/orphans.py`، `backend/app/worker/jobs.py` (به‌جای پوشه `jobs/`، چون `jobs.py` از P1-T09 وجود دارد و حذف یا جایگزینی فایل بدون اجازه ممنوع است)
- **معیار پذیرش:**
  - شکست حذف فایل ردیف را نگه می‌دارد و دور بعد دوباره تلاش می‌شود
  - فایل یتیم زیر ۲۴ ساعت حذف نمی‌شود
- **تست‌ها:**
  - `test_fr032_*`
  - `test_fr033_*`
  - `test_orphan_sweep_*`
  - `test_jobs_idempotent`
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-10 — `NOT STARTED` → `IN PROGRESS` — شروع پس از Merge P7-T03 با دستور مالک محصول.
  - 2026-12-10 — `IN PROGRESS` → `REVIEW REQUIRED` — پنج Job به ترتیب در `JOBS`: `purge_trash` (سند طراحی ۵.۲: Batch ۲۰تایی با `FOR UPDATE SKIP LOCKED` و `lock_timeout` پنج ثانیه، «اول فایل، بعد ردیف»؛ یادداشتی که حذف فایلش شکست بخورد با ردیف‌هایش می‌ماند و دور بعد دوباره تلاش می‌شود)، `purge_pending_registrations`، `purge_contact_change_requests` و `purge_expired_sessions` (۵.۴: Batch ۵۰۰تایی؛ نشست با توکن‌هایش آبشاری حذف می‌شود)، و `sweep_orphan_files` (ADR-005: فایل بدون ارجاع در `note_images` و `users.avatar_url` که بیش از ۲۴ ساعت از تغییرش گذشته). هر Batch تراکنش خودش را دارد. ۱۳ تست در `backend/tests/test_worker_jobs.py` و تست ترتیب Jobها در `test_worker.py`؛ یک دور واقعی Worker روی دیتابیس موقت اجرا شد؛ `scripts/check` سبز.
  - 2026-12-10 — `REVIEW REQUIRED` → `APPROVED` — PR شماره ۵۲ Merge شد (merge `0d73fae`)؛ CI روی main سبز.

### P7-T05: صفحه جست‌وجو و فیلترها (فرانت‌اند)

- **وضعیت:** `APPROVED`
- **توضیح:** جست‌وجو با ردیف فیلترها، هایلایت نتایج، Empty و Error، مطابق ماکاپ Search و MSearch.
- **فاز:** P7، جست‌وجو، فیلتر، آرشیو، سطل زباله و Worker
- **اولویت:** بالا | **اندازه:** M
- **وابستگی‌ها:** P7-T01، P6-T10
- **نیازمندی‌های مرتبط:** FR-029، NFR-008
- **فایل‌های مرتبط:** `frontend/src/pages/search/SearchPage.vue`، `frontend/src/lib/search.ts`، `frontend/src/lib/highlight.ts`، `frontend/src/lib/richText.ts`، `frontend/src/components/board/NoteCard.vue`، `frontend/src/components/shell/AppTopBar.vue`، `frontend/src/router/routes.ts`
- **معیار پذیرش:**
  - مطابق ماکاپ
- **تست‌ها:**
  - Vitest
  - سناریوی E2E UC-005
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge + تأیید ظاهر
- **تاریخچه:**
  - 2026-12-10 — `NOT STARTED` → `IN PROGRESS` — شروع پس از Merge P7-T04 با دستور مالک محصول.
  - 2026-12-10 — `IN PROGRESS` → `REVIEW REQUIRED` — صفحه جست‌وجو مطابق ماکاپ Search و MSearch: متن از نوار بالا، ردیف فیلترهای نوع، برچسب و رنگ (روی موبایل با اسکرول افقی)، «پاک کردن همه»، خط تعداد نتیجه، هایلایت عبارت در عنوان، متن و آیتم‌ها با همان نرمال‌سازی ي/ك و حروف انگلیسی، و حالت‌های Loading، Empty و Error. متن و فیلترها در آدرس می‌مانند؛ بدون متن و فیلتر درخواستی فرستاده نمی‌شود (A-42، منتظر تأیید). ۱۲ تست Vitest؛ `scripts/check` سبز؛ ظاهر روی دسکتاپ و موبایل در مرورگر بررسی شد. سناریوی E2E UC-005 در P8-T01 نوشته می‌شود.
  - 2026-12-10 — `REVIEW REQUIRED` → `APPROVED` — ظاهر و A-42 (گزینه الف) توسط مالک محصول تأیید شد؛ PR شماره ۵۳ Merge شد (merge `e52fad7`).

### P7-T06: آرشیو و سطل زباله (فرانت‌اند)

- **وضعیت:** `APPROVED`
- **توضیح:** صفحه آرشیو (خالی و دارای یادداشت، خروج از آرشیو)، سطل زباله با روزهای باقی‌مانده، پیش‌نمایش فقط‌خواندنی، بازیابی، حذف دائمی و خالی کردن، Toast با Undo فقط برای آرشیو.
- **فاز:** P7، جست‌وجو، فیلتر، آرشیو، سطل زباله و Worker
- **اولویت:** بالا | **اندازه:** M
- **وابستگی‌ها:** P7-T03، P5-T09
- **نیازمندی‌های مرتبط:** FR-030، FR-031، NFR-008، UC-006
- **فایل‌های مرتبط:** `frontend/src/pages/archive/ArchivePage.vue`، `frontend/src/pages/trash/TrashPage.vue`، `frontend/src/components/trash/` (TrashCard و TrashPreview)، `frontend/src/lib/trash.ts`، `frontend/src/lib/leaveNote.ts`، `frontend/src/lib/notes.ts`، `NoteCard.vue`، `CardMenuSheet.vue`، `NoteEditor.vue`، `BoardPage.vue`، `stores/board.ts`، `LabelPage.vue`، `SearchPage.vue`، `router/routes.ts`
- **معیار پذیرش:**
  - مطابق ماکاپ Archive، ArchiveFull، Trash و TrashPreview
- **تست‌ها:**
  - Vitest
  - سناریوی E2E UC-006
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge + تأیید ظاهر
- **تاریخچه:**
  - 2026-12-10 — `NOT STARTED` → `IN PROGRESS` — شروع پس از Merge P7-T05 با دستور مالک محصول.
  - 2026-12-10 — `IN PROGRESS` → `REVIEW REQUIRED` — دکمه آرشیو و «انتقال به سطل زباله» روی کارت (نوار دسکتاپ و منوی ⋮)، منوی موبایل (MCardMenu) و ویرایشگر (EditorText و MEditor)؛ آرشیو از بورد Toast «یادداشت آرشیو شد» با «برگرداندن» دارد و سطل زباله Undo ندارد (ADR-012). از ویرایشگر اول ذخیره و Snapshot انجام می‌شود، بعد درخواست. صفحه آرشیو (خالی و دارای یادداشت، خروج از آرشیو، پین که یادداشت را از آرشیو بیرون می‌برد، بدون Drag چون سرور جابه‌جایی آرشیو را رد می‌کند). صفحه سطل زباله با روزهای باقی‌مانده، پیش‌نمایش فقط‌خواندنی، بازیابی، حذف برای همیشه و خالی کردن با تأیید (A-43، منتظر تأیید). ۲۱ تست Vitest تازه و به‌روزرسانی چهار تست منوی قدیمی؛ `scripts/check` سبز؛ ظاهر روی دسکتاپ و موبایل بررسی شد و چرخه UC-006 (آرشیو، سطل زباله، بازیابی به آرشیو) روی Development اجرا شد. سناریوی E2E در P8-T01.

  - 2026-12-10 — `REVIEW REQUIRED` → `APPROVED` — ظاهر و A-43 (گزینه الف) توسط مالک محصول تأیید شد؛ PR شماره ۵۴ Merge شد (merge `a48ceaf`، CI سبز).

## فاز P8: بررسی جامع، E2E، امنیت و رفع نواقص

### P8-T01: تست‌های End-to-End

- **وضعیت:** `APPROVED`
- **توضیح:** Playwright برای UC-001 تا UC-006 روی Compose کامل.
- **فاز:** P8، بررسی جامع، E2E، امنیت و رفع نواقص
- **اولویت:** بالا | **اندازه:** M
- **وابستگی‌ها:** P7-T06، P7-T05، P4-T05
- **نیازمندی‌های مرتبط:** UC-001، UC-002، UC-003، UC-004، UC-005، UC-006
- **فایل‌های مرتبط:** `e2e/`
- **معیار پذیرش:**
  - هر شش سناریو پاس می‌شوند
- **تست‌ها:**
  - `e2e/uc00*.spec.ts`
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-10 — `NOT STARTED` → `IN PROGRESS` — شروع پس از Merge P7-T06 و عبور از G7 با دستور مالک محصول.
  - 2026-12-10 — `IN PROGRESS` → `REVIEW REQUIRED` — Playwright `1.65.2` در پوشه `e2e/` (فقط Chromium) و دستور `scripts/e2e` که روی Stack کامل Development پشت Caddy اجرا می‌شود و اول api را برای صفر شدن شمارنده‌های Rate Limit Restart می‌کند (A-44، گزینه الف، تأییدشده). شش سناریو در `e2e/tests/uc001.spec.ts` تا `uc006.spec.ts`، هر کدام مطابق گام‌ها و نتیجه مورد انتظار SRS: UC-001 با بستن مرورگر و بازگشت فقط با Cookieهای ماندگار؛ UC-002 با بررسی آزاد بودن ایمیل جدید برای دیگران پیش از تأیید؛ UC-003 با لپ‌تاپ و موبایل (Pixel 7) در دو نشست و ذخیره متن موبایل به‌عنوان یادداشت جدید؛ UC-004 با Refresh واقعی و ارسال دوباره توکن اول؛ UC-005 با هشتگ، تبدیل رفت‌وبرگشت و فیلتر طوفانی + کار/شخصی + لینک روی پنج یادداشت؛ UC-006 با پین، آرشیو، سطل زباله، بازیابی و دانلود `.txt`. یک حساب مشترک در `account.setup.ts` برای UC-002، UC-003، UC-005 و UC-006. `scripts/e2e` دو بار پشت سر هم اجرا شد: هر بار ۷ از ۷ پاس. راهنما در `docs/dev-setup.md` بخش ۷.
  - 2026-12-10 — `REVIEW REQUIRED` → `APPROVED` — مالک محصول A-44 (گزینه الف) را تأیید و PR شماره ۵۵ را Merge کرد (merge `106f49e`).

### P8-T02: بررسی امنیت

- **وضعیت:** `APPROVED`
- **توضیح:** تست‌های IDOR برای همه Endpointها، هدرهای امنیتی، کوکی‌ها، CSRF، آپلود، Rate Limit، و بررسی وابستگی‌ها.
- **فاز:** P8، بررسی جامع، E2E، امنیت و رفع نواقص
- **اولویت:** بالا | **اندازه:** M
- **وابستگی‌ها:** P8-T01
- **نیازمندی‌های مرتبط:** NFR-001، NFR-002، NFR-003، NFR-004، NFR-005، NFR-006، NFR-010، NFR-011
- **فایل‌های مرتبط:** `backend/tests/security/`، `docs/security-review.md`
- **معیار پذیرش:**
  - هیچ یافته باز با شدت بالا
  - گزارش امنیت ثبت شده
- **تست‌ها:**
  - `test_nfr010_idor_matrix`
  - گزارش بررسی
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge + تأیید گزارش
- **تاریخچه:**
  - 2026-12-10 — `NOT STARTED` → `IN PROGRESS` — شروع پس از Merge P8-T01 با دستور مالک محصول.
  - 2026-12-10 — `IN PROGRESS` → `REVIEW REQUIRED` — گزارش `docs/security-review.md` با شش یافته (بدون یافته باز با شدت بالا یا متوسط) و چک‌لیست NFR-001 تا NFR-006، NFR-010، NFR-011، CSRF و هدرها. تست‌های تازه در `backend/tests/security/`: ماتریس IDOR با ۳۰ درخواست روی همه Endpointهای دارای شناسه (`test_nfr010_idor_matrix`، `test_nfr010_idor_answer_equals_unknown_id`، `test_nfr010_idor_ids_in_bodies_and_queries`) و تست نگهبانی که Endpoint تازه بیرون از ماتریس را رد می‌کند (`test_nfr010_idor_matrix_covers_every_id_route`)؛ CSRF روی همه ۴۰ عملیات تغییردهنده (`test_csrf_every_state_changing_route_refuses_foreign_origin`)؛ Rate Limit OTP پروفایل و بررسی رمز فعلی (`test_nfr011_profile_contact_otp_limits`، `test_nfr011_profile_contact_verify_limits`، `test_nfr011_current_password_checks_are_limited`). رفع F-01: ویرایشگر با `injectCSS: false` و قواعد پایه در `main.css` (`test_nfr006_editor_adds_no_style_tag_for_strict_csp`). رفع F-02 طبق A-45 (گزینه الف، تأییدشده). وابستگی‌ها: پایتون از OSV و npm audit، بدون آسیب‌پذیری در وابستگی‌های اجرایی.
  - 2026-12-10 — `REVIEW REQUIRED` → `APPROVED` — مالک محصول گزارش امنیت و A-45 (گزینه الف) را تأیید و PR شماره ۵۶ را Merge کرد (merge `644fa5e`).

### P8-T03: Responsive، مرورگرها و دسترس‌پذیری پایه

- **وضعیت:** `APPROVED`
- **توضیح:** بررسی تبلت، اهداف لمسی، متن LTR و ترکیبی، و اجرا در Chrome، Firefox، Edge و Safari.
- **فاز:** P8، بررسی جامع، E2E، امنیت و رفع نواقص
- **اولویت:** بالا | **اندازه:** M
- **وابستگی‌ها:** P8-T01
- **نیازمندی‌های مرتبط:** NFR-008
- **فایل‌های مرتبط:** `frontend/`
- **معیار پذیرش:**
  - فهرست مشکلات بسته شده یا به‌صورت بدهی ثبت شده
- **تست‌ها:**
  - Playwright روی Chromium، Firefox و WebKit
  - آزمون دستی (تصمیم D-09)
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge + تأیید ظاهر
- **تاریخچه:**
  - 2026-12-10 — `NOT STARTED` → `IN PROGRESS` — شروع پس از Merge P8-T02 با دستور مالک محصول.
  - 2026-12-10 — `IN PROGRESS` → `REVIEW REQUIRED` — پروژه‌های Playwright برای Chromium، Firefox، WebKit (جایگزین Safari، D-09) و Edge نصب‌شده؛ `scripts/e2e` هر مرورگر را جدا و با Restart api اجرا می‌کند (`E2E_BROWSERS`). شش تست تازه در e2e/tests/layout.spec.ts: `nfr008: no horizontal scroll from phone to desktop width`، `nfr008: sidebar is full, an icon rail or a drawer by width`، `nfr008: touch targets are at least 44px on a phone`، `nfr008: mixed Persian and English text keeps each line in order`، `nfr008: email and phone fields are typed left to right`، `a11y: Persian rtl pages with named controls, labelled fields and image alt`. یافته‌ها و رفع: (۱) `unicode-bidi: plaintext` طبق ADR-012 روی متن یادداشت‌ها اعمال نشده بود (کارت، سطل، پیش‌نمایش، عنوان و موارد چک‌لیست در ویرایشگر)؛ (۲) هدف لمسی زیر ۴۴ پیکسل در موبایل: نوار ابزار و دکمه‌های گرد ویرایشگر (کلاس `size-11` به‌خاطر CSS اسکوپ‌شده اثر نداشت)، پالت رنگ، منوها، چک‌لیست، برچسب‌ها، تب‌های ثبت‌نام، فیلترهای جست‌وجو و پیوند «فراموشی رمز»؛ ظاهر دسکتاپ (از md به بالا) تغییری نکرد. اسکرول افقی در هیچ عرضی نبود. نتیجه: ۱۳ تست E2E روی Chromium، WebKit و Edge پاس؛ Firefox مخصوص Playwright روی ویندوز این دستگاه اجرا نمی‌شود (خطای side-by-side)؛ طبق A-46 (گزینه الف، تأییدشده) داخل ایمیج رسمی Playwright در Docker اجرا می‌شود و ۱۳ تست آن هم پاس شد. آزمون روی iPhone واقعی (D-09) و دوربین گوشی (A-37) پس از استقرار روی سرور. `scripts/check` سبز (۶۵۳ بک‌اند، ۳۸۴ فرانت). مالک محصول ظاهر را تأیید کرد و اجازه پوش داد (منتظر Merge).
  - 2026-12-10 — `REVIEW REQUIRED` → `APPROVED` — مالک محصول ظاهر را تأیید و PR شماره ۵۷ را Merge کرد (merge `993c4da`، CI سبز).

### P8-T04: تکمیل ماتریس ردیابی و رفع نواقص

- **وضعیت:** `APPROVED`
- **توضیح:** اطمینان از اینکه هر FR، BR و NFR تست پاس‌شده دارد، و رفع نواقص باقی‌مانده.
- **فاز:** P8، بررسی جامع، E2E، امنیت و رفع نواقص
- **اولویت:** بالا | **اندازه:** M
- **وابستگی‌ها:** P8-T02، P8-T03
- **نیازمندی‌های مرتبط:** همه
- **فایل‌های مرتبط:** `project-management/TRACEABILITY.md`
- **معیار پذیرش:**
  - هیچ نیازمندی بدون تست نیست
- **تست‌ها:**
  - اجرای کامل تست‌ها
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-10 — `NOT STARTED` → `IN PROGRESS` — شروع پس از Merge P8-T03 با دستور مالک محصول.
  - 2026-12-10 — `IN PROGRESS` → `REVIEW REQUIRED` — بررسی خودکار ۸۲۶ تست pytest، Vitest و Playwright: هر ۷۵ نیازمندی (۳۳ FR، ۱۱ NFR، ۲۵ BR، ۶ UC) دست‌کم یک تست با شناسه خودش در نام دارد و هیچ تستی Skip نشده (جز یک Skip شرطی Symlink در `test_storage.py`). ستون «تست‌ها» در TRACEABILITY با نام دقیق تست‌ها جایگزین شد (نام‌های پیشنهادی قدیمی بعضاً وجود نداشتند) و همه ردیف‌ها `پاس‌شده` شدند. کمبود پیداشده: حذف هم‌زمان ایمیل و موبایل در NFR-007 تست نداشت؛ `test_nfr007_concurrent_removals_keep_one_contact` اضافه شد (کد درست بود، قفل ردیف کاربر). `scripts/check` سبز (۶۵۴ بک‌اند، ۳۸۴ فرانت)؛ E2E بی‌تغییر از P8-T03 (۱۳ تست روی چهار مرورگر).
  - 2026-12-10 — `REVIEW REQUIRED` → `APPROVED` — مالک محصول PR شماره ۵۸ را Merge کرد (merge `00ce320`).

### P8-T05: داده نمونه برای دمو

- **وضعیت:** `APPROVED`
- **توضیح:** اسکریپت ساخت یک کاربر نمونه با چند یادداشت متنی، چک‌لیست، برچسب و رنگ.
- **فاز:** P8، بررسی جامع، E2E، امنیت و رفع نواقص
- **اولویت:** پایین | **اندازه:** S
- **وابستگی‌ها:** P8-T04
- **نیازمندی‌های مرتبط:** —
- **فایل‌های مرتبط:** `backend/scripts/seed.py`
- **معیار پذیرش:**
  - اجرای دوباره داده تکراری نمی‌سازد
- **تست‌ها:**
  - `test_seed_idempotent`
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-10 — `NOT STARTED` → `IN PROGRESS` — شروع پس از Merge P8-T04 با دستور مالک محصول.
  - 2026-12-10 — `IN PROGRESS` → `REVIEW REQUIRED` — `backend/scripts/seed.py` (اجرا با `uv run python -m scripts.seed`): کاربر نمونه با ۷ یادداشت (متنی، چک‌لیست، چهار رنگ و بیشتر، دو پین، یک آرشیو) و ۳ برچسب، از طریق سرویس‌های API. اجرای دوباره چیزی نمی‌سازد. فقط با `APP_ENV=development` اجرا می‌شود (A-47 گزینه الف، تأییدشده). تست‌ها: `test_seed_idempotent` و `test_seed_covers_text_checklist_labels_colours_pin_archive` در `backend/tests/test_seed.py`. روی دیتابیس Development اجرا و با ورود در مرورگر دیده شد. `scripts` به فایل‌های mypy اضافه شد. `scripts/check` سبز.
  - 2026-12-10 — `REVIEW REQUIRED` → `APPROVED` — مالک محصول A-47 (گزینه الف) را تأیید و PR شماره ۵۹ را Merge کرد (merge `54bbe61`، CI سبز).

## فاز P9: آماده‌سازی استقرار

### P9-T01: اسکریپت‌های Backup و Restore

- **وضعیت:** `APPROVED`
- **توضیح:** `backup.sh` و `restore.sh` با توقف کوتاه api و worker، `pg_dump`، آرشیو فایل‌ها، رمزگذاری `gpg`، چرخش ۷ نسخه، و یک Restore آزمایشی واقعی.
- **فاز:** P9، آماده‌سازی استقرار
- **اولویت:** بالا | **اندازه:** M
- **وابستگی‌ها:** P8-T04، P1-T12
- **نیازمندی‌های مرتبط:** ADR-009
- **فایل‌های مرتبط:** `scripts/backup.sh`، `scripts/restore.sh`
- **معیار پذیرش:**
  - Restore آزمایشی موفق و ثبت‌شده
- **تست‌ها:**
  - آزمون دستی Restore و گزارش
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-10 — `NOT STARTED` → `IN PROGRESS` — شروع فاز P9 با دستور مالک محصول (G8 تأییدشده).
  - 2026-12-10 — `IN PROGRESS` → `REVIEW REQUIRED` — `scripts/backup.sh` و `scripts/restore.sh` طبق ADR-009 (توقف کوتاه api و worker، `pg_dump --format=custom`، `tar` فایل‌ها، `gpg --symmetric` با AES256، چرخش `BACKUP_KEEP_DAILY=7`، Restore با `pg_restore --clean --if-exists` در یک تراکنش و اجرای `migrate`). راهنما و گزارش Restore آزمایشی در `docs/backup-restore.md`: دو Restore روی Stack جدای `barg-restore-test` با شمارش جدول‌ها و هش فایل‌های برابر، ورود، یادداشت‌ها و تصویر دیده شد، پاسخ ۵۰۳ نگهداری در زمان Backup دیده شد. متغیرهای `BACKUP_*` در `.env.example` و `backups/` در `.gitignore`. تصمیم A-48 گزینه الف با تأیید مالک محصول. خط تاریخچه P8-T05 که زیر عنوان فاز P9 افتاده بود سر جایش رفت. `scripts/check` سبز.
  - 2026-12-10 — `REVIEW REQUIRED` → `APPROVED` — مالک محصول A-48 (گزینه الف) را تأیید و PR شماره ۶۱ را Merge کرد (merge `8fe529f`، CI سبز).

### P9-T02: آزمون Production روی کامپیوتر شخصی

- **وضعیت:** `APPROVED`
- **توضیح:** اجرای کامل `compose.prod.yaml` روی localhost، بررسی Healthcheckها، Restart، محدودیت لاگ و نبود `/api/docs`.
- **فاز:** P9، آماده‌سازی استقرار
- **اولویت:** بالا | **اندازه:** S
- **وابستگی‌ها:** P9-T01
- **نیازمندی‌های مرتبط:** ADR-001، ADR-002، ADR-007، ADR-008
- **فایل‌های مرتبط:** `compose.prod.yaml`
- **معیار پذیرش:**
  - همه بررسی‌ها در گزارش ثبت شده
- **تست‌ها:**
  - چک‌لیست دستی
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-10 — `NOT STARTED` → `IN PROGRESS` — شروع پس از Merge P9-T01 با دستور مالک محصول.
  - 2026-12-11 — `IN PROGRESS` → `REVIEW REQUIRED` — Stack پروداکشن (`barg-prod`) روی localhost اجرا و چک‌لیست ۱۳ بندی در `docs/production-test.md` ثبت شد: Healthcheckها، Restart پس از خاموشی هر سرویس، لاگ `10m×3`، یک پروسه Uvicorn، نبود `/api/docs` و پورت دیتابیس، هدرها، سرو فایل فقط از API. F-03: نگهبان CSP تازه در `e2e/tests/fixtures.ts` یک `eval` داخل `vuedraggable` را پیدا کرد؛ با افزونه Build در `frontend/vite.config.ts` رفع شد (A-49 گزینه الف با تأیید مالک محصول). سپس E2E روی پروداکشن و Development، هر کدام ۵۲ از ۵۲ در چهار مرورگر. `scripts/e2e` با `E2E_ENV_FILE` و `E2E_COMPOSE_FILES` روی Stack دیگر هم اجرا می‌شود. `scripts/check` سبز.
  - 2026-12-11 — `REVIEW REQUIRED` → `APPROVED` — مالک محصول A-49 (گزینه الف) را تأیید و PR شماره ۶۲ را Merge کرد (merge `dffe286`، CI سبز).

### P9-T03: Runbook استقرار روی VPS

- **وضعیت:** `APPROVED`
- **توضیح:** راهنمای گام‌به‌گام انتقال به VPS، فایروال، DNS، `.env` تولید، Backup زمان‌بندی‌شده و نسخه خارج از سرور.
- **فاز:** P9، آماده‌سازی استقرار
- **اولویت:** متوسط | **اندازه:** S
- **وابستگی‌ها:** P9-T02
- **نیازمندی‌های مرتبط:** ADR-002، ADR-009
- **فایل‌های مرتبط:** `docs/deploy-runbook.md`
- **معیار پذیرش:**
  - مالک محصول بتواند بدون کمک دنبالش کند
- **تست‌ها:**
  - بازبینی دستی
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge + تأیید محتوا
- **تاریخچه:**
  - 2026-12-11 — `NOT STARTED` → `IN PROGRESS` — شروع پس از Merge P9-T02 با دستور مالک محصول.
  - 2026-12-11 — `IN PROGRESS` → `REVIEW REQUIRED` — `docs/deploy-runbook.md`: DNS، فایروال `ufw` (22، 80، 443)، نصب Docker از راهنمای رسمی، گرفتن کد (Deploy key برای مخزن خصوصی)، پوشه‌ها و `.env` تولید، اولین اجرا و گواهی Let's Encrypt، انتقال داده لپ‌تاپ با Backup و Restore، آزمون دستی، cron بکاپ روزانه، کپی هفتگی بیرون از سرور با `scp`، Restore آزمایشی ماهانه، آزمون Restart سرور، به‌روزرسانی نسخه. `scripts/restore.sh` روی لینوکس مالک فایل‌ها را به کاربر ایمیج api برمی‌گرداند (بسته ساخته‌شده روی ویندوز). `scripts/check` سبز. آزمون واقعی Runbook با خود مالک محصول روی سرور است.
  - 2026-12-11 — `REVIEW REQUIRED` → `APPROVED` — مالک محصول Runbook را پذیرفت و PR شماره ۶۳ را Merge کرد (merge `67412e8`).

### P9-T04: انتشار MVP

- **وضعیت:** `APPROVED`
- **توضیح:** چک‌لیست انتشار، به‌روزرسانی CHANGELOG و تگ `v1.0.0-mvp`.
- **فاز:** P9، آماده‌سازی استقرار
- **اولویت:** بالا | **اندازه:** S
- **وابستگی‌ها:** P9-T03
- **نیازمندی‌های مرتبط:** —
- **فایل‌های مرتبط:** `project-management/CHANGELOG.md`
- **معیار پذیرش:**
  - همه دروازه‌های فاز تأیید شده‌اند
- **تست‌ها:**
  - —
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge + تأیید انتشار
- **تاریخچه:**
  - 2026-12-11 — `NOT STARTED` → `IN PROGRESS` — شروع پس از Merge P9-T03 با دستور مالک محصول.
  - 2026-12-11 — `IN PROGRESS` → `REVIEW REQUIRED` — چک‌لیست انتشار `docs/release-checklist.md` (دروازه‌های G0 تا G8 عبور، G9 منتظر تأیید؛ کیفیت و آزمون؛ کارهای بعد از استقرار: D-09، A-37، اجرای Runbook)؛ بخش `[Unreleased]` در CHANGELOG به `[v1.0.0-mvp]` تبدیل شد؛ G5 که در CHANGELOG جا مانده بود ثبت شد. تگ `v1.0.0-mvp` پس از Merge و تأیید G9 طبق A-50 (گزینه الف، تأییدشده) ساخته می‌شود. `scripts/check` سبز.
  - 2026-12-11 — `REVIEW REQUIRED` → `APPROVED` — مالک محصول PR شماره ۶۴ را Merge کرد (merge `c453c7a`) و دروازه G9 و انتشار را در گفتگو تأیید کرد؛ تگ `v1.0.0-mvp` روی `c453c7a` ساخته شد (A-50).

## پس از MVP: بهبودها

### UI-T01: رفع مشکلات ظاهری و Responsive پس از MVP

- **وضعیت:** `APPROVED`
- **توضیح:** رفع هفت مشکل ظاهری که در بررسی کامل رابط کاربری (Playwright، Chromium و WebKit، عرض ۳۲۰، موبایل، تبلت و دسکتاپ) پیدا شد. فقط ظاهر؛ رفتار و API تغییر نمی‌کند.
- **فاز:** پس از MVP
- **اولویت:** متوسط | **اندازه:** S
- **وابستگی‌ها:** P9-T04
- **نیازمندی‌های مرتبط:** NFR-008، FR-021، FR-031
- **فایل‌های مرتبط:** `frontend/src/components/board/NoteCard.vue`، `frontend/src/components/trash/TrashCard.vue`، `frontend/src/components/editor/NoteEditor.vue`، `frontend/src/pages/board/BoardPage.vue`، `frontend/src/pages/trash/TrashPage.vue`، `frontend/src/pages/auth/`
- **معیار پذیرش:**
  - دکمه شناور + روی موبایل هیچ کارتی را در انتهای صفحه نمی‌پوشاند
  - دکمه × برچسب در ویرایشگر و لینک‌های صفحه‌های ورود، ثبت‌نام و بازیابی روی موبایل دست‌کم ۴۴ پیکسل جای لمس دارند
  - صفحه سطل زباله مثل آرشیو عنوان دیدنی دارد
  - منوی ⋮ و پالت رنگ کارت در دسکتاپ اگر پایین جا نباشد رو به بالا باز می‌شوند
  - عنوان کارت حداکثر ۳ خط نشان داده می‌شود
  - فقط خط اول عنوان کارت برای دکمه ⋮ و پین جا باز می‌کند
- **تست‌ها:**
  - Vitest برای هر مورد و تست اندازه لمسی در `e2e/tests/layout.spec.ts`
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** ظاهر + Merge
- **تاریخچه:**
  - 2026-12-11 — `NOT STARTED` → `IN PROGRESS` — مالک محصول فهرست هفت‌موردی بررسی ظاهر را دید و دستور رفع هر هفت مورد را داد.
  - 2026-12-11 — `IN PROGRESS` → `REVIEW REQUIRED` — هر هفت مورد رفع شد: `pb-20` زیر صفحه اصلی موبایل برای دکمه +؛ دکمه × برچسب ویرایشگر `size-11` روی موبایل با حاشیه منفی تا ارتفاع چیپ ثابت بماند؛ لینک‌های «ثبت‌نام»، «ورود»، «بازیابی رمز عبور» و «بازگشت به ورود» با `min-h-11` روی موبایل؛ عنوان دیدنی «سطل زباله» روی موبایل (روی دسکتاپ فقط برای صفحه‌خوان)؛ منوی ⋮ و پالت رنگ کارت پس از باز شدن اندازه گرفته می‌شوند و اگر از پایین پنجره بیرون بزنند رو به بالا باز می‌شوند؛ عنوان کارت و کارت سطل زباله `line-clamp-3`؛ به‌جای `pl-7` روی کل عنوان، یک Float کوچک فقط خط اول را برای دکمه‌های پین و ⋮ کنار می‌زند. تست‌ها: سه تست Vitest در `NoteCard.test.ts`، `test_nfr008_trash_page_has_a_visible_heading`، تست E2E `nfr008: the phone + button leaves the last cards uncovered`، و تست اندازه لمسی حالا لینک‌های درون جمله (فقط ارتفاع)، × برچسب و صفحه بازیابی را هم می‌سنجد. `scripts/check` سبز (۶۵۶ بک‌اند، ۳۸۸ فرانت). E2E: Chromium، WebKit و Edge هر کدام ۱۴ از ۱۴. Firefox (داخل Docker، A-46) در هر اجرا دو یا سه تست متفاوت را با پایان زمان رد می‌کند؛ روی main بدون این تغییرات هم دو تست (`no horizontal scroll` و `uc006`) همین‌طور رد شد، پس مشکل از کندی Firefox روی این دستگاه است، نه این تسک.
  - 2026-12-11 — `REVIEW REQUIRED` → `APPROVED` — مالک محصول ظاهر را دید و PR شماره ۶۶ را Merge کرد (merge `72a8738`)؛ CI روی main سبز.

### DOC-T01: README ریشه مخزن

- **وضعیت:** `REVIEW REQUIRED`
- **توضیح:** نوشتن `README.md` در ریشه مخزن برای GitHub: معرفی پروژه، امکانات، فناوری‌ها، معماری سرویس‌ها، پیش‌نیازها، دستورهای اجرای Development، تست‌ها، استقرار Production، ساختار پوشه‌ها و پیوند مستندات؛ متن اصلی انگلیسی و یک راهنمای سریع فارسی. فقط مستندات؛ کد تغییر نمی‌کند.
- **فاز:** پس از MVP
- **اولویت:** متوسط | **اندازه:** S
- **وابستگی‌ها:** P9-T04
- **نیازمندی‌های مرتبط:** —
- **فایل‌های مرتبط:** `README.md`
- **معیار پذیرش:**
  - هر دستور و مسیر README در مخزن وجود دارد و با `docs/dev-setup.md` و `CLAUDE.md` یکی است
  - امکانات فقط آن چیزی است که SRS دارد
- **تست‌ها:**
  - بازبینی دستی؛ بررسی وجود همه پیوندها و سرویس‌های Compose
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge + تأیید محتوا
- **تاریخچه:**
  - 2026-12-12 — `NOT STARTED` → `IN PROGRESS` — مالک محصول نوشتن README و گذاشتن آن در GitHub را خواست.
  - 2026-12-12 — `IN PROGRESS` → `REVIEW REQUIRED` — `README.md` نوشته شد. همه پیوندهای فایل بررسی شد؛ `docker compose -f compose.yaml -f compose.dev.yaml config` شش سرویس db، migrate، api، worker، web و proxy را نشان داد؛ دستورها از `scripts/check`، `scripts/e2e`، `frontend/package.json`، `docs/dev-setup.md` و `backend/scripts/seed.py` گرفته شد. مجوز (License) هنوز انتخاب نشده و README همین را می‌گوید.

### BUG-T01: برچسب‌های حساب قبلی پس از تعویض حساب در همان مرورگر

- **وضعیت:** `REVIEW REQUIRED`
- **توضیح:** گزارش مالک محصول: پس از خروج از یک حساب و ورود یا ثبت‌نام با حساب دیگر در همان مرورگر، برچسب‌های حساب قبلی در منوی کناری دیده می‌شدند. علت: فهرست برچسب‌ها (و تخته یادداشت‌ها) در حافظه صفحه نگه داشته می‌شد و هنگام عوض شدن حساب پاک نمی‌شد؛ چون فهرست برچسب‌ها فقط یک بار بارگذاری می‌شود، حساب جدید فهرست قبلی را می‌دید. سرور درست کار می‌کرد و هر کاربر فقط برچسب‌های خودش را می‌گیرد.
- **فاز:** پس از MVP
- **اولویت:** بالا | **اندازه:** S
- **وابستگی‌ها:** P9-T04
- **نیازمندی‌های مرتبط:** FR-027، FR-006، NFR-002
- **فایل‌های مرتبط:** `frontend/src/stores/auth.ts`، `frontend/src/stores/labels.ts`، `frontend/src/stores/board.ts`
- **معیار پذیرش:**
  - پس از خروج، یا پایان نشست، برچسب‌ها و یادداشت‌های حساب قبلی از حافظه صفحه پاک می‌شوند
  - حساب تازه فقط برچسب‌های خودش را می‌بیند
  - بررسی دوباره همان حساب داده را پاک نمی‌کند
- **تست‌ها:**
  - سه تست Vitest در `frontend/src/stores/__tests__/auth.test.ts` (دو تای اول بدون این اصلاح رد می‌شوند)
- **مسئول:** Claude (اجرا)، Abbas (بازبینی و Merge)
- **نیاز به تأیید مالک محصول:** Merge
- **تاریخچه:**
  - 2026-12-12 — `NOT STARTED` → `IN PROGRESS` — گزارش باگ و دستور رفع از مالک محصول.
  - 2026-12-12 — `IN PROGRESS` → `REVIEW REQUIRED` — هر بار که کاربر واردشده عوض می‌شود (خروج، پایان نشست، ورود با حساب دیگر)، store برچسب‌ها و تخته با `reset()` خالی می‌شوند. سه تست Vitest؛ پیش از اصلاح دو تست رد شدند و پس از آن همه سبز.
