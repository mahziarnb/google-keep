# مستند طراحی دیتابیس، امنیت، هم‌زمانی و تراکنش‌ها — NoteApp MVP

* **نسخه سند:** بازنگری ۴ (پس از ممیزی ۷ دسامبر ۲۰۲۶ و دو بازبینی خارجی)
* **انطباق:** `SRS v1.2` (۱۱ موجودیت؛ بدون جدول یا ستون خارج از SRS)
* **پشته فنی:** `FastAPI` + `SQLAlchemy 2 (AsyncSession)` + `Alembic` + `PostgreSQL 14+ (UUID)` + `Vue.js`
* **مرجعیت:** `SRS v1.2` مرجع ثابت نیازمندی‌هاست و تغییر نمی‌کند. فایل `noteapp_mvp_postgresql14_ddl.sql` مرجع قطعی ساختار فیزیکی، قیدهای `CHECK`، ایندکس‌های جزئی و قید `DEFERRABLE` است. فایل `noteapp_mvp_erd.drawio` و نمودار Mermaid این سند نمایش ساختاری همان DDL هستند.
* **اصل طراحی:** طراحی MVP ساده و قابل‌توسعه است؛ هر سازوکاری که SRS نخواسته و برای جلوگیری از باگ واقعی لازم نیست، حذف شده است.

### خلاصه تغییرات بازنگری ۲ تا ۴

| مورد | تغییر |
|---|---|
| هم‌ترازی با SRS بخش ۷ | حذف ستون `note_labels.user_id` و FKهای مرکب، حذف `uq_notes_id_user` و `uq_labels_id_user`، حذف ستون `note_versions.editor_session_id`، حذف جدول `pending_file_deletions`. |
| قیدهای جدید | `name/title/text = btrim(...)`، `chk_notes_content_pair`، حذف `DEFAULT 0` از `notes.sort_order`. |
| جست‌وجو | `normalize_persian_search` مستقل از Locale (`COLLATE "C"`)؛ `id` به‌عنوان tie-breaker در ایندکس‌های جست‌وجو و تصاویر. |
| نشست (بازنگری ۳) | Reuse Detection سخت‌گیرانه و بدون استثنا مطابق `FR-005` و `UC-004`؛ تمدید هم‌زمان با Single-flight در کلاینت (بخش ۳.۱). پنجره ارفاقی بازنگری ۲ حذف شد. |
| یادداشت خالی‌شده | محتوا پاک نمی‌شود و Snapshot اضافه ساخته نمی‌شود (بخش ۴.۵). |
| CSRF | جایگزینی معماری توکن CSRF با `SameSite=Strict` و بررسی `Origin` (بخش ۳.۲). |
| فایل‌ها | حذف Outbox؛ پاک‌سازی سطل زباله «اول فایل، بعد ردیف» (بخش ۵). |
| Refresh Token (بازنگری ۴) | خواندن مجدد توکن پس از قفل نشست و بررسی `expires_at` توکن (بخش ۳.۱). |
| اعتبارسنجی فایل (بازنگری ۴) | بررسی امضای واقعی فایل (Magic Bytes)، سقف حجم و فرمت‌های مجاز پروفایل و یادداشت، بررسی نسبت ۱:۱ پروفایل (بخش ۴.۱۰). |
| مهلت ۲۴ ساعته (بازنگری ۴) | `expires_at = created_at + 24h` با پیش‌فرض و قید DDL؛ حذف/فیلتر رکورد منقضی هنگام استعلام (بخش ۳.۴). |

---

## ۱. نمای کلی معماری داده و نمودار ERD (Mermaid)

ساختار زیر با `noteapp_mvp_postgresql14_ddl.sql` و `noteapp_mvp_erd.drawio` یکسان است. تمام کلیدهای خارجی `ON DELETE CASCADE` دارند. همه ستون‌ها `NOT NULL` هستند مگر آنکه `NULL` نوشته شده باشد.

```mermaid
erDiagram
    users ||--o{ contact_change_requests : "1 : 0..2 (CASCADE)"
    users ||--o{ user_sessions : "1 : 0..N (CASCADE)"
    user_sessions ||--o{ session_refresh_tokens : "1 : 0..N (CASCADE)"
    users ||--o{ notes : "1 : 0..N (CASCADE)"
    users ||--o{ labels : "1 : 0..50 (CASCADE)"
    notes ||--o{ note_checklist_items : "1 : 0..200 (CASCADE)"
    notes ||--o{ note_images : "1 : 0..5 (CASCADE)"
    notes ||--o{ note_versions : "1 : 0..30 (CASCADE)"
    notes ||--o{ note_labels : "1 : 0..N (CASCADE)"
    labels ||--o{ note_labels : "1 : 0..N (CASCADE)"

    users {
        UUID id PK
        VARCHAR_50 name "NOT NULL"
        VARCHAR_255 email UK "NULL"
        VARCHAR_16 phone_e164 UK "NULL"
        TEXT password_hash "NOT NULL"
        TEXT avatar_url "NULL (storage key)"
        VARCHAR_20 status "NOT NULL DEFAULT ACTIVE"
        TIMESTAMPTZ created_at "NOT NULL"
        TIMESTAMPTZ updated_at "NOT NULL"
    }

    pending_registrations {
        UUID id PK
        VARCHAR_50 name "NOT NULL"
        VARCHAR_10 contact_type UK "NOT NULL, UQ1"
        VARCHAR_255 contact_value UK "NOT NULL, UQ1"
        VARCHAR_20 status "NOT NULL DEFAULT PENDING_OTP"
        CHAR_64 continuation_token_hash UK "NULL"
        TIMESTAMPTZ otp_verified_at "NULL"
        TIMESTAMPTZ expires_at "NOT NULL"
        TIMESTAMPTZ created_at "NOT NULL"
    }

    contact_change_requests {
        UUID id PK
        UUID user_id FK "NOT NULL, UQ1"
        VARCHAR_10 contact_type "NOT NULL, UQ1"
        VARCHAR_255 new_contact_value "NOT NULL"
        TIMESTAMPTZ expires_at "NOT NULL"
        TIMESTAMPTZ created_at "NOT NULL"
    }

    user_sessions {
        UUID session_id PK
        UUID user_id FK "NOT NULL"
        TEXT user_agent "NULL"
        TIMESTAMPTZ created_at "NOT NULL"
        TIMESTAMPTZ last_used_at "NOT NULL"
        TIMESTAMPTZ absolute_expires_at "NOT NULL"
        TIMESTAMPTZ revoked_at "NULL"
    }

    session_refresh_tokens {
        UUID id PK
        UUID session_id FK "NOT NULL"
        CHAR_64 token_hash UK "NOT NULL"
        TIMESTAMPTZ expires_at "NOT NULL"
        TIMESTAMPTZ rotated_at "NULL"
        TIMESTAMPTZ revoked_at "NULL"
        TIMESTAMPTZ created_at "NOT NULL"
    }

    notes {
        UUID id PK
        UUID user_id FK "NOT NULL"
        VARCHAR_16 note_type "NOT NULL DEFAULT TEXT"
        VARCHAR_200 title "NOT NULL DEFAULT ''"
        TEXT content_html "NULL"
        TEXT content_plain_text "NULL"
        VARCHAR_16 color_code "NOT NULL DEFAULT DEFAULT"
        BOOLEAN is_pinned "NOT NULL DEFAULT FALSE"
        VARCHAR_16 status "NOT NULL DEFAULT ACTIVE"
        VARCHAR_16 previous_status "NULL"
        BIGINT sort_order "NOT NULL (no default)"
        INTEGER version "NOT NULL DEFAULT 1"
        TIMESTAMPTZ trashed_at "NULL"
        TIMESTAMPTZ created_at "NOT NULL"
        TIMESTAMPTZ updated_at "NOT NULL"
    }

    note_checklist_items {
        UUID id PK
        UUID note_id FK "NOT NULL, UQ1"
        VARCHAR_500 text "NOT NULL"
        BOOLEAN is_checked "NOT NULL DEFAULT FALSE"
        INTEGER sort_order "NOT NULL, UQ1 DEFERRABLE"
        TIMESTAMPTZ created_at "NOT NULL"
        TIMESTAMPTZ updated_at "NOT NULL"
    }

    note_images {
        UUID id PK
        UUID note_id FK "NOT NULL"
        TEXT file_url UK "NOT NULL (storage key)"
        VARCHAR_32 mime_type "NOT NULL"
        INTEGER file_size_bytes "NOT NULL"
        TIMESTAMPTZ created_at "NOT NULL"
    }

    note_versions {
        UUID id PK
        UUID note_id FK "NOT NULL"
        VARCHAR_16 note_type_snapshot "NOT NULL"
        VARCHAR_200 title_snapshot "NOT NULL DEFAULT ''"
        JSONB content_plain_snapshot "NOT NULL"
        TIMESTAMPTZ created_at "NOT NULL"
    }

    labels {
        UUID id PK
        UUID user_id FK "NOT NULL, UQ1"
        VARCHAR_50 name "NOT NULL"
        VARCHAR_50 normalized_name "NOT NULL, UQ1"
        TIMESTAMPTZ created_at "NOT NULL"
        TIMESTAMPTZ updated_at "NOT NULL"
    }

    note_labels {
        UUID note_id PK,FK
        UUID label_id PK,FK
    }
```

---

## ۲. قراردادهای داده، نرمال‌سازی و اعتبارسنجی

### ۲.۱ مالکیت و کلید فایل‌ها
* ایزوله‌سازی داده (`NFR-010`) در لایه Service انجام می‌شود: هر کوئری روی یادداشت، چک‌لیست، تصویر، برچسب و تاریخچه با شرط `user_id = :current_user` (مستقیم یا از طریق `notes.user_id`) اجرا می‌شود.
* اتصال برچسب به یادداشت (`note_labels`) فقط وقتی مجاز است که `notes.user_id` و `labels.user_id` هر دو برابر کاربر جاری باشند؛ Service این را پیش از `INSERT` بررسی می‌کند و در غیر این صورت `404` برمی‌گرداند.
* `users.avatar_url` و `note_images.file_url` (نام‌ها مطابق SRS) کلید ذخیره‌سازی خصوصی هستند، نه URL عمومی. دسترسی به فایل فقط از Endpoint احراز هویت‌شده با کنترل مالکیت است. کلیدها در بک‌اند با UUID ساخته می‌شوند.
* `note_images.file_url` قید `UNIQUE` دارد تا هیچ دو ردیفی به یک فایل اشاره نکنند؛ در غیر این صورت حذف یک تصویر فایلِ یادداشت دیگری را هم پاک می‌کرد. این با «کپی مستقل» تصاویر در `FR-020` سازگار است.

### ۲.۲ Trim و ذخیره رشته‌ها
لایه Service همه رشته‌ها را پیش از اعتبارسنجی طول `strip()` می‌کند. دیتابیس نیز با قید `x = btrim(x)` ذخیره مقدار Trim‌نشده را رد می‌کند:
* `users.name` و `pending_registrations.name`: طول ۲ تا ۵۰ پس از Trim.
* `notes.title`: پس از Trim؛ نبود عنوان = رشته خالی `''` (هرگز `NULL`).
* `note_checklist_items.text`: طول ۱ تا ۵۰۰ پس از Trim.
* `labels.name`: طول ۱ تا ۵۰ پس از Trim.

### ۲.۳ کاراکترهای مجاز نام کاربر (`BR-001`)
1. نرمال‌سازی فنی `unicodedata.normalize("NFC", value)` پیش از بررسی (نه `NFKC`/`NFKD`). این مرحله معنای قاعده را تغییر نمی‌دهد.
2. **مجموعه مجاز:** حروف الفبای فارسی (شامل `آ`، `ئ`، `ؤ`، `ء`، `ۀ` و نیز `ي`/`ك`)، حروف `A-Za-z`، فاصله، نیم‌فاصله (`U+200C`)، خط تیره (`-`) و آپاستروف (`'`).
3. نام همان‌طور که کاربر وارد کرده (پس از Trim) ذخیره می‌شود؛ تبدیلی روی حروف انجام نمی‌شود.
4. اعداد (دسته‌های یونیکد `Nd`، `Nl`، `No`) و سایر نمادها با `422` رد می‌شوند.

### ۲.۴ نرمال‌سازی نام برچسب (`BR-021`)
`labels.normalized_name` فقط در بک‌اند با `normalize_label_name(name)` محاسبه می‌شود:
1. `unicodedata.normalize("NFC", value)` و `strip()`
2. تبدیل `ي` ← `ی` و `ك` ← `ک`
3. تبدیل حروف انگلیسی به کوچک
هیچ تبدیل دیگری (از جمله ادغام فاصله‌ها) انجام نمی‌شود.

### ۲.۵ نرمال‌سازی جست‌وجو و فیلتر لینک (`BR-022`)
* تابع `IMMUTABLE` دیتابیسی `normalize_persian_search(text)` فقط `ي/ك` ← `ی/ک` و حروف کوچک انگلیسی را اعمال می‌کند و روی `notes.title`، `notes.content_plain_text` و `note_checklist_items.text` ایندکس `GIN pg_trgm` دارد. `lower()` با `COLLATE "C"` اجرا می‌شود تا نتیجه به Locale دیتابیس وابسته نباشد.
* همین تابع روی عبارت جست‌وجو هم اجرا می‌شود: `normalize_persian_search(col) LIKE '%' || normalize_persian_search(:q) || '%'` (کاراکترهای `%` و `_` در `:q` Escape می‌شوند).
* ترتیب نتایج: `updated_at DESC, id DESC` (ایندکس `idx_notes_user_status_updated`).
* **فیلتر لینک:** روی عنوان، متن ساده و آیتم‌های چک‌لیست با Regex زیر (مرز کلمه `\m` تا `www.` وسط کلمه لینک حساب نشود):
  ```sql
  col ~* '(\mhttps?://|\mwww\.)'
  ```

### ۲.۶ قالب ایمیل (`BR-003`، `FR-010`)
پس از Trim و تبدیل به حروف کوچک، ایمیل باید با `^[^@\s]+@[^@\s]+\.[^@\s]+$` منطبق و حداکثر ۲۵۴ کاراکتر باشد؛ در غیر این صورت `422`. نقطه‌ها و `+` تغییر نمی‌کنند.

### ۲.۷ ساختار `note_versions.content_plain_snapshot` (`FR-022`)
* `TEXT`: `{"text": "<متن ساده بدنه>"}`
* `CHECKLIST`: `{"items": [{"text": "<متن آیتم>", "is_checked": true|false}, ...]}`؛ ترتیب آرایه = ترتیب نمایش `(is_checked ASC, sort_order ASC)`.
* قید DDL فقط کلید سطح اول را بررسی می‌کند؛ ساختار عناصر `items` در Service اعتبارسنجی می‌شود.
* **فایل دانلود `.txt`:** خط اول عنوان (در صورت وجود) و یک خط خالی؛ سپس متن (TEXT) یا هر آیتم در یک خط با پیشوند `[x] ` یا `[ ] ` (CHECKLIST). کدگذاری `UTF-8` با BOM و پایان خط `\r\n`.

### ۲.۸ قرارداد تبدیل نوع یادداشت (`FR-024`)
* **`CHECKLIST` ← `TEXT`:** آیتم‌ها با ترتیب `(is_checked ASC, sort_order ASC)` و بدون علامت تیک با `\n` به هم متصل می‌شوند. اگر طول حاصل از ۲۰٬۰۰۰ کاراکتر (`BR-012`) بیشتر شود، با `422 CONTENT_TOO_LONG` رد می‌شود و هیچ تغییری اعمال نمی‌شود. در حالت موفق `note_type = 'TEXT'`، `content_plain_text` و `content_html` (Sanitized) ذخیره و آیتم‌ها در همان تراکنش حذف می‌شوند.
* **`TEXT` ← `CHECKLIST`:** خطوط غیرخالی پس از Trim با `sort_order` صریح `0, 1, 2, ...` به آیتم‌های تیک‌نخورده تبدیل می‌شوند (حداکثر ۲۰۰ آیتم و ۵۰۰ کاراکتر هر آیتم، در غیر این صورت `422`). `content_html` و `content_plain_text` هر دو `NULL` می‌شوند.
* تبدیل نوع، مانند هر تغییر محتوایی دیگر، تابع قواعد Snapshot بخش ۴.۳ است و قاعده جداگانه‌ای ندارد.

### ۲.۹ فهرست قیدهای `CHECK` (۳۵ قید)

| جدول | قیدها |
|---|---|
| `users` (۵) | `chk_users_name_trimmed_len`، `chk_users_email_normalized`، `chk_users_phone_e164_iran`، `chk_users_at_least_one_contact`، `chk_users_status` |
| `pending_registrations` (۶) | `chk_pending_reg_name_trimmed_len`، `chk_pending_reg_contact_type`، `chk_pending_reg_contact_format`، `chk_pending_reg_status`، `chk_pending_reg_verification_consistency`، `chk_pending_reg_expires` |
| `contact_change_requests` (۳) | `chk_contact_change_type`، `chk_contact_change_format`، `chk_contact_change_expires` |
| `user_sessions` (۱) | `chk_user_sessions_expires` |
| `session_refresh_tokens` (۱) | `chk_refresh_tokens_expires` |
| `notes` (۱۱) | `chk_notes_type`، `chk_notes_title_trimmed`، `chk_notes_content_pair`، `chk_notes_checklist_no_body`، `chk_notes_plain_text_len`، `chk_notes_color_code`، `chk_notes_status`، `chk_notes_previous_status`، `chk_notes_pin_only_when_active`، `chk_notes_trash_consistency`، `chk_notes_version_positive` |
| `note_checklist_items` (۲) | `chk_checklist_item_text_trimmed_len`، `chk_checklist_item_sort_order` |
| `note_images` (۲) | `chk_note_images_mime_type`، `chk_note_images_size` |
| `note_versions` (۲) | `chk_note_versions_type`، `chk_note_versions_snapshot_structure` |
| `labels` (۲) | `chk_labels_name_trimmed_len`، `chk_labels_normalized_len` |

**قیدهای یکتا و ایندکس‌های جزئی:** `uq_pending_reg_contact`، `uq_contact_change_user_type`، `uq_checklist_note_sort_order` (`DEFERRABLE INITIALLY DEFERRED`)، `uq_labels_user_normalized`، `uq_active_refresh_token_per_session` (جزئی: `rotated_at IS NULL AND revoked_at IS NULL`)، ایندکس‌های جزئی `idx_user_sessions_active_user`، `idx_notes_active_board`، `idx_notes_archived_board` و `idx_notes_trashed_at`.

---

## ۳. امنیت، نشست و Rate Limiting

### ۳.۱ نشست‌ها و چرخش Refresh Token (`FR-004`، `FR-005`، `BR-007`)
* هر نشست `absolute_expires_at = created_at + 30 days` دارد.
* انقضای هر Refresh Token جدید: `expires_at = min(NOW() + 7 days, session.absolute_expires_at)`.
* `user_sessions.last_used_at` فقط در Login و Refresh موفق به‌روزرسانی می‌شود.
* **چرخش و تشخیص استفاده مجدد در `POST /auth/refresh`:**
  1. با `token_hash` فقط `session_id` توکن پیدا می‌شود (بدون تصمیم‌گیری روی وضعیت توکن). توکن ناشناخته ← `401` و پاک کردن کوکی‌ها.
  2. ردیف `user_sessions` والد با `FOR UPDATE` قفل می‌شود. نشست باطل (`revoked_at IS NOT NULL`)، منقضی (`absolute_expires_at <= NOW()`) یا متعلق به حساب غیر `ACTIVE` ← `401` و پاک کردن کوکی‌ها.
  3. **پس از قفل**، ردیف توکن دوباره از دیتابیس خوانده می‌شود (`SELECT ... FROM session_refresh_tokens WHERE token_hash = :h FOR UPDATE`) تا وضعیت قدیمیِ حاصل از درخواست هم‌زمان استفاده نشود. سپس به این ترتیب تصمیم گرفته می‌شود:
     1. **مصرف‌شده یا باطل** (`rotated_at IS NOT NULL OR revoked_at IS NOT NULL`) ← استفاده مجدد (`UC-004`)، در هر زمان و بدون استثنا: کل نشست `revoked_at = NOW()`، تمام توکن‌های فعال آن `revoked_at = NOW()`، `401` و پاک کردن کوکی‌ها.
     2. **مصرف‌نشده ولی منقضی** (`expires_at <= NOW()`) ← `401 REFRESH_EXPIRED` و پاک کردن کوکی‌ها، بدون صدور توکن جدید و بدون ابطال نشست (کاربر دوباره وارد می‌شود).
     3. **معتبر و مصرف‌نشده** ← `rotated_at = NOW()`، درج توکن جدید (زیر ایندکس `uq_active_refresh_token_per_session`)، به‌روزرسانی `last_used_at`، صدور Access Token جدید و `200`.
* **تمدید هم‌زمان (`FR-005`):**
  * **سرور:** قفل `user_sessions FOR UPDATE` درخواست‌های تمدید یک نشست را پشت سر هم اجرا می‌کند و ایندکس `uq_active_refresh_token_per_session` تضمین می‌کند هرگز بیش از یک توکن فعال وجود نداشته باشد؛ پس چند توکن معتبر صادر نمی‌شود.
  * **کلاینت (Single-flight):** برای اینکه کلاینت هرگز توکن مصرف‌شده نفرستد و نشست به اشتباه باطل نشود، تمدید فقط از یک تابع انجام می‌شود:
    1. داخل هر تب فقط یک Promise تمدید در جریان است؛ هر درخواستی که `401` بگیرد منتظر همان Promise می‌ماند و سپس تکرار می‌شود.
    2. بین تب‌ها، تمدید داخل `navigator.locks.request('auth-refresh', ...)` اجرا می‌شود. تبی که قفل را می‌گیرد ابتدا درخواست اصلی را دوباره امتحان می‌کند (کوکی‌ها بین تب‌ها مشترک‌اند و ممکن است تب دیگری تمدید را انجام داده باشد)؛ فقط اگر باز `401` بگیرد، `POST /auth/refresh` را می‌فرستد.
    ```js
    let inflight = null;
    export function refreshOnce() {
      inflight ??= navigator.locks.request('auth-refresh', async () => {
        const probe = await fetch('/api/auth/me', { credentials: 'include' });
        if (probe.ok) return;                       // another tab already refreshed
        const r = await fetch('/api/auth/refresh', { method: 'POST', credentials: 'include' });
        if (!r.ok) throw new Error('LOGIN_REQUIRED');
      }).finally(() => { inflight = null; });
      return inflight;
    }
    ```
  * **محدودیت پذیرفته‌شده MVP:** اگر پاسخ یک تمدید موفق در شبکه گم شود، مرورگر کوکی جدید را ندارد و تلاش بعدی با توکن قبلی Reuse حساب می‌شود؛ کاربر باید دوباره وارد شود. این حالت ناشی از هم‌زمانی نیست و با سیاست سخت‌گیرانه `UC-004` سازگار است.
* ردیف‌های چرخیده و باطل‌شده تا حذف نشست والد (پاک‌سازی بخش ۵.۲) نگه داشته می‌شوند.
* **هش رمز عبور (`NFR-001`):** `Argon2id` (با Salt یکتا). bcrypt استفاده نمی‌شود، چون رمز ۶۴ کاراکتری با حروف چندبایتی از سقف ۷۲ بایت bcrypt عبور می‌کند. محاسبه هش خارج از تراکنش و در Thread Pool انجام می‌شود (`anyio.to_thread.run_sync`).

* **تغییر رمز (`FR-007`):** زیر قفل `users FOR NO KEY UPDATE` و قفل نشست‌های فعال (`... WHERE user_id = :uid AND revoked_at IS NULL ORDER BY session_id ASC FOR UPDATE`)، تمام نشست‌ها **به‌جز نشست جاری** باطل می‌شوند؛ Refresh Token نشست جاری فوراً چرخش می‌یابد.
* **بازیابی رمز (`FR-008`، Stateless و بدون جدول):**
  1. پس از تأیید OTP، یک توکن `HS256` با عمر ۱۰ دقیقه و کلید مشتق‌شده `HMAC-SHA256(SERVER_RESET_SECRET, user_id ‖ password_hash ‖ contact_value)` در کوکی `HttpOnly; Secure; SameSite=Strict` با `Path` محدود به مسیر Reset صادر می‌شود.
  2. در گام نهایی: اعتبارسنجی توکن؛ محاسبه هش رمز جدید خارج از تراکنش؛ تراکنش کوتاه با `users FOR NO KEY UPDATE` و بررسی مجدد ثابت ماندن `password_hash` و شناسه تماس (در غیر این صورت `401`، که یک‌بارمصرف بودن را تضمین می‌کند)؛ به‌روزرسانی `password_hash`، ابطال **همه** نشست‌ها و `COMMIT`.
  3. پاک کردن کوکی Reset، و پاک کردن کوکی‌های Auth مرورگر فقط اگر نشست آن متعلق به همان `user_id` باشد.

### ۳.۲ محافظت CSRF (ساده‌شده برای MVP)
استقرار تک‌دامنه است (Reverse Proxy روی `/api/*`)، پس سه لایه زیر کافی است و توکن CSRF جداگانه‌ای وجود ندارد:
1. **کوکی‌ها:** Access Token، Refresh Token، توکن ادامه ثبت‌نام و کوکی Reset همگی `HttpOnly; Secure; SameSite=Strict`.
2. **بررسی `Origin`:** هر درخواست `POST/PATCH/PUT/DELETE` باید هدر `Origin` برابر Origin خود برنامه (`APP_ORIGIN` در `.env`) داشته باشد؛ نبود یا مغایرت ← `403 ORIGIN_MISMATCH`.
3. **کنترل `Content-Type`:** هر Endpoint تغییردهنده فقط `application/json` یا (برای آپلود) `multipart/form-data` را می‌پذیرد؛ مغایرت ← `415`.

### ۳.۳ Rate Limiting قابل پیکربندی (`NFR-011`)
* **معماری MVP (بدون Redis):** درون‌حافظه‌ای با قید استقرار تک‌نمونه (`1 replica × --workers 1`). با Restart سرویس شمارنده‌ها صفر می‌شوند؛ این محدودیت پذیرفته‌شده MVP است.
* Uvicorn با `--proxy-headers` و `--forwarded-allow-ips` محدود به IP ثابت Reverse Proxy اجرا می‌شود.
* شناسه تماس در Bucketها به‌صورت `HMAC-SHA256(SERVER_RATELIMIT_SECRET, normalized_contact)` نگهداری می‌شود.
* عبور از آستانه ← `429` همراه با `Retry-After` (ثانیه).
* سقف سخت‌گیرانه روی **ترکیب IP و شناسه** است و سقف فقط‌شناسه بالاتر است تا مهاجم نتواند با چند تلاش اشتباه، ورود صاحب حساب را قفل کند.

| متغیر محیطی (`.env`) | دامنه / Bucket | پیش‌فرض MVP |
|---|---|---|
| `SERVER_RATELIMIT_SECRET` | کلید HMAC شناسه تماس (حداقل ۳۲ بایت، Fail-fast در Startup) | الزامی |
| `RATE_LIMIT_LOGIN_IP` | ورود — IP | `20/15m` |
| `RATE_LIMIT_LOGIN_IP_CONTACT` | ورود — IP + شناسه | `5/15m` |
| `RATE_LIMIT_LOGIN_CONTACT` | ورود — فقط شناسه | `20/15m` |
| `RATE_LIMIT_REGISTER_IP` | ثبت‌نام (`FR-001/002/003`) — IP | `10/1h` |
| `RATE_LIMIT_REGISTER_CONTACT` | ثبت‌نام — شناسه | `5/1h` |
| `RATE_LIMIT_OTP_IP` | درخواست/تأیید OTP — IP | `15/15m` |
| `RATE_LIMIT_OTP_CONTACT` | درخواست/تأیید OTP — شناسه | `5/15m` |
| `RATE_LIMIT_RECOVERY_IP` | بازیابی رمز (`FR-008`) — IP | `10/15m` |
| `RATE_LIMIT_RECOVERY_CONTACT` | بازیابی رمز — شناسه | `5/15m` |

> این مقادیر فقط پیش‌فرض MVP با `Mock OTP` هستند. قواعد OTP واقعی (`BR-006`) خارج از MVP است.

### ۳.۴ ثبت‌نام موقت و شناسه تماس (`FR-001` تا `FR-003`، `FR-010` تا `FR-013`)
* **مهلت دقیق ۲۴ ساعته (`BR-005`، `BR-008`):** در هر دو جدول `pending_registrations` و `contact_change_requests` ستون `expires_at` پیش‌فرض `NOW() + INTERVAL '24 hours'` دارد و قید `expires_at = created_at + INTERVAL '24 hours'` آن را تضمین می‌کند. Service این دو ستون را مقداردهی نمی‌کند. هیچ عملیاتی مهلت را تمدید نمی‌کند: ویرایش نام یا شناسه (`FR-002`)، تأیید OTP و تأیید دوباره OTP `expires_at` را تغییر نمی‌دهند. اعتبار کوکی ادامه ثبت‌نام برابر زمان باقی‌مانده تا `expires_at` است (`Max-Age = expires_at - NOW()`).
* **بررسی هنگام استعلام (`FR-033`):** هر جست‌وجوی `pending_registrations` (`FR-001`، `FR-002`، `FR-003` و اعتبارسنجی کوکی ادامه ثبت‌نام) شرط `expires_at > NOW()` دارد. هر خواندن `contact_change_requests` (نمایش پروفایل، تأیید OTP، لغو و ثبت درخواست جدید) ابتدا `DELETE FROM contact_change_requests WHERE user_id = :uid AND expires_at <= NOW()` را اجرا می‌کند و سپس فقط رکورد منقضی‌نشده را می‌بیند. Job دوره‌ای بخش ۵.۴ همچنان باقی رکوردها را پاک می‌کند.
* **`FR-001`:** پیش از `INSERT`، در همان تراکنش رکورد منقضی همان شناسه حذف می‌شود (`DELETE FROM pending_registrations WHERE contact_type = :t AND contact_value = :v AND expires_at <= NOW()`)، چون `uq_pending_reg_contact` غیرجزئی است.
* **تأیید دوباره OTP در وضعیت `OTP_VERIFIED`** (مثلاً پس از گم شدن کوکی): توکن ادامه ثبت‌نام جدید صادر و `continuation_token_hash` بازنویسی می‌شود؛ کوکی‌های قبلی خودبه‌خود نامعتبر می‌شوند. `expires_at` تغییر نمی‌کند.
* **گام نهایی `FR-003`:** درج در `users` به قید `UNIQUE` تکیه دارد. اگر شناسه در این فاصله توسط کاربر دیگری (مثلاً از مسیر `FR-010/011`) ثبت شده باشد، پاسخ `409 CONTACT_TAKEN` است و رکورد موقت حذف می‌شود. این رفتار مطابق «بررسی مجدد اتمیک» `FR-003` است.
* **`FR-010/011`:** درخواست تغییر به همان مقدار فعلی حساب با `422 SAME_CONTACT` رد می‌شود. درخواست جدید از همان نوع، طبق `BR-008` یک درخواست تازه است و با `INSERT ... ON CONFLICT (user_id, contact_type) DO UPDATE SET new_contact_value = EXCLUDED.new_contact_value, created_at = NOW(), expires_at = NOW() + INTERVAL '24 hours'` جایگزین قبلی می‌شود. گام تأیید نهایی زیر `users FOR UPDATE` انجام و تضاد `UNIQUE` با `409 CONTACT_TAKEN` پاسخ داده می‌شود.
* **`FR-012`:** زیر `users FOR UPDATE`؛ `chk_users_at_least_one_contact` آخرین خط دفاع در برابر حذف آخرین شناسه است.

---

## ۴. هم‌زمانی، قفل‌گذاری، Optimistic Locking و تاریخچه نسخه‌ها

### ۴.۱ ترتیب قفل‌ها (بدون دور) و Mutex بورد
همه تراکنش‌ها این ترتیب یک‌طرفه را رعایت می‌کنند:

```text
users (FOR NO KEY UPDATE | FOR UPDATE فقط هنگام تغییر email/phone_e164)
        ↓
notes (ORDER BY id ASC FOR UPDATE)
        ↓
جداول فرزند (note_checklist_items، note_images، note_versions، note_labels، user_sessions)
```

**Mutex بورد کاربر:** عملیات زیر در ابتدای تراکنش `SELECT id FROM users WHERE id = :uid FOR NO KEY UPDATE` و سپس ردیف‌های لازم `notes` را با `ORDER BY id ASC FOR UPDATE` قفل می‌کنند:
1. ایجاد یادداشت (شامل ایجاد با اولین تصویر)
2. کپی یادداشت (`FR-020`)
3. ذخیره تغییرات به‌عنوان یادداشت مستقل (مسیر `409` در `FR-017` و پیش‌نویس‌های بخش ۴.۶)
4. پین / آنپین
5. آرشیو / خروج از آرشیو (و Undo آرشیو)
6. انتقال به سطل زباله (دستی، و انتقال یادداشت خالی‌شده هنگام خروج)
7. بازیابی از سطل زباله
8. جابه‌جایی کارت‌ها (`notes.sort_order`)
9. ایجاد برچسب (منو یا `#`)، برای حفظ سقف ۵۰ برچسب

### ۴.۲ ترتیب بورد و `notes.sort_order` (`FR-021`)
* نمای `ACTIVE`: `(is_pinned DESC, sort_order DESC, created_at DESC, id DESC)` با ایندکس `idx_notes_active_board`.
* نمای `ARCHIVED`: `(sort_order DESC, created_at DESC, id DESC)` با ایندکس `idx_notes_archived_board`. در MVP جابه‌جایی دستی در نمای آرشیو وجود ندارد؛ `FR-021` فقط Pinned و Others را قابل جابه‌جایی می‌داند.
* `notes.sort_order` پیش‌فرض ندارد و همیشه در Service مقدار می‌گیرد. ورود کارت به بالای بخش مقصد (ایجاد، کپی، ذخیره به‌عنوان یادداشت مستقل، پین، آنپین، آرشیو، خروج از آرشیو، بازیابی): `COALESCE(MAX(sort_order بخش مقصد), 0) + 1000`.
* **Undo آرشیو (`FR-030`):** همان عملیات خروج از آرشیو است: `status = 'ACTIVE'`، `is_pinned = FALSE` و بالای بخش Others. پین قبلی برگردانده نمی‌شود.
* **محاسبه ضدسرریز:** محاسبات در Python (اعداد صحیح نامحدود) انجام و پیش از ذخیره بازه `abs(v) <= 9_000_000_000_000_000_000` بررسی می‌شود:
  * بالای بخش: `max + 1000`؛ پایین بخش: `min - 1000`.
  * بین دو کارت `prev > next`: `(prev + next) // 2`؛ اگر `prev - next < 2` یا مقدار خارج از بازه باشد ← بازشماری.
* **بازشماری بخش:** زیر همان Mutex، کارت‌های بخش از پایین (رتبه ۱) تا بالا (رتبه N) با `1000, 2000, ..., N*1000` بازشماری می‌شوند، بدون تغییر `version` و `updated_at`.

### ۴.۳ Optimistic Locking (`FR-017`، `BR-013`، `NFR-007`)
* نسخه مورد انتظار با هدر `If-Match: "<version>"` ارسال می‌شود و سرور در پاسخ‌های خواندن و تغییر موفق `ETag: "<version>"` برمی‌گرداند.

| وضعیت `If-Match` در عملیات مشمول | پاسخ |
|---|---|
| ارسال نشده | `428 PRECONDITION_REQUIRED` |
| فرمت نامعتبر (غیرعددی یا `"*"`) | `400 INVALID_IF_MATCH_HEADER` |
| مغایر با `notes.version` | `409 {"code": "VERSION_CONFLICT", "current_version": <int>}` |
| منطبق | اجرا، `version = version + 1`، `ETag` جدید |

* **ماتریس عملیات (مطابق `SRS` بخش ۴.۶):**

| عملیات | `If-Match` | `version` | `updated_at` | Snapshot |
|---|---|---|---|---|
| ویرایش عنوان یا متن (`TEXT`) | بله | `+1` | بله | طبق ۴.۴ |
| افزودن/ویرایش/تیک/حذف/جابه‌جایی آیتم چک‌لیست | بله | `+1` | بله | طبق ۴.۴ |
| تبدیل نوع (`TEXT <-> CHECKLIST`) | بله | `+1` | بله | طبق ۴.۴ |
| تغییر قالب‌بندی Rich Text | بله | `+1` | بله | خیر |
| تغییر رنگ | بله | `+1` | بله | خیر |
| افزودن یا حذف تصویر | بله | `+1` | بله | خیر |
| پین / آنپین / آرشیو / خروج از آرشیو / Trash / بازیابی | بله | `+1` | خیر | خیر |
| افزودن یا حذف برچسب روی یادداشت | خیر | خیر | بله | خیر |
| حذف سراسری برچسب (`DELETE /labels/{id}`) | خیر | خیر | بله، برای یادداشت‌های متصل | خیر |
| تغییر نام برچسب | خیر | خیر | خیر (فقط `labels.updated_at`) | خیر |
| جابه‌جایی کارت‌ها (`sort_order`) | خیر | خیر | خیر | خیر |
| Snapshot خروج (`POST /notes/{id}/versions/flush`) | خیر | خیر | خیر | بله، در صورت تغییر |
| کپی (روی یادداشت مبدأ) | خیر | خیر | خیر | خیر |
| حذف دائمی / خالی کردن سطل زباله | خیر | — | — | — |

* **حذف سراسری برچسب:** پیش از `DELETE FROM labels WHERE id = :label_id AND user_id = :uid`، یادداشت‌های متصل با `ORDER BY notes.id ASC FOR UPDATE` قفل و `updated_at = NOW()` می‌شوند (بدون تغییر `version`)؛ حذف برچسب ردیف‌های `note_labels` را آبشاری پاک می‌کند.
* **یادداشت در سطل زباله فقط‌خواندنی است (`FR-031`):** هر عملیات تغییردهنده روی یادداشت `TRASHED` (محتوا، چک‌لیست، تصویر، رنگ، برچسب، پین، آرشیو، کپی و `flush`) با `409 NOTE_IS_TRASHED` رد می‌شود. مشاهده، فهرست و دانلود تاریخچه، بازیابی و حذف دائمی مجازند.
* **آیتم‌های چک‌لیست فقط برای `CHECKLIST`:** هر نوشتن روی `note_checklist_items` زیر `notes FOR UPDATE` انجام می‌شود و Service ابتدا `note_type = 'CHECKLIST'` را بررسی می‌کند (در غیر این صورت `422`). برداشتن تیک یک آیتم `sort_order` آن را تغییر نمی‌دهد و آیتم به جای قبلی خود در بخش تیک‌نخورده برمی‌گردد.

### ۴.۴ تاریخچه نسخه‌ها (`FR-022`، `BR-016`)
همه Snapshotها زیر `notes FOR UPDATE` و در همان تراکنش تغییر ثبت می‌شوند. **قاعده عدم تکرار:** Snapshot جدید فقط اگر `(note_type, title, content_plain_snapshot)` با آخرین ردیف `note_versions` همان یادداشت متفاوت باشد درج می‌شود.
1. **اولین ذخیره هر جلسه ویرایش:** کلاینت در اولین درخواست تغییر محتوایی پس از باز کردن ویرایشگر، فیلد `"first_save_in_session": true` را در بدنه می‌فرستد. سرور پیش از اعمال تغییر، از وضعیت فعلی (قبل از تغییر) Snapshot می‌گیرد. اگر همین درخواست تکرار شود، قاعده عدم تکرار مانع ردیف دوم می‌شود.
2. **Snapshot پنج‌دقیقه‌ای (تصمیم سمت سرور):** در هر ذخیره محتوایی، اگر `NOW() - created_at آخرین Snapshot >= 5 minutes` باشد، از وضعیت فعلی (قبل از تغییر) Snapshot گرفته می‌شود. کلاینت تایمری ندارد.
3. **خروج عادی:** `POST /notes/{id}/versions/flush` از وضعیت فعلی Snapshot می‌گیرد (در صورت تغییر).
4. **سقف ۳۰ نسخه:** پس از هر درج، در همان تراکنش نسخه‌های قدیمی‌تر از ۳۰ نسخه آخر (`ORDER BY created_at DESC, id DESC OFFSET 30`) حذف می‌شوند.
5. Auto-save به‌تنهایی Snapshot نمی‌سازد، مگر یکی از شرط‌های ۱ یا ۲ برقرار باشد.

### ۴.۵ یادداشت خالی‌شده (`FR-015`، `BR-011`)
* Auto-save محتوای کاملاً خالی را به سرور نمی‌فرستد و ذخیره عادی محتوای خالی با `422` رد می‌شود؛ پس دیتابیس همیشه آخرین محتوای معتبر را دارد.
* هنگام خروج از ویرایشگر با محتوای خالی، کلاینت `PATCH /notes/{id}` با `{"finalize_empty_to_trash": true}` و `If-Match` می‌فرستد. ترتیب: `users FOR NO KEY UPDATE` ← `notes FOR UPDATE` ← بررسی `If-Match` ← `status = 'TRASHED'`، `previous_status` = وضعیت قبلی، `is_pinned = FALSE`، `trashed_at = NOW()`، `version + 1`.
* **محتوا پاک نمی‌شود** و **Snapshot ساخته نمی‌شود** (`SRS` بخش ۴.۶: Trash ← تاریخچه خیر). یادداشت با آخرین محتوای ذخیره‌شده در سطل زباله است و بازیابی آن همان محتوا را برمی‌گرداند (`FR-031`: بازیابی محتوا را تغییر نمی‌دهد).
* **بسته شدن ناگهانی تب:** درخواست بالا هنگام رویداد `pagehide` با `fetch(..., {keepalive: true})` ارسال می‌شود. اگر نرسد (کرش مرورگر یا قطع شبکه)، یادداشت با آخرین محتوای ذخیره‌شده در `ACTIVE` می‌ماند. **محدودیت پذیرفته‌شده MVP.**
* حذف آخرین تصویر یک یادداشت فقط‌تصویری آن را فوراً به Trash نمی‌برد؛ همان قاعده خروج از ویرایشگر اعمال می‌شود.

### ۴.۶ ذخیره خودکار، تعارض و پیش‌نویس IndexedDB (`FR-016`، `FR-017`)
* **تعارض کاذب پس از گم شدن پاسخ:** اگر پاسخ یک ذخیره گم شود و تلاش مجدد `409 VERSION_CONFLICT` بگیرد، کلاینت یادداشت را با `GET` می‌خواند. اگر محتوای سرور با تغییرات ذخیره‌نشده خودش یکی باشد، ذخیره را موفق حساب می‌کند و `ETag` جدید را برمی‌دارد؛ در غیر این صورت پیام تعارض `FR-017` نمایش داده می‌شود. Idempotency Key استفاده نمی‌شود.
* **پیش‌نویس برای یادداشتی که دیگر قابل ویرایش نیست:** اگر ارسال پیش‌نویس IndexedDB با `404` (حذف دائمی) یا `409 NOTE_IS_TRASHED` روبه‌رو شود، پیش‌نویس حذف نمی‌شود و همان گزینه `FR-017` («ذخیره به‌عنوان یادداشت مستقل») به کاربر پیشنهاد می‌شود.
* پیش‌نویس‌های IndexedDB با `user_id` کلیدگذاری و هنگام Logout پاک می‌شوند.

### ۴.۷ تصاویر یادداشت (`FR-025`، `BR-018`)
* **اولین تصویر روی یادداشت ذخیره‌نشده:** `POST /notes` با `multipart/form-data` (فایل + فیلدهای اختیاری) یادداشت `TEXT` را همراه تصویر در یک تراکنش می‌سازد (زیر Mutex بورد). یادداشت فقط‌تصویری طبق `BR-011` معتبر است، پس یادداشت خالی ذخیره نمی‌شود.
* **افزودن تصویر به یادداشت موجود:** `POST /notes/{id}/images` با `If-Match`؛ زیر `notes FOR UPDATE` سقف ۵ تصویر و مجموع ۲۰ مگابایت بررسی می‌شود.
* **چند فایل هم‌زمان:** کلاینت فایل‌ها را یکی‌یکی و پشت سر هم می‌فرستد و برای هر فایل `ETag` پاسخ قبلی را در `If-Match` بعدی می‌گذارد. نتیجه هر فایل جداگانه نمایش داده می‌شود و فایل‌های موفق ذخیره می‌مانند.
* **ترتیب نوشتن:** اول فایل در فضای ذخیره‌سازی نوشته می‌شود، سپس تراکنش دیتابیس. اگر تراکنش شکست بخورد، فایل بلافاصله Best-effort حذف و خطا لاگ می‌شود.
* ترتیب نمایش: `(created_at ASC, id ASC)`.
* حذف `EXIF` فقط برای تصویر پروفایل الزامی است (`NFR-005`).
* اعتبارسنجی هر فایل طبق بخش ۴.۱۰.

### ۴.۸ تصویر پروفایل (`FR-014`، `BR-010`)
* اعتبارسنجی فایل طبق بخش ۴.۱۰ (فقط `JPEG` و `PNG`، حداکثر ۵ مگابایت).
* ابعاد تصویر از هدر فایل و **پیش از Decode** خوانده می‌شود (مثلاً `PIL.Image.open` بدون `load()`)؛ بیش از ۴۰۹۶×۴۰۹۶ ← `422`. `Image.MAX_IMAGE_PIXELS` روی همین سقف تنظیم می‌شود.
* **نسبت ۱:۱:** برش در رابط کاربری انجام می‌شود (`FR-014`) و کلاینت تصویر مربع برش‌خورده را می‌فرستد. سرور بررسی می‌کند عرض و ارتفاع دقیقاً برابر باشند؛ در غیر این صورت `422 IMAGE_NOT_SQUARE`.
* خروجی: کوچک‌سازی به حداکثر ۵۱۲×۵۱۲، حذف کامل `EXIF` و متادیتا، ذخیره با همان فرمت ورودی (`JPEG` ← `JPEG`، `PNG` ← `PNG`).
* جایگزینی: فایل جدید نوشته، `users.avatar_url` در تراکنش به‌روز و `COMMIT` می‌شود؛ سپس فایل قبلی حذف می‌شود.

### ۴.۹ سقف‌های عددی و قفل محافظ هر کدام

| سقف (SRS) | محل بررسی | قفل محافظ |
|---|---|---|
| ۲۰۰ آیتم، ۵۰۰ کاراکتر هر آیتم، ۲۰٬۰۰۰ کاراکتر کل (`BR-017`) | Service (طول هر آیتم در DDL نیز) | `notes FOR UPDATE` + `If-Match` |
| ۵ تصویر، ۵ مگابایت تکی، ۲۰ مگابایت کل (`BR-018`) | Service (حجم تکی در DDL نیز) | `notes FOR UPDATE` + `If-Match` |
| ۵۰ برچسب برای هر کاربر (`BR-020`) | Service | `users FOR NO KEY UPDATE` |
| ۳۰ نسخه تاریخی (`BR-016`) | حذف قدیمی‌ها در همان تراکنش درج | `notes FOR UPDATE` |
| حداکثر یک درخواست تماس از هر نوع (`BR-008`) | DDL | `UNIQUE (user_id, contact_type)` |

### ۴.۱۰ اعتبارسنجی فایل‌های تصویری (`NFR-005`، `BR-010`، `BR-018`)
همه آپلودها (پروفایل و یادداشت) پیش از هر ذخیره‌ای این مراحل را به ترتیب طی می‌کنند:
1. **سقف حجم هنگام دریافت:** بدنه به‌صورت جریانی خوانده می‌شود و با عبور از ۵٬۲۴۲٬۸۸۰ بایت (۵ مگابایت) فوراً `413 FILE_TOO_LARGE` برمی‌گردد. فایل صفر بایتی ← `422`.
2. **نوع واقعی از امضای ابتدای فایل (Magic Bytes):** هدر `Content-Type` و پسوند نام فایل که کلاینت فرستاده نادیده گرفته می‌شوند.

   | فرمت | امضا (ابتدای فایل) | `mime_type` ذخیره‌شده |
   |---|---|---|
   | JPEG/JPG | `FF D8 FF` | `image/jpeg` |
   | PNG | `89 50 4E 47 0D 0A 1A 0A` | `image/png` |
   | WebP | `52 49 46 46` (RIFF) + ۴ بایت + `57 45 42 50` (WEBP) | `image/webp` |

   هر امضای دیگری (از جمله GIF و SVG) ← `422 UNSUPPORTED_IMAGE_TYPE`.
3. **فرمت‌های مجاز بر اساس مقصد:**
   * تصویر یادداشت: `image/jpeg`، `image/png`، `image/webp`.
   * تصویر پروفایل: فقط `image/jpeg` و `image/png`؛ WebP، GIF، SVG و سایر فرمت‌ها ← `422 UNSUPPORTED_IMAGE_TYPE`.
4. **بررسی ساختار:** فایل با Pillow باز می‌شود (بدون Decode کامل)؛ خطای باز شدن یا مغایرت `Image.format` با امضای مرحله ۲ ← `422 INVALID_IMAGE`.
5. **ذخیره:** `note_images.mime_type` از نتیجه مرحله ۲ پر می‌شود، نه از ورودی کلاینت. قید `chk_note_images_mime_type` در DDL آخرین خط دفاع است.
6. سقف‌های مخصوص هر مقصد پس از این مراحل بررسی می‌شوند: ابعاد و نسبت ۱:۱ پروفایل (بخش ۴.۸)، تعداد ۵ تصویر و مجموع ۲۰ مگابایت یادداشت (بخش ۴.۷ و ۴.۹).

---

## ۵. فایل‌ها و Jobهای پاک‌سازی (`FR-031`، `FR-032`، `FR-033`)

### ۵.۱ اصل حذف فایل
جدول Outbox وجود ندارد. حذف فایل از فضای ذخیره‌سازی Idempotent است (نبود فایل = موفق).
* **حذف تکی تصویر و جایگزینی/حذف آواتار:** اول ردیف دیتابیس در تراکنش حذف یا به‌روز و `COMMIT` می‌شود، سپس فایل حذف می‌شود. اگر حذف فایل شکست بخورد، خطا لاگ می‌شود و فایل یتیم در فضای ذخیره‌سازی می‌ماند. **محدودیت پذیرفته‌شده MVP** (فایل از طریق API در دسترس نیست، چون ردیفی به آن اشاره نمی‌کند).
* **پاک‌سازی خودکار سطل زباله (`FR-032`):** «اول فایل، بعد ردیف» در یک تراکنش، تا شکست در حذف فایل ردیف را نگه دارد و اجرای بعدی دوباره تلاش کند، همان‌طور که `FR-032` خواسته است.
* **حذف دائمی دستی (`FR-031`):** «اول ردیف، بعد فایل» (بخش ۵.۳).

### ۵.۲ پاک‌سازی خودکار سطل زباله (`FR-032`، بیش از ۱۶۸ ساعت)
```sql
BEGIN;
SET LOCAL lock_timeout = '5s';

-- 1) انتخاب و قفل یک Batch کوچک (Restore هم‌زمان منتظر می‌ماند)
SELECT id
FROM notes
WHERE status = 'TRASHED'
  AND trashed_at < NOW() - INTERVAL '168 hours'
ORDER BY trashed_at ASC, id ASC
LIMIT 20
FOR UPDATE SKIP LOCKED;

-- 2) کلید تصاویر همین یادداشت‌ها
SELECT note_id, file_url FROM note_images WHERE note_id = ANY(:note_ids);

-- 3) در Python: حذف فایل‌های هر یادداشت از فضای ذخیره‌سازی.
--    یادداشتی که حذف حتی یکی از فایل‌هایش شکست بخورد، از :ok_ids کنار گذاشته
--    می‌شود (خطا لاگ می‌شود) و در اجرای بعدی دوباره تلاش می‌شود.

-- 4) حذف ردیف‌های موفق (حذف آبشاری note_images، note_checklist_items، note_versions، note_labels)
DELETE FROM notes WHERE id = ANY(:ok_ids);

COMMIT;
```
یادداشتی که فایل‌هایش پاک شده ولی ردیفش به‌دلیل خطای بعدی حذف نشده، در اجرای بعدی دوباره پردازش می‌شود (حذف فایل Idempotent است). چون بازیابی فقط «ظرف ۷ روز» مجاز است (`FR-031`)، بازیابی یادداشتی با `trashed_at <= NOW() - INTERVAL '168 hours'` با `410 NOTE_EXPIRED` رد می‌شود؛ پس کاربر هرگز یادداشتی را که پاک‌سازی فایل‌هایش شروع شده بازیابی نمی‌کند.

### ۵.۳ حذف دائمی دستی و خالی کردن سطل زباله (`FR-031`)
این مسیر به‌عکس ۵.۲ «اول ردیف، بعد فایل» است تا کاربر هرگز یادداشتی با فایل ناقص در سطل زباله نداشته باشد:
1. تراکنش: قفل یادداشت‌ها با `WHERE user_id = :user_id AND status = 'TRASHED'` (در حذف تکی `AND id = :note_id`) و `ORDER BY id ASC FOR UPDATE`، خواندن کلید تصاویر آن‌ها، `DELETE FROM notes WHERE id = ANY(:note_ids)` و `COMMIT`.
2. پس از `COMMIT`، حذف فایل‌ها از فضای ذخیره‌سازی. شکست حذف فایل لاگ می‌شود و فایل یتیم می‌ماند (همان محدودیت پذیرفته‌شده ۵.۱).

### ۵.۴ پاک‌سازی دوره‌ای داده‌های منقضی (`FR-033`)

#### ۱) ثبت‌نام‌های موقت منقضی
```sql
WITH expired AS (
    SELECT id FROM pending_registrations
    WHERE expires_at <= NOW()
    ORDER BY expires_at ASC
    LIMIT 500
    FOR UPDATE SKIP LOCKED
)
DELETE FROM pending_registrations USING expired
WHERE pending_registrations.id = expired.id;
```

#### ۲) درخواست‌های تغییر تماس منقضی
```sql
WITH expired AS (
    SELECT id FROM contact_change_requests
    WHERE expires_at <= NOW()
    ORDER BY expires_at ASC
    LIMIT 500
    FOR UPDATE SKIP LOCKED
)
DELETE FROM contact_change_requests USING expired
WHERE contact_change_requests.id = expired.id;
```

#### ۳) نشست‌های منقضی (حذف آبشاری `session_refresh_tokens`)
```sql
WITH expired AS (
    SELECT session_id FROM user_sessions
    WHERE absolute_expires_at <= NOW()
    ORDER BY absolute_expires_at ASC
    LIMIT 500
    FOR UPDATE SKIP LOCKED
)
DELETE FROM user_sessions USING expired
WHERE user_sessions.session_id = expired.session_id;
```

---

## ۶. چک‌لیست اعتبارسنجی پیش از پیاده‌سازی
1. اجرای کامل `noteapp_mvp_postgresql14_ddl.sql` روی دیتابیس خالی PostgreSQL 14+ و تأیید ایجاد ۱۱ جدول، ۳۵ قید `CHECK`، ایندکس‌های `GIN pg_trgm`، ایندکس‌های جزئی و قید `DEFERRABLE INITIALLY DEFERRED`.
2. تست قیدهای جدید: رد `name`/`title`/`text` با فاصله ابتدا یا انتها، رد `content_html` بدون `content_plain_text`، رد `INSERT` یادداشت بدون `sort_order`.
3. تست `If-Match`: دو ویرایش یا پین هم‌زمان ← `409 VERSION_CONFLICT` برای دومی و `ETag` معتبر برای اولی.
4. تست Refresh: ارسال توکن مصرف‌شده در هر زمانی (حتی بلافاصله پس از چرخش) ← ابطال کل نشست و رد درخواست‌های بعدی با `401` (`UC-004`)؛ دو تب که هم‌زمان Access Token منقضی دارند (با Single-flight) ← فقط یک `POST /auth/refresh`، بدون ابطال نشست؛ دو درخواست هم‌زمان مستقیم به سرور ← حداکثر یک توکن فعال در `session_refresh_tokens`.
5. تست Snapshot: تکرار درخواست `first_save_in_session` ردیف دوم نمی‌سازد؛ انتقال یادداشت خالی‌شده به Trash محتوا را حفظ می‌کند و Snapshot نمی‌سازد.
6. تست پاک‌سازی سطل زباله: شبیه‌سازی خطای حذف فایل ← ردیف یادداشت باقی می‌ماند و اجرای بعدی آن را حذف می‌کند؛ بازیابی یادداشت بیش از ۱۶۸ ساعت ← `410 NOTE_EXPIRED`.
7. تست سقف برچسب: دو ایجاد هم‌زمان در حالت ۴۹ برچسب ← فقط یکی موفق.
8. تست Refresh Token منقضی و مصرف‌نشده ← `401 REFRESH_EXPIRED` بدون ابطال نشست.
9. تست آپلود: فایل PNG با پسوند `.jpg`، فایل GIF با `Content-Type: image/png`، WebP برای پروفایل و تصویر غیرمربع پروفایل ← همگی رد می‌شوند.
10. تست مهلت ۲۴ ساعته: `INSERT` با `expires_at` دلخواه ← رد توسط قید؛ درخواست پروفایل منقضی در نمایش پروفایل دیده نمی‌شود.
