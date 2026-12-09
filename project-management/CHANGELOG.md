# CHANGELOG — تاریخچه تغییرات

> قالب: هر ورودی تاریخ، نوع (`Added`، `Changed`، `Fixed`، `Removed`، `Decision`، `Gate`) و توضیح دارد. عبور از دروازه‌های فاز هم اینجا ثبت می‌شود.

## [Unreleased]

### Added
- 2026-12-08 — پیش‌نویس سیستم کنترل پروژه در `project-management/`: ROADMAP، TASKS، TRACEABILITY، PROJECT-CONTROL، DECISIONS و CHANGELOG (P0-T01، منتظر بازبینی).
- 2026-12-08 — پیش‌نویس اسکیل `keep-project-workflow` و پیشنهاد خط الزامی ابتدای `CLAUDE.md` (P0-T01، منتظر بازبینی).
- 2026-12-08 — فایل `.gitattributes` برای یکسان‌سازی پایان خط با LF (P0-T02).
- 2026-12-08 — نسخه Markdown فقط‌خواندنی SRS در `docs/srs/` (P0-T03، تصمیم A-20).
- 2026-12-08 — قانون خلاصه چک‌لیستی پیش از هر فاز در `PROJECT-CONTROL.md` و اسکیل (A-21).
- 2026-12-08 — اسکلت بک‌اند FastAPI در `backend/`: پروژه `uv`، App Factory، تنظیمات از Environment Variables با Fail-fast در Production، `GET /api/health`، مستندات API فقط در Development و Dockerfile چندمرحله‌ای (P1-T01).
- 2026-12-08 — اسکلت فرانت‌اند در `frontend/`: Vue 3، Vite، TypeScript، Pinia، Vue Router و Tailwind CSS 4؛ صفحه خالی RTL، فونت Vazirmatn به‌صورت Self-host و توکن‌های رنگ و پالت ۱۲ رنگ یادداشت (P1-T02).
- 2026-12-08 — Docker Compose پایه و Development: `compose.yaml`، `compose.dev.yaml`، `.env.example`، نقش دیتابیس بدون Superuser، Caddyfile حداقلی Development و Healthcheckها؛ migrate و worker جایگزین موقت تا P2-T01 و P1-T09 (P1-T03).
- 2026-12-08 — Caddy در Development: هدرهای امنیتی، CSP، پاسخ ۵۰۳ نگهداری، IP واقعی کاربر با `--proxy-headers` و آدرس ثابت proxy، و راهنمای `docs/dev-setup.md` با روش Trust کردن گواهی محلی (P1-T04).
- 2026-12-08 — هسته مشترک بک‌اند: قالب یکسان خطای `{code, detail}`، بررسی `Origin` (`403 ORIGIN_MISMATCH`) و `Content-Type` (`415`) برای درخواست‌های تغییردهنده، تبدیل ارقام فارسی و عربی و Session دیتابیس Async؛ `APP_ORIGIN` اجباری شد (P1-T05).
- 2026-12-08 — زیرساخت تست: `scripts/check` (ruff، mypy، pytest روی PostgreSQL 16.16 موقت، vue-tsc و build فرانت‌اند)، Fixture تراکنش برگشت‌پذیر برای هر تست، و محافظ نام دیتابیس تست (`_test`) (P1-T06).
- 2026-12-08 — Rate Limiter درون‌حافظه‌ای در `backend/app/core/ratelimit.py`: Bucketهای IP، IP+شناسه و شناسه، HMAC شناسه، پاسخ `429 RATE_LIMITED` با `Retry-After`، مقادیر `RATE_LIMIT_*` در `.env.example` و `compose.yaml`؛ هنوز به Endpointی وصل نیست (P1-T07).
- 2026-12-08 — StorageService در `backend/app/storage/`: ذخیره فایل روی Volume مشترک با کلید نسبی UUID، نوشتن اتمی، خواندن جریانی، حذف Idempotent، فهرست فایل‌های قدیمی برای جاروی یتیم‌ها و رد کلیدهای خارج از ریشه (P1-T08).
- 2026-12-08 — اسکلت Worker در `backend/app/worker/`: حلقه asyncio با بازه `WORKER_INTERVAL_SECONDS`، قفل `pg_try_advisory_lock` روی Connection اختصاصی، توقف مرتب با SIGTERM، فایل Heartbeat و Healthcheck در Compose؛ هنوز بدون Job واقعی (P1-T09).
- 2026-12-08 — کامپوننت‌های مشترک فرانت‌اند (دکمه، فیلد، دکمه آیکنی، Empty، بنر خطا، خطای فیلد، Toast، Spinner، اسکلت کارت)، پیام‌های خطای فارسی بر اساس `code`، کلاینت API با تمدید Single-flight، تاریخ شمسی و ارقام، و صفحه نمونه `/_dev/components` فقط در Development (P1-T10).
- 2026-12-08 — پوسته برنامه: نوار بالا، منوی کناری، نوار آیکنی تبلت و منوی کشویی موبایل، مسیرهای خالی صفحات و اسکلت محافظ مسیر (P1-T11). رفع اشکال Development: سرویس‌های web و api در Compose Development تغییر فایل‌ها را با Polling می‌بینند (`CHOKIDAR_USEPOLLING`، `WATCHFILES_FORCE_POLLING`)، چون Docker Desktop روی ویندوز رویداد تغییر فایل را به کانتینر نمی‌رساند و Vite فایل‌های قدیمی را نشان می‌داد.
- 2026-12-08 — تصمیم A-26: افزودن `vitest`، `@vue/test-utils` و `happy-dom` فقط برای توسعه؛ تست‌های واحد فرانت‌اند در `scripts/check` اجرا می‌شوند.
- 2026-12-08 — تصمیم A-25: از فاز P2 تسک‌های کوچک و مرتبط یک فاز می‌توانند در یک شاخه `batch/...` و یک PR جمع شوند؛ `PROJECT-CONTROL.md` بخش ۷ و اسکیل `keep-project-workflow` به‌روز شدند.
- 2026-12-08 — تصمیم‌های A-23 و A-24: افزودن `ruff` و `mypy` فقط به‌عنوان ابزار توسعه.
- 2026-12-08 — ADR-014 و تصمیم A-22: پورت قابل تنظیم دیتابیس روی میزبان در Development (`DB_HOST_PORT`).
- 2026-12-09 — CI در GitHub Actions (`.github/workflows/ci.yml`): روی هر PR و Push به `main`، lint، Type check و تست بک‌اند روی PostgreSQL `16.16`، تست‌های واحد، Type check و build فرانت‌اند، و ساخت ایمیج بک‌اند (P1-T13).
- 2026-12-09 — Compose Production (`compose.prod.yaml`) و ایمیج proxy که فرانت‌اند را build و با Caddy سرو می‌کند (`docker/caddy/Dockerfile`، `Caddyfile.prod`)؛ بدون سرویس `web`، با `restart: unless-stopped` و محدودیت حجم لاگ؛ راهنمای اجرای محلی Production و Job ساخت ایمیج proxy در CI (P1-T12).
- 2026-12-09 — Migrationها و مدل داده (batch `batch/P2-schema`): Alembic Async و Migration اولیه که DDL مرجع را بدون تغییر اجرا می‌کند (P2-T01)، تست خودکار انطباق اسکیما با چک‌لیست بخش ۶ سند طراحی (P2-T02)، و مدل‌های SQLAlchemy منطبق با اسکیما (P2-T03). سرویس `migrate` حالا `alembic upgrade head` را اجرا می‌کند؛ CI و `scripts/check` پیش از تست‌ها Migration را روی دیتابیس خالی اجرا می‌کنند (P2-T01 تا P2-T03).
- 2026-12-09 — پایه احراز هویت (batch `batch/P3-foundation`): قوانین نام، رمز عبور، ایمیل و موبایل در بک‌اند و فرانت‌اند (P3-T01)، و هش رمز Argon2id، Access Token با JWT و کوکی‌های `HttpOnly; Secure; SameSite=Strict` (P3-T02).
- 2026-12-09 — شروع و ویرایش ثبت‌نام موقت: `POST /api/auth/register` و `PATCH /api/auth/register/{registration_id}` با مهلت ثابت ۲۴ ساعته، یکتایی شناسه در برابر حساب‌ها و ثبت‌نام‌های منقضی‌نشده، و ادامه ثبت‌نام موجود (P3-T03).
- 2026-12-09 — تأیید Mock OTP و تعیین رمز: `POST /api/auth/register/{registration_id}/otp`، `GET /api/auth/register/current` و `POST /api/auth/register/password`؛ کوکی ادامه ثبت‌نام تا پایان مهلت ۲۴ ساعته، ساخت حساب ACTIVE و حذف رکورد موقت در یک تراکنش (P3-T04).
- 2026-12-09 — ورود: `POST /api/auth/login` با ایمیل یا موبایل و رمز؛ نشست مستقل با سقف مطلق ۳۰ روز، Refresh Token هفت‌روزه و Access Token پانزده‌دقیقه‌ای در کوکی‌ها؛ پاسخ یکسان `INVALID_CREDENTIALS` برای شناسه ناموجود و رمز اشتباه (P3-T05).
- 2026-12-09 — نشست‌ها (batch `batch/P3-sessions`): بررسی نشست از دیتابیس در هر درخواست محافظت‌شده و `GET /api/auth/me` (P3-T06)؛ `POST /api/auth/refresh` با چرخش اتمیک Refresh Token، انقضای متحرک تا سقف ۳۰ روز و ابطال کل نشست در استفاده مجدد (P3-T07).
- 2026-12-09 — امنیت حساب (batch `batch/P3-account-security`): خروج فقط از نشست جاری و تغییر رمز با ابطال سایر نشست‌ها (P3-T08)؛ بازیابی رمز با Mock OTP، کوکی Reset ده‌دقیقه‌ای یک‌بارمصرف، پاسخ یکسان برای شناسه موجود و ناموجود (A-27) و ابطال همه نشست‌ها (P3-T09)؛ Rate Limit روی ثبت‌نام، ورود، OTP و بازیابی رمز (P3-T10)؛ منتظر بازبینی.
- 2026-12-09 — نشست، ورود و خروج در فرانت‌اند (P3-T12): وضعیت ورود از `GET /api/auth/me`، محافظ مسیر واقعی با بازگشت امن به مسیر قبلی، صفحه ورود مطابق ماکاپ Auth و MLogin، خروج از صفحه موقت پروفایل، و هدایت به ورود وقتی تمدید نشست شکست می‌خورد. P3-T11 با تأیید مالک محصول به P3-T12 و P3-T13 تقسیم شد.
- 2026-12-09 — ثبت‌نام و بازیابی رمز در فرانت‌اند (P3-T13): ثبت‌نام سه‌مرحله‌ای با کد شش‌خانه‌ای، ویرایش پیش از تأیید، تعیین رمز با چک‌لیست زنده و بازگشت مستقیم با کوکی ادامه (UC-001)؛ بازیابی رمز سه‌مرحله‌ای بدون افشای وجود حساب؛ سناریوی دستی UC-001.
- 2026-12-09 — پروفایل: نام و شناسه‌های تماس (batch `batch/P4-profile-contacts`: P4-T01، P4-T02، P4-T03): `GET` و `PATCH /api/profile`، درخواست ۲۴ ساعته افزودن یا تغییر ایمیل و موبایل با رمز فعلی و بدون رزرو، تأیید با Mock OTP و جایگزینی اتمیک زیر قفل `users`، لغو درخواست، و حذف شناسه با حفظ دست‌کم یکی. کدهای خطای جدید: `CONTACT_REQUEST_NOT_FOUND`، `CONTACT_NOT_SET`، `LAST_CONTACT`.
- 2026-12-09 — تصویر پروفایل (P4-T04): `POST`، `GET` و `DELETE /api/profile/avatar`. فقط JPEG و PNG مربع تا ۵ مگابایت و ۴۰۹۶×۴۰۹۶ (نوع از Magic Bytes)، کوچک‌سازی به ۵۱۲×۵۱۲ و حذف EXIF، سرو فقط برای خود کاربر. سقف حجم بدنه هنگام دریافت (`BodyLimitMiddleware`). وابستگی جدید `python-multipart` (A-30). کدهای خطای جدید: `IMAGE_DIMENSIONS_TOO_LARGE`، `AVATAR_NOT_FOUND`.
- 2026-12-09 — صفحه پروفایل (P4-T06): صفحه مستقل `/profile` با ویرایش نام، دیالوگ‌های تغییر یا افزودن ایمیل و موبایل، وارد کردن کد، لغو درخواست در انتظار، حذف شناسه با پیام «حداقل یک شناسه»، و خروج. کامپوننت مشترک `BaseDialog`. P4-T05 با تأیید مالک محصول به P4-T06 و P4-T07 تقسیم شد.
- 2026-12-09 — تصویر پروفایل و تغییر رمز (P4-T07): انتخاب و برش ۱:۱ با `vue-advanced-cropper`، بررسی نوع، حجم و ابعاد پیش از آپلود، حذف تصویر، و تغییر رمز (کارت دسکتاپ و دیالوگ موبایل).
- 2026-12-09 — عبور از دروازه G4 با تأیید مالک محصول: UC-002 روی Development نمایش داده شد و ظاهر صفحه پروفایل تأیید شد. تصمیم A-31 (D-03، گزینه الف).
- 2026-12-09 — ساخت، خواندن و فهرست یادداشت‌ها (P5-T01) و پاک‌سازی Rich Text با `nh3` (P5-T03): `POST`، `GET /api/notes` و `GET /api/notes/{id}` با `ETag`، تشخیص یادداشت خالی، سقف‌های BR-012 و BR-017، Mutex بورد و ایزوله‌سازی. وابستگی `nh3` (ADR-011) اضافه شد.
- 2026-12-09 — ویرایش یادداشت با Optimistic Locking (P5-T02): `PATCH /api/notes/{id}` با `If-Match` و ۴۰۹، ماتریس ۴.۶ برای عنوان، متن و قالب‌بندی، Snapshot هنگام ذخیره (BR-016) و انتقال یادداشت خالی‌شده به سطل زباله هنگام خروج.
- 2026-12-09 — تاریخچه نسخه‌ها (P5-T04: Snapshot خروج، فهرست و دانلود `.txt`) و پین، Unpin و ترتیب دستی کارت‌ها (P5-T05).
- 2026-12-09 — تقسیم P5-T06 به P5-T09 و P5-T10، و P5-T07 به P5-T11 و P5-T12 با تأیید مالک محصول.
- 2026-12-09 — بورد یادداشت‌ها (P5-T09): بخش‌های پین‌شده و سایر، Grid و List با ذخیره در localStorage، کارت‌ها، پین و Unpin (دسکتاپ و منوی ⋮ موبایل)، Skeleton، Empty و Error.
- 2026-12-09 — جابه‌جایی کارت‌ها (P5-T10): Drag & Drop داخل هر بخش با `vuedraggable`، لمس طولانی در موبایل، برگشت کارت هنگام خطا؛ افزونه جای‌گذاری مستقل از جهت برای Grid راست‌به‌چپ.
- 2026-12-09 — ویرایشگر متنی و ذخیره خودکار (P5-T11): TipTap با تگ‌ها و کلیدهای A-31، دیالوگ دسکتاپ و تمام‌صفحه موبایل، ذخیره خودکار ۱ و ۵ ثانیه با وضعیت سه‌حالته، ساخت یادداشت جدید، `flush` و انتقال یادداشت خالی‌شده به سطل زباله هنگام خروج، کادر «یادداشت بنویسید…» و دکمه + موبایل. وابستگی‌های `@tiptap/*` (ADR-011).
- 2026-12-09 — پیش‌نویس آفلاین و تعارض (P5-T12): نگه‌داری تغییرات ذخیره‌نشده در IndexedDB با `idb-keyval` (کلید `user_id`) و ارسال دوباره پس از اتصال، دیالوگ تعارض ۴۰۹ و تشخیص تعارض کاذب، رفتار یادداشت حذف‌شده یا در سطل زباله، پاک شدن پیش‌نویس‌ها هنگام Logout. فیلد `id` در پاسخ ورود و `/api/auth/me`.
- 2026-12-09 — دیالوگ تاریخچه نسخه‌ها (P5-T08): منوی ⋮ در ویرایشگر، فهرست نسخه فعلی و حداکثر ۳۰ نسخه قبلی با دانلود `.txt`، حالت‌های بارگذاری، خالی و خطا، بدون Restore.
- 2026-12-09 — API آیتم‌های چک‌لیست (P6-T01، A-33): فیلد `items` در `PATCH /api/notes/{id}` برای افزودن، ویرایش، تیک، جابه‌جایی و حذف آیتم‌ها، «برداشتن تیک همه» و «حذف تیک‌خورده‌ها»؛ سقف‌های BR-017؛ فیلد `sort_order` در آیتم‌های پاسخ.

### Changed
- 2026-12-09 — تصمیم A-27 (پاسخ یکسان در بازیابی رمز)، تصمیم A-28 (D-11 گزینه الف: پیام `ACCOUNT_EXISTS` در ثبت‌نام طبق FR-001 می‌ماند) و ریسک‌های R-04 (محدودیت Mock OTP) و R-05 (افشای وجود حساب در ثبت‌نام) در `DECISIONS.md` ثبت شدند.
- 2026-12-08 — اعمال بازبینی مالک محصول بر P0-T01: وضعیت `CANCELLED` (A-18)، DoD ویژه P0 (A-19)، تکمیل ماتریس ردیابی برای UC-001، UC-004، UC-006، BR-013، BR-023 و NFR-007، جدول ماتریس ۴.۶ با تسک و تست هر ردیف، و معیارهای پذیرش صریح `version`، `updated_at` و Snapshot در P5-T02، P5-T05، P6-T01 تا P6-T04، P6-T06، P7-T02 و P7-T03.

### Gate
- 2026-12-08 — P0-T01 با PR شماره ۱ Merge و `APPROVED` شد.
- 2026-12-08 — P0-T02 با PR شماره ۲ Merge و `APPROVED` شد.
- 2026-12-08 — عبور از دروازه G0 با تأیید مالک محصول؛ P0-T03 با PR شماره ۳ Merge و APPROVED شد.
- 2026-12-08 — P1-T01 با PR شماره ۴ Merge و `APPROVED` شد.
- 2026-12-08 — P1-T02 با PR شماره ۵ Merge و `APPROVED` شد.
- 2026-12-08 — P1-T03 با PR شماره ۶ Merge و `APPROVED` شد.
- 2026-12-08 — P1-T04 با PR شماره ۷ Merge و `APPROVED` شد.
- 2026-12-08 — P1-T05 با PR شماره ۸ Merge و `APPROVED` شد.
- 2026-12-08 — P1-T06 با PR شماره ۹ Merge و `APPROVED` شد.
- 2026-12-08 — P1-T07 با PR شماره ۱۰ Merge و `APPROVED` شد.
- 2026-12-08 — P1-T08 با PR شماره ۱۱ Merge و `APPROVED` شد.
- 2026-12-08 — P1-T09 با PR شماره ۱۲ Merge و `APPROVED` شد.
- 2026-12-08 — P1-T10 با PR شماره ۱۳ Merge و `APPROVED` شد.
- 2026-12-09 — P1-T11 با PR شماره ۱۴ Merge و `APPROVED` شد.
- 2026-12-09 — P1-T13 با PR شماره ۱۵ Merge و `APPROVED` شد.
- 2026-12-09 — P1-T12 با PR شماره ۱۶ Merge و `APPROVED` شد.
- 2026-12-09 — عبور از دروازه G1 با تأیید مالک محصول: همه تسک‌های P1 `APPROVED`، CI سبز، Stack کامل Healthy و اجرای Production روی localhost نشان داده شد.
- 2026-12-09 — P2-T01، P2-T02 و P2-T03 با PR شماره ۱۷ (batch `batch/P2-schema`) Merge و `APPROVED` شدند.
- 2026-12-09 — عبور از دروازه G2 با تأیید مالک محصول: همه تسک‌های P2 `APPROVED`، CI سبز، بند ۱ و ۲ چک‌لیست بخش ۶ سند طراحی به‌صورت خودکار سبز.
- 2026-12-09 — عبور از دروازه G3 با تأیید مالک محصول: UC-001 و UC-004 روی Development نمایش داده شدند، ظاهر صفحات احراز هویت تأیید شد و P3-T11 (تقسیم‌شده) `CANCELLED` شد. تصمیم A-29: P4 و P5 ترتیبی.
- 2026-12-09 — P3-T01 و P3-T02 با PR شماره ۱۸ (batch `batch/P3-foundation`) Merge و `APPROVED` شدند.
- 2026-12-09 — P3-T03 با PR شماره ۱۹ Merge و `APPROVED` شد (کامیت Merge `908b3ff`).
- 2026-12-09 — P3-T04 با PR شماره ۲۰ Merge و `APPROVED` شد (کامیت Merge `813d1fb`).
- 2026-12-09 — P3-T05 با PR شماره ۲۱ Merge و `APPROVED` شد (کامیت Merge `bad82f1`).
- 2026-12-09 — P3-T06 و P3-T07 با PR شماره ۲۲ (batch `batch/P3-sessions`) Merge و `APPROVED` شدند (کامیت Merge `05fe491`).

## 2026-12-08 — مستندات معماری و طراحی

### Added
- کامیت `bcfbcfc`: `CLAUDE.md`، ADR-001 تا ADR-013 در `docs/adr/`، ماکاپ‌ها، تصاویر و گزارش بازبینی طراحی در `docs/design/`.

## 2026-12-08 — ساختار اولیه

### Added
- کامیت `a9f63f2`: ساختار پوشه‌ها، `.gitignore`، SRS نسخه ۱.۲، DDL، ERD و سند طراحی دیتابیس و هم‌زمانی.
