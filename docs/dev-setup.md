# راهنمای اجرای برگ در Development

این راهنما کل برنامه (دیتابیس، بک‌اند، فرانت‌اند و Caddy) را روی کامپیوتر شخصی با Docker بالا می‌آورد. دستورها از ریشه مخزن اجرا می‌شوند.

## پیش‌نیازها

- Docker Desktop (یا Docker Engine با Compose v2)، روشن.
- پورت‌های 80 و 443 کامپیوتر آزاد باشند (Caddy از آن‌ها استفاده می‌کند).
- برای اجرای تست‌ها بیرون از Docker: `uv` و Python 3.12 (بک‌اند)، Node 22 (فرانت‌اند). برای فقط اجرای برنامه لازم نیستند.

## ۱. ساخت فایل `.env`

فایل نمونه را کپی کنید و مقدارها را پر کنید:

```
cp .env.example .env
```

- رمزها (`POSTGRES_PASSWORD`، `APP_DB_PASSWORD` و سه `SERVER_*_SECRET`) را با مقدار تصادفی پر کنید:

  ```
  python -c "import secrets; print(secrets.token_hex(32))"
  ```

- **`DB_HOST_PORT`:** دیتابیس Docker فقط روی `127.0.0.1` همین کامپیوتر و روی این پورت باز می‌شود. اگر PostgreSQL دیگری روی کامپیوتر روی 5432 اجرا می‌شود (مثلاً PostgreSQL نصب‌شده روی ویندوز)، مقدار را `5433` بگذارید (ADR-014).
- فایل `.env` هرگز commit نمی‌شود.

## ۲. بالا آوردن و خاموش کردن

```
docker compose -f compose.yaml -f compose.dev.yaml up -d --build
docker compose -f compose.yaml -f compose.dev.yaml ps
```

بعد از چند ثانیه همه سرویس‌ها باید `healthy` یا `running` باشند و `migrate` با کد ۰ تمام شده باشد. برنامه در `https://localhost` است.

```
docker compose -f compose.yaml -f compose.dev.yaml down      # داده‌ها می‌مانند
docker compose -f compose.yaml -f compose.dev.yaml down -v   # داده‌ها و گواهی‌ها هم پاک می‌شوند
```

## ۳. اعتماد به گواهی محلی Caddy

Caddy برای `localhost` گواهی HTTPS را با یک CA محلی خودش می‌سازد. تا وقتی مرورگر به این CA اعتماد نکند، هشدار امنیتی نشان می‌دهد. این کار یک بار لازم است، مگر اینکه Volume `caddy_data` پاک شود (با `down -v`)؛ آن وقت CA عوض می‌شود و باید دوباره انجام شود.

### گرفتن فایل گواهی ریشه

وقتی سرویس‌ها بالا هستند:

```
mkdir -p data
docker compose -f compose.yaml -f compose.dev.yaml cp proxy:/data/caddy/pki/authorities/local/root.crt data/caddy-root.crt
```

پوشه `data/` در `.gitignore` است.

### ویندوز (Chrome و Edge)

راه ساده با دوبار کلیک:

1. در File Explorer روی `data\caddy-root.crt` دوبار کلیک کنید و **Install Certificate** را بزنید.
2. **Current User** را انتخاب کنید و Next.
3. **Place all certificates in the following store** را انتخاب کنید، **Browse** و سپس **Trusted Root Certification Authorities**، و Next و Finish.
4. در پنجره هشدار امنیتی ویندوز **Yes** را بزنید.
5. مرورگر را کامل ببندید و دوباره باز کنید.

یا با PowerShell (برای کاربر فعلی، بدون نیاز به Administrator):

```powershell
certutil -user -addstore Root data\caddy-root.crt
```

### macOS (Safari و Chrome)

```
sudo security add-trusted-cert -d -r trustRoot -k /Library/Keychains/System.keychain data/caddy-root.crt
```

### Firefox

Firefox مخزن گواهی خودش را دارد:

1. Settings ← Privacy & Security ← Certificates ← **View Certificates**.
2. زبانه **Authorities** ← **Import** و انتخاب `caddy-root.crt`.
3. تیک **Trust this CA to identify websites** و OK.

(راه دیگر: در `about:config` مقدار `security.enterprise_roots.enabled` را `true` کنید تا Firefox از گواهی‌های ویندوز یا macOS استفاده کند.)

### بررسی

`https://localhost` باید بدون هشدار باز شود. `curl` ویندوز وضعیت ابطال گواهی محلی را نمی‌تواند بررسی کند، پس با آن `--ssl-no-revoke` بزنید:

```
curl --ssl-no-revoke https://localhost/api/health
```

پاسخ درست: `{"status":"ok"}`.

### حذف اعتماد (در صورت نیاز)

ویندوز: `certmgr.msc` ← Trusted Root Certification Authorities ← Certificates ← گواهی **Caddy Local Authority** را حذف کنید.

## ۴. نکته‌ها

- هر درخواست `/api/...` بدون تغییر مسیر به بک‌اند می‌رسد؛ بقیه مسیرها به سرور Vite.
- اگر بک‌اند یا Vite در حال Restart باشد، Caddy پاسخ ۵۰۳ می‌دهد (برای `/api` با قالب `{"code": "SERVICE_UNAVAILABLE", "detail": null}`).
- فایل‌های کاربران در `STORAGE_HOST_PATH` (پیش‌فرض `./data/storage`) ذخیره می‌شوند و Caddy هیچ مسیری برای سرو مستقیم آن‌ها ندارد.
- مستندات API در Development: `https://localhost/api/docs`.

## ۵. اجرای Production روی همین کامپیوتر (اختیاری)

برای دیدن نسخه Production پیش از انتقال به سرور (P1-T12):

- در Production سرویس `web` وجود ندارد. فرانت‌اند در ایمیج `proxy` build می‌شود و Caddy خودش آن را سرو می‌کند (`docker/caddy/Dockerfile`).
- کد Mount نمی‌شود و پورت دیتابیس باز نیست. همه سرویس‌ها به‌جز `migrate` سیاست `restart: unless-stopped` و محدودیت حجم لاگ دارند.
- یک فایل env جدا با `APP_ENV=production`، `SITE_ADDRESS=localhost`، `APP_ORIGIN=https://localhost` و Secretهای تصادفی ۳۲ بایتی بسازید. Secret ضعیف یا پیش‌فرض باعث می‌شود api بالا نیاید.
- Development و Production از یک شبکه و پورت‌های 80 و 443 استفاده می‌کنند، پس همزمان بالا نمی‌آیند. اول Development را با `down` (بدون `-v`) خاموش کنید.

```
docker compose -f compose.yaml -f compose.dev.yaml down
docker compose -p barg-prod --env-file prod.env -f compose.yaml -f compose.prod.yaml up -d --build --wait
docker compose -p barg-prod --env-file prod.env -f compose.yaml -f compose.prod.yaml down -v
docker compose -f compose.yaml -f compose.dev.yaml up -d
```

- نام پروژه `barg-prod` Volumeهای این اجرا را از داده‌های Development جدا نگه می‌دارد. با `down -v` فقط Volumeهای همین اجرا پاک می‌شوند.
- Caddy برای `localhost` گواهی را از یک CA محلی تازه می‌گیرد، چون Volume `caddy_data` این پروژه جداست. مرورگر به این گواهی اعتماد ندارد مگر آن را هم مثل بخش ۳ Trust کنید. برای یک بررسی سریع، `curl -k https://localhost/api/health` کافی است.
- روی سرور واقعی، `SITE_ADDRESS` و `APP_ORIGIN` دامنه سرور هستند و گواهی Let's Encrypt خودکار گرفته می‌شود (پیوست ADR-002).

## ۶. آزمون با گوشی واقعی در شبکه محلی (اختیاری)

برای آزمون‌هایی که فقط روی گوشی واقعی انجام می‌شوند، مثل باز شدن دوربین هنگام افزودن تصویر (تصمیم D-08، P6-T09). حالت موبایل مرورگر دسکتاپ دوربین را باز نمی‌کند.

1. گوشی و کامپیوتر باید به یک Wi-Fi وصل باشند. نشانی IP کامپیوتر را با `ipconfig` پیدا کنید (خط `IPv4 Address` زیر کارت Wi-Fi، مثلاً `192.168.1.10`). در ادامه به‌جای `<IP>` همین نشانی را بگذارید.
2. در `.env` این دو مقدار را موقتاً عوض کنید و سرویس‌ها را دوباره بالا بیاورید (api، proxy و web با مقدار تازه ساخته می‌شوند):

   ```
   SITE_ADDRESS=<IP>
   APP_ORIGIN=https://<IP>
   ```

   ```
   docker compose -f compose.yaml -f compose.dev.yaml up -d
   ```

   هر دو باید همان IP باشند: بک‌اند درخواستی را که `Origin` آن با `APP_ORIGIN` یکی نباشد رد می‌کند (`403 ORIGIN_MISMATCH`). در این مدت `https://localhost` روی خود کامپیوتر کار نمی‌کند؛ از `https://<IP>` استفاده کنید.
3. اگر گوشی صفحه را باز نکرد، پورت 443 را در فایروال ویندوز برای شبکه Private باز کنید (PowerShell با دسترسی Administrator):

   ```
   New-NetFirewallRule -DisplayName "Barg dev 443" -Direction Inbound -Protocol TCP -LocalPort 443 -Action Allow -Profile Private
   ```

4. گواهی ریشه Caddy را مثل بخش ۳ در `data/caddy-root.crt` بگیرید و به گوشی بفرستید (مثلاً با کابل یا پیام‌رسان به خودتان)، بعد نصب کنید:
   - **اندروید:** Settings ← Security ← Encryption & credentials ← Install a certificate ← CA certificate، و فایل را انتخاب کنید. نام منوها در گوشی‌های مختلف کمی فرق دارد.
   - **آیفون:** فایل را باز کنید تا Profile دانلود شود؛ Settings ← Profile Downloaded ← Install. بعد Settings ← General ← About ← Certificate Trust Settings و اعتماد کامل به این گواهی را روشن کنید.
5. در مرورگر گوشی `https://<IP>` را باز کنید و وارد شوید.
6. پس از آزمون، `.env` را به `localhost` برگردانید و دوباره `up -d` بزنید. در صورت تمایل گواهی را از گوشی و قانون فایروال را حذف کنید (`Remove-NetFirewallRule -DisplayName "Barg dev 443"`).

## ۷. تست‌های End-to-End (P8-T01)

سناریوهای UC-001 تا UC-006 با Playwright روی Stack کامل Development اجرا می‌شوند (پوشه `e2e/`، تصمیم A-44). پیش‌نیاز: Stack بالا باشد (بخش ۲) و Node 22 یا جدیدتر نصب باشد.

```
scripts/e2e
```

این دستور را در Git Bash از ریشه مخزن بزنید. کارهایی که انجام می‌دهد:

1. کانتینر api را Restart می‌کند تا شمارنده‌های Rate Limit صفر شوند (یک اجرا چند بار ثبت‌نام و ورود دارد).
2. وابستگی‌های `e2e/` و مرورگرهای Chromium و WebKit مخصوص Playwright را نصب می‌کند (فقط بار اول دانلود می‌شود). Edge همان Edge نصب‌شده روی ویندوز است. Firefox داخل ایمیج رسمی Playwright در Docker اجرا می‌شود (تصمیم A-46، حدود ۲ گیگابایت در بار اول)، چون Firefox مخصوص Playwright روی بعضی ویندوزها باز نمی‌شود.
3. برای هر مرورگر (Chromium، Firefox، WebKit به‌جای Safari، و Edge؛ NFR-008) جدا api را Restart می‌کند و همه تست‌ها را یکی‌یکی اجرا می‌کند؛ نتیجه هر کدام با `ok` یا `x` نمایش داده می‌شود. تست‌ها سناریوهای UC-001 تا UC-006 و بررسی Responsive، هدف لمسی، متن ترکیبی و دسترس‌پذیری (`tests/layout.spec.ts`) هستند.

برای اجرای فقط چند مرورگر: `E2E_BROWSERS="chromium webkit" scripts/e2e`.

هر اجرا چند حساب و یادداشت تازه با شماره و ایمیل یکتا (دامنه `example.com`) در دیتابیس Development می‌سازد و چیزی پاک نمی‌کند. برای اجرای فقط یک سناریو نام فایلش را بدهید، مثلاً `scripts/e2e tests/uc003.spec.ts`. اگر سناریویی رد شد، گزارش و Trace آن در `e2e/test-results/` است و با `npx playwright show-trace <مسیر trace.zip>` (از داخل `e2e/`) باز می‌شود.

## ۸. داده نمونه برای دمو (P8-T05)

برای دیدن برنامه با چند یادداشت آماده، یک کاربر نمونه با یادداشت متنی، چک‌لیست، برچسب، رنگ، پین و یک یادداشت آرشیوشده بسازید. از پوشه `backend/` (به `uv` نیاز دارد) و با پورت دیتابیس Development (`DB_HOST_PORT`، تصمیم ADR-014):

```
APP_ENV=development DATABASE_URL=postgresql+asyncpg://USER:PASS@127.0.0.1:5433/DB uv run python -m scripts.seed
```

ورود با موبایل `09120000000` و رمز `demoPass2026` است. اسکریپت از همان سرویس‌های API استفاده می‌کند، پس همه قانون‌ها (BR-012، BR-017، BR-019) رعایت می‌شوند. اجرای دوباره چیزی نمی‌سازد و فقط پیام «وجود دارد» می‌دهد. چون رمز این حساب در کد نوشته شده، اسکریپت اگر `APP_ENV` برابر `development` نباشد اجرا نمی‌شود (A-47).
