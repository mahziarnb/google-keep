# ADR-001: ساختار سرویس‌ها و Docker Compose

- وضعیت: پذیرفته‌شده
- تاریخ: 2026-12-08

## زمینه

پروژه فعلاً روی کامپیوتر شخصی توسعه و اجرا می‌شود، اما باید هر زمان بدون تغییر معماری یا بازنویسی منطق برنامه روی یک VPS با دامنه اختصاصی منتشر شود. Kubernetes، Redis، Celery و صف پیام برای MVP لازم نیستند.

## تصمیم

از ابتدا همه چیز با Docker و Docker Compose اجرا می‌شود. سرویس‌ها:

| سرویس | ایمیج | مسئولیت | پورت عمومی |
| --- | --- | --- | --- |
| `proxy` | Caddy (پین‌شده) | تنها نقطه ورود. HTTPS، هدایت `/api` به `api`، و در Production سرو فایل‌های build‌شده فرانت‌اند | Dev: 443 (و 80)؛ Prod: 80 و 443 |
| `web` | Node 22 (Vite) | **فقط در Development**: سرور Vite با Hot Reload. در Production وجود ندارد | ندارد (پشت `proxy`) |
| `api` | ایمیج بک‌اند (Python 3.12) | FastAPI، همه Endpointها زیر `/api` | ندارد |
| `worker` | **همان ایمیج `api`** با دستور اجرای متفاوت | Jobهای زمان‌بندی‌شده (ADR-006) | ندارد |
| `migrate` | **همان ایمیج `api`** | یک اجرای کوتاه `alembic upgrade head` | ندارد |
| `db` | `postgres:16.16` (ADR-004) | PostgreSQL با Volume دائمی | Dev: فقط `127.0.0.1`؛ Prod: ندارد |

- **Production بدون کانتینر `web`:** خروجی `vite build` در مرحله build (multi-stage) داخل ایمیج Caddy کپی می‌شود و Caddy آن را سرو می‌کند. یک کانتینر کمتر و یک نقطه خرابی کمتر.
- **Migration جدا از استارت api:** Migration هرگز داخل استارت `api` یا `worker` اجرا نمی‌شود.
- **ترتیب بالا آمدن** (با `depends_on`):
  - `migrate` → `db` با `condition: service_healthy`
  - `api` و `worker` → `migrate` با `condition: service_completed_successfully`
  - `proxy` → `api` با `condition: service_healthy`
  - اگر Migration شکست بخورد، `api` و `worker` بالا نمی‌آیند.
  - `migrate` با `restart: "no"` تعریف می‌شود و هیچ سیاست Restart دائمی ندارد.
- **Volumeها:** `db_data` (دیتابیس)، `storage` (فایل‌های کاربران، مشترک بین `api` و `worker`)، `caddy_data` و `caddy_config`.
- **فایل‌ها:** `compose.yaml` (پایه مشترک)، `compose.dev.yaml` و `compose.prod.yaml` (تفاوت‌ها، ADR-002).

## پیامدها

- انتقال به VPS فقط تغییر `.env` و اجرای `compose.prod.yaml` است، نه تغییر کد.
- چون `api` تک‌نمونه است (ADR-007)، Scale افقی در MVP ممنوع است.
- `worker` و `migrate` از همان کد و وابستگی‌های `api` استفاده می‌کنند و دو ایمیج جدا نگهداری نمی‌شود.
