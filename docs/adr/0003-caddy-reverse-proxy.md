# ADR-003: Caddy، Origin مشترک و HTTPS

- وضعیت: پذیرفته‌شده
- تاریخ: 2026-12-08

## زمینه

- NFR-002 کوکی‌های `Secure` را الزامی کرده و NFR-008 مرورگر Safari را می‌خواهد. Safari کوکی `Secure` را روی `http` نگه نمی‌دارد، پس حتی در Development هم HTTPS لازم است.
- محافظت CSRF در سند طراحی (بخش ۳.۲) بر پایه یک Origin واحد است (کوکی `SameSite=Strict` و بررسی هدر `Origin`).

## تصمیم

- Caddy از ابتدا در هر دو محیط حضور دارد و فرانت‌اند و بک‌اند پشت یک Origin مشترک هستند.
- Development: `https://localhost` با CA محلی خود Caddy. Production: دامنه واقعی با گواهی خودکار.
- **هدایت `/api`:** با `handle /api/*` و **نه** `handle_path`، تا پیشوند `/api` حذف نشود. FastAPI همه روت‌هایش را با پیشوند `/api` تعریف می‌کند. هیچ بازنویسی مسیر دیگری انجام نمی‌شود.
- Caddy هدرهای `X-Forwarded-*` را می‌فرستد و Uvicorn با `--proxy-headers` و `--forwarded-allow-ips` محدود به آدرس `proxy` اجرا می‌شود (سند طراحی، بخش ۳.۳).
- **فایل‌های خصوصی کاربران:** Caddy هیچ دسترسی‌ای به Volume `storage` ندارد و هیچ مسیری برای سرو مستقیم فایل‌ها تعریف نمی‌شود. تصاویر یادداشت و آواتار فقط از Endpoint احرازشده `api` با کنترل مالکیت سرو می‌شوند (سند طراحی، بخش ۲.۱).
- Volumeهای دائمی `caddy_data` (برای `/data`: گواهی‌ها و CA محلی) و `caddy_config` (برای `/config`) تعریف می‌شوند تا گواهی‌ها و CA محلی با هر بار بالا آمدن عوض نشوند.
- هدرهای امنیتی پایه در Caddy: `Strict-Transport-Security` (فقط Production)، `X-Content-Type-Options: nosniff`، `Referrer-Policy`، و یک `Content-Security-Policy` محدود.

## اعتماد به گواهی محلی در Development

این بخش در راهنمای Development (`docs/dev-setup.md`، هنگام راه‌اندازی اسکلت) با جزئیات کامل نوشته می‌شود. خلاصه:

1. بعد از اولین اجرای `proxy`، گواهی ریشه CA محلی Caddy از کانتینر کپی می‌شود: مسیر `/data/caddy/pki/authorities/local/root.crt`.
2. ویندوز: نصب در «Trusted Root Certification Authorities» از طریق `certmgr.msc` یا `certutil -addstore -f Root root.crt`. Chrome و Edge از همین مخزن استفاده می‌کنند.
3. macOS: افزودن به Keychain با `security add-trusted-cert -d -r trustRoot -k /Library/Keychains/System.keychain root.crt` (برای Safari و Chrome).
4. Firefox: Settings → Certificates → Import، یا فعال کردن `security.enterprise_roots.enabled`.
5. گوشی (برای تست دوربین روی دستگاه واقعی، FR-025): نصب همان گواهی روی گوشی و دسترسی از شبکه محلی. اختیاری است.

## پیامدها

- رفتار کوکی و CSRF در Development دقیقاً مثل Production است.
- با پاک شدن Volume `caddy_data`، CA محلی عوض می‌شود و باید دوباره Trust شود.
