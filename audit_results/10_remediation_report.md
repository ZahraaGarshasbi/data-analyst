# گزارش یکپارچه اصلاحات و وضعیت یافته‌ها

این گزارش بر اساس نسخه فعلی کد در `data-analyst/` تهیه شده است. هر یافته شناسه، محل، وضعیت، دلیل فنی و تست تأییدکننده دارد.

| شناسه | موضوع | محل | وضعیت | دلیل فنی | تأیید |
|---|---|---|---|---|---|
| F-01 | هم‌پوشانی نمونه‌ها در آزمون‌های آماری | `notebooks/03_segmentation_trends.ipynb` (سلول‌های ۱۴ و ۱۶) | اصلاح‌شده | گروه مرجع به `label = benign` و `anomaly_type = ""` تغییر کرد (n = 8,574). آزمون Mann-Whitney هر نوع ناهنجاری با همین گروه و بدون هم‌پوشانی انجام می‌شود. خروجی: همه p > 0.05، Holm p = 1.000، |r| ≤ 0.057. | اجرای کامل نوت‌بوک 03 بدون خطا؛ `reports/analysis_summary.md` به‌روز شد |
| F-02 | نام‌گذاری گمراه‌کننده گروه خالی | `notebooks/04_dashboard_reporting.ipynb` (سلول ۱۱) | اصلاح‌شده | برچسب `benign_no_anomaly` به `unspecified_no_anomaly` تغییر کرد و عنوان نمودار اصلاح شد. | اجرای کامل نوت‌بوک 04 بدون خطا؛ `reports/figures/anomaly_bytes.png` بازتولید شد |
| F-03 | انتشار غیرهماهنگ دو فایل Parquet | `data/cleaning.py` → `write_outputs()` | اصلاح‌شده | هر دو فایل قبلی ابتدا پشتیبان می‌شوند. در صورت خطا در هر مرحله، هر دو مسیر به وضعیت قبلی برمی‌گردند (فایل قدیمی بازگردانده یا فایل تازه‌منتشرشده حذف می‌شود). | `test_write_outputs_rollback_on_failure`، `test_write_outputs_no_previous_fail_on_clean_publish_leaves_no_outputs`، `test_write_outputs_no_previous_fail_on_quarantine_publish_rolls_back_clean`، `test_write_outputs_previous_files_fail_on_quarantine_backup_keeps_both_old` |
| F-04 | از دست رفتن مقدار خام `bytes` در Quarantine | `data/cleaning.py`، `sql/schema.sql`، `sql/staging.sql` | اصلاح‌شده | ستون `bytes_raw` (متن اصلی) اضافه شد؛ `bytes` به صورت عدد صحیح nullable ذخیره می‌شود. `rejected_network_logs` هم `bytes BIGINT` و `bytes_raw VARCHAR` دارد. | `test_quarantine_bytes_raw_preserved` |
| F-05 | نبود تراکنش صریح و ابهام Full Refresh در SQL | `sql/staging.sql`، `DATA_DICTIONARY.md`، `README.md` | اصلاح‌شده | کل بارگذاری در `BEGIN TRANSACTION ... COMMIT` قرار گرفت و حالت Full Refresh صریحاً مستند شد. | `test_sql_schema_staging_analytics`، `test_sql_vs_pandas_reconciliation`، `test_examples_sql_runs` |
| F-06 | مستندنبودن سیاست گرد کردن Median | `data/cleaning.py`، `DATA_DICTIONARY.md`، `README.md`، `reports/data_quality_report.md` | اصلاح‌شده | سیاست «گرد کردن نیم‌به‌بالا برای تعداد زوج» مستند شد (۱۰ و ۱۱ → ۱۱). | `test_even_median_rounding_consistent` |
| F-07 | دقت عددی Scorecard و سهم بایت‌های منفی | `data/cleaning.py` → `_build_scorecard_frame()` | اصلاح‌شده | جمع بایت‌ها با عدد صحیح int64 انجام می‌شود (بدون float64). ستون `affected_abs_bytes` اضافه شد و `affected_bytes_share` بر پایه قدرمطلق محاسبه می‌شود. | `test_scorecard_uses_exact_integer_bytes` |
| F-08 | پروفایل‌سازی ناقص داده خام | `notebooks/01_profiling_cleaning.ipynb` | اصلاح‌شده | جدول پروفایل هر ستون پیش از پاک‌سازی اضافه شد: نوع ذخیره‌شده، نوع مورد انتظار، خالی، نامعتبر غیرخالی، درصد خطا، تعداد یکتا؛ به همراه تفکیک IP نامعتبر `src_ip`/`dst_ip` و وضعیت `bytes`. | اجرای کامل نوت‌بوک 01 بدون خطا |
| F-09 | اجرای قدیمی تست‌ها و گزارش‌های ناهماهنگ | `tests/`، `reports/`، `audit_results/` | اصلاح‌شده | ۴۳ تست اجرا و پاس شد (۳۸ تست قبلی + ۵ تست جدید). چهار نوت‌بوک دوباره اجرا شدند. این گزارش به‌عنوان مرجع وضعیت فعلی اضافه شد. | `pytest -q tests` → 43 passed |

## محدودیت‌های باقی‌مانده (پذیرفته‌شده)

- بارگذاری SQL فقط Full Refresh است؛ بارگذاری افزایشی چند-batch پیاده‌سازی نشده است.
- Kafka، RisingWave و Iceberg اضافه نشدند؛ معماری Batch برای صورت مسئله کافی است.
- Manifest هش خروجی‌ها پیاده‌سازی نشده است (پیشنهاد بهبود آینده).
