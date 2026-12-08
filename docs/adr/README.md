# Architecture Decision Records (ADR)

تصمیم‌های معماری و فنی پروژه «برگ» (NoteApp MVP). هر ADR یک تصمیم را با زمینه، تصمیم و پیامدهایش ثبت می‌کند.

**ترتیب اعتبار منابع:** SRS نسخه ۱.۲ ← DDL (`docs/noteapp_mvp_postgresql14_ddl.sql`) ← سند طراحی دیتابیس، امنیت و هم‌زمانی (`docs/noteapp_mvp_database_concurrency_documentation.md`، بازنگری ۴) ← این ADRها. ADRها هیچ نیازمندی SRS را تغییر نمی‌دهند و فقط جزئیاتی را مشخص می‌کنند که SRS باز گذاشته است.

| شماره | عنوان | وضعیت |
| --- | --- | --- |
| [ADR-001](0001-docker-compose-services.md) | ساختار سرویس‌ها و Docker Compose | پذیرفته‌شده |
| [ADR-002](0002-dev-prod-environments.md) | تفکیک Development و Production، متغیرهای محیطی و Secretها | پذیرفته‌شده (اصلاح‌شده با ADR-014) |
| [ADR-003](0003-caddy-reverse-proxy.md) | Caddy، Origin مشترک و HTTPS | پذیرفته‌شده |
| [ADR-004](0004-postgresql-and-migrations.md) | PostgreSQL 16 و Migration با Alembic | پذیرفته‌شده |
| [ADR-005](0005-storage-service.md) | StorageService، کلید نسبی و جاروی فایل‌های یتیم | پذیرفته‌شده |
| [ADR-006](0006-worker-and-jobs.md) | Worker، Jobها، Advisory Lock و Idempotency | پذیرفته‌شده |
| [ADR-007](0007-rate-limiting-single-instance.md) | Rate Limiting درون‌حافظه‌ای و محدودیت تک‌نمونه | پذیرفته‌شده |
| [ADR-008](0008-healthchecks.md) | Healthcheckها | پذیرفته‌شده |
| [ADR-009](0009-backup-restore.md) | Backup و Restore | پذیرفته‌شده |
| [ADR-010](0010-ci-and-testing.md) | CI و استراتژی تست | پذیرفته‌شده |
| [ADR-011](0011-libraries.md) | کتابخانه‌های بک‌اند و فرانت‌اند | پذیرفته‌شده |
| [ADR-012](0012-ui-design-decisions.md) | تصمیم‌های طراحی رابط کاربری | پذیرفته‌شده |
| [ADR-013](0013-conventions.md) | قراردادهای مشترک (خطای API، تاریخ، ارقام، ذخیره خودکار، زبان کد) | پذیرفته‌شده |
| [ADR-014](0014-configurable-dev-db-host-port.md) | پورت قابل تنظیم دیتابیس روی میزبان در Development | پذیرفته‌شده |

همه این تصمیم‌ها در تاریخ ۱۷ آذر ۱۴۰۵ (۸ دسامبر ۲۰۲۶) توسط مالک محصول تأیید شده‌اند. ADR-014 هم در همان روز با انتخاب مالک محصول (P1-T03) پذیرفته شد.

## قالب ADR جدید

```
# ADR-NNN: عنوان
- وضعیت: پیشنهادی | پذیرفته‌شده | جایگزین‌شده با ADR-XXX
- تاریخ:
## زمینه
## تصمیم
## پیامدها
```

ADR پذیرفته‌شده ویرایش محتوایی نمی‌شود. برای تغییر تصمیم، ADR جدید نوشته و وضعیت ADR قبلی «جایگزین‌شده» می‌شود.
