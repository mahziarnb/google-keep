// Persian messages for API error codes (ADR-013). The backend only sends
// {"code", "detail"}; user-facing text lives here, keyed by code. Later tasks
// add the codes of their endpoints.

export const ERROR_MESSAGES: Record<string, string> = {
  // Generic and transport
  NETWORK_ERROR: 'اتصال به سرور برقرار نشد. اتصال اینترنت را بررسی کنید و دوباره تلاش کنید.',
  INTERNAL_ERROR: 'خطایی در سرور رخ داد. لطفاً دوباره تلاش کنید.',
  SERVICE_UNAVAILABLE: 'سرویس موقتاً در دسترس نیست. چند لحظه دیگر دوباره تلاش کنید.',
  DATABASE_UNAVAILABLE: 'سرویس موقتاً در دسترس نیست. چند لحظه دیگر دوباره تلاش کنید.',
  BAD_REQUEST: 'درخواست نامعتبر است.',
  VALIDATION_ERROR: 'اطلاعات واردشده معتبر نیست.',
  NOT_FOUND: 'مورد خواسته‌شده پیدا نشد.',
  METHOD_NOT_ALLOWED: 'این عملیات مجاز نیست.',
  UNAUTHORIZED: 'لطفاً دوباره وارد شوید.',
  LOGIN_REQUIRED: 'نشست شما به پایان رسیده است. لطفاً دوباره وارد شوید.',
  REFRESH_EXPIRED: 'نشست شما به پایان رسیده است. لطفاً دوباره وارد شوید.',
  FORBIDDEN: 'اجازه انجام این عملیات را ندارید.',
  ORIGIN_MISMATCH: 'درخواست از مبدأ نامعتبر ارسال شده است. صفحه را دوباره بارگذاری کنید.',
  UNSUPPORTED_MEDIA_TYPE: 'نوع داده ارسالی پشتیبانی نمی‌شود.',
  RATE_LIMITED: 'تعداد تلاش‌ها بیش از حد مجاز است. کمی بعد دوباره تلاش کنید.',
  // Notes and concurrency (design document 4)
  VERSION_CONFLICT: 'این یادداشت در دستگاه دیگری تغییر کرده است.',
  PRECONDITION_REQUIRED: 'نسخه یادداشت مشخص نیست. صفحه را دوباره بارگذاری کنید.',
  INVALID_IF_MATCH_HEADER: 'نسخه یادداشت نامعتبر است. صفحه را دوباره بارگذاری کنید.',
  NOTE_IS_TRASHED: 'این یادداشت در سطل زباله است و قابل ویرایش نیست.',
  NOTE_EXPIRED: 'این یادداشت برای همیشه حذف شده است.',
  NOTE_NOT_TRASHED: 'فقط یادداشت‌های سطل زباله را می‌توان برای همیشه حذف کرد.',
  CONTENT_TOO_LONG: 'متن یادداشت از حد مجاز طولانی‌تر است.',
  NOTE_NOT_FOUND: 'یادداشت پیدا نشد.',
  MOVE_ACROSS_SECTIONS: 'یادداشت پین‌شده و سایر یادداشت‌ها را نمی‌توان بین هم جابه‌جا کرد.',
  MOVE_NOT_ALLOWED: 'این یادداشت را نمی‌توان جابه‌جا کرد.',
  VERSION_NOT_FOUND: 'این نسخه پیدا نشد.',
  NOTE_TYPE_MISMATCH: 'این تغییر برای این نوع یادداشت ممکن نیست.',
  NOTE_EMPTY: 'یادداشت خالی ذخیره نمی‌شود.',
  TITLE_TOO_LONG: 'عنوان حداکثر ۲۰۰ کاراکتر است.',
  BODY_AND_ITEMS: 'یادداشت نمی‌تواند هم متن و هم چک‌لیست داشته باشد.',
  CHECKLIST_TOO_MANY_ITEMS: 'چک‌لیست حداکثر ۲۰۰ آیتم دارد.',
  CHECKLIST_ITEM_TOO_LONG: 'هر آیتم چک‌لیست حداکثر ۵۰۰ کاراکتر است.',
  CHECKLIST_ITEM_NOT_FOUND: 'این آیتم دیگر در چک‌لیست نیست.',
  // Images (design document 4.10)
  FILE_TOO_LARGE: 'حجم فایل بیش از ۵ مگابایت است.',
  UNSUPPORTED_IMAGE_TYPE: 'این نوع فایل پشتیبانی نمی‌شود.',
  INVALID_IMAGE: 'فایل تصویر معتبر نیست.',
  IMAGE_NOT_SQUARE: 'تصویر پروفایل باید مربع باشد.',
  IMAGE_DIMENSIONS_TOO_LARGE: 'ابعاد تصویر حداکثر ۴۰۹۶ در ۴۰۹۶ پیکسل است.',
  AVATAR_NOT_FOUND: 'تصویر پروفایل پیدا نشد.',
  TOO_MANY_IMAGES: 'هر یادداشت حداکثر ۵ تصویر دارد.',
  IMAGES_TOTAL_TOO_LARGE: 'حجم کل تصاویر یادداشت حداکثر ۲۰ مگابایت است.',
  IMAGE_NOT_FOUND: 'تصویر پیدا نشد.',
  // Labels (FR-027, BR-020, BR-021)
  INVALID_LABEL_NAME: 'نام برچسب باید ۱ تا ۵۰ کاراکتر باشد.',
  LABEL_EXISTS: 'برچسبی با این نام وجود دارد.',
  LABEL_LIMIT_REACHED: 'حداکثر ۵۰ برچسب می‌توانید بسازید.',
  LABEL_NOT_FOUND: 'برچسب پیدا نشد.',
  // Account fields (BR-001 to BR-004)
  INVALID_NAME:
    'نام باید ۲ تا ۵۰ حرف باشد و فقط حروف فارسی یا انگلیسی، فاصله، نیم‌فاصله، خط تیره و آپاستروف داشته باشد.',
  INVALID_PASSWORD: 'رمز عبور باید ۸ تا ۶۴ کاراکتر باشد و حداقل یک حرف انگلیسی داشته باشد.',
  INVALID_EMAIL: 'ایمیل معتبر نیست.',
  INVALID_PHONE: 'شماره موبایل معتبر نیست. شماره موبایل ایران را به شکل ۰۹۱۲۳۴۵۶۷۸۹ وارد کنید.',
  // Registration (FR-001 to FR-003)
  ACCOUNT_EXISTS:
    'با این ایمیل یا شماره موبایل قبلاً حساب ساخته شده است. وارد شوید یا رمز عبور را بازیابی کنید.',
  REGISTRATION_NOT_FOUND: 'مهلت ثبت‌نام به پایان رسیده است. لطفاً دوباره ثبت‌نام کنید.',
  REGISTRATION_ALREADY_VERIFIED: 'کد تأیید قبلاً پذیرفته شده است. رمز عبور خود را تعیین کنید.',
  INVALID_OTP: 'کد تأیید باید ۶ رقم باشد.',
  REGISTRATION_TOKEN_INVALID: 'برای ادامه ثبت‌نام، کد تأیید را دوباره وارد کنید.',
  // Login and password (FR-004, FR-007, FR-008)
  INVALID_CREDENTIALS: 'ایمیل، شماره موبایل یا رمز عبور اشتباه است.',
  WRONG_PASSWORD: 'رمز عبور فعلی اشتباه است.',
  RESET_TOKEN_INVALID: 'مهلت بازیابی رمز به پایان رسیده است. لطفاً دوباره شروع کنید.',
  // Contacts
  CONTACT_TAKEN: 'این ایمیل یا شماره موبایل قبلاً ثبت شده است.',
  SAME_CONTACT: 'شناسه جدید با شناسه فعلی یکسان است.',
  // Profile contacts (FR-010 to FR-013, BR-009)
  CONTACT_REQUEST_NOT_FOUND: 'درخواستی در انتظار تأیید نیست یا مهلت آن به پایان رسیده است.',
  CONTACT_NOT_SET: 'این شناسه در حساب شما ثبت نشده است.',
  LAST_CONTACT: 'حساب باید دست‌کم یک ایمیل یا شماره موبایل داشته باشد. ابتدا شناسه دیگری اضافه کنید.',
}

export const FALLBACK_MESSAGE = 'خطایی رخ داد. لطفاً دوباره تلاش کنید.'

/** The Persian message for an API error code, or a generic one. */
export function errorMessage(code: string | null | undefined): string {
  return (code && ERROR_MESSAGES[code]) || FALLBACK_MESSAGE
}
