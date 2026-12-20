# ارزیابی تخصصی و بازبینی کد پروژه: Network Traffic Analytics & Reporting

> [!IMPORTANT]
> این گزارش مربوط به نسخه پیش از اصلاحات است. وضعیت فعلی یافته‌ها و تست‌ها در `audit_results/10_remediation_report.md` آمده است.

این گزارش بر اساس دستورالعمل فایل [08_evaluation_prompt.md](file:///C:/Users/bnajari23/.gemini/antigravity/scratch/task1_0926_validation_work/audit_results/08_evaluation_prompt.md) و با تطبیق مستقیم با [CANDIDATE_TASK_SPEC.md](file:///C:/Users/bnajari23/.gemini/antigravity/scratch/task1_0926_validation_work/data-analyst/CANDIDATE_TASK_SPEC.md) و [DATA_DICTIONARY.md](file:///C:/Users/bnajari23/.gemini\antigravity/scratch/task1_0926_validation_work/data-analyst/DATA_DICTIONARY.md) تهیه شده است. تمام یافته‌ها، اعداد و خطاهای آزمایشگاهی مستقیماً از فایل‌های استخراج‌شده در مسیر `C:/Users/bnajari23/.gemini/antigravity/scratch/task1_0926_validation_work/data-analyst` و اجرای واقعی تست‌ها/اسکریپت‌های تشخیصی به دست آمده‌اند.

> [!NOTE]
> هیچ تغییری در کدهای پروژه اعمال نشده است؛ این گزارش حاوی تحلیل تابع‌به‌تابع، باگ‌های تأییدشده، ریسک‌ها، trade-offها و snippetهای پیشنهادی حداقل و هم‌راستا با spec است.

---

## خلاصه وضعیت کلی و بررسی ۵ محور کلیدی Prompt

| محور بررسی (Prompt #4) | وضعیت فعلی | ریسک / باگ مشاهده‌شده |
|---|---|---|
| **Cleaning rules** | تا حد زیادی منطبق با `DATA_DICTIONARY.md` | ۱) دور زدن dedup با صفر ابتدایی در پورت (`"080"` در برابر `"80"`)؛ ۲) خطای گرد کردن `float64` در `2**63 - 1` هنگام وجود `NaN`؛ ۳) قطع اعشار `.5` در میانه زوج (`int64` truncation)؛ ۴) رفتار نادرست با `None`/`np.nan` در ورودی غیر-CSV |
| **STOP threshold boundary** | درست (`> 0.05`، در `5.00%` متوقف نمی‌شود) | منطق `stop_triggered` و `enforce_stop_condition` درست است، اما `write_outputs` به‌تنهایی جلوی انتشار را نمی‌گیرد مگر caller از `run_pipeline` یا `enforce_stop_condition` استفاده کند |
| **Atomic writes** | شبه‌اتمیک تک‌فایلی، نه اتمیک زوجی | دو فایل Parquet به‌صورت جداگانه با `os.replace` جایگزین می‌شوند؛ اگر دومین `os.replace` (مثلاً با قفل ویندوز) خطا بدهد، فایل اول با داده جدید و فایل دوم با داده قدیم می‌ماند |
| **SQL grains** | Grain جدول‌ها درست است، اما schema و نوع ستون نقض شده | `staging.sql` با `CREATE OR REPLACE TABLE` تمام `PRIMARY KEY`های `schema.sql` را پاک می‌کند و در `UNION ALL` با `quarantine_logs.parquet`، ستون `port` در `raw_network_logs` و `stg_network_logs` را به `DOUBLE` تبدیل می‌کند |
| **Dashboard filters** | فیلتر خالی `anomaly_label` ایمن است، اما باگ تاریخ و معنایی دارد | ۱) انتخاب تک‌تاریخ یا رهاکردن range در `st.date_input` (tuple تک‌عضوی یا خالی) باعث `TypeError` می‌شود؛ ۲) تبدیل `anomaly_type == ""` به `"benign"` با `label == "malicious"` تناقض دارد |

---

## ۱. بررسی [data/cleaning.py](file:///C:/Users/bnajari23/.gemini/antigravity/scratch/task1_0926_validation_work/data-analyst/data/cleaning.py)

### تحلیل تابع‌به‌تابع

1. **`compute_batch_id(path)`** ([L52-L59](file:///C:/Users/bnajari23/.gemini/antigravity/scratch/task1_0926_validation_work/data-analyst/data/cleaning.py#L52-L59))
   - **هدف:** محاسبه هش SHA-256 فایل خام ورودی به‌صورت chunked (۱ مگابایت) برای تولید `batch_id`.
   - **چرا انتخاب شده:** وابستگی به محتوای فایل (نه نام فایل یا زمان اجرا) idempotency بین batchها را تضمین می‌کند؛ خواندن chunked از پر شدن حافظه روی فایل‌های بزرگ جلوگیری می‌کند.
   - **بهترین انتخاب؟** بله برای فایل‌های محلی. یک بهبود کوچک استفاده از `hashlib.file_digest(handle, "sha256")` در Python 3.11+ است، اما حلقه فعلی با شرط پیش‌نیاز Python 3.10+ (`README.md`) سازگارتر است.

2. **`load_raw(path)`** ([L62-L71](file:///C:/Users/bnajari23/.gemini/antigravity/scratch/task1_0926_validation_work/data-analyst/data/cleaning.py#L62-L71))
   - **هدف:** خواندن CSV به‌صورت `str` بدون تبدیل خودکار به `NaN`، بررسی وجود ۹ ستون الزامی، و افزودن `source_record_id` یک‌مبنایی.
   - **چرا انتخاب شده:** `dtype=str, keep_default_na=False` جلوی تبدیل‌های ضمنی pandas (مثل تبدیل `"NA"` یا پورت `"80.0"` یا پاک شدن صفرهای ابتدایی) را می‌گیرد و ردیابی فیزیکی ردیف (`source_record_id`) را برای dedup قطعی فراهم می‌کند.
   - **بهترین انتخاب؟** بله، الگوی بسیار استاندارد برای ingestion امن. فقط در صورت وجود ستون‌های اضافه یا BOM (`utf-8-sig`) می‌توان `encoding="utf-8-sig"` را در نظر گرفت (با حفظ هش اصلی در `compute_batch_id`).

3. **`_as_text(series)`** ([L74-L75](file:///C:/Users/bnajari23/.gemini/antigravity/scratch/task1_0926_validation_work/data-analyst/data/cleaning.py#L74-L75))
   - **هدف:** نرمال‌سازی یک `Series` به رشته trim‌شده و تبدیل `NA`/`None` به `""`.
   - **چرا انتخاب شده:** ورودی‌های حافظه‌ای (مثل DataFrame ساخته‌شده در تست‌ها) ممکن است `None`/`np.nan` داشته باشند.
   - **مشکل:** تبدیل زنجیره‌ای `.astype("string").fillna("").astype(str).str.strip()` سه بار کپی می‌سازد و کندتر از `series.fillna("").astype(str).str.strip()` است؛ همچنین در خط ۱۸۳ برای ستون `bytes` فراموش شده است!

4. **`is_valid_ipv4(value)`** ([L78-L94](file:///C:/Users/bnajari23/.gemini/antigravity/scratch/task1_0926_validation_work/data-analyst/data/cleaning.py#L78-L94))
   - **هدف:** اعتبارسنجی IPv4 چهاربخشی با بازه `0..255` و رد صفر ابتدایی (`"01"`).
   - **چرا انتخاب شده:** صریح، بدون خطای parsing مبهم (برخلاف برخی parserهای C که octal/leading-zero را می‌پذیرند) و قابل فهم برای جلسه فنی.
   - **بهترین انتخاب؟** بله برای خوانایی، اما در مقایسه با regex کامپایل‌شده یا `ipaddress.IPv4Address` (که سرعت و استاندارد بودن بالاتری دارد و صفرهای ابتدایی را در Python 3.9.5+ به‌صورت پیش‌فرض رد می‌کند) کندتر است و در `clean_data` به‌صورت row-by-row با `.map()` روی هر دو ستون IP اجرا می‌شود.
   - **Trade-off مهم:** رد کردن صفر ابتدایی (`len(part) > 1 and part.startswith("0")`) در `DATA_DICTIONARY.md` ذکر نشده و یک تصمیم پیاده‌سازی سخت‌گیرانه است (در `07_independent_acceptance_audit.md` هم به آن اشاره شده).

5. **`validate_ipv4_series(series)`** ([L97-L98](file:///C:/Users/bnajari23/.gemini/antigravity/scratch/task1_0926_validation_work/data-analyst/data/cleaning.py#L97-L98)) و **`validate_ip(series)`** ([L120-L123](file:///C:/Users/bnajari23/.gemini/antigravity/scratch/task1_0926_validation_work/data-analyst/data/cleaning.py#L120-L123)) و **`_ip_invalid_mask(series)`** ([L147-L149](file:///C:/Users/bnajari23/.gemini/antigravity/scratch/task1_0926_validation_work/data-analyst/data/cleaning.py#L147-L149))
   - **هدف:** توابع کمکی اعتبارسنجی سری IPv4.
   - **مشکل ساختاری/تکرار کد:** `validate_ipv4_series` اصلاً در هیچ جای کد یا تست استفاده نشده (dead code)! و `validate_ip` در `clean_data` صدا زده نمی‌شود؛ به‌جای آن `_ip_invalid_mask` منطق مشابهی را تکرار کرده است.
   - **بهترین انتخاب:** `validate_ipv4_series` حذف شود (یا `validate_ip` مستقیماً با `_as_text` و regex برداری پیاده شود و `_ip_invalid_mask` از `text.ne("") & ~validate_ip(text)` استفاده کند تا منطق تکراری حذف شود).

6. **`validate_timestamp(series, return_details=False)`** ([L101-L117](file:///C:/Users/bnajari23/.gemini/antigravity/scratch/task1_0926_validation_work/data-analyst/data/cleaning.py#L101-L117))
   - **هدف:** بررسی فرمت دقیق `YYYY-MM-DD HH:MM:SS`، قابلیت parse در تقویم واقعی (مثل رد `2024-02-30`) و قرارداشتن در سال ۲۰۲۴ UTC.
   - **چرا انتخاب شده:** ترکیب regex و `pd.to_datetime(..., format=..., utc=True)` از parse اشتباه فرمت‌های `2024/01/01` یا `01-01-2024` جلوگیری می‌کند و تفکیک `invalid` از `out_of_range` را ممکن می‌سازد.
   - **بهترین انتخاب؟** بله، ترکیب بسیار مناسبی است. نکته ظریف: برگرداندن نوع متفاوت (`dict` در برابر `Series`) بر اساس `return_details` تایپ‌هینت تابع را مبهم کرده و در نسخه فعلی تایپ برگشتی آن annotation ندارد.

7. **`validate_port(series)`** ([L126-L134](file:///C:/Users/bnajari23/.gemini/antigravity/scratch/task1_0926_validation_work/data-analyst/data/cleaning.py#L126-L134))
   - **هدف:** بررسی عدد صحیح بودن پورت و قرارداشتن در بازه `1..65535`.
   - **نکته عملکردی و سبکی:** شرط `(numbers % 1 == 0)` پس از regex `r"^-?\d+$"` زائد است و `pd.to_numeric` روی اعداد خیلی بزرگ ممکن است به `float64` سرریز شود (گرچه `<= 65535` جلوی پذیرش آن‌ها را می‌گیرد). همچنین پورت `"080"` پذیرفته می‌شود (برخلاف سیاست IPv4).

8. **`validate_bytes(series)`** ([L137-L144](file:///C:/Users/bnajari23/.gemini/antigravity/scratch/task1_0926_validation_work/data-analyst/data/cleaning.py#L137-L144))
   - **هدف:** تأیید خالی بودن یا عدد صحیح غیرمنفی در بازه `int64`.
   - **باگ تأییدشده (دقت `float64`):** هنگام وجود رشته خالی `""` (که در `.where(integer_form)` تبدیل به `NaN` می‌شود)، `pd.to_numeric` کل سری را به `float64` می‌برد. در `float64` مقدار مجاز `2**63 - 1` (`9223372036854775807`) به `9223372036854775808.0` گرد می‌شود و مقایسه `<= 2**63 - 1` غلط (`False`) برمی‌گرداند! بعلاوه این تابع در `clean_data` استفاده نشده و منطقش آنجا دوباره نوشته شده است.

9. **`clean_data(raw_frame, batch_id=None, raw_path=None)`** ([L152-L347](file:///C:/Users/bnajari23/.gemini/antigravity/scratch/task1_0926_validation_work/data-analyst/data/cleaning.py#L152-L347))
   - **هدف:** اجرای کامل قرارداد پاک‌سازی: نرمال‌سازی متن، اعتبارسنجی ستون‌ها، تخصیص `rejection_reason` بر اساس اولویت، deduplication قطعی، imputation میانه، ساخت scorecard غیرانحصاری و محاسبه متریک‌ها (از جمله شرط STOP).
   - **چرا انتخاب شده:** تفکیک شفاف میان **occurrence غیرانحصاری** و **primary rejection reason**، حفظ ترتیب فیزیکی (`source_record_id`) و محاسبه میانه فقط از رکوردهای معتبر پاک‌شده (جلوگیری از نشت داده‌های ناسالم به میانه) تصمیم‌های مهندسی درستی هستند.
   - **باگ‌ها و ریسک‌های تأییدشده با اجرای واقعی روی کد:**
     1. **باگ دور زدن Deduplication با صفر ابتدایی پورت (Lines 193-202):** `_composite_key` از `frame["port"]` به‌صورت متن خام استفاده می‌کند قبل از تبدیل عددی. در آزمایش واقعی با دو ردیف همسان با پورت `"080"` و `"80"`، هر دو وارد `clean_frame` شدند (`clean len: 2`, `dup keys in clean: 1`)!
     2. **باگ قطع اعشار در میانه زوج (Lines 232-234, 318, 336):** اگر تعداد مقادیر معتبر `bytes` زوج باشد و میانه اعشاری مثل `10.5` شود، `clean_frame["bytes"].astype("int64")` آن را بی‌صدا به `10` truncate می‌کند، در حالی که `metrics["median_bytes"] == 10.5` و `metrics["imputed_bytes"]` برابر `21` (به جای `20` واقعی در خروجی) گزارش می‌شود!
     3. **باگ `None`/`np.nan` در `bytes` (Line 183):** استفاده از `frame["bytes"].astype(str).str.strip()` به جای `_as_text(frame["bytes"])` باعث می‌شود اگر caller یک DataFrame با `None` یا `np.nan` به `clean_data` بدهد، به `"None"`/`"nan"` تبدیل شده و به‌اشتباه `INVALID_BYTES` بخورد (تأییدشده در تست آزمایشی).
     4. **باگ سرریز `2**63 - 1` (Line 185-189):** دقیقاً مثل `validate_bytes`، مقدار معتبر `9223372036854775807` در کنار ردیف `""` به‌دلیل تبدیل `pd.to_numeric` به `float64` به‌اشتباه به عنوان `INVALID_BYTES` قرنطینه شد (تأییدشده در تست آزمایشی).
     5. **تضاد منطقی در Scorecard برای `NEGATIVE_BYTES` (Lines 265, 270):** جمع جبری `bytes_numeric` باعث می‌شود مقادیر منفی حجم کل مشاهده‌شده را کم کنند و `affected_bytes` برای `NEGATIVE_BYTES` منفی (`-251,354`) شود؛ در صورت وجود ردیف‌های منفی بزرگ، حتی ممکن است `total_bytes_observed` صفر یا منفی شود و `affected_bytes_share` بی‌معنی گردد. (اگر هدف حجم ترافیک ازدست‌رفته/خطادار است، باید `abs` یا جمع غیرمنفی یا ستون مجزا مستند شود؛ تغییر بی‌صدای آن مجاز نیست و باید به‌عنوان trade-off علامت‌گذاری شود.)
     6. **طول و تکرار:** تابع نزدیک به ۲۰۰ خط است و بهتر است به توابع کوچک‌تر (`_compute_primary_reasons`, `_build_scorecard_frame`, `_parse_bytes_column`) تقسیم شود.

10. **`write_outputs(...)`** ([L350-L378](file:///C:/Users/bnajari23/.gemini/antigravity/scratch/task1_0926_validation_work/data-analyst/data/cleaning.py#L350-L378))
    - **هدف:** نوشتن فایل‌های Parquet در فایل موقت، اعتبارسنجی با `pd.read_parquet` و جایگزینی با `os.replace`.
    - **تحلیل:** هر فایل به‌تنهایی ایمن نوشته می‌شود، اما **جایگزینی زوجی (paired atomicity)** کامل نیست؛ اگر `os.replace(clean_tmp, clean_path)` موفق شود و `os.replace(quarantine_tmp, quarantine_path)` خطا بدهد (مثلاً به‌دلیل باز بودن فایل توسط Streamlit/DuckDB روی ویندوز)، دو فایل از دو batch مختلف ناهم‌تراز می‌شوند. همچنین `pd.read_parquet(clean_tmp)` فقط خوانایی فایل را چک می‌کند، نه تعداد ردیف یا schema.

11. **`enforce_stop_condition(metrics)`** ([L381-L388](file:///C:/Users/bnajari23/.gemini/antigravity/scratch/task1_0926_validation_work/data-analyst/data/cleaning.py#L381-L388)) و **`run_pipeline(...)`** ([L391-L402](file:///C:/Users/bnajari23/.gemini/antigravity/scratch/task1_0926_validation_work/data-analyst/data/cleaning.py#L391-L402)) و **`build_scorecard(...)`** ([L405-L412](file:///C:/Users/bnajari23/.gemini/antigravity/scratch/task1_0926_validation_work/data-analyst/data/cleaning.py#L405-L412))
    - **تحلیل:** `enforce_stop_condition` و `run_pipeline` مرز STOP (`> 0.05`) را درست اجرا می‌کنند؛ اما `build_scorecard` کل `clean_data` را دوباره اجرا می‌کند و در هیچ‌جا استفاده نشده است.

### اصلاحات پیشنهادی دقیق برای `data/cleaning.py`

```python
# 1) استفاده از _as_text برای bytes و parse امن int64 بدون خطای float64:
def _parse_int64_series(series: pd.Series) -> tuple[pd.Series, pd.Series, pd.Series, pd.Series]:
    """Parse integer text into nullable Int64 without float64 rounding at 2**63-1."""
    text = _as_text(series)
    empty = text.eq("")
    integer_form = text.str.match(r"^-?\d+$", na=False) & ~empty
    parsed = pd.Series(pd.NA, index=series.index, dtype="Int64")
    overflow = pd.Series(False, index=series.index, dtype=bool)
    min_i64, max_i64 = -(2**63), 2**63 - 1
    for idx in text.index[integer_form]:
        val = int(text.at[idx])
        if min_i64 <= val <= max_i64:
            parsed.at[idx] = val
        else:
            overflow.at[idx] = True
    invalid = text.ne("") & (~integer_form | overflow)
    negative = parsed.notna() & (parsed < 0)
    return parsed, empty, invalid, negative
```

```python
# 2) نرمال‌سازی پورت پیش از ساخت composite_key برای جلوگیری از دور زدن dedup با "080" vs "80":
port_num = pd.to_numeric(frame["port"].where(~invalid_port), errors="coerce")
canonical_port = port_num.astype("Int64").astype(str).where(~invalid_port, frame["port"])
composite_key = frame["timestamp"] + "|" + frame["src_ip"] + "|" + frame["dst_ip"] + "|" + canonical_port
```

```python
# 3) گرد کردن قطعی میانه (Round half-up یا int(round)) پیش از impute و گزارش metrics:
median_raw = float(median_candidates.median()) if not median_candidates.empty else 0.0
median_bytes = int(round(median_raw))  # مطابق تایپ INTEGER در DATA_DICTIONARY.md
```

---

## ۲. بررسی لایه SQL (`sql/`)

### الف) [sql/schema.sql](file:///C:/Users/bnajari23/.gemini/antigravity/scratch/task1_0926_validation_work/data-analyst/sql/schema.sql)
- **هدف:** تعریف DDL و کلیدهای یکتای جداول `raw_network_logs`، `stg_network_logs`، `rejected_network_logs` و `mart_daily_network_stats`.
- **مشکل جدی:** این فایل `CREATE TABLE IF NOT EXISTS` تعریف می‌کند، اما بلافاصله در `staging.sql` دستور `CREATE OR REPLACE TABLE ... AS SELECT` اجرا می‌شود که **کلیدهای `PRIMARY KEY` و تایپ‌های دقیق `schema.sql` را از بین می‌برد**. بنابراین `schema.sql` عملاً نقش تزئینی/مستندسازی دارد و در runtime تضمین‌شده نیست.

### ب) [sql/staging.sql](file:///C:/Users/bnajari23/.gemini/antigravity/scratch/task1_0926_validation_work/data-analyst/sql/staging.sql)
- **هدف:** بارگذاری دو Parquet در `raw_network_logs` و ساخت `stg_network_logs`، `rejected_network_logs` و `mart_daily_network_stats`.
- **باگ تایپ داده (Lines 12 & 27 & 36-50):**
  در `raw_network_logs`، ستون `port` از clean به `INTEGER` و از quarantine به `DOUBLE` (`TRY_CAST(port AS DOUBLE)`) cast و با `UNION ALL` ترکیب شده است. در DuckDB، نتیجه `INTEGER UNION ALL DOUBLE` به نوع **`DOUBLE`** ارتقا می‌یابد و در نتیجه `stg_network_logs.port` هم **`DOUBLE`** می‌شود — برخلاف `schema.sql` (`port INTEGER NOT NULL`) و `DATA_DICTIONARY.md` (`port INTEGER`)!
- **تناقض NULL semantics (Line 73):**
  `COALESCE(SUM(bytes), 0)::BIGINT AS total_bytes` در `mart_daily_network_stats` در تضاد جزئی با `DATA_DICTIONARY.md` (`SUM(bytes) (NULLs ignored)`) و `schema.sql` (`total_bytes BIGINT`) است؛ اگر روزی همه ردیف‌های یک گروه `bytes IS NULL` باشند، `total_bytes` صفر می‌شود در حالی که `avg_bytes` مقدار `NULL` دارد.
- **روش بهتر (حفظ DDL و grain):** به جای `CREATE OR REPLACE TABLE`، از `TRUNCATE TABLE ...; INSERT INTO ... SELECT ...;` (پس از `schema.sql`) استفاده شود تا هم `PRIMARY KEY`ها و تایپ `INTEGER` پورت در `stg_network_logs` حفظ شوند و هم idempotency روی تکرار batch تضمین شود (یا در صورت مدل چند-batch، `DELETE WHERE batch_id = ...`).

```sql
-- اصلاح در sql/staging.sql برای حفظ INTEGER بودن port در raw/staging و حفظ PKهای schema.sql:
-- 1) در raw_network_logs: port در هر دو شاخه INTEGER بماند (مقدار نامعتبر quarantine در rejected_network_logs به‌صورت VARCHAR حفظ می‌شود)
TRY_CAST(port AS INTEGER) AS port
-- 2) به جای CREATE OR REPLACE TABLE از INSERT بعد از TRUNCATE روی جداول schema.sql استفاده شود.
```

### ج) [sql/analytics.sql](file:///C:/Users/bnajari23/.gemini/antigravity/scratch/task1_0926_validation_work/data-analyst/sql/analytics.sql)
- **کوئری ۱ (Top 5 error sources, L7-L13):** جمع از `mart_daily_network_stats`؛ استفاده از `ORDER BY total_error_events DESC, src_ip` برای شکستن تساوی قطعی خوب است. (توجه: اگر برای رتبه ۵ تساوی وجود داشته باشد، فقط ۵ مورد اول به ترتیب حروفچینی برگردانده می‌شوند.)
- **کوئری ۲ (Daily traffic ranking, L16-L25):** استفاده از `RANK() OVER (PARTITION BY event_date ORDER BY total_bytes DESC)` مطابق spec است. پیشنهاد: افزودن `NULLS LAST` (`ORDER BY total_bytes DESC NULLS LAST`) برای ایمنی در برابر مقادیر `NULL` احتمالی.
- **کوئری ۳ (Weekly trend, L28-L60):** ساخت `date_spine` با `generate_series` بین `MIN(event_date)` تا `MAX(event_date)` بسیار خوب است تا روزهای بدون رویداد حذف نشوند.
  - **نکته ظریف (Window boundary):** `ROWS BETWEEN 6 PRECEDING AND CURRENT ROW` برای ۶ روز اول (`2024-01-01` تا `2024-01-06`) میانگین را بر ۱ تا ۶ روز تقسیم می‌کند (trailing partial window)، در حالی که `metrics/definitions.yml` نوشته `denominator: 7 days`. این رفتار باید یا در مستندات به‌عنوان partial window در شروع بازه تصریح شود یا با `CASE WHEN COUNT(*) OVER (...) = 7` برای ۶ روز اول `NULL` برگرداند (flag trade-off!).
- **کوئری ۴ (Daily KPIs, L63-L72):** `SUM(total_bytes) * 1.0 / NULLIF(SUM(total_events), 0) AS avg_bytes_per_event`. در batch فعلی به‌دلیل imputation تمام `bytes`ها غیر-`NULL` هستند؛ اما از نظر تئوری اگر `NULL` در `stg_network_logs.bytes` وجود داشت، این فرمول با `AVG(bytes)` که در `definitions.yml` آمده (`denominator: COUNT(bytes) non-null`) فرق می‌کرد.
- **کوئری ۵ (Malicious share, L75-L81):** درست از `stg_network_logs` خوانده شده چون `label` در grain مارت نیست.

---

## ۳. بررسی [dashboards/app.py](file:///C:/Users/bnajari23/.gemini/antigravity/scratch/task1_0926_validation_work/data-analyst/dashboards/app.py)

### تحلیل تابع‌به‌تابع

1. **`load_data()`** ([L14-L21](file:///C:/Users/bnajari23/.gemini/antigravity/scratch/task1_0926_validation_work/data-analyst/dashboards/app.py#L14-L21))
   - **هدف:** بارگذاری cacheشده دو فایل Parquet و افزودن `event_date`، `hour` و `anomaly_label`.
   - **چرا انتخاب شده:** `@st.cache_data` از خواندن مکرر دیسک در تعاملات UI جلوگیری می‌کند.
   - **ایرادها:**
     - `pd.to_datetime(clean["timestamp"])` دو بار صدا زده شده (هزینه اضافی).
     - `clean["anomaly_type"].replace("", "benign")` از نظر معنایی نادرست است: ردیف‌هایی که `label == "malicious"` و `anomaly_type == ""` هستند (۴۴۳ ردیف در این دیتاست!) به‌اشتباه `"benign"` برچسب می‌خورند. بهتر است `"none"` یا `"unspecified"` نام‌گذاری شود و فیلتر جداگانه برای `label` هم اضافه شود.

2. **`filter_data(clean, start_date, end_date, protocols, statuses, anomalies)`** ([L24-L32](file:///C:/Users/bnajari23/.gemini/antigravity/scratch/task1_0926_validation_work/data-analyst/dashboards/app.py#L24-L32))
   - **هدف:** اعمال فیلترهای بازه تاریخ، پروتکل، وضعیت و نوع ناهنجاری روی جدول `clean`.
   - **چرا انتخاب شده:** جداسازی تابع فیلتر از `main()` امکان تست واحد آن را بدون نیاز به اجرای سرور Streamlit فراهم کرده است (در `test_regression_validation.py` تست شده).
   - **بهترین انتخاب؟** منطق فیلتر خالی (`anomalies == []` ← صفر ردیف) ایمن است، اما اگر `start_date > end_date` باشد هیچ هشداری نمی‌دهد و استفاده از ترکیب چند ماسک بدون `.copy()` روی خروجی کوچک مشکلی ندارد، اما استفاده از DuckDB یا پیش‌محاسبه اختیاری فقط در داده‌های خیلی بزرگ‌تر لازم می‌شود (برای ۹٬۳۸۲ ردیف، pandas بهترین انتخاب است).

3. **`main()`** ([L35-L104](file:///C:/Users/bnajari23/.gemini/antigravity/scratch/task1_0926_validation_work/data-analyst/dashboards/app.py#L35-L104))
   - **باگ واقعی در `date_input` (Lines 45-49):**
     اگر کاربر هنگام انتخاب بازه در UI فقط تاریخ شروع را کلیک کند یا بازه را پاک کند، `st.sidebar.date_input` یک tuple یک‌عضوی `(date,)` یا `()` برمی‌گرداند. شرط `len(date_range) == 2` غلط می‌شود، شاخه `else` مقدار `start_date = end_date = date_range` (یعنی خود `tuple`) را می‌گذارد و مقایسه `clean["event_date"] >= start_date` با **`TypeError`** کرش می‌کند!
   - **کاستی تحلیلی:** نبود نمایش/فیلتر `label` (`malicious_share`)، نبود date spine در نمودار روزانه `fig_daily` و نبود برچسب فارسی/واحد کامل در نمودارهای میله‌ای (`fig_proto`, `fig_status`, `fig_hour`).

```python
# اصلاح پیشنهادی در dashboards/app.py:
# 1) در load_data():
ts = pd.to_datetime(clean["timestamp"], utc=True)
clean["event_date"] = ts.dt.date
clean["hour"] = ts.dt.hour
clean["anomaly_label"] = clean["anomaly_type"].replace("", "unspecified")

# 2) در main() برای مدیریت ایمن tuple تک‌عضوی یا خالی st.date_input:
if isinstance(date_range, (tuple, list)):
    if len(date_range) == 2:
        start_date, end_date = date_range
    elif len(date_range) == 1:
        start_date = end_date = date_range[0]
    else:
        start_date, end_date = min_date, max_date
else:
    start_date = end_date = date_range
```

---

## ۴. بررسی نوت‌بوک‌ها (`notebooks/01` تا `04`)

بررسی metadata فایل‌های `.ipynb` نشان می‌دهد هر ۴ نوت‌بوک به‌ترتیب از cell 1 تا انتها اجرا شده‌اند و هیچ خروجی `error` ندارند. با این حال موارد زیر قابل بهبود است:

- **ساختار روایی (همه نوت‌بوک‌ها):** هر ۴ نوت‌بوک فقط یک سلول Markdown در ابتدا دارند (عنوان) و بین سلول‌های کد هیچ توضیح تفسیری/روایی مطابق استاندارد `CANDIDATE_TASK_SPEC.md` (`with clear markdown narrative`) نیست.
- **[01_profiling_cleaning.ipynb](file:///C:/Users/bnajari23/.gemini/antigravity/scratch/task1_0926_validation_work/data-analyst/notebooks/01_profiling_cleaning.ipynb):**
  - در Cell 1 تابع `build_scorecard` import شده اما استفاده نمی‌شود؛ `enforce_stop_condition` به‌جای Cell 1 در Cell 7 import شده است.
  - در Cell 5، `pd.to_numeric(..., errors="coerce")` تعداد پورت‌ها و byteهای غیرعددی (`abc`) را مخفی می‌کند و گزارش نمی‌دهد.
- **[02_kpi_analysis.ipynb](file:///C:/Users/bnajari23/.gemini/antigravity/scratch/task1_0926_validation_work/data-analyst/notebooks/02_kpi_analysis.ipynb):**
  - در Cell 2 دستور `sql.split(";")` شکننده است (اگر در کامنت `;` باشد می‌شکند) و `except Exception` خطای SQL واقعی را با پیام `"executed (no result set)"` می‌پوشاند!
  - در Cellهای 4 تا 6 کوئری‌های `analytics.sql` دوباره به‌صورت دستی تکرار شده‌اند (تخطی از single source of truth).
- **[03_segmentation_trends.ipynb](file:///C:/Users/bnajari23/.gemini/antigravity/scratch/task1_0926_validation_work/data-analyst/notebooks/03_segmentation_trends.ipynb):**
  - **مرتب‌سازی اشتباه روز هفته (Cell 3):** `weekday = clean.groupby("weekday").size()` روزهای هفته را الفبایی مرتب می‌کند (Friday, Monday, ...).
  - **نام‌گذاری گمراه‌کننده و نبود Effect Size / CI (Cell 11):** عبارت `"Cliff-like median ratio:"` نسبت میانه‌ها (`mal.median() / ben.median()`) را چاپ می‌کند که Cliff's delta نیست! همچنین هیچ effect size واقعی (مثل rank-biserial correlation یا Cliff's delta و Cramér's V)، هیچ confidence interval و هیچ اصلاح آزمون چندگانه (Holm/Bonferroni روی ۴ نوع ناهنجاری) محاسبه نشده است.
  - **تداخل برچسب‌های محور X (Cell 13):** `daily_sorted["event_date"].astype(str)` با ۳۶۶ تاریخ باعث هم‌پوشانی کامل لیبل‌های محور افقی می‌شود.
- **[04_dashboard_reporting.ipynb](file:///C:/Users/bnajari23/.gemini/antigravity/scratch/task1_0926_validation_work/data-analyst/notebooks/04_dashboard_reporting.ipynb):**
  - **نبود date spine در `daily_trend.png` (Cell 2):** اگر روزی بدون رویداد وجود داشته باشد، `rolling(7)` روی ردیف‌های بعدی اشتباه حساب می‌شود و axis تاریخ به‌صورت رشته ۳۶۶تایی روی هم می‌افتد.
  - **فقدان پایه مقایسه `benign` در `anomaly_bytes.png` (Cell 6):** فیلتر `clean["anomaly_type"] != ""` گروه `benign` را حذف می‌کند، در حالی که هدف مقایسه با ترافیک عادی است.
  - **کد تکراری `port_bucket` (Cell 4):** منطق دسته‌بندی پورت بین نوت‌بوک ۰۳ و ۰۴ تکرار شده است.

---

## ۵. بررسی تست‌ها (`tests/`)

### نتیجه اجرای واقعی در محیط فعلی
در اجرای `pytest` روی محیط محلی (Python 3.13.15، چون `.venv` با uv روی Python 3.11 سیستم مبدأ ساخته شده و قابل اجرا نبود):
- [tests/test_cleaning.py](file:///C:/Users/bnajari23/.gemini/antigravity/scratch/task1_0926_validation_work/data-analyst/tests/test_cleaning.py): **۱۱ تست PASS**، و **۱ تست FAIL** (`test_atomic_write_outputs`) به‌دلیل نبود پکیج `pyarrow` در Python سیستم.
- [tests/test_integration.py](file:///C:/Users/bnajari23/.gemini/antigravity/scratch/task1_0926_validation_work/data-analyst/tests/test_integration.py) و [tests/test_regression_validation.py](file:///C:/Users/bnajari23/.gemini/antigravity/scratch/task1_0926_validation_work/data-analyst/tests/test_regression_validation.py): در مرحله collection به‌دلیل نبود `duckdb` و `plotly` در Python سیستم خطای `ModuleNotFoundError` دادند. (طبق لاگ قبلی موجود در `audit_results/05_execution_logs/pytest_final.log` در محیط مبدأ هر ۳۲ تست پاس شده بودند، اما در این محیط قابل تأیید مجدد کامل نیستند.)

### ارزیابی کیفیت و خلأهای پوشش تست
- **نقاط قوت:** تست دقیق مرز ۵٪ (`4.99%`, `5.00%`, `5.01%`)، تطبیق تک‌تک گروه‌های `mart_daily_network_stats` بین DuckDB و pandas (`test_sql_per_group`)، و بررسی مقادیر واقعی دیتاست (`9,382` و `918`).
- **خلأهای پوشش تست (تست‌هایی که پیشنهاد می‌شود اضافه شوند):**
  1. تست deduplication وقتی پورت با صفر ابتدایی است (`"080"` در برابر `"80"`).
  2. تست `None`/`np.nan` در ستون `bytes` ورودی به `clean_data`.
  3. تست میانه زوج با مقدار `.5` و برابری `sum(imputed bytes)` با `metrics["imputed_bytes"]`.
  4. تست نوع داده `INTEGER` برای `stg_network_logs.port` در DuckDB (که فعلاً `DOUBLE` است و کشف نشده!).
  5. تست `dashboards.app` برای tuple تک‌عضوی `date_input`.

---

## ۶. بررسی گزارش‌ها (`reports/`)

1. **[reports/data_quality_report.md](file:///C:/Users/bnajari23/.gemini/antigravity/scratch/task1_0926_validation_work/data-analyst/reports/data_quality_report.md):**
   - شفاف، دقیق و دارای تفکیک occurrence در برابر primary reason و سنجش اثر بایتی.
   - **دو نکته کوچک:** در بخش ۳ (خط ۲۵-۳۴)، `INVALID_BYTES` از فهرست ۷گانه اولویت قوانین جا افتاده (هرچند در `cleaning.py` وجود دارد و در این batch صفر بوده است)؛ و در جدول scorecard، مقدار `affected_bytes` برای `NEGATIVE_BYTES` منفی (`-251,354`) درج شده بدون توضیح علامت منفی.
2. **[reports/analysis_summary.md](file:///C:/Users/bnajari23/.gemini/antigravity/scratch/task1_0926_validation_work/data-analyst/reports/analysis_summary.md) و [reports/executive_summary.md](file:///C:/Users/bnajari23/.gemini/antigravity/scratch/task1_0926_validation_work/data-analyst/reports/executive_summary.md):**
   - خلاصه اجرایی واقعاً یک‌صفحه‌ای، غیرفنی و با اعداد مستند است؛ یافته کلیدی یکتا بودن `src_ip` (۹۹.۵۵٪) و ناهماهنگی `label`/`anomaly_type` صادقانه گزارش شده‌اند.
   - **ناهماهنگی کوچک عددی:** `analysis_summary.md` و `executive_summary.md` به درستی `232` وضعیت `UNKNOWN` در داده clean را گزارش می‌کنند، اما `recommendations.md` (خط ۱۲) عدد `234` (تعداد خام) را در کنار `918` ردیف قرنطینه‌شده نوشته بدون تفکیک خام در برابر تمیز.
3. **[reports/recommendations.md](file:///C:/Users/bnajari23/.gemini/antigravity/scratch/task1_0926_validation_work/data-analyst/reports/recommendations.md) و [reports/metric_governance.md](file:///C:/Users/bnajari23/.gemini/antigravity/scratch/task1_0926_validation_work/data-analyst/reports/metric_governance.md):**
   - پوشش کامل Part 5 (توصیه‌ها با trade-off، جدول SLA و assumption register).
4. **[reports/final_implementation_report.md](file:///C:/Users/bnajari23/.gemini/antigravity/scratch/task1_0926_validation_work/data-analyst/reports/final_implementation_report.md):**
   - **اطلاعات قدیمی (Stale):** خط ۶۸ تعداد تست‌ها را `18` نوشته (در حالی که ۳۲ تست در ۳ فایل وجود دارد) و خط ۱۳۰ مسیر محلی ویندوز (`E:\freelancer\stinace\task1_0926_reviewed\data-analyst`) را hardcode کرده است که با قاعده مسیرهای portable در تضاد است.

---

## ۷. بررسی لایه معنایی (`metrics/`)

- **[metrics/definitions.yml](file:///C:/Users/bnajari23/.gemini/antigravity/scratch/task1_0926_validation_work/data-analyst/metrics/definitions.yml):**
  - تعریف ۸ متریک اصلی با grain، فرمول، نحوه برخورد با `NULL` و هشدارها بسیار روشن است.
  - **دو ناهماهنگی با SQL:**
    1. `avg_bytes` می‌گوید `denominator: COUNT(bytes) non-null events` و `caveats: not the same as total_bytes / total_events when bytes are missing`؛ اما `sql/analytics.sql` (خط ۶۷) آن را `SUM(total_bytes) * 1.0 / NULLIF(SUM(total_events), 0)` محاسبه کرده و خود `mart_daily_network_stats` ستون `non_null_bytes_count` را ذخیره نکرده است (البته به‌دلیل imputation در این دیتاست نتیجه یکسان است).
    2. `moving_avg_7d_events` می‌گوید `denominator: 7 days, including zero-event days`، اما `examples.sql` و `analytics.sql` در ۶ روز اول مخرج ۱ تا ۶ دارند.
- **[metrics/examples.sql](file:///C:/Users/bnajari23/.gemini/antigravity/scratch/task1_0926_validation_work/data-analyst/metrics/examples.sql):**
  - سه کوئری نمونه استاندارد و قابل اجرا روی DuckDB دارد؛ پیشنهاد می‌شود یک مثال هم برای `error_rate` در سطح سگمنت (`protocol`/`port_bucket`) با توضیح عدم ترکیب `raw` و `mart` اضافه شود.
