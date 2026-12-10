# TRACEABILITY — ماتریس ردیابی نیازمندی ← تسک ← تست

> مرجع شناسه‌ها: SRS نسخه ۱.۲. ستون «وضعیت پوشش» یکی از این مقادیر است: `برنامه‌ریزی‌شده` (تست هنوز نوشته نشده)، `نوشته‌شده` (تست در کد هست)، `پاس‌شده` (تست در CI سبز است و تسک APPROVED شده). این ماتریس در پایان هر تسک به‌روز می‌شود و در P8-T04 باید همه ردیف‌ها `پاس‌شده` باشند.

> نام تست‌ها پیشنهادی‌اند و هنگام پیاده‌سازی ممکن است دقیق‌تر شوند؛ قاعده ثابت این است که نام یا docstring هر تست شناسه نیازمندی را دارد (ADR-010).

## نیازمندی‌های عملکردی (FR)

| شناسه | عنوان | تسک‌ها | تست‌های برنامه‌ریزی‌شده | وضعیت پوشش |
| --- | --- | --- | --- | --- |
| FR-001 | شروع ثبت‌نام و ایجاد ثبت‌نام موقت (Pending Registration) | P3-T03، P3-T13 | `test_fr001_*` (P3-T03)<br>`test_fr001_*` در Vitest (P3-T13) | برنامه‌ریزی‌شده |
| FR-002 | ویرایش نام یا تغییر شناسه تماس پیش از تأیید OTP | P3-T03، P3-T13 | `test_fr002_*` (P3-T03)<br>`test_fr002_*` در Vitest (P3-T13) | برنامه‌ریزی‌شده |
| FR-003 | تأیید OTP (Mock)، صدور توکن ادامه ثبت‌نام و تعیین رمز عبور | P3-T04، P3-T13 | `test_fr003_*` (P3-T04)<br>`test_fr003_*` در Vitest (P3-T13) | برنامه‌ریزی‌شده |
| FR-004 | ورود به حساب کاربری (Login) | P3-T05، P3-T12 | `test_fr004_*` (P3-T05)<br>`test_fr004_*` در Vitest (P3-T12) | برنامه‌ریزی‌شده |
| FR-005 | مدیریت نشست‌های هم‌زمان، اعتبارسنجی فوری، چرخش و تمدید توکن | P3-T06، P3-T07 | `test_fr005_revoked_session_401` و سایر `test_fr005_*` (P3-T06)<br>`test_fr005_rotation` (P3-T07)<br>`test_fr005_absolute_30d` (P3-T07) | برنامه‌ریزی‌شده |
| FR-006 | خروج از حساب کاربری (Logout) | P3-T08، P3-T12 | `test_fr006_*` (P3-T08)<br>`test_fr006_*` در Vitest (P3-T12) | برنامه‌ریزی‌شده |
| FR-007 | تغییر رمز عبور از داخل حساب کاربری | P3-T08، P4-T07 | `test_fr007_*` (P3-T08)<br>`test_fr007_*` (P4-T07) | برنامه‌ریزی‌شده |
| FR-008 | بازیابی رمز عبور (Password Recovery) | P3-T09، P3-T13 | `test_fr008_*` (P3-T09)<br>`test_fr008_*` در Vitest (P3-T13) | برنامه‌ریزی‌شده |
| FR-009 | مشاهده اطلاعات پروفایل و ویرایش نام کاربر | P4-T01، P4-T06 | `test_fr009_*` (P4-T01)<br>تست‌های P4-T06 | برنامه‌ریزی‌شده |
| FR-010 | افزودن یا تغییر ایمیل در پروفایل | P4-T02، P4-T06 | `test_fr010_*` (P4-T02)<br>تست‌های P4-T06 | برنامه‌ریزی‌شده |
| FR-011 | افزودن یا تغییر شماره تلفن در پروفایل | P4-T02، P4-T06 | `test_fr011_*` (P4-T02)<br>تست‌های P4-T06 | برنامه‌ریزی‌شده |
| FR-012 | حذف ایمیل یا شماره تلفن از پروفایل | P4-T03، P4-T06 | `test_fr012_*` (P4-T03)<br>تست‌های P4-T06 | برنامه‌ریزی‌شده |
| FR-013 | لغو درخواست موقت شناسه تماس (Cancel Pending Request) | P4-T02، P4-T06 | `test_fr013_*` (P4-T02)<br>تست‌های P4-T06 | برنامه‌ریزی‌شده |
| FR-014 | مدیریت تصویر پروفایل (بارگذاری، برش، تغییر و حذف) | P4-T04، P4-T07 | `test_fr014_*` (P4-T04)<br>`test_fr014_*` و `test_br010_*` (P4-T07) | برنامه‌ریزی‌شده |
| FR-015 | ایجاد، ویرایش یادداشت و تشخیص یادداشت خالی | P5-T01، P5-T02، P5-T11 | `test_fr015_*` (P5-T01)<br>تست‌های P5-T02<br>`test_fr015_*` (P5-T11) | برنامه‌ریزی‌شده |
| FR-016 | ذخیره خودکار، نمایش وضعیت ذخیره و بازیابی موقت با IndexedDB | P5-T11، P5-T12 | `test_fr016_*`، `test_br016_*` (P5-T11)<br>`test_fr016_*` (P5-T12) | برنامه‌ریزی‌شده |
| FR-017 | مدیریت ویرایش هم‌زمان یادداشت‌ها (Optimistic Locking) | P5-T02، P5-T12 | `test_fr017_*` (P5-T02)<br>`test_fr017_*` (P5-T12) | برنامه‌ریزی‌شده |
| FR-018 | قالب‌بندی متن غنی (Rich Text Formatting) | P5-T03، P5-T11 | `test_fr018_*` (P5-T03)<br>`test_fr018_*`، `test_a31_*` (P5-T11) | برنامه‌ریزی‌شده |
| FR-019 | قابلیت Undo و Redo هنگام ویرایش یادداشت | P5-T11، P6-T08 | `test_fr019_*`، `test_a31_*` (P5-T11)<br>`test_fr019_*` چک‌لیست در `checklist.test.ts` و `NoteEditor.test.ts` (P6-T08) | برنامه‌ریزی‌شده |
| FR-020 | کپی کردن یادداشت (Make a Copy) | P6-T07، P6-T10 | `test_fr020_*` (P6-T07)<br>`test_fr020_copy_from_card_menu_goes_on_top` (P6-T10) | پیاده‌سازی شد |
| FR-021 | تغییر نمای نمایش (Grid / List) و مرتب‌سازی دستی (Drag & Drop) | P5-T05، P5-T09، P5-T10 | `test_fr021_create_renumbers_section_near_limit` (P5-T01)<br>`test_fr021_*` (P5-T05)<br>`test_fr021_*` (P5-T09)<br>`test_fr021_drag_*`، `test_fr021_failed_move_*`، `test_fr021_card_*` (P5-T10) | برنامه‌ریزی‌شده |
| FR-022 | ثبت، مشاهده و دانلود تاریخچه نسخه‌ها (Version History) | P5-T04، P5-T08 | `test_fr022_*` (P5-T04)<br>`test_fr022_*` (P5-T08) | برنامه‌ریزی‌شده |
| FR-023 | ایجاد و مدیریت چک‌لیست تک‌سطحی | P6-T01، P6-T08 | `test_fr023_*`، `test_br017_limits`، `test_matrix_46_checklist*` (P6-T01)<br>`test_fr023_*` در `checklist.test.ts`، `ChecklistEditor.test.ts`، `NoteEditor.test.ts` و `BoardPage.test.ts` (P6-T08) | پیاده‌سازی شد (P6-T01، P6-T08) |
| FR-024 | تبدیل دوطرفه یادداشت متنی و چک‌لیستی | P6-T02، P6-T08 | `test_fr024_*`، `test_br017_convert_limits`، `test_matrix_46_convert*` (P6-T02)<br>`test_fr024_*` در `noteSession.test.ts` و `NoteEditor.test.ts` (P6-T08) | پیاده‌سازی شد (P6-T02، P6-T08) |
| FR-025 | افزودن، مشاهده تمام‌صفحه و حذف تصاویر یادداشت | P6-T03، P6-T09، P6-T11 | `test_fr025_*`، `test_matrix_46_image`، `test_nfr010_image_idor` (P6-T03)<br>`test_fr025_*` در `noteSession.test.ts`، `NoteEditor.test.ts` و `BoardPage.test.ts` (P6-T09)<br>`test_fr025_card_shows_*` (P6-T11)<br>آزمون دستی دوربین روی گوشی واقعی (D-08، در P8-T03، A-37) | پیاده‌سازی شد (P6-T03، P6-T09)؛ آزمون دوربین در P8-T03 |
| FR-026 | تغییر رنگ پس‌زمینه یادداشت (پالت ثابت ۱۲ رنگ) | P6-T04، P6-T10 | `test_fr026_*` (P6-T04)<br>`test_fr026_*` در `noteSession.test.ts`، `NoteEditor.test.ts` و `BoardPage.test.ts` (P6-T10) | پیاده‌سازی شد |
| FR-027 | ایجاد، ویرایش نام و حذف برچسب (Label) | P6-T05، P6-T10 | `test_fr027_*` (P6-T05)<br>`test_fr027_*` در `labels.test.ts` و `LabelPage.test.ts` (P6-T10) | پیاده‌سازی شد |
| FR-028 | تخصیص برچسب، فیلتر و مدیریت برچسب از طریق هشتگ (#) | P6-T06، P6-T10 | `test_fr028_*` (P6-T06)<br>`test_fr028_*` در `noteSession.test.ts`، `NoteEditor.test.ts`، `BoardPage.test.ts`، `labels.test.ts`، `LabelPage.test.ts` و `shell.test.ts` (P6-T10) | پیاده‌سازی شد؛ فیلتر ترکیبی جست‌وجو در P7-T01 |
| FR-029 | جست‌وجوی متنی، فیلتر لینک و ترکیب فیلترها | P7-T01، P7-T05 | `test_fr029_partial_match_in_title_body_and_items`، `test_fr029_includes_archived_and_excludes_trash`، `test_fr029_type_filter_checklist_and_image` و `test_fr029_invalid_filter_values_are_422` (P7-T01)<br>`test_fr029_search_page_shows_highlighted_results`، `test_fr029_filter_chips_combine_and_go_into_the_address`، `test_fr029_clear_all_removes_filters_and_keeps_text`، `test_fr029_filter_without_text_searches`، `test_fr029_highlight_matches_partially_and_ignores_case` و `test_br022_highlight_treats_arabic_yeh_and_kaf_as_persian` (P7-T05) | برنامه‌ریزی‌شده |
| FR-030 | پین کردن، برداشتن پین و آرشیو یادداشت (Pin / Unpin / Archive / Unarchive) | P5-T05، P5-T09، P7-T02، P7-T06 | `test_fr030_*` (P5-T05)<br>`test_fr030_*` (P5-T09)<br>`test_fr030_archive_hides_the_note_from_the_board`، `test_fr030_unarchive_goes_on_top_of_others`، `test_fr030_archive_needs_if_match_and_checks_the_version`، `test_fr030_trashed_note_cannot_be_archived` ، `test_fr030_archive_lands_on_top_of_the_archive`، `test_fr030_archive_list_latest_archived_first`، `test_fr030_archive_list_ignores_updated_at` و `test_fr030_archive_list_needs_a_session` (P7-T02)<br>`test_fr030_archive_hides_card_and_undo_brings_it_back`، `test_fr030_mobile_menu_archives`، `test_fr030_archive_from_editor_saves_then_archives`، `test_fr030_unarchive_leaves_archive_with_toast` و `test_fr030_pin_takes_note_out_of_archive` (P7-T06) | برنامه‌ریزی‌شده |
| FR-031 | انتقال به سطل زباله، بازیابی با حفظ وضعیت قبلی و حذف دائمی | P7-T03، P7-T06 | `test_fr031_move_to_trash`، `test_fr031_trashed_note_is_read_only`، `test_fr031_restore_active_note_to_top_of_others`، `test_fr031_trash_list_latest_first`، `test_fr031_delete_forever_removes_everything`، `test_fr031_delete_forever_needs_the_trash`، `test_fr031_file_delete_failure_keeps_the_row_deleted`، `test_fr031_empty_trash` و دیگر `test_fr031_*` (P7-T03)<br>`test_fr031_trash_from_card_has_no_undo`، `test_fr031_trash_from_archive`، `test_fr031_restore_from_card`، `test_fr031_expired_note_cannot_be_restored`، `test_fr031_preview_is_read_only_and_restores`، `test_fr031_delete_forever_asks_first` و `test_fr031_empty_trash_asks_first` (P7-T06) | برنامه‌ریزی‌شده |
| FR-032 | حذف خودکار یادداشت‌های سطل زباله پس از ۷ روز | P7-T04، P7-T06 | `test_fr032_purge_trash_after_168_hours`، `test_fr032_file_delete_failure_keeps_the_row_for_next_round`، `test_fr032_purge_trash_works_in_batches` و `test_fr032_missing_file_counts_as_deleted` (P7-T04)<br>`test_fr032_days_left_rounds_up_and_says_today_under_a_day` و `test_fr032_trash_cards_show_days_left` (P7-T06) | برنامه‌ریزی‌شده |
| FR-033 | حذف خودکار ثبت‌نام‌ها و درخواست‌های موقت منقضی‌شده پس از ۲۴ ساعت | P4-T01، P7-T04 | `test_fr033_expired_request_is_not_shown` (P4-T01)<br>`test_fr033_purge_pending_registrations`، `test_fr033_purge_contact_change_requests`، `test_fr033_purge_expired_sessions_with_their_tokens` و `test_fr033_purge_expired_works_in_batches` (P7-T04) | برنامه‌ریزی‌شده |

## نیازمندی‌های غیرعملکردی (NFR)

| شناسه | عنوان | تسک‌ها | تست‌های برنامه‌ریزی‌شده | وضعیت پوشش |
| --- | --- | --- | --- | --- |
| NFR-001 | امنیت رمز عبور | P3-T02، P8-T02 | `test_nfr001_argon2id` (P3-T02)<br>بررسی در `docs/security-review.md` (P8-T02) | برنامه‌ریزی‌شده |
| NFR-002 | امنیت کوکی و توکن | P1-T01، P1-T04، P1-T05، P3-T02، P3-T12، P8-T02 | تست‌های P1-T01<br>تست‌های P1-T04<br>تست‌های P1-T05<br>`test_nfr002_cookie_flags` (P3-T02)<br>`test_nfr002_*` در Vitest (P3-T12)<br>`test_csrf_every_state_changing_route_refuses_foreign_origin` (P8-T02) | برنامه‌ریزی‌شده |
| NFR-003 | اعتبارسنجی و ابطال فوری نشست | P3-T06، P8-T02 | `test_nfr003_expired_session_401` (P3-T06)<br>بررسی در `docs/security-review.md` (P8-T02) | برنامه‌ریزی‌شده |
| NFR-004 | امنیت چرخش توکن | P3-T07، P8-T02 | `test_nfr004_concurrent_refresh` (P3-T07)<br>بررسی در `docs/security-review.md` (P8-T02) | برنامه‌ریزی‌شده |
| NFR-005 | امنیت آپلود فایل | P4-T04، P6-T03، P8-T02 | `test_nfr005_magic_bytes` (P4-T04)<br>`test_br018_fake_or_unsupported_file` (P6-T03)<br>بررسی در `docs/security-review.md` (P8-T02) | پروفایل و تصاویر یادداشت پیاده‌سازی شد؛ P8-T02 برنامه‌ریزی‌شده |
| NFR-006 | امنیت محتوای غنی (XSS) | P5-T03، P5-T09، P8-T02 | `test_nfr006_*` (P5-T03)<br>`test_nfr006_card_html_keeps_only_allowed_tags` (P5-T09)<br>`test_nfr006_editor_adds_no_style_tag_for_strict_csp` در Vitest (P8-T02) | برنامه‌ریزی‌شده |
| NFR-007 | عملیات اتمیک (Atomicity) | P3-T04، P3-T07، P4-T02، P4-T03، P5-T02 | `test_nfr007_register_atomic` (P3-T04)<br>`test_nfr007_rotation_atomic` (P3-T07)<br>`test_nfr007_contact_replace_atomic` (P4-T02)<br>`test_nfr007_contact_delete_atomic` (P4-T03)<br>`test_nfr007_version_update_atomic` (P5-T02) | برنامه‌ریزی‌شده |
| NFR-008 | واکنش‌گرایی و RTL | P1-T02، P1-T10، P1-T11، P3-T12، P3-T13، P4-T06، P4-T07، P5-T09، P5-T10، P5-T11، P6-T08، P6-T09، P6-T10، P7-T05، P7-T06، P8-T03 | تست‌های P1-T02<br>تست‌های P1-T10<br>تست‌های P1-T11<br>تست‌های P3-T12، P3-T13<br>تست‌های P4-T06، P4-T07<br>`test_nfr008_*` (P5-T09)<br>تست‌های P5-T10<br>تست‌های P5-T11<br>تست‌های P6-T08<br>تست‌های P6-T09<br>تست‌های P6-T10<br>`test_nfr008_search_idle_without_text_or_filter` و `test_nfr008_search_empty_and_error_states` (P7-T05)<br>`test_nfr008_archive_empty_state` و `test_nfr008_trash_empty_state` (P7-T06)<br>`e2e/tests/layout.spec.ts`: `nfr008: no horizontal scroll from phone to desktop width`، `nfr008: sidebar is full, an icon rail or a drawer by width`، `nfr008: touch targets are at least 44px on a phone`، `nfr008: mixed Persian and English text keeps each line in order`، `nfr008: email and phone fields are typed left to right`، `a11y: Persian rtl pages with named controls, labelled fields and image alt`، و UC-001 تا UC-006 روی Chromium، Firefox، WebKit و Edge (P8-T03) | برنامه‌ریزی‌شده |
| NFR-009 | تاب‌آوری ذخیره خودکار | P5-T12 | `test_nfr009_*`، `test_fr016_*` (P5-T12) | برنامه‌ریزی‌شده |
| NFR-010 | ایزوله‌سازی داده‌ها (Authorization) | P3-T06، P4-T04، P5-T01، P6-T03، P6-T05، P8-T02 | `test_nfr010_session_of_another_user_401` (P3-T06)<br>`test_nfr010_avatar_idor` (P4-T04)<br>`test_nfr010_notes_idor` (P5-T01)<br>`test_nfr010_image_idor` (P6-T03)<br>`test_nfr010_label_idor` (P6-T05)<br>`test_nfr010_note_label_idor` (P6-T06)<br>`test_nfr010_search_never_returns_another_users_notes` (P7-T01)<br>`test_nfr010_archive_other_users_note_is_404` و `test_nfr010_archive_list_is_per_user` (P7-T02)<br>`test_nfr010_trash_is_per_user` (P7-T03)<br>`test_nfr010_copy_other_users_note` (P6-T07)<br>`test_nfr010_idor_matrix`، `test_nfr010_idor_answer_equals_unknown_id`، `test_nfr010_idor_ids_in_bodies_and_queries` و `test_nfr010_idor_matrix_covers_every_id_route` (P8-T02) | برنامه‌ریزی‌شده |
| NFR-011 | محدودیت نرخ (Rate Limiting) | P1-T07، P3-T10، P8-T02 | `test_ratelimit_threshold`، `test_ratelimit_config` (P1-T07)<br>`test_nfr011_login_limits` (P3-T10)<br>`test_nfr011_register_limits` (P3-T10)<br>`test_nfr011_recovery_limits` (P3-T10)<br>`test_nfr011_registration_otp_limits`، `test_nfr011_limits_are_configurable` (P3-T10)<br>`test_nfr011_profile_contact_otp_limits`، `test_nfr011_profile_contact_verify_limits` و `test_nfr011_current_password_checks_are_limited` (P8-T02) | برنامه‌ریزی‌شده |

## قوانین کسب‌وکار (BR)

| شناسه | عنوان | تسک‌ها | تست‌های برنامه‌ریزی‌شده | وضعیت پوشش |
| --- | --- | --- | --- | --- |
| BR-001 | قوانین نام کاربر | P3-T01، P4-T01 | `test_br001_name_rules` (P3-T01)<br>تست‌های P4-T01 | برنامه‌ریزی‌شده |
| BR-002 | قوانین رمز عبور | P3-T01 | `test_br002_password_policy` (P3-T01) | نوشته‌شده |
| BR-003 | استانداردسازی ایمیل | P3-T01 | `test_br003_email_normalization` (P3-T01) | نوشته‌شده |
| BR-004 | استانداردسازی موبایل | P3-T01 | `test_br004_mobile_e164` (P3-T01) | نوشته‌شده |
| BR-005 | ثبت‌نام موقت ۲۴ ساعته | P3-T03، P3-T04، P7-T04 | `test_br005_no_extension` (P3-T03)<br>`test_br005_expiry_invalidates_cookie_and_record` (P3-T04)<br>`test_fr033_purge_pending_registrations` (P7-T04) | برنامه‌ریزی‌شده |
| BR-006 | قوانین OTP (MVP و واقعی) | P3-T04، P3-T09 | `test_br006_mock_otp` (P3-T04)<br>`test_fr008_mock_otp_needs_six_digits` (P3-T09) | برنامه‌ریزی‌شده |
| BR-007 | سیاست نشست و توکن | P3-T02، P3-T05، P3-T07، P3-T08، P3-T09 | تست‌های P3-T02<br>`test_br007_expiry_values` (P3-T05)<br>`test_fr005_rotation`، `test_br007_refresh_never_past_session_end` (P3-T07)<br>`test_fr006_*`، `test_fr007_*` (P3-T08)<br>`test_fr008_full_recovery_revokes_all_sessions` (P3-T09) | برنامه‌ریزی‌شده |
| BR-008 | درخواست موقت پروفایل | P4-T02 | `test_br008_*` (P4-T02) | برنامه‌ریزی‌شده |
| BR-009 | حفظ حداقل یک شناسه | P4-T03 | `test_br009_last_contact_cannot_be_removed` (P4-T03) | برنامه‌ریزی‌شده |
| BR-010 | محدودیت تصویر پروفایل | P4-T04 | `test_br010_*` (P4-T04) | نوشته‌شده |
| BR-011 | تشخیص یادداشت خالی | P5-T01، P5-T02، P6-T03 | `test_br011_empty_detection` (P5-T01)<br>تست‌های P5-T02<br>تست‌های P6-T03 | برنامه‌ریزی‌شده |
| BR-012 | انواع یادداشت و سقف طول | P5-T01، P5-T03 | `test_br012_limits` و `test_br012_checklist_limits` (P5-T01)<br>`test_br012_plain_text_one_line_per_block` (P5-T03) | برنامه‌ریزی‌شده |
| BR-013 | کنترل هم‌زمانی (Version) | P5-T02، P5-T05، P6-T01، P6-T02، P6-T03، P6-T04، P6-T06، P7-T02، P7-T03 | `test_matrix_46_title_body` (P5-T02)<br>`test_matrix_46_formatting` (P5-T02)<br>`test_matrix_46_pin_unpin` (P5-T05)<br>`test_matrix_46_sort_order` (P5-T05)<br>`test_matrix_46_checklist` (P6-T01)<br>`test_matrix_46_convert` (P6-T02)<br>`test_matrix_46_image` (P6-T03)<br>`test_matrix_46_color` (P6-T04)<br>`test_matrix_46_label` (P6-T06)<br>`test_br013_label_no_version` (P6-T06)<br>`test_matrix_46_archive` (P7-T02)<br>`test_matrix_46_trash` (P7-T03) | برنامه‌ریزی‌شده |
| BR-014 | محدودیت Rich Text | P5-T03 | `test_br014_*` (P5-T03) | برنامه‌ریزی‌شده |
| BR-015 | قوانین کپی یادداشت | P6-T07 | `test_br015_*` (P6-T07) | پیاده‌سازی شد |
| BR-016 | قوانین تاریخچه نسخه‌ها | P5-T02، P5-T04 | `test_br016_*` (P5-T02: Snapshot هنگام ذخیره)<br>`test_br016_*` (P5-T04) | برنامه‌ریزی‌شده |
| BR-017 | محدودیت و تبدیل چک‌لیست | P6-T01، P6-T02، P6-T08 | `test_br017_limits` (P6-T01)<br>تست‌های P6-T02<br>`test_br017_*` در `checklist.test.ts`، `ChecklistEditor.test.ts` و `NoteEditor.test.ts` (P6-T08) | برنامه‌ریزی‌شده |
| BR-018 | محدودیت تصاویر یادداشت | P6-T03، P6-T09 | `test_br018_*` (P6-T03)<br>`test_br018_*` در `noteSession.test.ts` و `NoteEditor.test.ts` (P6-T09) | پیاده‌سازی شد |
| BR-019 | پالت رنگ ثابت (۱۲ مقدار) | P6-T04 | `test_br019_palette` (P6-T04) | پیاده‌سازی شد |
| BR-020 | سقف و طول برچسب | P6-T05، P6-T10 | `test_br020_*` (P6-T05)<br>`test_br020_limit_error` (P6-T10) | پیاده‌سازی شد |
| BR-021 | یکتایی برچسب و هشتگ | P6-T05، P6-T06، P6-T10 | `test_br021_*` (P6-T05)<br>تست‌های P6-T06<br>`test_br021_same_name_error_under_field`، `test_fr028_hashtag_*` (P6-T10) | پیاده‌سازی شد |
| BR-022 | جست‌وجو و فیلتر لینک | P7-T01 | `test_br022_normalizes_arabic_letters_and_english_case`، `test_br022_wildcards_in_query_match_literally` و `test_br022_link_filter_patterns` (P7-T01) | برنامه‌ریزی‌شده |
| BR-023 | ترکیب فیلترها و updated_at | P5-T02، P5-T05، P6-T06، P7-T01، P7-T02، P7-T03 | `test_matrix_46_title_body` (P5-T02)<br>`test_matrix_46_formatting` و `test_matrix_46_trash_on_exit` (P5-T02)<br>`test_matrix_46_pin_unpin` (P5-T05)<br>`test_matrix_46_sort_order` (P5-T05)<br>`test_matrix_46_label` (P6-T06)<br>`test_br023_colour_label_and_link_combine_with_and_or` و `test_br023_results_ordered_by_updated_at_desc_not_by_pin` (P7-T01)<br>`test_matrix_46_archive` (P7-T02)<br>`test_matrix_46_trash` (P7-T03) | برنامه‌ریزی‌شده |
| BR-024 | قوانین پین، Unpin و آرشیو | P5-T05، P7-T02 | `test_br024_*` (P5-T05)<br>`test_br024_archive_unpins_the_note` و `test_br024_pin_archived` (P7-T02) | برنامه‌ریزی‌شده |
| BR-025 | سطل زباله و بازیابی | P7-T03، P7-T04 | `test_br025_restore_keeps_content_colour_and_labels`، `test_br025_restore_after_7_days_is_410` و `test_br025_restore_just_before_7_days` (P7-T03)<br>`test_fr032_purge_trash_after_168_hours` (P7-T04) | برنامه‌ریزی‌شده |

## سناریوهای کاربری (UC)

| شناسه | عنوان | تسک‌ها | تست‌های برنامه‌ریزی‌شده | وضعیت پوشش |
| --- | --- | --- | --- | --- |
| UC-001 | ثبت‌نام نیمه‌تمام، تأیید OTP و بازگشت با کوکی ادامه ثبت‌نام | P3-T03، P3-T04، P3-T13، P8-T01 | `test_uc001_pending_registration` (P3-T03)<br>`test_uc001_flow` (P3-T04)<br>`test_uc001_*` در Vitest و سناریوی دستی `frontend/e2e/UC-001.md` (P3-T13)<br>`uc001: unfinished registration resumes at the password step` در `e2e/tests/uc001.spec.ts` (P8-T01) | برنامه‌ریزی‌شده |
| UC-002 | تغییر ایمیل در پروفایل بدون رزرو انحصاری و با تضمین اتمیک | P4-T02، P4-T06، P8-T01 | `test_uc002_email_change_keeps_old_until_verified`، `test_br008_no_reservation_and_atomic_recheck`، `test_fr010_concurrent_verifications_one_wins` (P4-T02)<br>`uc002: email change stays pending until the code, then switches atomically` در `e2e/tests/uc002.spec.ts` (P8-T01) | برنامه‌ریزی‌شده |
| UC-003 | ویرایش هم‌زمان یادداشت در دو دستگاه و مدیریت خطای تعارض (409) | P5-T02، P5-T12، P8-T01 | `test_uc003_two_devices` (P5-T02)<br>`test_uc003_*` و سناریوی دستی UC-003 (P5-T12)<br>`uc003: concurrent edit shows the conflict and loses nothing` در `e2e/tests/uc003.spec.ts` (P8-T01) | برنامه‌ریزی‌شده |
| UC-004 | تشخیص استفاده مجدد از Refresh Token مصرف‌شده (Reuse Detection) | P3-T07، P8-T01 | `test_uc004_reuse_detection` (P3-T07)<br>`uc004: reusing a spent refresh token revokes the session` در `e2e/tests/uc004.spec.ts` (P8-T01) | برنامه‌ریزی‌شده |
| UC-005 | تبدیل چک‌لیست به متن، هشتگ مستقل و جست‌وجوی ترکیبی | P6-T02، P6-T06، P7-T01، P7-T05، P8-T01 | `test_uc005_convert` (P6-T02)<br>`test_uc005_hashtag` (P6-T06)<br>`test_br023_colour_label_and_link_combine_with_and_or` (P7-T01)<br>`test_fr029_filter_chips_combine_and_go_into_the_address` (P7-T05)<br>`uc005: hashtag, checklist round trip and combined filters` در `e2e/tests/uc005.spec.ts` (P8-T01) | برنامه‌ریزی‌شده |
| UC-006 | پین/Unpin، آرشیو، سطل زباله، بازیابی و دانلود تاریخچه متنی | P5-T04، P5-T05، P7-T02، P7-T03، P7-T06، P8-T01 | `test_uc006_download_txt` (P5-T04)<br>`test_uc006_unpin_to_top` (P5-T05)<br>`test_uc006_archive_unpins` (P7-T02)<br>`test_uc006_restore_archived` (P7-T03)<br>`test_fr030_archive_hides_card_and_undo_brings_it_back`، `test_fr031_restore_from_card` و `test_fr030_unarchive_leaves_archive_with_toast` (P7-T06؛ سناریوی کامل E2E در P8-T01)<br>`uc006: pin, archive, trash, restore and version download` در `e2e/tests/uc006.spec.ts` (P8-T01) | برنامه‌ریزی‌شده |

## ماتریس اثر تغییرات (SRS بخش ۴.۶)

هر ردیف ماتریس ۴.۶ یک تست جدا دارد که هر سه ستون را بررسی می‌کند: تغییر یا عدم تغییر `updated_at`، بررسی و افزایش یا عدم افزایش `version` (و ۴۰۹ با نسخه قدیمی)، و ساخت یا عدم ساخت Snapshot. این تست‌ها پوشش BR-013 و BR-023 را هم تشکیل می‌دهند.

| نوع تغییر | `updated_at` | `version` | Snapshot | تسک | تست |
| --- | --- | --- | --- | --- | --- |
| عنوان، متن بدنه | بله | بله | بله | P5-T02 | `test_matrix_46_title_body` |
| آیتم‌های چک‌لیست (افزودن، حذف، ویرایش، تیک، جابه‌جایی) | بله | بله | بله | P6-T01 | `test_matrix_46_checklist` |
| تبدیل نوع یادداشت (متن و چک‌لیست) | بله | بله | بله | P6-T02 | `test_matrix_46_convert` |
| تغییر قالب‌بندی متن (Rich Text) | بله | بله | خیر | P5-T02 | `test_matrix_46_formatting` |
| افزودن یا حذف تصویر | بله | بله | خیر | P6-T03 | `test_matrix_46_image` |
| تغییر رنگ | بله | بله | خیر | P6-T04 | `test_matrix_46_color` |
| اتصال یا قطع برچسب | بله | خیر | خیر | P6-T06 | `test_matrix_46_label` |
| Pin و Unpin | خیر | بله | خیر | P5-T05 | `test_matrix_46_pin_unpin` |
| Archive و Unarchive | خیر | بله | خیر | P7-T02 | `test_matrix_46_archive` |
| Trash و Restore | خیر | بله | خیر | P7-T03 | `test_matrix_46_trash` |
| جابه‌جایی کارت (`sort_order`) | خیر | خیر | خیر | P5-T05 | `test_matrix_46_sort_order` |
