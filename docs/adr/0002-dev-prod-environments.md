# ADR-002: تفکیک Development و Production، متغیرهای محیطی و Secretها

- وضعیت: پذیرفته‌شده (اصلاح‌شده با ADR-014: پورت میزبان دیتابیس در Development)
- تاریخ: 2026-12-08

## زمینه

کد برنامه باید در هر دو محیط یکسان باشد و فقط تنظیمات عوض شوند.

## تصمیم

- همه تنظیمات از Environment Variables خوانده می‌شوند. `.env.example` (بدون مقدار واقعی) داخل مخزن است. `.env` واقعی هرگز داخل مخزن نمی‌رود (در `.gitignore` هست).
- `compose.yaml` پایه مشترک است. `compose.dev.yaml` و `compose.prod.yaml` فقط تفاوت‌ها را دارند:
  - Dev: `docker compose -f compose.yaml -f compose.dev.yaml up`
  - Prod: `docker compose -f compose.yaml -f compose.prod.yaml up -d`

| موضوع | Development | Production |
| --- | --- | --- |
| دامنه و HTTPS | `https://localhost` با گواهی محلی Caddy | دامنه واقعی با گواهی خودکار Let's Encrypt |
| متغیرهای آدرس | `SITE_ADDRESS=localhost`، `APP_ORIGIN=https://localhost` | `SITE_ADDRESS=<domain>`، `APP_ORIGIN=https://<domain>` |
| کد | کد Mount می‌شود؛ Reload خودکار (`uvicorn --reload` و Vite) | ایمیج‌های build‌شده، بدون Mount |
| فرانت‌اند | سرویس `web` (Vite) پشت Caddy | فایل‌های استاتیک داخل ایمیج Caddy |
| پورت‌ها | db فقط روی `127.0.0.1:5432` | فقط 80 و 443 روی `proxy` |
| پایداری | پیش‌فرض | `restart: unless-stopped` (به‌جز `migrate`)، Healthcheck، محدودیت حجم لاگ (`json-file` با `max-size` و `max-file`) |
| Secretها | مقادیر ساده محلی | مقادیر تصادفی قوی. اگر Secret خالی، کوتاه یا برابر مقدار پیش‌فرض نمونه باشد، برنامه در Startup بالا نمی‌آید (Fail-fast) |
| مستندات API (`/api/docs`) | فعال | خاموش |
| مسیر فایل‌ها | `STORAGE_HOST_PATH` (مثلاً `./data/storage`) | `STORAGE_HOST_PATH` روی دیسک دائمی سرور |

- Secretهای Development هرگز در Production استفاده نمی‌شوند.
- **OTP:** در MVP فقط Mock OTP پیاده‌سازی می‌شود (طبق SRS). بنر یا هشدار جداگانه برای حالت نمایشی لازم نیست (تصمیم مالک محصول).

## پیامدها

- تفاوت دو محیط فقط در Compose override و `.env` است.
- راهنمای انتقال به VPS (پیوست زیر) بدون تغییر کد انجام می‌شود.

## پیوست: الزامات انتقال از کامپیوتر شخصی به VPS

1. VPS با Docker و Docker Compose؛ فایروال فقط پورت‌های 22، 80 و 443 را باز بگذارد.
2. دامنه‌ای که رکورد A (و در صورت نیاز AAAA) آن به IP سرور اشاره کند.
3. ساخت `.env` تولید با Secretهای جدید.
4. تعیین مسیر دائمی فایل‌ها و دیتابیس روی دیسک سرور.
5. اگر داده فعلی منتقل می‌شود: Backup روی سیستم شخصی و Restore روی سرور (ADR-009).
6. اجرای `compose.prod.yaml` (که `migrate` را هم اجرا می‌کند) و یک تست دستی سریع: ثبت‌نام، ورود، ساخت یادداشت، آپلود تصویر.
7. زمان‌بندی Backup روزانه با cron سیستم‌عامل و نگهداری یک نسخه خارج از سرور (ADR-009).
