# گزارش بررسی امنیت MVP برگ (P8-T02)

- **تاریخ:** 2026-12-10
- **نسخه بررسی‌شده:** شاخه `task/P8-T02-security-review` بر پایه `main` در `106f49e`
- **بررسی‌کننده:** Claude؛ **تأیید:** مالک محصول (2026-12-10)
- **دامنه:** NFR-001 تا NFR-006، NFR-010 و NFR-011 از SRS؛ بخش‌های ۳ و ۴ سند طراحی؛ ADR-002، ADR-003، ADR-005، ADR-006 و ADR-007

## ۱. خلاصه

هیچ یافته باز با شدت بالا یا متوسط باقی نمانده است. دو یافته با شدت متوسط پیدا و در همین تسک رفع شد (F-01 و F-02). یک مورد کم‌شدت به آزمون Production در P9-T02 سپرده شد (F-03) و سه مورد کم‌شدت یا اطلاعاتی به‌عنوان ریسک پذیرفته ثبت شد.

| شناسه | شدت | عنوان | وضعیت |
| --- | --- | --- | --- |
| F-01 | متوسط | ویرایشگر TipTap تگ `<style>` می‌ساخت که CSP پروداکشن آن را مسدود می‌کند | رفع شد |
| F-02 | متوسط | حدس زدن رمز فعلی با یک نشست دزدیده‌شده محدودیت نداشت | رفع شد (A-45) |
| F-03 | کم | Build پروداکشن با CSP واقعی هنوز End-to-End آزموده نشده است | رفع شد در P9-T02 (A-49) |
| F-04 | کم | آسیب‌پذیری متوسط در وابستگی‌های فقط-توسعه فرانت‌اند | پذیرفته |
| F-05 | اطلاعاتی | هدر `Permissions-Policy` نیست و هدر `Via: 1.1 Caddy` فرستاده می‌شود | پذیرفته |
| F-06 | اطلاعاتی | ویرایش و OTP ثبت‌نام موقت فقط با شناسه ثبت‌نام انجام می‌شود | پذیرفته |

## ۲. روش

1. فهرست همه ۵۵ عملیات روی ۴۴ مسیر از OpenAPI خود برنامه درآمد و هر کدام با نیازمندی‌ها و سند طراحی مقایسه شد.
2. برای ادعاهای اصلی تست خودکار نوشته شد (بخش ۴)؛ تست‌ها روی PostgreSQL 16.16 واقعی اجرا می‌شوند و دو تست نگهبان، Endpoint تازه‌ای را که در ماتریس نباشد رد می‌کنند.
3. هدرهای Caddy روی `https://localhost` با `curl -I` و در `docker/caddy/` بررسی شد.
4. وابستگی‌ها: پایتون (۴۳ بسته قفل‌شده در `uv.lock`) از پایگاه OSV، و npm با `npm audit` برای `frontend/` و `e2e/`.
5. کد امنیتی موجود (هش رمز، توکن‌ها، کوکی‌ها، نشست، آپلود، پاک‌سازی Rich Text، جست‌وجو) خوانده شد و تست‌های موجود آن‌ها فهرست شد.

## ۳. یافته‌ها

### F-01: تگ style ویرایشگر زیر CSP پروداکشن (متوسط، رفع شد)

- **شرح:** TipTap به‌طور پیش‌فرض قواعد پایه ویرایشگر (`white-space: pre-wrap` و مانند آن) را با یک تگ `<style>` به صفحه اضافه می‌کند. CSP پروداکشن (`style-src 'self'` بدون `'unsafe-inline'`) این تگ را مسدود می‌کند. در Development دیده نمی‌شد چون CSP آن `'unsafe-inline'` دارد (برای Vite).
- **اثر:** در پروداکشن خطای CSP در Console و نبودن قواعد پایه، مثلاً جمع شدن فاصله‌های پشت سر هم در متن یادداشت. خطر امنیتی مستقیم نداشت، ولی راه ساده «رفع» آن (افزودن `'unsafe-inline'` به CSP) دفاع در برابر XSS را ضعیف می‌کرد.
- **رفع:** `injectCSS: false` در `NoteEditor.vue` و انتقال همان قواعد به `frontend/src/styles/main.css`. CSP تغییری نکرد.
- **تست:** `test_nfr006_editor_adds_no_style_tag_for_strict_csp` (Vitest).

### F-02: حدس رمز فعلی با نشست دزدیده‌شده (متوسط، رفع شد، تصمیم A-45)

- **شرح:** سه Endpoint رمز فعلی کاربر واردشده را بررسی می‌کنند: تغییر رمز (`POST /api/auth/password`)، افزودن یا تغییر شناسه (`POST /api/profile/contacts/{kind}`) و حذف شناسه (`POST /api/profile/contacts/{kind}/remove`). اولی و سومی هیچ Rate Limitی نداشتند و دومی فقط بر اساس شناسه جدید محدود بود که با عوض کردن آن دور زده می‌شد.
- **اثر:** کسی که به یک نشست باز دسترسی پیدا کند (مثلاً دستگاه بازمانده) می‌توانست بی‌محدودیت رمز را حدس بزند و بعد با تغییر رمز همه نشست‌های صاحب حساب را ببندد. حمله به نشست معتبر نیاز دارد، پس شدت متوسط است.
- **رفع:** هر سه Endpoint حالا در دامنه `login` با کلید همان کاربر شمرده می‌شوند (`user_password_key` در `app/core/ratelimit.py`)، یعنی همان سقف صفحه ورود: ۵ بار در ۱۵ دقیقه از یک IP و ۲۰ بار در ۱۵ دقیقه در کل. پیام فارسی `RATE_LIMITED` از قبل در `errors.fa.ts` بود.
- **تست:** `test_nfr011_current_password_checks_are_limited`.

### F-03: CSP پروداکشن روی Build واقعی (کم، سپرده به P9-T02)

- **نتیجه P9-T02 (2026-12-10):** E2E روی Stack پروداکشن با نگهبان CSP یک نقض پیدا کرد: `eval` داخل `vuedraggable` در صفحه بورد. با A-49 رفع شد و همه ۵۲ تست در چهار مرورگر بدون نقض پاس شد. جزئیات در `docs/production-test.md`.

- **شرح:** صفحات فازهای P3 تا P7 فقط در Development (CSP آزادتر) دیده شده‌اند. F-01 نشان داد چنین تفاوتی ممکن است. جست‌وجوی کد مورد دیگری پیدا نکرد (`v-html` فقط با `safeNoteHtml`، بدون `<style>` یا `innerHTML` دیگر).
- **پیشنهاد:** در P9-T02 (آزمون Production روی کامپیوتر شخصی) تست‌های E2E روی Stack پروداکشن اجرا شوند (از داخل `e2e/` با `npx playwright test` و `E2E_BASE_URL`؛ `scripts/e2e` فقط برای Development است) و Console از نظر خطای CSP بررسی شود.

### F-04: وابستگی‌های فقط-توسعه (کم، پذیرفته)

- `npm audit` در `frontend/`: صفر آسیب‌پذیری برای وابستگی‌های اجرایی (`--omit=dev`). پنج مورد متوسط فقط در زنجیره `@vue/test-utils` ← `js-beautify` ← `glob` و `minimatch` است (DoS با الگوهای glob). این بسته‌ها فقط در اجرای تست‌ها استفاده می‌شوند و در Build نیستند؛ رفع آن نسخه قدیمی‌تر `@vue/test-utils` را لازم دارد.
- `npm audit` در `e2e/`: صفر. پایتون: هیچ‌کدام از ۴۳ بسته قفل‌شده در OSV آسیب‌پذیری ثبت‌شده ندارد.

### F-05: هدرهای تکمیلی (اطلاعاتی، پذیرفته)

- `Permissions-Policy` تنظیم نشده است. برنامه از هیچ API حساس مرورگر استفاده نمی‌کند (دوربین موبایل با `<input type="file" capture>` باز می‌شود که به این هدر وابسته نیست)، پس اثری ندارد.
- `Via: 1.1 Caddy` نام Proxy را نشان می‌دهد؛ اطلاعات حساسی نیست (`Server` حذف شده است).

### F-06: شناسه ثبت‌نام موقت (اطلاعاتی، پذیرفته)

- `PATCH /api/auth/register/{registration_id}` و `POST .../otp` فقط با شناسه ثبت‌نام کار می‌کنند. شناسه UUID تصادفی (۱۲۲ بیت) است و فقط به شروع‌کننده برگردانده می‌شود؛ بعد از OTP ادامه فقط با کوکی HttpOnly ممکن است (BR-005) و هر دو Endpoint Rate Limit دارند. با Mock بودن OTP (R-04: بدون داده واقعی کاربر) خطر عملی ندارد؛ با OTP واقعی هم حدس کد ۶ رقمی با سقف ۵ بار در ۱۵ دقیقه محدود است.

## ۴. چک‌لیست بر اساس نیازمندی

| نیازمندی | نتیجه | شواهد (تست‌ها) |
| --- | --- | --- |
| NFR-001 هش رمز | Argon2id با Salt یکتا؛ رمز در لاگ یا پاسخ نمی‌آید | `test_nfr001_argon2id`، `test_nfr001_broken_hash_is_a_failed_check`، `test_nfr001_hashing_runs_in_a_thread` |
| NFR-002 کوکی و توکن | همه توکن‌ها فقط در کوکی HttpOnly، Secure و SameSite=Strict با مسیر محدود؛ چیزی در localStorage نیست | `test_nfr002_cookie_flags`، `test_nfr002_clear_auth_cookies_keeps_flags_and_paths`، `test_jwt_expires_after_15_minutes`، `test_fr005_absolute_30d`؛ E2E: `uc001` (کوکی ماندگار HttpOnly و Secure) |
| NFR-003 ابطال فوری نشست | نشست در هر درخواست از دیتابیس بررسی می‌شود | `test_nfr003_expired_session_401`، `test_fr005_revoked_session_401`، `test_fr005_only_the_revoked_device_is_logged_out`، `test_fr006_logout_revokes_current_session` |
| NFR-004 چرخش توکن | اتمیک، امن در درخواست هم‌زمان، Reuse کل نشست را باطل می‌کند | `test_nfr004_concurrent_refresh`، `test_nfr004_sequential_refreshes_keep_one_active_token`، `test_uc004_reuse_detection`؛ E2E: `uc004` |
| NFR-005 آپلود | نوع از Magic Bytes، EXIF آواتار حذف، سقف حجم پیش از خواندن بدنه | `test_nfr005_magic_bytes`، `test_nfr005_type_from_content_not_name`، `test_nfr005_sniff_signatures`، `test_nfr005_exif_removed`، `test_br010_large_body_refused_before_parsing` |
| NFR-006 XSS | پاک‌سازی در سرور (شش تگ مجاز) و دوباره در فرانت‌اند پیش از `v-html`؛ CSP سخت در پروداکشن | `test_nfr006_xss_removed`، `test_nfr006_stored_html_is_sanitized`، `test_fr018_pasted_html_keeps_only_allowed_tags`، `test_nfr006_editor_adds_no_style_tag_for_strict_csp` |
| NFR-010 ایزوله‌سازی داده | ۳۰ درخواست روی همه Endpointهای دارای شناسه با شناسه‌های کاربر دیگر: همه `404 *_NOT_FOUND`، همان پاسخ شناسه ناموجود، و داده صاحب بدون تغییر | `test_nfr010_idor_matrix`، `test_nfr010_idor_answer_equals_unknown_id`، `test_nfr010_idor_ids_in_bodies_and_queries`، `test_nfr010_idor_matrix_covers_every_id_route`؛ به‌علاوه تست‌های `test_nfr010_*` هر فاز |
| NFR-011 Rate Limit | ثبت‌نام، ورود، OTP (ثبت‌نام، بازیابی و پروفایل) و بازیابی محدودند و مقادیر از Environment می‌آیند؛ بررسی رمز فعلی هم (F-02) | `test_nfr011_login_limits`، `test_nfr011_login_ip_limit`، `test_nfr011_register_limits`، `test_nfr011_registration_otp_limits`، `test_nfr011_recovery_limits`، `test_nfr011_limits_are_configurable`، `test_nfr011_profile_contact_otp_limits`، `test_nfr011_profile_contact_verify_limits`، `test_nfr011_current_password_checks_are_limited` |
| CSRF (سند طراحی ۳.۲) | همه POST، PUT، PATCH و DELETE بدون Origin یا با Origin بیگانه، حتی با کوکی نشست معتبر، `403 ORIGIN_MISMATCH` می‌گیرند | `test_csrf_every_state_changing_route_refuses_foreign_origin`، `test_origin_*` در `test_core.py` |
| فایل‌ها (ADR-003، ADR-005) | Caddy مسیری به Volume فایل‌ها ندارد؛ تصویر فقط با نشست و مالکیت؛ دیتابیس فقط کلید نسبی | `test_nfr010_image_idor`، `test_nfr010_avatar_idor`، تست‌های `tests/test_storage.py` |
| خطاها و مستندات API | خطای ۵۰۰ جزئیات داخلی را نشان نمی‌دهد؛ `/api/docs` فقط در Development | `test_error_format_500_hides_internals`، `test_docs_only_in_development` |
| جست‌وجو | `%`، `_` و `\` در LIKE به‌صورت حرف عادی؛ طول عبارت حداکثر ۲۰۰ | تست‌های `tests/test_search.py` |

## ۵. هدرهای امنیتی (Caddy)

| هدر | Development | Production |
| --- | --- | --- |
| `Content-Security-Policy` | دارد؛ با `'unsafe-inline'` برای style و `wss://localhost` برای HMR | `default-src 'self'`، بدون `'unsafe-inline'`، `frame-ancestors 'none'`، `object-src 'none'` |
| `Strict-Transport-Security` | ندارد (ADR-003) | `max-age=31536000` |
| `X-Content-Type-Options` | `nosniff` | `nosniff` |
| `X-Frame-Options` | `DENY` | `DENY` |
| `Referrer-Policy` | `same-origin` | `same-origin` |
| `Server` | حذف‌شده | حذف‌شده |

## ۶. کارهای بعدی

- P9-T02: اجرای تست‌های E2E روی Stack پروداکشن محلی و بررسی Console برای خطای CSP (F-03).
- با فعال شدن OTP واقعی (بیرون از MVP): بازبینی F-06 و سقف‌های OTP.
