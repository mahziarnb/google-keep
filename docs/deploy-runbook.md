# Runbook استقرار «برگ» روی VPS (P9-T03)

این راهنما قدم‌به‌قدم برگ را روی یک سرور لینوکس بالا می‌آورد (ADR-002 پیوست، ADR-009). فرض‌ها: سرور **Ubuntu 24.04 LTS** با دسترسی `root` از راه SSH، و یک دامنه یا زیردامنه (در مثال‌ها `notes.example.com`). همه دستورها روی سرور و با `root` اجرا می‌شوند، مگر جایی که نوشته شده «روی لپ‌تاپ».

> هر جا `notes.example.com` آمده، دامنه خودتان را بگذارید.

## ۰. پیش از شروع

- [ ] سرور با حداقل ۲ گیگابایت RAM و ۲۰ گیگابایت دیسک (پیشنهاد؛ Build فرانت‌اند و PostgreSQL با کمتر از این کند می‌شوند).
- [ ] دسترسی به پنل DNS دامنه.
- [ ] روی لپ‌تاپ: آخرین نسخه `main` و فایل Passphrase بکاپ (`docs/backup-restore.md` بخش ۱)، اگر داده لپ‌تاپ را منتقل می‌کنید.

## ۱. DNS

1. در پنل DNS یک رکورد **A** بسازید: نام `notes`، مقدار IP عمومی سرور. اگر سرور IPv6 دارد، رکورد **AAAA** هم بسازید؛ اگر ندارد، AAAA نسازید.
2. صبر کنید تا رکورد پخش شود. روی لپ‌تاپ در PowerShell:

```powershell
Resolve-DnsName notes.example.com
```

باید IP سرور را نشان دهد. تا وقتی نشان نمی‌دهد، به بخش ۶ نروید؛ Caddy بدون DNS درست گواهی نمی‌گیرد.

## ۲. به‌روزرسانی سرور و فایروال

```
apt update && apt upgrade -y
apt install -y git gnupg ufw
ufw allow 22/tcp
ufw allow 80/tcp
ufw allow 443/tcp
ufw enable
ufw status
```

فقط 22، 80 و 443 باز می‌مانند. دیتابیس در Production هیچ پورتی روی سرور ندارد (`compose.prod.yaml`)، پس از بیرون در دسترس نیست.

## ۳. نصب Docker

Docker Engine و افزونه Compose را طبق راهنمای رسمی نصب کنید: <https://docs.docker.com/engine/install/ubuntu/> (بخش «Install using the apt repository»: حذف بسته‌های قدیمی، افزودن مخزن Docker، سپس نصب `docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin`). بعد:

```
systemctl enable --now docker
docker run --rm hello-world
docker compose version
```

`enable` باعث می‌شود Docker بعد از Restart سرور خودش بالا بیاید؛ سرویس‌های برگ با `restart: unless-stopped` پشت سرش بالا می‌آیند.

## ۴. گرفتن کد

```
git clone https://github.com/mahziarnb/google-keep.git /opt/barg
cd /opt/barg
git log --oneline -1
```

اگر مخزن خصوصی است، یک **Deploy key** فقط‌خواندنی بسازید (`ssh-keygen -t ed25519 -f /root/.ssh/barg_deploy`، کلید عمومی را در GitHub › Settings › Deploy keys مخزن بگذارید) و با `git clone git@github.com:mahziarnb/google-keep.git /opt/barg` بگیرید. توکن شخصی GitHub روی سرور نگذارید.

## ۵. پوشه‌ها و فایل `.env` تولید

```
install -d -m 750 /srv/barg
install -d -o 10001 -g 10001 -m 750 /srv/barg/storage
install -d -m 700 /srv/barg/backups
```

`10001` کاربر برنامه داخل ایمیج است (`backend/Dockerfile`)؛ api و worker باید بتوانند در پوشه فایل‌ها بنویسند. دیتابیس در Volume `barg_db_data` روی دیسک سرور می‌ماند.

```
cp .env.example .env
chmod 600 .env
```

`.env` را با `nano .env` باز کنید و این مقدارها را بگذارید (بقیه را دست نزنید):

| متغیر | مقدار |
| --- | --- |
| `APP_ENV` | `production` |
| `SITE_ADDRESS` | `notes.example.com` |
| `APP_ORIGIN` | `https://notes.example.com` |
| `POSTGRES_PASSWORD`، `APP_DB_PASSWORD` | هر کدام یک مقدار تصادفی تازه |
| `SERVER_JWT_SECRET`، `SERVER_RESET_SECRET`، `SERVER_RATELIMIT_SECRET` | هر کدام یک مقدار تصادفی تازه |
| `STORAGE_HOST_PATH` | `/srv/barg/storage` |
| `BACKUP_DIR` | `/srv/barg/backups` |
| `BACKUP_PASSPHRASE_FILE` | `/root/barg-backup.pass` |

مقدار تصادفی: هر بار `openssl rand -hex 32` را اجرا و خروجی را کپی کنید. Secretها نباید با لپ‌تاپ یکی باشند؛ با Secret کوتاه یا پیش‌فرض، api بالا نمی‌آید. `APP_DB_USER` همان `noteapp` بماند (Restore به آن نیاز دارد). `DB_HOST_PORT` در Production استفاده نمی‌شود.

فایل Passphrase بکاپ:

- **اگر داده لپ‌تاپ را منتقل می‌کنید:** همان Passphrase لپ‌تاپ را در `/root/barg-backup.pass` بگذارید، وگرنه بسته لپ‌تاپ باز نمی‌شود.
- **اگر از صفر شروع می‌کنید:** `openssl rand -base64 32 > /root/barg-backup.pass`.

```
chmod 600 /root/barg-backup.pass
```

یک نسخه از این Passphrase را جای امنی بیرون از سرور (مثلاً مدیر رمز عبور) نگه دارید. بدون آن هیچ بکاپی باز نمی‌شود.

## ۶. اولین اجرا

```
cd /opt/barg
docker compose -f compose.yaml -f compose.prod.yaml up -d --build --wait
docker compose -f compose.yaml -f compose.prod.yaml ps
```

هر چهار سرویس `db`، `api`، `worker` و `proxy` باید `healthy` باشند و `migrate` با `Exited (0)` تمام شده باشد. اگر `--wait` خطا داد: `docker compose -f compose.yaml -f compose.prod.yaml logs --tail=50 api proxy`.

Caddy در اولین درخواست گواهی Let's Encrypt می‌گیرد. بررسی:

```
curl -sI https://notes.example.com/ | head -1
curl -s https://notes.example.com/api/health
curl -s -o /dev/null -w "%{http_code}\n" https://notes.example.com/api/docs
```

انتظار: `HTTP/2 200`، پاسخ سلامت با کد ۲۰۰، و `404` برای `/api/docs`.

## ۷. انتقال داده لپ‌تاپ (اختیاری)

اگر از صفر شروع می‌کنید، به بخش ۸ بروید.

1. **روی لپ‌تاپ** در Git Bash، از Stack Development یک بکاپ بگیرید (`docs/backup-restore.md`):

```
COMPOSE_FILES="compose.yaml compose.dev.yaml" BACKUP_PASSPHRASE_FILE=/c/path/to/barg-backup.pass scripts/backup.sh
```

2. **روی لپ‌تاپ** در PowerShell بسته را به سرور بفرستید:

```powershell
scp .\backups\barg-<زمان>.tar.gpg root@notes.example.com:/srv/barg/backups/
```

3. روی سرور:

```
cd /opt/barg
scripts/restore.sh /srv/barg/backups/barg-<زمان>.tar.gpg
```

نام پروژه (`barg`) را که پرسید تایپ کنید. اسکریپت مالک فایل‌ها را به کاربر برنامه (`10001`) برمی‌گرداند؛ بررسی: `ls -ln /srv/barg/storage` باید `10001 10001` نشان دهد.

> **حساب نمونه (P8-T05):** اگر داده Development را منتقل کردید، کاربر نمونه با رمز شناخته‌شده `demoPass2026` هم منتقل شده است (A-47). بعد از ورود با آن حساب، از صفحه پروفایل رمزش را عوض کنید یا با آن کار نکنید.

## ۸. آزمون دستی سریع

در مرورگر `https://notes.example.com`:

- [ ] قفل HTTPS بدون هشدار
- [ ] ثبت‌نام با یک شماره تازه (کد Mock: `123456`)
- [ ] ورود و خروج
- [ ] ساخت یک یادداشت متنی و یک چک‌لیست
- [ ] آپلود یک تصویر و دیدن آن روی کارت
- [ ] اگر داده منتقل شد: یادداشت‌ها و تصاویر قدیمی دیده می‌شوند

همین‌جا آزمون‌های بعد از استقرار را هم انجام دهید: یک‌بار با iPhone یا Mac واقعی در Safari (D-09) و یک‌بار گرفتن عکس با دوربین گوشی از دکمه تصویر (A-37).

## ۹. بکاپ روزانه و نسخه بیرون از سرور

یک بکاپ دستی بگیرید تا مطمئن شوید کار می‌کند:

```
cd /opt/barg && scripts/backup.sh
ls -l /srv/barg/backups
```

زمان‌بندی روزانه با cron (ساعت سرور معمولاً UTC است؛ `00:30` UTC یعنی حدود ۴ صبح به وقت تهران):

```
crontab -e
```

این خط را اضافه کنید:

```
30 0 * * * cd /opt/barg && scripts/backup.sh >> /var/log/barg-backup.log 2>&1
```

فردا بررسی کنید: `tail -5 /var/log/barg-backup.log` باید با `backup OK` تمام شود. در زمان بکاپ برنامه چند ثانیه پیام «در حال به‌روزرسانی» نشان می‌دهد (R-02).

**نسخه بیرون از سرور (ADR-009):** هر هفته **روی لپ‌تاپ** در PowerShell بسته‌ها را بکشید:

```powershell
scp root@notes.example.com:/srv/barg/backups/*.tar.gpg D:\barg-backups\
```

(پوشه مقصد را خودتان انتخاب کنید و نسخه‌های قدیمی آن را گاهی پاک کنید.) بسته‌ها رمزشده‌اند، پس کپی روی دیسک یا فضای ابری شخصی امن است.

**Restore آزمایشی ماهانه:** یکی از بسته‌های کپی‌شده روی لپ‌تاپ را طبق `docs/backup-restore.md` بخش ۵ روی یک Stack جدا Restore کنید و ورود، یادداشت‌ها و تصاویر را ببینید.

## ۱۰. آزمون Restart سرور

```
reboot
```

پس از برگشتن SSH:

```
cd /opt/barg && docker compose -f compose.yaml -f compose.prod.yaml ps
```

همه سرویس‌ها باید دوباره `healthy` باشند و سایت باز شود.

## ۱۱. به‌روزرسانی به نسخه تازه

```
cd /opt/barg
scripts/backup.sh
git pull
docker compose -f compose.yaml -f compose.prod.yaml up -d --build --wait
docker compose -f compose.yaml -f compose.prod.yaml ps
```

`migrate` خودش اجرا می‌شود (ADR-001). اگر نسخه تازه مشکل داشت: `git checkout <commit قبلی>`، همان `up -d --build --wait`، و در صورت نیاز Restore آخرین بکاپ.

## ۱۲. دستورهای روزمره

| کار | دستور (در `/opt/barg`) |
| --- | --- |
| وضعیت | `docker compose -f compose.yaml -f compose.prod.yaml ps` |
| لاگ api | `docker compose -f compose.yaml -f compose.prod.yaml logs --tail=100 api` |
| Restart api (صفر شدن شمارنده‌های Rate Limit، R-01) | `docker compose -f compose.yaml -f compose.prod.yaml restart api` |
| خاموش کردن بدون پاک شدن داده | `docker compose -f compose.yaml -f compose.prod.yaml down` |

**هرگز** `down -v` را روی سرور اجرا نکنید؛ دیتابیس را پاک می‌کند.
