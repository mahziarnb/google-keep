# چک‌لیست انتشار MVP «برگ» (`v1.0.0-mvp`، P9-T04)

- **تاریخ:** 2026-12-11
- **نسخه:** `v1.0.0-mvp`، روی commit ادغام P9-T04 در `main`
- **مرجع:** SRS نسخه ۱.۲، `project-management/ROADMAP.md` (دروازه‌ها)، `PROJECT-CONTROL.md` §۴ (DoD فاز)

## ۱. دروازه‌های فاز

| دروازه | شرط (ROADMAP) | وضعیت | ثبت |
| --- | --- | --- | --- |
| G0 | اسکیل در `.claude/skills/` مخزن | عبور، 2026-12-08 | CHANGELOG |
| G1 | اجرای Prod روی localhost | عبور، 2026-12-09 | CHANGELOG |
| G2 | چک‌لیست بخش ۶ سند طراحی سبز | عبور، 2026-12-09 | CHANGELOG |
| G3 | UC-001 و UC-004 در مرورگر | عبور، 2026-12-09 | CHANGELOG |
| G4 | UC-002 در مرورگر | عبور، 2026-12-09 | CHANGELOG |
| G5 | UC-003 با دو مرورگر هم‌زمان | عبور، 2026-12-09 | تاریخچه P6-T01 در TASKS؛ در CHANGELOG جا مانده بود و در همین تسک ثبت شد |
| G6 | تبدیل و هشتگ UC-005 | عبور، 2026-12-10 | CHANGELOG |
| G7 | UC-005 و UC-006 کامل | عبور، 2026-12-10 | CHANGELOG |
| G8 | ماتریس ردیابی کامل و گزارش امنیت تأییدشده | عبور، 2026-12-10 | CHANGELOG |
| G9 | Restore آزمایشی و تأیید انتشار | **منتظر تأیید مالک محصول** | Restore آزمایشی: `docs/backup-restore.md` بخش ۶ |

## ۲. کیفیت و آزمون

- [x] همه تسک‌های P0 تا P9-T03 `APPROVED` یا `CANCELLED` هستند (P9-T04 همین تسک است).
- [x] CI روی `main` سبز (`.github/workflows/ci.yml`، ADR-010).
- [x] `scripts/check` سبز: ۶۵۶ تست بک‌اند روی PostgreSQL 16.16، ۳۸۴ تست فرانت‌اند، type check و build.
- [x] E2E (UC-001 تا UC-006، Responsive و دسترس‌پذیری) با نگهبان CSP: ۵۲ از ۵۲ روی Chromium، Firefox، WebKit و Edge، هم روی Stack پروداکشن و هم Development (`docs/production-test.md`).
- [x] ماتریس ردیابی: هر ۷۵ ردیف FR، NFR، BR و UC `پاس‌شده`؛ ردیف‌های ADR هم ثبت شده‌اند (`project-management/TRACEABILITY.md`).
- [x] بررسی امنیت: هیچ یافته باز با شدت بالا یا متوسط؛ F-03 در P9-T02 رفع شد؛ F-04 تا F-06 پذیرفته (`docs/security-review.md`).
- [x] آزمون Production روی کامپیوتر شخصی: چک‌لیست ۱۳ بندی پاس (`docs/production-test.md`).
- [x] Backup و Restore: سه Backup و دو Restore آزمایشی موفق (`docs/backup-restore.md`).
- [x] Runbook استقرار روی VPS (`docs/deploy-runbook.md`).
- [x] `.env` و رازها در مخزن نیستند؛ `.env.example` به‌روز است.

## ۳. ریسک‌های پذیرفته‌شده (`DECISIONS.md`)

R-01 (صفر شدن Rate Limit با Restart api)، R-02 (قطعی کوتاه در زمان Backup)، R-03 (بسته شدن ناگهانی تب)، R-04 (Mock OTP)، R-05 (افشای وجود حساب در ثبت‌نام)، و یافته‌های F-04 تا F-06.

## ۴. کارهای بعد از استقرار روی سرور

این‌ها به سرور واقعی نیاز دارند و مانع تگ نیستند؛ پس از اجرای `docs/deploy-runbook.md` انجام و در CHANGELOG ثبت می‌شوند:

- [ ] اجرای Runbook و آزمون دستی سریع روی دامنه (بخش ۸ Runbook).
- [ ] آزمون Safari روی iPhone یا Mac واقعی (D-09).
- [ ] گرفتن عکس با دوربین گوشی واقعی (A-37، FR-025).
- [ ] اولین بکاپ cron، اولین کپی بیرون از سرور و Restart سرور (بخش‌های ۹ و ۱۰ Runbook).
- [ ] اگر داده لپ‌تاپ منتقل شد: بررسی مالک فایل‌ها پس از Restore (`ls -ln /srv/barg/storage`).

## ۵. باز در اختیار مالک محصول

- [ ] D-10: Branch Protection روی `main` در تنظیمات GitHub (پیشنهاد: فعال، PR و CI الزامی).

## ۶. گام‌های انتشار

1. Merge این شاخه (P9-T04) در GitHub توسط مالک محصول.
2. CI سبز روی commit ادغام.
3. تأیید دروازه G9 توسط مالک محصول.
4. ساخت تگ `v1.0.0-mvp` روی همان commit (تصمیم A-50).
5. ثبت G9 و تگ در CHANGELOG در اولین شاخه بعدی.
