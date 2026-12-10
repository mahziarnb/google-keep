# گزارش آزمون Production روی کامپیوتر شخصی (P9-T02)

- **تاریخ:** 2026-12-10
- **کد:** `main` در `8fe529f` به‌اضافه تغییرات همین تسک
- **روش اجرا:** پروژه جدای `barg-prod` با `compose.yaml` و `compose.prod.yaml` و یک فایل env جدا (`APP_ENV=production`، `SITE_ADDRESS=localhost`، Secretها و رمزهای دیتابیس تصادفی ۳۲ بایتی، پوشه فایل جدا)، طبق `docs/dev-setup.md` بخش ۵. Stack Development در این مدت با `down` (بدون `-v`) خاموش بود و داده‌اش دست نخورد. در پایان `barg-prod` با `down -v` پاک شد.

## ۱. چک‌لیست

| # | بررسی | مرجع | نتیجه |
| --- | --- | --- | --- |
| 1 | `up -d --build --wait`: `db`، `api`، `worker` و `proxy` هر چهار `healthy` | ADR-008 | پاس |
| 2 | `migrate` یک‌بار اجرا شد و با کد ۰ خارج شد؛ سیاست Restart آن `no` | ADR-001 | پاس |
| 3 | `db`، `api`، `worker` و `proxy` با `restart: unless-stopped` | ADR-002 | پاس |
| 4 | Restart پس از خاموش شدن پروسه اصلی: `SIGTERM` به `api` و `worker`، `SIGTERM` به Caddy و خاموشی سریع PostgreSQL؛ هر کدام خودکار دوباره بالا آمد و `healthy` شد، و api پس از برگشت دیتابیس دوباره `200` داد | ADR-002، ADR-008 | پاس |
| 5 | محدودیت لاگ: درایور `json-file` با `max-size=10m` و `max-file=3` روی هر چهار سرویس | ADR-002 | پاس |
| 6 | فقط یک پروسه Uvicorn با `--workers 1` در کانتینر `api` | ADR-007 | پاس |
| 7 | `/api/docs`، `/api/redoc` و `/api/openapi.json` پاسخ `404` | ADR-002 | پاس |
| 8 | پورت دیتابیس روی میزبان باز نیست؛ فقط `proxy` پورت‌های 80 و 443 را دارد | ADR-002 | پاس |
| 9 | `http://localhost/` با `308` به HTTPS می‌رود | ADR-003 | پاس |
| 10 | هدرها: HSTS (`max-age=31536000`)، CSP پروداکشن بدون `unsafe-inline` و `unsafe-eval`، `X-Frame-Options: DENY`، `X-Content-Type-Options: nosniff`، `Referrer-Policy: same-origin`، بدون هدر `Server` | ADR-003 | پاس |
| 11 | `index.html` با `Cache-Control: no-cache`، فایل‌های `/assets/` با `max-age=31536000, immutable` | ADR-003 | پاس |
| 12 | فایل کاربر: یک تصویر آپلودشده با ورود از `/api/notes/<id>/images/<id>` برگشت (`200 image/png`)، بدون کوکی `401`؛ مسیر مستقیم کلید ذخیره (`/notes/...`، `/storage/notes/...`، `/app/storage/notes/...`) فقط `index.html` برمی‌گرداند، نه فایل | ADR-003، ADR-005 | پاس |
| 13 | E2E کامل (UC-001 تا UC-006، Responsive و دسترس‌پذیری) روی Chromium، Firefox (داخل Docker، A-46)، WebKit و Edge، با نگهبان CSP | F-03، NFR-008 | پاس پس از رفع A-49 |

## ۲. یافته F-03: CSP پروداکشن روی Build واقعی

برای این آزمون یک نگهبان به تست‌های E2E اضافه شد (`e2e/tests/fixtures.ts`): رویداد `securitypolicyviolation` در همه صفحه‌های هر تست گرفته می‌شود و هر نقض CSP تست را رد می‌کند. این رویداد در هر چهار موتور مرورگر یکسان است.

- **اجرای اول:** همه سناریوها از نظر کارکرد درست بودند، اما ۱۰ تست از ۱۳ در هر مرورگر به‌خاطر نقض CSP رد شد. همه ۷۲ مورد یکی بود: `script-src` جلوی یک `eval` را در صفحه بورد گرفته بود.
- **علت:** بسته `vuedraggable` نسخه 4.1.0 یک Bundle وبپک است که برای پیدا کردن شیء سراسری `new Function("return this")()` را اجرا می‌کند. CSP آن را می‌بندد و کد بعد از آن به `window` برمی‌گردد، پس چیزی خراب نمی‌شد، ولی هر بار بورد یک نقض CSP در Console ثبت می‌کرد. در Development هم همین بود.
- **رفع (A-49):** یک افزونه کوچک در `frontend/vite.config.ts` هنگام Build و هنگام آماده‌سازی وابستگی‌های سرور Development همین عبارت را با `globalThis` (همان شیء، بدون eval) جایگزین می‌کند. اگر نسخه تازه‌ای از کتابخانه این عبارت را نداشته باشد، Build با پیام روشن رد می‌شود. وابستگی تازه‌ای اضافه نشد و CSP سخت‌گیرانه ماند.
- **اجرای دوم پروداکشن:** ۱۳ از ۱۳ در هر چهار مرورگر (۵۲ تست) بدون هیچ نقض CSP پاس شد.
- **Development:** همه تست‌ها با همین نگهبان روی Stack Development هم اجرا شد (بخش ۳).

## ۳. اجرای E2E روی Development

پس از رفع، `scripts/e2e` روی Stack Development هم با نگهبان CSP اجرا شد: ۱۳ از ۱۳ در هر چهار مرورگر (۵۲ تست) بدون نقض CSP. پس رفع A-49 در سرور Development (آماده‌سازی وابستگی‌ها) هم کار می‌کند.

## ۴. اجرای دوباره

```
docker compose -f compose.yaml -f compose.dev.yaml down
docker compose -p barg-prod --env-file prod.env -f compose.yaml -f compose.prod.yaml up -d --build --wait
COMPOSE_PROJECT_NAME=barg-prod E2E_ENV_FILE=prod.env E2E_COMPOSE_FILES="compose.yaml compose.prod.yaml" scripts/e2e
docker compose -p barg-prod --env-file prod.env -f compose.yaml -f compose.prod.yaml down -v
docker compose -f compose.yaml -f compose.dev.yaml up -d
```

## ۵. آنچه این آزمون پوشش نمی‌دهد

- گواهی Let's Encrypt واقعی و دامنه: پس از استقرار روی سرور (P9-T03).
- آزمون روی iPhone واقعی (D-09) و دوربین گوشی (A-37): پس از استقرار روی سرور.
- Restart پس از راه‌اندازی دوباره خود سرور: روی VPS بررسی می‌شود (Runbook).
