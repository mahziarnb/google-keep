# ADR-004: PostgreSQL 16 و Migration با Alembic

- وضعیت: پذیرفته‌شده
- تاریخ: 2026-12-08

## زمینه

DDL پروژه (`docs/noteapp_mvp_postgresql14_ddl.sql`) برای PostgreSQL 14 به بالا نوشته شده است. PostgreSQL باید در Development، Production و CI با نسخه و افزونه‌های یکسان اجرا شود.

## تصمیم

- **نسخه:** PostgreSQL 16 با تگ دقیق Patch: **`postgres:16.16`**. آخرین نسخه پایدار ۱۶ در زمان این تصمیم 16.16 است (منتشرشده در نوامبر ۲۰۲۶). `latest`، `16` یا `16.x` هرگز استفاده نمی‌شوند. هنگام ساخت اسکلت، تگ با `docker pull` بررسی و در صورت نیاز با Digest (`postgres:16.16@sha256:...`) قفل می‌شود. ارتقای Patch فقط با یک تغییر صریح در همه فایل‌های Compose و CI انجام می‌شود.
- **همان تگ در همه جا:** `compose.yaml` (dev و prod) و سرویس PostgreSQL در CI (ADR-010).
- **DDL بدون تغییر می‌ماند.** فایل DDL مرجع است و ویرایش نمی‌شود. محتوای آن به اولین Migration Alembic تبدیل می‌شود و روی PG16 بدون تغییر اجرا می‌شود (هیچ ویژگی حذف‌شده‌ای از PG14 در آن نیست؛ این در تست Migration بررسی می‌شود).
- **`pg_trgm`:** در اولین Migration با `CREATE EXTENSION IF NOT EXISTS pg_trgm;` ساخته می‌شود (همان دستوری که در DDL هست). این افزونه داخل ایمیج رسمی وجود دارد و چیزی نصب نمی‌شود.
- **نقش‌های دیتابیس:**
  - نقش Superuser ایمیج (`POSTGRES_USER`) فقط برای راه‌اندازی اولیه و Backup استفاده می‌شود.
  - برنامه (`api`، `worker` و `migrate`) با یک نقش جدا و **بدون Superuser** (مثلاً `noteapp`) که مالک دیتابیس برنامه است وصل می‌شود.
  - از PostgreSQL 13 به بعد `pg_trgm` یک افزونه Trusted است، پس مالک دیتابیس بدون Superuser می‌تواند آن را بسازد.
  - این نقش با یک اسکریپت init (`/docker-entrypoint-initdb.d`) هنگام ساخت اولیه Volume ساخته می‌شود.
- **Migration:** فقط از طریق سرویس `migrate` (ADR-001). همه Migrationها باید روی دیتابیس خالی و روی نسخه قبلی هر دو بدون خطا اجرا شوند.
- **درایور:** `asyncpg` با SQLAlchemy 2 Async برای برنامه. Alembic همان URL را استفاده می‌کند.

## پیامدها

- اولین تست Migration بررسی می‌کند که ۱۱ جدول، ۳۵ قید `CHECK`، ایندکس‌های `GIN pg_trgm`، ایندکس‌های جزئی و قید `DEFERRABLE INITIALLY DEFERRED` ساخته شده‌اند (چک‌لیست بخش ۶ سند طراحی).
- اگر برنامه اشتباهاً دسترسی Superuser بخواهد، در Development هم شکست می‌خورد و مشکل زود دیده می‌شود.
