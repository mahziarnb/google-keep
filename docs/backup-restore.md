# Backup و Restore (P9-T01)

این راهنما دو اسکریپت `scripts/backup.sh` و `scripts/restore.sh` را توضیح می‌دهد (ADR-009، تصمیم A-48). هر دو را در bash اجرا کنید: روی سرور لینوکس مستقیم، روی ویندوز در Git Bash.

## ۱. پیش‌نیازها

- Docker Compose، `tar` و `gpg` روی همان دستگاهی که Stack روشن است. Git Bash ویندوز هر دو را دارد؛ روی سرور لینوکس معمولاً نصب‌اند (`apt install gnupg` در غیر این صورت).
- یک فایل Passphrase، بیرون از مخزن، با یک خط رمز طولانی و تصادفی:

```
python3 -c "import secrets; print(secrets.token_urlsafe(32))" > /root/barg-backup.pass
chmod 600 /root/barg-backup.pass
```

- مسیر آن را در `.env` بگذارید: `BACKUP_PASSPHRASE_FILE=/root/barg-backup.pass`. روی لینوکس اسکریپت فایلی با دسترسی غیر از `600` (یا `400`) را رد می‌کند.
- **این Passphrase را جای امنی بیرون از سرور هم نگه دارید.** بدون آن هیچ Backupی باز نمی‌شود.

## ۲. تنظیمات

| متغیر | پیش‌فرض | توضیح |
| --- | --- | --- |
| `ENV_FILE` | `.env` | فایل env همان Stack |
| `COMPOSE_FILES` | `compose.yaml compose.prod.yaml` | برای Development: `"compose.yaml compose.dev.yaml"` |
| `COMPOSE_PROJECT_NAME` | نام پوشه | فقط وقتی Stack با `-p` بالا آمده |
| `STORAGE_HOST_PATH` | `./data/storage` | پوشه فایل‌های کاربران |
| `BACKUP_DIR` | `./backups` | محل بسته‌ها (در `.gitignore` است) |
| `BACKUP_KEEP_DAILY` | `7` | تعداد بسته‌هایی که نگه داشته می‌شوند |
| `BACKUP_PASSPHRASE_FILE` | — | الزامی |

هر متغیر اول از محیط خوانده می‌شود، بعد از فایل env. فایل env فقط خوانده می‌شود و اجرا نمی‌شود. مسیرهای نسبی نسبت به ریشه مخزن‌اند.

## ۳. گرفتن Backup

```
scripts/backup.sh
```

ترتیب کار (ADR-009):

1. `worker` و `api` متوقف می‌شوند. در این مدت Caddy برای `/api` پاسخ `503` با `{"code":"SERVICE_UNAVAILABLE","detail":null}` و برای صفحه‌ها پیام «در حال به‌روزرسانی» می‌دهد.
2. `pg_dump --format=custom` با کاربر مدیر دیتابیس (ADR-004).
3. آرشیو `tar` از پوشه فایل‌ها.
4. `api` و `worker` دوباره روشن می‌شوند و اسکریپت تا سالم شدن Healthcheck آن‌ها صبر می‌کند. اگر هر گامی خطا بدهد، باز هم این دو روشن می‌شوند.
5. `manifest.txt` (زمان، Revision مایگریشن، Commit کد)، dump و آرشیو فایل‌ها در یک بسته `tar` قرار می‌گیرند و با `gpg --symmetric --cipher-algo AES256` رمز می‌شوند: `backups/barg-<زمان UTC>.tar.gpg`.
6. فقط `BACKUP_KEEP_DAILY` بسته آخر می‌ماند و قدیمی‌ترها پاک می‌شوند.

زمان‌بندی روزانه با cron و کپی بسته به بیرون از سرور در Runbook استقرار (P9-T03) می‌آید.

## ۴. Restore

```
scripts/restore.sh backups/barg-20261210T143127Z.tar.gpg
```

**Restore کل دیتابیس و کل پوشه فایل‌های همان Stack را با محتوای بسته جایگزین می‌کند.** اسکریپت نام پروژه Compose را می‌پرسد و فقط با تایپ دقیق آن ادامه می‌دهد (`--yes` این سؤال را حذف می‌کند).

1. بسته در یک پوشه موقت رمزگشایی و باز می‌شود. اگر Passphrase یا بسته خراب باشد، همین‌جا متوقف می‌شود و چیزی تغییر نمی‌کند.
2. `db` روشن و `worker` و `api` متوقف می‌شوند.
3. `pg_restore --clean --if-exists --single-transaction`: یا همه دیتابیس برمی‌گردد یا هیچ.
4. محتوای پوشه فایل‌ها پاک و آرشیو جایگزینش می‌شود. روی سرور لینوکس (با `root`) مالک فایل‌ها به کاربر برنامه در ایمیج api (`10001`) برگردانده می‌شود، چون بسته‌ای که روی ویندوز ساخته شده مالک‌های همان دستگاه را دارد (P9-T03).
5. `migrate` اجرا می‌شود (اگر بسته از نسخه قدیمی‌تر باشد).
6. `api` و `worker` روشن می‌شوند و اسکریپت تا سالم شدنشان صبر می‌کند.

اگر از گام ۳ به بعد خطایی رخ دهد، `api` و `worker` عمداً خاموش می‌مانند تا داده نیمه‌کاره به کاربر نرسد. علت را رفع و Restore را دوباره اجرا کنید.

Stack مقصد باید همان `APP_DB_USER` را داشته باشد، چون جدول‌ها متعلق به این نقش‌اند (ADR-004).

## ۵. Restore آزمایشی

ADR-009: پیش از انتشار و بعد ماهانه، یک Backup واقعی را روی یک Stack جدا Restore کنید و ورود، یادداشت‌ها و تصاویر را ببینید. Backup تست‌نشده معتبر نیست. روش روی یک کامپیوتر (A-48):

```
# یک env جدا با APP_ENV=production، Secretهای تازه، همان APP_DB_USER و پوشه فایل جدا
export COMPOSE_PROJECT_NAME=barg-restore-test
docker compose -f compose.yaml -f compose.dev.yaml down          # پورت 80/443 آزاد شود؛ داده می‌ماند
docker compose --env-file restore-test.env -f compose.yaml -f compose.prod.yaml up -d --build --wait
ENV_FILE=restore-test.env scripts/restore.sh backups/<بسته>.tar.gpg
# بررسی در https://localhost، سپس:
docker compose --env-file restore-test.env -f compose.yaml -f compose.prod.yaml down -v
unset COMPOSE_PROJECT_NAME
docker compose -f compose.yaml -f compose.dev.yaml up -d
```

## ۶. گزارش Restore آزمایشی 2026-12-10 (P9-T01)

- **مبدأ:** Stack Development روی لپ‌تاپ (۴۹ کاربر، ۲۵۰ یادداشت، ۲۷ تصویر، ۲۹ فایل).
- **مقصد:** پروژه جدای `barg-restore-test` با `compose.prod.yaml`، Volumeها و پوشه فایل جدا. داده Development دست نخورد.
- **Backup:** سه اجرا، هر کدام حدود ۲۷ ثانیه و بسته حدود ۵.۷ مگابایت. در اجرای سوم `/api/health` هر ثانیه خوانده شد: ۱۱ پاسخ `503` با بدنه `SERVICE_UNAVAILABLE` در زمان توقف و بعد دوباره `200`. با `BACKUP_KEEP_DAILY=2` قدیمی‌ترین بسته پاک شد.
- **Restore اول:** روی Stack تازه. شمارش ۹ جدول (کاربر، یادداشت، تصویر، برچسب، اتصال برچسب، آیتم چک‌لیست، نسخه، نشست، `alembic_version`) و هش SHA-256 همه فایل‌ها با مبدأ یکسان بود.
- **Restore دوم:** روی همان Stack پرشده، از Backupی که یک یادداشت تازه با تصویر داشت. شمارش‌ها و هش فایل‌ها باز یکسان بود؛ مالک جدول‌ها همچنان `noteapp`.
- **بررسی دستی:** ورود با حساب نمونه (P8-T05) موفق؛ ۷ یادداشت دیده شد؛ تصویر یادداشت از `/api/notes/<id>/images/<id>` با هش برابر با فایل اصلی دریافت شد؛ بدون ورود `401`؛ `/api/docs` در Production `404`. صفحه بورد در مرورگر Chromium با تصویر نمایش داده شد.
- **Passphrase اشتباه:** رمزگشایی شکست خورد، اسکریپت متوقف شد و سرویس‌ها روشن ماندند.
- **نتیجه:** موفق.
