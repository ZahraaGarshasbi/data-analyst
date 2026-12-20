# Evaluation Prompt: Network Traffic Analytics & Reporting Project

## Role
You are a senior code reviewer and data analytics mentor. Evaluate the provided project code and suggest concrete improvements. For every function and module, explain WHY it was used and whether it is the best choice. Point out bugs, risks, performance issues, and style problems. Keep changes minimal and aligned with the spec.

## Project root
E:\freelancer\stinace\task1_0926_validation_work\data-analyst

## File tree
```
.gitignore
CANDIDATE_TASK_SPEC.md
dashboards/app.py
data/clean_network_logs.parquet
data/cleaning.py
data/quarantine_logs.parquet
DATA_DICTIONARY.md
metrics/definitions.yml
metrics/examples.sql
network_logs_dirty.csv
notebooks/01_profiling_cleaning.ipynb
notebooks/02_kpi_analysis.ipynb
notebooks/03_segmentation_trends.ipynb
notebooks/04_dashboard_reporting.ipynb
README.md
reports/.gitkeep
reports/analysis_summary.md
reports/data_quality_report.md
reports/executive_summary.md
reports/figures/anomaly_bytes.png
reports/figures/daily_events.png
reports/figures/daily_trend.png
reports/figures/heatmap_hour_weekday.png
reports/figures/protocol_port.png
reports/figures/status.png
reports/figures/top_sources.png
reports/final_implementation_report.md
reports/metric_governance.md
reports/recommendations.md
requirements-dev.txt
requirements.txt
sql/analytics.sql
sql/schema.sql
sql/staging.sql
tests/test_cleaning.py
tests/test_integration.py
tests/test_regression_validation.py
```

## Evaluation instructions
1. Read the spec (CANDIDATE_TASK_SPEC.md) and data dictionary first.
2. Review each file in the order: data/cleaning.py -> sql/* -> dashboards/app.py -> notebooks -> tests -> reports -> metrics.
3. For each function, state its purpose, why it was chosen, and a better alternative if any.
4. Check correctness of cleaning rules, STOP threshold boundary, atomic writes, SQL grains, and dashboard filters.
5. Suggest improvements with exact code snippets and file paths.
6. Do not change mandatory behavior silently; flag trade-offs.

## Binary files (not inlined)
- data/clean_network_logs.parquet, data/quarantine_logs.parquet
- reports/figures/*.png
- network_logs_dirty.csv (10,300 rows; first 5 lines below)
```
timestamp,src_ip,dst_ip,port,bytes,protocol,status,label,anomaly_type
2024-05-31 10:46:50,223.243.76.173,67.185.25.227,993,5398309,SSH,SUCCESS,benign,
2024-09-14 20:56:20,192.168.111.161,130.139.125.61,22025,1761148,HTTPS,ERROR,benign,
2024-09-02 18:01:25,192.168.140.105,74.42.200.38,3216,6963727,TCP,REFUSED,benign,
2024-06-18 07:59:20,59.90.53.140,171.197.54.33,59672,7373410,TCP,RESET,benign,
```

## Source files

### CANDIDATE_TASK_SPEC.md
```
# Candidate Task Specification: Network Traffic Analytics & Reporting

## Overview

This document specifies the complete requirements for the **Data Analyst (Mid/Senior)** take-home assignment. You are expected to turn raw, dirty network logs into a trustworthy analytics layer, answer business questions with SQL and rigorous descriptive/diagnostic analysis, and communicate findings to non-technical stakeholders through clear reports and a dashboard.

This is an **analytics** role: you are evaluated on **data quality, SQL, descriptive and diagnostic insight, visualization, and stakeholder communication** — **not** on building ML models, MLOps services, or production pipelines.

---

## 1. Project Goal

Deliver an **analysis and reporting** product for network traffic that demonstrates:

- **Data Profiling & Quality Reporting** — measure and document the data's quality issues and their business impact
- **SQL Analytics Layer** — a clean, queryable `staging → analytics mart` model with documented metric definitions
- **Descriptive & Diagnostic Analysis** — KPIs, trends, seasonality, and segment behavior that explain *what happened and why*
- **Visualization & Reporting** — publication-quality charts, a dashboard, and an executive summary
- **Decision Support** — actionable recommendations, trade-offs, and metric governance (Senior)

**Time Budget:** Mid-level **4–6 hours**; Senior **6–8 hours**  
**Deadline:** 3–5 business days  
**Primary Language:** Python (pandas, numpy) + SQL (DuckDB or SQLite; PostgreSQL optional)  
**Delivery:** Git Repository + SQL + Jupyter Notebooks + Reports

**Levels:** Parts 1–4 define the **Mid-level bar**. Senior candidates must also complete Parts 5–6 (decision support, metric governance, and a self-service semantic layer) and are evaluated on analytical rigor, business framing, and defensibility of conclusions.

---

## 2. Dataset

**Files Provided:**
- `network_logs_dirty.csv` — 10,300 raw network logs with quality issues
- `DATA_DICTIONARY.md` — Schema, cleaning rules, allowed ranges, mart definition, required queries

**Target Context:** `label` (`benign` vs `malicious`, ~5–10% malicious) and `anomaly_type` (`port_scan`, `ddos`, `brute_force`, `data_exfil`) describe **security-relevant traffic**. Use them to *segment and characterize* traffic — this is a **descriptive/diagnostic** task, **not** a predictive modeling task.

**Challenge:** The dataset has data quality issues (duplicates, invalid timestamps, invalid IPs/ports, negative bytes, missing values, NULL status). You must handle these as part of your analysis and **report their impact** on your conclusions.

**Data Quality Issues (Injected):**
- ~2.8% duplicate records (by `timestamp + src_ip + dst_ip + port`)
- ~1.8% invalid timestamps, ~1.0% out-of-range timestamps (outside 2024)
- ~1.6% invalid IPs, ~1.2% invalid ports
- ~0.5% negative bytes, ~2.3% NULL status, ~4.4% missing values

> ⚠️ **Analyst's mandate:** *Measure before you trust.* Every metric in your analysis must rest on a documented cleaning decision, and you must state how many records (and how much traffic volume) each decision affected.

---

## 3. Implementation Requirements

### Part 1: Data Profiling & Quality Report

**Requirements:**
- Profile the raw file **before** cleaning: row count, column dtypes, null rates, distinct counts, ranges, and a per-column issue inventory.
- Implement the cleaning policy from `DATA_DICTIONARY.md` in `data/cleaning.py`:
  - quarantine invalid/missing required fields, invalid IPs/ports, negative bytes, duplicates
  - impute `bytes` NULLs with the batch median; set empty `status` to `UNKNOWN`
- Produce a **Data Quality Scorecard**: for each issue, the count, rate, records quarantined, and the **share of total bytes affected** (i.e., business impact, not just row impact).
- State the **pipeline stop condition** outcome: if >5% of records have invalid/missing timestamps → STOP (document whether the provided file triggers it).

**Deliverables:**
- `notebooks/01_profiling_cleaning.ipynb` — Profiling + cleaning + scorecard
- `data/clean_network_logs.parquet` — Cleaned dataset
- `data/quarantine_logs.parquet` — Quarantined records with `rejection_reason`
- `reports/data_quality_report.md` — Scorecard, cleaning rationale, and impact on downstream metrics

### Part 2: SQL Analytics Layer

**Requirements:**
- Load cleaned data into a database (**DuckDB** recommended for zero-setup analytics; SQLite or PostgreSQL acceptable — document the trade-off).
- Build the model `raw → staging → analytics mart` using **SQL**:
  - `stg_network_logs` — cleaned, typed, one row per event
  - `mart_daily_network_stats` — daily aggregation per `src_ip` per `DATA_DICTIONARY.md`
    (`total_events`, `total_bytes`, `avg_bytes`, `error_events`)
- Implement the **required analytical queries** from `DATA_DICTIONARY.md`:
  1. **Top 5 error sources** (`src_ip`, `total_error_events`, ordered desc)
  2. **Daily traffic ranking** (`event_date`, `src_ip`, `total_bytes`, `daily_rank` via `RANK()`/`DENSE_RANK()`)
  3. **Weekly trend** (7-day moving average of `total_events`) — bonus
- Document **metric definitions** (what counts as an "error event", how `avg_bytes` treats NULLs, etc.).

**Deliverables:**
- `sql/schema.sql` — Table/DDL definitions
- `sql/staging.sql` — Cleaning/staging transformations
- `sql/analytics.sql` — Required analytical queries
- `notebooks/02_kpi_analysis.ipynb` — Runs the SQL and presents results

### Part 3: Descriptive & Diagnostic Analysis

**Requirements:**
- Define and compute **core KPIs** at daily level: total events, total bytes, avg bytes/event, error rate, distinct source IPs, and (where usable) malicious share.
- **Trends & seasonality:** hourly/daily/weekly patterns; identify peaks and troughs; comment on weekday vs weekend behavior.
- **Segment profiling:** break traffic down by `protocol`, `port` (and port ranges/buckets), and `status`; identify the top talkers and error-heavy segments.
- **Diagnostic analysis:** for each `anomaly_type`, characterize what distinguishes it (bytes distribution, dominant ports/protocols, error status mix) and quantify how it differs from benign traffic.
- **Statistical soundness:** use confidence intervals or simple hypothesis tests (e.g., chi-square, t-test) where you claim a difference is meaningful; note when samples are too small to conclude.

> **Data caveat (state it explicitly):** in this dataset `src_ip` is effectively unique per row and labels may be generated independently of the observable features. If you find that behavior-based segmentation is degenerate or that labels carry no learnable signal, **report it as a finding** — that is a valid (and valued) analytical result.

**Deliverables:**
- `notebooks/03_segmentation_trends.ipynb` — Trends, segments, anomaly profiles
- `reports/analysis_summary.md` — Key findings with embedded visualizations

### Part 4: Reporting & Visualization

**Requirements:**
- **Publication-quality charts** (titles, axis labels, units, legends, readable scales).
- A **dashboard** (Streamlit recommended; a static HTML/Plotly export is acceptable) exposing the headline KPIs and at least two interactive filters.
- A **one-page executive summary** for non-technical leadership: the 3–5 findings that matter, with the numbers to back them.

**Deliverables:**
- `notebooks/04_dashboard_reporting.ipynb` — Chart generation + export
- `dashboards/app.py` — Dashboard (runnable with `streamlit run dashboards/app.py`)
- `reports/executive_summary.md` — 1-page, non-technical
- `reports/analysis_summary.md` — Full technical findings (max 8 pages)

### Part 5: Decision Support & Metric Governance *(Senior; optional bonus for Mid)*

**Requirements:**
- **Actionable recommendations:** for the top 2–3 findings, propose a concrete action, the expected impact, and the trade-offs/risks.
- **Data-quality SLAs & monitoring plan:** which quality dimensions to monitor in production, alert thresholds, and how regressions would be detected.
- **Metric governance:** a single source of truth for KPI definitions, owners, and known limitations.
- **Assumption & limitation register:** what could invalidate your conclusions.

**Deliverables:**
- `reports/recommendations.md` — Findings → actions → impact → trade-offs
- `reports/metric_governance.md` — KPI definitions, SLAs, monitoring plan, limitations

### Part 6: Self-Service / Semantic Layer *(Senior; optional bonus for Mid)*

**Requirements:**
- Package the analysis as a **reusable metrics layer** so others can query it safely:
  - parameterized metric definitions (e.g. `metrics/definitions.yml` or `.sql`)
  - a documented schema for consumers, with example queries
  - guardrails (what NOT to do: e.g., mixing raw and mart grains)

**Deliverables:**
- `metrics/definitions.yml` — Metric definitions + grain documentation
- `metrics/examples.sql` — Example consumer queries
- `README.md` section documenting the semantic layer

---

## 4. Required Deliverables

Your Git repository must contain:

### Code, SQL & Notebooks
```
data-analyst/
├── data/
│   ├── cleaning.py               # Starter stub (implement)
│   ├── clean_network_logs.parquet
│   └── quarantine_logs.parquet
├── sql/
│   ├── schema.sql                # Starter stub (implement)
│   ├── staging.sql               # Starter stub (implement)
│   └── analytics.sql             # Starter stub (implement)
├── notebooks/
│   ├── 01_profiling_cleaning.ipynb
│   ├── 02_kpi_analysis.ipynb
│   ├── 03_segmentation_trends.ipynb
│   └── 04_dashboard_reporting.ipynb
├── dashboards/
│   └── app.py                    # Starter stub (implement)
├── metrics/                      # Senior: semantic layer
│   ├── definitions.yml
│   └── examples.sql
├── reports/
│   ├── data_quality_report.md
│   ├── analysis_summary.md
│   ├── executive_summary.md
│   ├── recommendations.md        # Senior
│   └── metric_governance.md      # Senior
├── requirements.txt
├── requirements-dev.txt
└── README.md
```

### Documentation Standards
- All notebooks: **executable end-to-end** (01 → 04) with clear markdown narrative
- Code: modular, reusable functions in `data/` with docstrings
- SQL: readable, commented, single source of truth for transformations
- Visualizations: self-explanatory, with units and titles
- Statistical claims: supported by a test/interval, or explicitly flagged as exploratory

---

## 5. Acceptance Criteria

- [ ] **Profiling** inventories every documented quality issue with counts and rates
- [ ] **Cleaning** follows `DATA_DICTIONARY.md` and is documented with rationale
- [ ] **DQ scorecard** quantifies impact (rows *and* bytes affected)
- [ ] **SQL layer** builds a clean staging table and the daily mart per spec
- [ ] **Required queries** (top error sources, daily ranking, weekly trend) return correct results
- [ ] **KPIs & trends** are defined, computed, and visualized
- [ ] **Segmentation/diagnostic** analysis characterizes anomaly types vs benign
- [ ] **Dashboard** runs and exposes headline KPIs with filters
- [ ] **Executive summary** is 1 page and non-technical
- [ ] **Notebooks** run end-to-end without errors
- [ ] **Code/SQL** is modular, documented, and reproducible

**Senior extension (Senior candidates only):**

- [ ] Recommendations are specific, with expected impact and trade-offs
- [ ] Data-quality SLAs and a monitoring plan are defined
- [ ] KPI metric governance and a limitations register exist
- [ ] A reusable semantic/metrics layer is provided and documented

---

## 6. Evaluation Rubric (100 Points)

| Criterion | Points |
|-----------|--------|
| Data Cleaning & Data-Quality Reporting | 15 |
| SQL Analytics & Query Quality | 20 |
| Descriptive & Diagnostic Analysis | 20 |
| Visualization, Dashboard & Reporting | 15 |
| Business Insight & Stakeholder Communication | 15 |
| Reproducibility, Documentation & Code Quality | 10 |
| Technical Explanation & Code Ownership | 5 |

**Minimum Thresholds (must score ≥50% on each):**
- Data Cleaning & Data-Quality Reporting
- SQL Analytics & Query Quality
- Descriptive & Diagnostic Analysis

**Level calibration:**

| Level | Requirement |
|---|---|
| **Mid-level** | Overall ≥60; ≥50% on the three minimum-threshold criteria; Parts 1–4 complete (profiling/cleaning, SQL layer, descriptive analysis, reporting). Senior parts optional/bonus. |
| **Senior** | Overall ≥75; ≥50% on all criteria; complete Parts 5–6 with business framing, governance, a semantic layer, and defensible conclusions. |

---

## 7. Technical Session (Post-Submission)

**40-minute review:**
- 8 min: Data profiling & cleaning walkthrough (decisions and their impact)
- 8 min: SQL layer & metric definitions
- 8 min: Key findings — trends, segments, anomaly profiles
- 8 min: Business framing & recommendations
- 8 min: Q&A

**Scenarios to discuss:**
- A stakeholder disputes your top finding — how do you defend or revise it?
- The numbers changed after a pipeline re-run — why, and how would you prevent it?
- Leadership wants a single "network health" KPI — how do you define it and what are the pitfalls?
- A new data-quality issue appears next month — how would you catch and communicate it?

---

## 8. Important Notes

- **No ML modeling or MLOps required** — this is an analytics, SQL, and communication task.
- **Jupyter notebooks + SQL + reports** are the primary deliverables.
- **Trustworthy data first:** an analyst who reports confidently on uncleaned data fails, even with pretty charts.
- **Business translation** is a core competency being evaluated.
- **Mid-level:** complete the core analysis (profiling/cleaning, SQL, descriptive analysis, reporting) with sound definitions.
- **Senior:** add decision support, governance, and a reusable semantic layer.
- **AI assistance allowed** but you must understand and explain all code and analysis.

---

## 9. Submission

- Submit Git repository URL
- Submit at least **1 business day before** the technical session
- The CSV is included in this package for local use; do **not** commit it to your submission repository.
- All notebooks must run sequentially (01 → 04)

---

**Good Luck!** 📊🔎
```

### DATA_DICTIONARY.md
```
# Data Dictionary: network_logs_dirty.csv

## File Metadata
| Property | Value |
|----------|-------|
| **File Name** | `network_logs_dirty.csv` |
| **Format** | CSV |
| **Encoding** | UTF-8 |
| **Delimiter** | Comma (`,`) |
| **Timezone** | UTC |
| **Total Records** | 10,300 (including ~300 duplicates) |
| **Unique Records (est.)** | ~10,000 |
| **Header Row** | Yes |

---

## Schema

| Column | Type | Required | Description | Constraints / Valid Values |
|--------|------|----------|-------------|----------------------------|
| `timestamp` | STRING (datetime) | ✅ Yes | Event timestamp in UTC | Must parse as `YYYY-MM-DD HH:MM:SS`; must fall within **2024-01-01 00:00:00** to **2024-12-31 23:59:59** (inclusive) |
| `src_ip` | STRING (IPv4) | ✅ Yes | Source IP address | Valid IPv4 address (e.g., `192.168.1.1`, `10.0.0.1`, `8.8.8.8`) |
| `dst_ip` | STRING (IPv4) | ✅ Yes | Destination IP address | Valid IPv4 address |
| `port` | INTEGER | ✅ Yes | Destination port | Range: **1 – 65535** |
| `bytes` | INTEGER | No | Data volume transferred (bytes) | Must be **≥ 0** if present; `NULL`/empty allowed |
| `protocol` | STRING | No | Communication protocol | Observed: `TCP`, `UDP`, `ICMP`, `HTTP`, `HTTPS`, `DNS`, `SSH`, `FTP`, `ICMP` |
| `status` | STRING | No | Connection status | Observed: `SUCCESS`, `TIMEOUT`, `RESET`, `REFUSED`, `UNREACHABLE`, `ERROR`, `UNKNOWN` (after cleaning), empty/`NULL` |
| `label` | STRING | No | Traffic classification | `benign`, `malicious` |
| `anomaly_type` | STRING | No | Type of anomaly (if malicious) | `port_scan`, `ddos`, `brute_force`, `data_exfil`, empty |

---

## Data Contract Rules (from assignment)

1. **Timestamp** must be valid UTC and within allowed range: **2024-01-01 00:00:00 → 2024-12-31 23:59:59**
2. **Composite key for deduplication**: `timestamp + src_ip + dst_ip + port`
3. `bytes` can be `NULL` but **never negative**
4. Empty `status` → set to `UNKNOWN` (not an error event)
5. Records with missing/invalid required fields (`timestamp`, `src_ip`, `dst_ip`, `port`) → **Quarantine**
6. **Pipeline stop condition**: If >5% of input records have invalid/missing timestamps → STOP

---

## Known Data Quality Issues (Injected)

| Issue | Approx. Count | Rate | Example Values |
|-------|---------------|------|----------------|
| **Duplicate records** (by composite key) | ~288 | ~2.8% | Exact copies of valid rows |
| **Missing timestamp** | ~190 | ~1.8% | Empty string, `not-a-timestamp`, `2024-02-30 12:00:00`, `2024/01/01 12:00:00`, `01-01-2024 12:00:00` |
| **Out-of-range timestamp** | ~100 | ~1.0% | `2019-05-16`, `2021-01-09`, `2029-01-01`, `2030-05-01`, `2033-04-29` |
| **Missing src_ip / dst_ip** | ~166 | ~1.6% | Empty string, `not.an.ip`, `192.168.1` (incomplete) |
| **Invalid IP format** | ~166 | ~1.6% | `999.999.999.999`, `300.200.100.50`, `192.168.1.256` |
| **Invalid port** | ~125 | ~1.2% | `-1`, `0`, `65536`, `99999`, `abc`, empty |
| **Negative bytes** | ~50 | ~0.5% | `-7461`, `-359`, `-5290`, `-9776`, `-4166` |
| **NULL/empty status** | ~234 | ~2.3% | Empty string |
| **Missing bytes** | ~454 (across cols) | ~4.4% | Empty string |
| **Other malformed** | Various | — | `not-a-timestamp`, `abc` in port, `192.168.1.256`, `999.999.999.999` |

> **Note**: Total invalid + out-of-range timestamps = ~290 (2.8%) — **below the 5% pipeline stop threshold**.

---

## Cleaning Policy (Per Assignment)

| Condition | Action |
|-----------|--------|
| Invalid timestamp | Quarantine (`INVALID_TIMESTAMP`) |
| Timestamp out of range | Quarantine (`TIMESTAMP_OUT_OF_RANGE`) |
| Missing `src_ip` or `dst_ip` | Quarantine (`MISSING_REQUIRED_FIELD`) |
| Invalid IP format | Quarantine (`INVALID_IP`) |
| Invalid port | Quarantine (`INVALID_PORT`) |
| `bytes` = NULL/empty | Replace with **batch median** (non-negative) |
| `bytes` < 0 | Quarantine (`NEGATIVE_BYTES`) |
| `status` = NULL/empty | Set to `UNKNOWN` |
| Duplicate (by composite key) | Keep **1** (deterministic), quarantine rest (`DUPLICATE_RECORD`) |

---

## Aggregation Logic (Daily, per `src_ip`)

| Output Column | Calculation |
|---------------|-------------|
| `event_date` | `DATE(timestamp)` in UTC |
| `src_ip` | Group by |
| `total_events` | `COUNT(*)` |
| `total_bytes` | `SUM(bytes)` (NULLs ignored) |
| `avg_bytes` | `AVG(bytes)` (NULLs ignored) |
| `error_events` | `COUNT(*) WHERE status IN ('TIMEOUT', 'RESET')` — `UNKNOWN` excluded |

---

## Error Event Definition
- `status` ∈ (`TIMEOUT`, `RESET`) → **Error Event**
- `status` = `UNKNOWN` → **NOT** an error event

---

## Idempotency Keys

| Layer | Unique Constraint / Upsert Key |
|-------|-------------------------------|
| `raw_network_logs` | `batch_id` (file hash) — prevent re-insert of same batch |
| `stg_network_logs` | `batch_id` + composite key — re-run produces identical results |
| `rejected_network_logs` | `batch_id` + `source_record_id` — no duplicate quarantine rows |
| `mart_daily_network_stats` | `event_date` + `src_ip` — upsert on re-run |

---

## Analytical Queries (Required)

1. **Top 5 Error Sources**: `src_ip`, `total_error_events` from mart, ordered desc, limit 5
2. **Daily Traffic Ranking**: `event_date`, `src_ip`, `total_bytes`, `daily_rank` using `RANK()` or `DENSE_RANK()` partition by `event_date` order by `total_bytes` desc
3. **Weekly Trend (Optional)**: 7-day moving average of `total_events` per day
```

### README.md
```
# Network Traffic Analytics & Reporting

Analytics and reporting project for network traffic. Focus on data quality, SQL, descriptive and diagnostic analysis, visualization, and stakeholder communication.

## Prerequisites

- Python 3.10+ (tested with 3.11.15)
- The provided `network_logs_dirty.csv` (not committed to the repository)

## Setup

```bash
cd data-analyst
python -m venv .venv
.venv/Scripts/activate   # Windows
# source .venv/bin/activate  # macOS/Linux
pip install -r requirements.txt -r requirements-dev.txt
```

## Run the data pipeline

```bash
python -c "from pathlib import Path; import sys; sys.path.insert(0, '.'); from data.cleaning import load_raw, compute_batch_id, clean_data, write_outputs; r=load_raw(Path('network_logs_dirty.csv')); b=compute_batch_id(Path('network_logs_dirty.csv')); c,q,s,m=clean_data(r, batch_id=b); write_outputs(c,q,Path('data/clean_network_logs.parquet'),Path('data/quarantine_logs.parquet')); print(m)"
```

Or run notebook 01 end to end, which does the same and writes both Parquet files.

## Run SQL

```bash
# From the project root, in Python:
python -c "import duckdb; con=duckdb.connect(); [con.execute(open(f'sql/{f}').read()) for f in ['schema.sql','staging.sql','analytics.sql']]; print('SQL OK')"
```

## Run notebooks in order

```bash
jupyter nbconvert --execute --to notebook --inplace notebooks/01_profiling_cleaning.ipynb
jupyter nbconvert --execute --to notebook --inplace notebooks/02_kpi_analysis.ipynb
jupyter nbconvert --execute --to notebook --inplace notebooks/03_segmentation_trends.ipynb
jupyter nbconvert --execute --to notebook --inplace notebooks/04_dashboard_reporting.ipynb
```

## Run the dashboard

```bash
streamlit run dashboards/app.py
```

Open http://127.0.0.1:8501. Health endpoint: http://127.0.0.1:8501/_stcore/health

## Run tests

```bash
pytest -q
```

## Outputs

- `data/clean_network_logs.parquet` — 9,382 clean events
- `data/quarantine_logs.parquet` — 918 quarantined events with `rejection_reason`
- `reports/data_quality_report.md` — scorecard and cleaning rationale
- `reports/analysis_summary.md` — technical findings
- `reports/executive_summary.md` — one-page non-technical summary
- `reports/recommendations.md` — actions and trade-offs
- `reports/metric_governance.md` — KPI governance and SLAs
- `reports/figures/*.png` — exported charts

## Semantic layer

The reusable metric layer lives in `metrics/`:

- `metrics/definitions.yml` — metric names, grain, formulas, filters, caveats
- `metrics/examples.sql` — example consumer queries

Guardrails:

- Use the mart (`mart_daily_network_stats`) for daily KPIs; do not recompute from raw.
- Use the official error definition: TIMEOUT and RESET only.
- Keep UTC dates.
- Do not mix raw and mart grains in one query.
- Report quarantine impact when presenting any KPI.
- Treat `malicious_share` as descriptive because label quality is uncertain.

## Reproducibility

- `source_record_id` is the 1-based physical row number from the raw CSV.
- `batch_id` is the SHA-256 hash of the raw input file.
- Deduplication keeps the row with the smallest `source_record_id`.
- Both Parquet files are written to temporary files, validated, then published.
- Reruns are idempotent: the same input file produces the same outputs.
- The raw CSV is never committed (see `.gitignore`).

## Key results

- Input rows: 10,300; clean: 9,382; quarantined: 918
- Median bytes for imputation: 5,187,972
- Imputed bytes rows: 35
- Combined timestamp issue rate: 2.82% (STOP not triggered)
- Overall error rate: 32.54%
- Malicious share: 4.86%
```

### requirements.txt
```
# Core dependencies
pandas==2.2.0
numpy==1.26.0
scipy==1.12.0
matplotlib==3.8.0
seaborn==0.13.0
plotly==5.18.0
pyarrow==15.0.0
duckdb==0.10.0
SQLAlchemy==2.0.29
streamlit==1.32.0
jupyter==1.0.0
nbformat==5.9.0
ipykernel==6.29.0
tqdm==4.66.0
PyYAML==6.0.1
```

### requirements-dev.txt
```
# Development dependencies
pytest==8.0.0
pytest-cov==4.1.0
ruff==0.3.0
black==24.1.0
isort==5.13.0
mypy==1.8.0
pre-commit==3.6.0
nbqa==1.7.0  # for linting notebooks
```

### .gitignore
```
# Python
__pycache__/
*.py[cod]
*$py.class
.pytest_cache/
.mypy_cache/
.ruff_cache/

# Jupyter
.ipynb_checkpoints/

# Data (provided input — do not commit)
network_logs_dirty.csv
# Parquet deliverables are intentionally committed; ignore other parquet artifacts
*.parquet
!data/clean_network_logs.parquet
!data/quarantine_logs.parquet
*.joblib
*.json

# Local analytics database
*.duckdb
*.duckdb.wal
*.sqlite
*.sqlite3
*.db

# Dashboard / report outputs
reports/*.html
dashboards/.streamlit/

# OS
.DS_Store
Thumbs.db

# Environment
.env
.env.local
.venv/
venv/
```

### data/cleaning.py
```
"""Data cleaning and quality helpers for the network traffic dataset.

This module is the single source of truth for turning the raw CSV into the
clean and quarantine Parquet deliverables. SQL staging reads those Parquet
files; it does not re-implement cleaning rules.
"""

from __future__ import annotations

import hashlib
import os
import re
import tempfile
import uuid
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

RAW_COLUMNS = [
    "timestamp",
    "src_ip",
    "dst_ip",
    "port",
    "bytes",
    "protocol",
    "status",
    "label",
    "anomaly_type",
]

REJECTION_PRIORITY = [
    "INVALID_TIMESTAMP",
    "TIMESTAMP_OUT_OF_RANGE",
    "MISSING_REQUIRED_FIELD",
    "INVALID_IP",
    "INVALID_PORT",
    "INVALID_BYTES",
    "NEGATIVE_BYTES",
    "DUPLICATE_RECORD",
]

TIMESTAMP_START = pd.Timestamp("2024-01-01 00:00:00")
TIMESTAMP_END = pd.Timestamp("2024-12-31 23:59:59")
TIMESTAMP_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$")

PORT_MIN = 1
PORT_MAX = 65535


def compute_batch_id(path: str | Path) -> str:
    """Return the SHA-256 hash of the raw input file."""
    path = Path(path)
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def load_raw(path: str | Path) -> pd.DataFrame:
    """Load the raw CSV as strings and add a 1-based physical source_record_id."""
    path = Path(path)
    frame = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8")
    missing = [column for column in RAW_COLUMNS if column not in frame.columns]
    if missing:
        raise ValueError(f"Raw CSV is missing required columns: {missing}")
    frame = frame[RAW_COLUMNS].copy()
    frame.insert(0, "source_record_id", np.arange(1, len(frame) + 1, dtype=np.int64))
    return frame


def _as_text(series: pd.Series) -> pd.Series:
    return series.astype("string").fillna("").astype(str).str.strip()


def is_valid_ipv4(value: Any) -> bool:
    """Return True for a dotted-quad IPv4 address with octets in 0..255."""
    if not isinstance(value, str):
        value = "" if value is None else str(value)
    value = value.strip()
    parts = value.split(".")
    if len(parts) != 4:
        return False
    for part in parts:
        if not part.isdigit():
            return False
        if len(part) > 1 and part.startswith("0"):
            return False
        number = int(part)
        if number < 0 or number > 255:
            return False
    return True


def validate_ipv4_series(series: pd.Series) -> pd.Series:
    return series.map(is_valid_ipv4).astype(bool)


def validate_timestamp(series: pd.Series, return_details: bool = False):
    """Validate strict ``YYYY-MM-DD HH:MM:SS`` timestamps within the 2024 UTC range."""
    text = _as_text(series)
    pattern_ok = text.str.match(TIMESTAMP_PATTERN, na=False)
    parsed = pd.to_datetime(text.where(pattern_ok), format="%Y-%m-%d %H:%M:%S", errors="coerce", utc=True)
    invalid = (text == "") | (~pattern_ok) | parsed.isna()
    out_of_range = parsed.notna() & ((parsed < TIMESTAMP_START.tz_localize("UTC")) | (parsed > TIMESTAMP_END.tz_localize("UTC")))
    valid = ~(invalid | out_of_range)
    if return_details:
        return {
            "text": text,
            "parsed": parsed,
            "invalid": invalid,
            "out_of_range": out_of_range,
            "valid": valid,
        }
    return valid


def validate_ip(series: pd.Series) -> pd.Series:
    """Return True where a required IP value is a valid IPv4 address."""
    text = _as_text(series)
    return text.ne("") & text.map(is_valid_ipv4)


def validate_port(series: pd.Series) -> pd.Series:
    """Return True where a required port is an integer in 1..65535."""
    text = _as_text(series)
    valid = pd.Series(False, index=series.index, dtype=bool)
    integer_mask = text.str.match(r"^-?\d+$", na=False)
    if integer_mask.any():
        numbers = pd.to_numeric(text.where(integer_mask), errors="coerce")
        valid = integer_mask & numbers.notna() & (numbers % 1 == 0) & (numbers >= PORT_MIN) & (numbers <= PORT_MAX)
    return valid.fillna(False).astype(bool)


def validate_bytes(series: pd.Series) -> pd.Series:
    """Return True where bytes is empty/NULL or a non-negative integer within int64 range."""
    text = _as_text(series)
    empty = text == ""
    integer_form = text.str.match(r"^-?\d+$", na=False) & ~empty
    numeric = pd.to_numeric(text.where(integer_form), errors="coerce")
    in_range = numeric.notna() & (numeric >= 0) & (numeric <= 2**63 - 1)
    return (empty | (integer_form & in_range)).fillna(False).astype(bool)


def _ip_invalid_mask(series: pd.Series) -> pd.Series:
    text = _as_text(series)
    return text.ne("") & ~text.map(is_valid_ipv4)


def clean_data(
    raw_frame: pd.DataFrame,
    batch_id: str | None = None,
    raw_path: str | Path | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Apply the approved cleaning policy and return clean, quarantine, scorecard, metrics."""
    if batch_id is None:
        if raw_path is None:
            raise ValueError("Either batch_id or raw_path must be provided")
        batch_id = compute_batch_id(raw_path)

    frame = raw_frame.copy()
    if "source_record_id" not in frame.columns:
        frame.insert(0, "source_record_id", np.arange(1, len(frame) + 1, dtype=np.int64))
    frame = frame.sort_values("source_record_id", kind="mergesort").reset_index(drop=True)

    text_fields = ["timestamp", "src_ip", "dst_ip", "port", "protocol", "status", "label", "anomaly_type"]
    for column in text_fields:
        frame[column] = _as_text(frame[column])
    raw_port_text = frame["port"].copy()

    timestamp_details = validate_timestamp(frame["timestamp"], return_details=True)
    parsed_timestamp = timestamp_details["parsed"]
    invalid_timestamp = timestamp_details["invalid"]
    out_of_range = timestamp_details["out_of_range"]

    missing_required = frame["src_ip"].eq("") | frame["dst_ip"].eq("")
    invalid_ip = _ip_invalid_mask(frame["src_ip"]) | _ip_invalid_mask(frame["dst_ip"])
    invalid_port = ~validate_port(frame["port"])
    if "bytes" not in frame.columns:
        frame["bytes"] = ""
    bytes_text = frame["bytes"].astype(str).str.strip()
    byte_integer_form = bytes_text.str.match(r"^-?\d+$", na=False) & bytes_text.ne("")
    bytes_numeric = pd.to_numeric(bytes_text.where(byte_integer_form), errors="coerce")
    invalid_byte_form = bytes_text.ne("") & (~byte_integer_form)
    overflow_bytes = byte_integer_form & (bytes_numeric.isna() | (bytes_numeric.abs() > 2**63 - 1))
    invalid_bytes = bytes_text.ne("") & (invalid_byte_form | overflow_bytes)
    negative_bytes = byte_integer_form & bytes_numeric.notna() & (bytes_numeric < 0) & ~overflow_bytes
    missing_bytes = bytes_text.eq("")
    empty_status = frame["status"].eq("")

    composite_key = (
        frame["timestamp"]
        + "|"
        + frame["src_ip"]
        + "|"
        + frame["dst_ip"]
        + "|"
        + frame["port"]
    )
    frame["_composite_key"] = composite_key

    # Primary rejection reasons for field-level issues, in approved priority order.
    primary = pd.Series(pd.NA, index=frame.index, dtype="object")
    for mask, reason in [
        (invalid_timestamp, "INVALID_TIMESTAMP"),
        (out_of_range, "TIMESTAMP_OUT_OF_RANGE"),
        (missing_required, "MISSING_REQUIRED_FIELD"),
        (invalid_ip, "INVALID_IP"),
        (invalid_port, "INVALID_PORT"),
        (invalid_bytes, "INVALID_BYTES"),
        (negative_bytes, "NEGATIVE_BYTES"),
    ]:
        primary = primary.where(~(mask & primary.isna()), reason)

    field_valid_mask = primary.isna()

    # Duplicate detection only among otherwise field-valid records.
    duplicate_extra = pd.Series(False, index=frame.index, dtype=bool)
    if field_valid_mask.any():
        valid_subset = frame.loc[field_valid_mask].copy()
        valid_subset["_duplicate_extra"] = valid_subset.duplicated("_composite_key", keep="first")
        duplicate_extra.loc[valid_subset.index] = valid_subset["_duplicate_extra"].to_numpy()
    primary = primary.where(~(field_valid_mask & duplicate_extra & primary.isna()), "DUPLICATE_RECORD")

    quarantine_mask = primary.notna()
    clean_eligible_mask = field_valid_mask & ~duplicate_extra

    # Median from clean-eligible, non-missing, non-negative bytes only.
    median_candidates = bytes_numeric.loc[clean_eligible_mask & ~missing_bytes & (bytes_numeric >= 0) & ~overflow_bytes]
    median_bytes = float(median_candidates.median()) if not median_candidates.empty else 0.0
    if median_bytes == int(median_bytes):
        median_bytes = int(median_bytes)

    # Build normalized columns.
    frame["bytes"] = bytes_numeric
    impute_mask = clean_eligible_mask & missing_bytes
    frame.loc[impute_mask, "bytes"] = median_bytes
    frame["status"] = frame["status"].where(frame["status"].ne(""), "UNKNOWN")
    frame["port"] = pd.to_numeric(frame["port"], errors="coerce")

    # Timestamp canonical string for valid rows (already valid format).
    frame["timestamp"] = timestamp_details["text"]

    # Occurrence counts (non-exclusive). Duplicate occurrence is counted on the raw
    # composite key, including rows that may be rejected for another reason.
    raw_duplicate_occurrence = frame.duplicated("_composite_key", keep="first")

    occurrence_masks = {
        "INVALID_TIMESTAMP": invalid_timestamp,
        "TIMESTAMP_OUT_OF_RANGE": out_of_range,
        "MISSING_REQUIRED_FIELD": missing_required,
        "INVALID_IP": invalid_ip,
        "INVALID_PORT": invalid_port,
        "INVALID_BYTES": invalid_bytes,
        "NEGATIVE_BYTES": negative_bytes,
        "DUPLICATE_RECORD": raw_duplicate_occurrence,
        "MISSING_BYTES": missing_bytes,
        "EMPTY_STATUS": empty_status,
    }

    # Total observed bytes uses every numeric byte value in the raw file, including
    # negatives, so byte impact is reported against the observed raw volume.
    total_bytes_observed = float(bytes_numeric.fillna(0).sum()) if len(bytes_numeric) else 0.0
    total_rows = len(frame)

    scorecard_rows = []
    for issue, mask in occurrence_masks.items():
        affected = float(bytes_numeric.where(mask, 0).fillna(0).sum()) if len(bytes_numeric) else 0.0
        quarantined_count = int((primary == issue).sum()) if issue in REJECTION_PRIORITY else 0
        scorecard_rows.append(
            {
                "issue": issue,
                "occurrence_count": int(mask.sum()),
                "occurrence_rate": float(mask.mean()) if total_rows else 0.0,
                "quarantined_count": quarantined_count,
                "quarantined_rate": float(quarantined_count / total_rows) if total_rows else 0.0,
                "affected_bytes": affected,
                "affected_bytes_share": float(affected / total_bytes_observed) if total_bytes_observed else 0.0,
            }
        )
    scorecard = pd.DataFrame(scorecard_rows)

    clean_columns = [
        "source_record_id",
        "batch_id",
        "timestamp",
        "src_ip",
        "dst_ip",
        "port",
        "bytes",
        "protocol",
        "status",
        "label",
        "anomaly_type",
    ]
    quarantine_columns = [
        "source_record_id",
        "batch_id",
        "timestamp",
        "src_ip",
        "dst_ip",
        "port",
        "bytes",
        "protocol",
        "status",
        "label",
        "anomaly_type",
        "rejection_reason",
    ]

    frame["batch_id"] = batch_id

    clean_frame = frame.loc[~quarantine_mask, clean_columns].copy()
    # Ensure typed columns for the clean deliverable.
    clean_frame["port"] = clean_frame["port"].astype("int64")
    clean_frame["bytes"] = clean_frame["bytes"].astype("int64")
    clean_frame["source_record_id"] = clean_frame["source_record_id"].astype("int64")

    quarantine_frame = frame.loc[quarantine_mask, ["source_record_id", "batch_id", "timestamp", "src_ip", "dst_ip", "port", "bytes", "protocol", "status", "label", "anomaly_type"]].copy()
    # Preserve raw port text (including invalid values like 'abc') for traceability.
    quarantine_frame["port"] = raw_port_text.loc[quarantine_mask].to_numpy()
    quarantine_frame["rejection_reason"] = primary.loc[quarantine_mask].to_numpy()
    quarantine_frame = quarantine_frame[quarantine_columns]
    quarantine_frame["source_record_id"] = quarantine_frame["source_record_id"].astype("int64")
    quarantine_frame["bytes"] = pd.to_numeric(quarantine_frame["bytes"], errors="coerce")

    metrics: dict[str, Any] = {
        "batch_id": batch_id,
        "input_rows": int(total_rows),
        "clean_rows": int(len(clean_frame)),
        "quarantine_rows": int(len(quarantine_frame)),
        "median_bytes": median_bytes,
        "imputed_count": int(impute_mask.sum()),
        "imputed_bytes": int(median_bytes * int(impute_mask.sum())),
        "invalid_timestamp_count": int(invalid_timestamp.sum()),
        "out_of_range_count": int(out_of_range.sum()),
        "missing_unparseable_rate": float(invalid_timestamp.mean()) if total_rows else 0.0,
        "combined_timestamp_rate": float((invalid_timestamp | out_of_range).mean()) if total_rows else 0.0,
        "stop_triggered": bool((invalid_timestamp | out_of_range).mean() > 0.05) if total_rows else False,
        "duplicate_occurrence_count": int(raw_duplicate_occurrence.sum()),
        "duplicate_quarantined_count": int((primary == "DUPLICATE_RECORD").sum()),
        "total_bytes_observed": total_bytes_observed,
    }

    return clean_frame, quarantine_frame, scorecard, metrics


def write_outputs(
    clean_frame: pd.DataFrame,
    quarantine_frame: pd.DataFrame,
    clean_path: str | Path,
    quarantine_path: str | Path,
) -> None:
    """Write both Parquet files to temp files, validate both, then publish both."""
    clean_path = Path(clean_path)
    quarantine_path = Path(quarantine_path)
    clean_path.parent.mkdir(parents=True, exist_ok=True)
    quarantine_path.parent.mkdir(parents=True, exist_ok=True)

    clean_tmp = clean_path.parent / f".{clean_path.name}.{uuid.uuid4().hex}.tmp"
    quarantine_tmp = quarantine_path.parent / f".{quarantine_path.name}.{uuid.uuid4().hex}.tmp"
    try:
        clean_frame.to_parquet(clean_tmp, index=False, engine="pyarrow")
        quarantine_frame.to_parquet(quarantine_tmp, index=False, engine="pyarrow")

        # Validate both temporary files before publishing either of them.
        pd.read_parquet(clean_tmp)
        pd.read_parquet(quarantine_tmp)

        os.replace(clean_tmp, clean_path)
        os.replace(quarantine_tmp, quarantine_path)
    finally:
        if clean_tmp.exists():
            clean_tmp.unlink()
        if quarantine_tmp.exists():
            quarantine_tmp.unlink()


def enforce_stop_condition(metrics: dict[str, Any]) -> None:
    """Raise RuntimeError when the combined invalid timestamp rate exceeds 5%."""
    if metrics.get("stop_triggered"):
        raise RuntimeError(
            "STOP: combined invalid timestamp rate "
            f"{metrics.get('combined_timestamp_rate', 0.0):.4%} exceeds 5%; "
            "pipeline must not publish outputs."
        )


def run_pipeline(
    raw_path: str | Path,
    clean_path: str | Path,
    quarantine_path: str | Path,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Load, clean, enforce STOP, and publish outputs."""
    raw = load_raw(raw_path)
    batch_id = compute_batch_id(raw_path)
    clean, quarantine, scorecard, metrics = clean_data(raw, batch_id=batch_id)
    enforce_stop_condition(metrics)
    write_outputs(clean, quarantine, clean_path, quarantine_path)
    return clean, quarantine, scorecard, metrics


def build_scorecard(
    raw_frame: pd.DataFrame,
    batch_id: str | None = None,
    raw_path: str | Path | None = None,
) -> pd.DataFrame:
    """Build and return the non-exclusive quality scorecard for a raw frame."""
    _, _, scorecard, _ = clean_data(raw_frame, batch_id=batch_id, raw_path=raw_path)
    return scorecard
```

### dashboards/app.py
```
"""Streamlit dashboard for the cleaned network traffic dataset."""

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CLEAN_PATH = PROJECT_ROOT / "data" / "clean_network_logs.parquet"
QUARANTINE_PATH = PROJECT_ROOT / "data" / "quarantine_logs.parquet"


@st.cache_data
def load_data():
    clean = pd.read_parquet(CLEAN_PATH)
    quarantine = pd.read_parquet(QUARANTINE_PATH)
    clean["event_date"] = pd.to_datetime(clean["timestamp"]).dt.date
    clean["hour"] = pd.to_datetime(clean["timestamp"]).dt.hour
    clean["anomaly_label"] = clean["anomaly_type"].replace("", "benign")
    return clean, quarantine


def filter_data(clean, start_date, end_date, protocols, statuses, anomalies):
    """Apply dashboard filters. An empty anomaly selection returns no rows."""
    return clean[
        (clean["event_date"] >= start_date)
        & (clean["event_date"] <= end_date)
        & (clean["protocol"].isin(protocols))
        & (clean["status"].isin(statuses))
        & (clean["anomaly_label"].isin(anomalies))
    ]


def main():
    st.set_page_config(page_title="Network Traffic Analytics", layout="wide")
    st.title("Network Traffic Analytics Dashboard")
    st.caption("Cleaned data only. Quarantined rows are reported separately.")

    clean, quarantine = load_data()

    st.sidebar.header("Filters")
    min_date = clean["event_date"].min()
    max_date = clean["event_date"].max()
    date_range = st.sidebar.date_input("Date range", value=(min_date, max_date), min_value=min_date, max_value=max_date)
    if isinstance(date_range, tuple) and len(date_range) == 2:
        start_date, end_date = date_range
    else:
        start_date = end_date = date_range

    protocols = sorted(clean["protocol"].dropna().unique().tolist())
    selected_protocols = st.sidebar.multiselect("Protocol", protocols, default=protocols)
    statuses = sorted(clean["status"].dropna().unique().tolist())
    selected_statuses = st.sidebar.multiselect("Status", statuses, default=statuses)
    anomaly_options = sorted(clean["anomaly_label"].dropna().unique().tolist())
    selected_anomalies = st.sidebar.multiselect("Anomaly type (empty selection returns no rows)", anomaly_options, default=anomaly_options)

    filtered = filter_data(clean, start_date, end_date, selected_protocols, selected_statuses, selected_anomalies)

    total_events = len(filtered)
    total_bytes = int(filtered["bytes"].sum()) if total_events else 0
    error_events = int(filtered["status"].isin(["TIMEOUT", "RESET"]).sum()) if total_events else 0
    error_rate = error_events / total_events if total_events else 0.0
    distinct_src = int(filtered["src_ip"].nunique()) if total_events else 0
    avg_bytes = total_bytes / total_events if total_events else 0.0

    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Total events", f"{total_events:,}")
    col2.metric("Total bytes", f"{total_bytes:,}")
    col3.metric("Error rate", f"{error_rate:.2%}")
    col4.metric("Distinct source IPs", f"{distinct_src:,}")
    col5.metric("Avg bytes/event", f"{avg_bytes:,.0f}")

    st.caption(
        f"Data quality: {len(clean):,} clean events, {len(quarantine):,} quarantined events "
        f"({len(quarantine) / (len(clean) + len(quarantine)):.1%} of input)."
    )

    if total_events == 0:
        st.warning("No data matches the selected filters.")
        return

    daily = (
        filtered.groupby("event_date")
        .agg(total_events=("source_record_id", "count"), total_bytes=("bytes", "sum"))
        .reset_index()
    )
    fig_daily = px.line(daily, x="event_date", y="total_events", title="Daily events")
    fig_daily.update_layout(xaxis_title="Date (UTC)", yaxis_title="Events")
    st.plotly_chart(fig_daily, use_container_width=True)

    col_a, col_b = st.columns(2)
    proto = filtered.groupby("protocol", as_index=False).size().rename(columns={"size": "events"})
    fig_proto = px.bar(proto, x="protocol", y="events", title="Events by protocol")
    col_a.plotly_chart(fig_proto, use_container_width=True)

    status = filtered.groupby("status", as_index=False).size().rename(columns={"size": "events"})
    fig_status = px.bar(status, x="status", y="events", title="Events by status")
    col_b.plotly_chart(fig_status, use_container_width=True)

    hourly = filtered.groupby("hour", as_index=False).size().rename(columns={"size": "events"})
    fig_hour = px.bar(hourly, x="hour", y="events", title="Events by UTC hour")
    st.plotly_chart(fig_hour, use_container_width=True)


if __name__ == "__main__":
    main()
```

### sql/schema.sql
```
-- schema.sql
-- DuckDB DDL for the network traffic analytics model.
-- Grain and keys follow DATA_DICTIONARY.md.

CREATE TABLE IF NOT EXISTS raw_network_logs (
    source_record_id BIGINT NOT NULL,
    batch_id VARCHAR NOT NULL,
    timestamp TIMESTAMP,
    src_ip VARCHAR,
    dst_ip VARCHAR,
    port INTEGER,
    bytes BIGINT,
    protocol VARCHAR,
    status VARCHAR,
    label VARCHAR,
    anomaly_type VARCHAR,
    is_quarantined BOOLEAN NOT NULL,
    -- Idempotency: one physical row per input row within a batch.
    PRIMARY KEY (batch_id, source_record_id)
);

CREATE TABLE IF NOT EXISTS stg_network_logs (
    source_record_id BIGINT NOT NULL,
    batch_id VARCHAR NOT NULL,
    timestamp TIMESTAMP NOT NULL,
    src_ip VARCHAR NOT NULL,
    dst_ip VARCHAR NOT NULL,
    port INTEGER NOT NULL,
    bytes BIGINT,
    protocol VARCHAR,
    status VARCHAR NOT NULL,
    label VARCHAR,
    anomaly_type VARCHAR,
    -- Grain: one row per valid network event.
    PRIMARY KEY (batch_id, source_record_id)
);

CREATE TABLE IF NOT EXISTS rejected_network_logs (
    source_record_id BIGINT NOT NULL,
    batch_id VARCHAR NOT NULL,
    timestamp VARCHAR,
    src_ip VARCHAR,
    dst_ip VARCHAR,
    port VARCHAR,
    bytes DOUBLE,
    protocol VARCHAR,
    status VARCHAR,
    label VARCHAR,
    anomaly_type VARCHAR,
    rejection_reason VARCHAR NOT NULL,
    -- Grain: one row per quarantined input row.
    PRIMARY KEY (batch_id, source_record_id)
);

CREATE TABLE IF NOT EXISTS mart_daily_network_stats (
    event_date DATE NOT NULL,
    src_ip VARCHAR NOT NULL,
    total_events BIGINT NOT NULL,
    total_bytes BIGINT,
    avg_bytes DOUBLE,
    error_events BIGINT NOT NULL,
    -- Grain: one row per (event_date, src_ip).
    PRIMARY KEY (event_date, src_ip)
);
```

### sql/staging.sql
```
-- staging.sql
-- Rebuild the raw, staging, and analytics mart tables from the Parquet deliverables.
-- Run from the project root so the relative Parquet paths resolve.

CREATE OR REPLACE TABLE raw_network_logs AS
SELECT
    source_record_id,
    batch_id,
    CAST(timestamp AS TIMESTAMP) AS timestamp,
    src_ip,
    dst_ip,
    CAST(port AS INTEGER) AS port,
    CAST(bytes AS BIGINT) AS bytes,
    protocol,
    status,
    label,
    anomaly_type,
    FALSE AS is_quarantined
FROM read_parquet('data/clean_network_logs.parquet')
UNION ALL
SELECT
    source_record_id,
    batch_id,
    TRY_CAST(timestamp AS TIMESTAMP) AS timestamp,
    src_ip,
    dst_ip,
    TRY_CAST(port AS DOUBLE) AS port,
    TRY_CAST(bytes AS DOUBLE) AS bytes,
    protocol,
    status,
    label,
    anomaly_type,
    TRUE AS is_quarantined
FROM read_parquet('data/quarantine_logs.parquet');

CREATE OR REPLACE TABLE stg_network_logs AS
SELECT
    source_record_id,
    batch_id,
    timestamp,
    src_ip,
    dst_ip,
    port,
    bytes,
    protocol,
    status,
    label,
    anomaly_type
FROM raw_network_logs
WHERE is_quarantined = FALSE;

CREATE OR REPLACE TABLE rejected_network_logs AS
SELECT
    source_record_id,
    batch_id,
    timestamp,
    src_ip,
    dst_ip,
    port,
    bytes,
    protocol,
    status,
    label,
    anomaly_type,
    rejection_reason
FROM read_parquet('data/quarantine_logs.parquet');

CREATE OR REPLACE TABLE mart_daily_network_stats AS
SELECT
    CAST(timestamp AS DATE) AS event_date,
    src_ip,
    COUNT(*)::BIGINT AS total_events,
    COALESCE(SUM(bytes), 0)::BIGINT AS total_bytes,
    AVG(bytes) AS avg_bytes,
    COUNT(*) FILTER (WHERE status IN ('TIMEOUT', 'RESET'))::BIGINT AS error_events
FROM stg_network_logs
GROUP BY 1, 2;
```

### sql/analytics.sql
```
-- analytics.sql
-- Required analytical queries and daily KPIs for the clean network traffic mart.
-- Error event definition: status IN ('TIMEOUT', 'RESET'). UNKNOWN is not an error.
-- Dates are UTC. avg_bytes ignores NULL bytes. error_rate = error_events / total_events.

-- 1. Top 5 error sources
SELECT
    src_ip,
    SUM(error_events) AS total_error_events
FROM mart_daily_network_stats
GROUP BY src_ip
ORDER BY total_error_events DESC, src_ip
LIMIT 5;

-- 2. Daily traffic ranking by total bytes
SELECT
    event_date,
    src_ip,
    total_bytes,
    RANK() OVER (
        PARTITION BY event_date
        ORDER BY total_bytes DESC
    ) AS daily_rank
FROM mart_daily_network_stats
ORDER BY event_date, daily_rank, src_ip;

-- 3. Weekly trend: 7-day moving average of daily total events on a complete date spine
WITH daily_totals AS (
    SELECT
        event_date,
        SUM(total_events) AS daily_events
    FROM mart_daily_network_stats
    GROUP BY event_date
),
date_spine AS (
    SELECT CAST(d AS DATE) AS event_date
    FROM (
        SELECT UNNEST(generate_series(
            (SELECT MIN(event_date) FROM daily_totals),
            (SELECT MAX(event_date) FROM daily_totals),
            INTERVAL 1 DAY
        )) AS d
    )
),
filled AS (
    SELECT
        s.event_date,
        COALESCE(d.daily_events, 0) AS daily_events
    FROM date_spine AS s
    LEFT JOIN daily_totals AS d USING (event_date)
)
SELECT
    event_date,
    daily_events,
    AVG(daily_events) OVER (
        ORDER BY event_date
        ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
    ) AS moving_avg_7d_events
FROM filled
ORDER BY event_date;

-- 4. Daily KPIs
SELECT
    event_date,
    SUM(total_events) AS total_events,
    SUM(total_bytes) AS total_bytes,
    SUM(total_bytes) * 1.0 / NULLIF(SUM(total_events), 0) AS avg_bytes_per_event,
    SUM(error_events) * 1.0 / NULLIF(SUM(total_events), 0) AS error_rate,
    COUNT(DISTINCT src_ip) AS distinct_src_ips
FROM mart_daily_network_stats
GROUP BY event_date
ORDER BY event_date;

-- 5. Malicious share by day (from staging, because label is event-level)
SELECT
    CAST(timestamp AS DATE) AS event_date,
    COUNT(*) FILTER (WHERE label = 'malicious') * 1.0 / NULLIF(COUNT(*), 0) AS malicious_share,
    COUNT(*) FILTER (WHERE label = 'malicious') AS malicious_events
FROM stg_network_logs
GROUP BY 1
ORDER BY 1;
```

### metrics/definitions.yml
```
version: 1
source_models:
  stg_network_logs:
    grain: one row per valid network event
    source: data/clean_network_logs.parquet
  mart_daily_network_stats:
    grain: one row per (event_date, src_ip)
    source: stg_network_logs

metrics:
  - name: total_events
    business_meaning: Number of valid network events.
    grain: event_date, src_ip
    formula: COUNT(*) in stg_network_logs, or SUM(total_events) in the mart.
    source_table: mart_daily_network_stats
    numerator: total_events
    denominator: none
    null_handling: no nulls expected in the event count
    filters: cleaned events only; quarantined rows excluded
    caveats: excludes 918 quarantined rows

  - name: total_bytes
    business_meaning: Volume of traffic in bytes.
    grain: event_date, src_ip
    formula: SUM(bytes)
    source_table: mart_daily_network_stats
    numerator: bytes
    denominator: none
    null_handling: NULL bytes are ignored by SUM; 35 missing values were imputed with the batch median
    filters: cleaned events only
    caveats: 35 imputed values affect this metric by 181,579,020 bytes

  - name: avg_bytes
    business_meaning: Average bytes per event.
    grain: event_date, src_ip
    formula: AVG(bytes)
    source_table: mart_daily_network_stats
    numerator: SUM(bytes)
    denominator: COUNT(bytes) non-null events
    null_handling: NULL bytes are ignored
    filters: cleaned events only
    caveats: not the same as total_bytes / total_events when bytes are missing

  - name: error_events
    business_meaning: Events with status TIMEOUT or RESET.
    grain: event_date, src_ip
    formula: COUNT(*) FILTER (WHERE status IN ('TIMEOUT', 'RESET'))
    source_table: mart_daily_network_stats
    numerator: events with status TIMEOUT or RESET
    denominator: none
    null_handling: UNKNOWN status is not an error
    filters: cleaned events only
    caveats: UNKNOWN rows remain in the denominator of error_rate

  - name: error_rate
    business_meaning: Share of events that are TIMEOUT or RESET.
    grain: event_date, src_ip, or any rollup
    formula: error_events / total_events
    source_table: mart_daily_network_stats
    numerator: error_events
    denominator: total_events
    null_handling: denominator is all clean events, including UNKNOWN
    filters: cleaned events only
    caveats: do not exclude UNKNOWN from the denominator

  - name: distinct_src_ips
    business_meaning: Number of distinct source IP addresses.
    grain: event_date or rollup
    formula: COUNT(DISTINCT src_ip)
    source_table: stg_network_logs or mart_daily_network_stats
    numerator: distinct src_ip values
    denominator: none
    null_handling: none
    filters: cleaned events only
    caveats: src_ip is nearly unique per row in this dataset, so this metric approximates event count

  - name: malicious_share
    business_meaning: Share of events labeled malicious.
    grain: event_date or segment
    formula: COUNT(*) FILTER (WHERE label = 'malicious') / COUNT(*)
    source_table: stg_network_logs
    numerator: events with label = malicious
    denominator: all clean events
    null_handling: none
    filters: cleaned events only
    caveats: labels may be independent of observable features; report as descriptive only

  - name: moving_avg_7d_events
    business_meaning: 7-day moving average of daily total events.
    grain: event_date
    formula: AVG(daily_events) over the current and 6 preceding days on a complete date spine
    source_table: mart_daily_network_stats
    numerator: daily_events
    denominator: 7 days, including zero-event days
    null_handling: missing days are filled with zero
    filters: cleaned events only
    caveats: use a complete date spine so gaps are not dropped
guardrails:
  - Use the mart for daily KPIs; do not recompute from raw.
  - Use the official error definition; TIMEOUT and RESET only.
  - Keep UTC dates; do not mix time zones.
  - Do not mix raw and mart grains in one query.
  - Report quarantine impact when presenting any KPI.
  - Treat malicious_share as descriptive because label quality is uncertain.
```

### metrics/examples.sql
```
-- Example consumer queries for the semantic layer.
-- Run after sql/schema.sql and sql/staging.sql.

-- Daily KPI summary
SELECT
    event_date,
    SUM(total_events) AS total_events,
    SUM(total_bytes) AS total_bytes,
    SUM(error_events) * 1.0 / NULLIF(SUM(total_events), 0) AS error_rate,
    COUNT(DISTINCT src_ip) AS distinct_src_ips
FROM mart_daily_network_stats
GROUP BY event_date
ORDER BY event_date;

-- Top 5 error sources
SELECT
    src_ip,
    SUM(error_events) AS total_error_events
FROM mart_daily_network_stats
GROUP BY src_ip
ORDER BY total_error_events DESC
LIMIT 5;

-- 7-day moving average of daily events
WITH daily_totals AS (
    SELECT event_date, SUM(total_events) AS daily_events
    FROM mart_daily_network_stats
    GROUP BY event_date
),
date_spine AS (
    SELECT CAST(d AS DATE) AS event_date
    FROM (
        SELECT UNNEST(generate_series(
            (SELECT MIN(event_date) FROM daily_totals),
            (SELECT MAX(event_date) FROM daily_totals),
            INTERVAL 1 DAY
        )) AS d
    )
)
SELECT
    s.event_date,
    COALESCE(d.daily_events, 0) AS daily_events,
    AVG(COALESCE(d.daily_events, 0)) OVER (
        ORDER BY s.event_date
        ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
    ) AS moving_avg_7d_events
FROM date_spine AS s
LEFT JOIN daily_totals AS d USING (event_date)
ORDER BY s.event_date;
```

### tests/test_cleaning.py
```
import sys
from pathlib import Path

import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from data.cleaning import (
    clean_data,
    compute_batch_id,
    is_valid_ipv4,
    load_raw,
    validate_bytes,
    validate_ip,
    validate_port,
    validate_timestamp,
    write_outputs,
)

RAW_PATH = PROJECT_ROOT / "network_logs_dirty.csv"


def make_frame(rows):
    columns = [
        "timestamp",
        "src_ip",
        "dst_ip",
        "port",
        "bytes",
        "protocol",
        "status",
        "label",
        "anomaly_type",
    ]
    return pd.DataFrame(rows, columns=columns)


def test_ipv4_validation():
    assert is_valid_ipv4("192.168.1.1")
    assert is_valid_ipv4("10.0.0.1")
    assert not is_valid_ipv4("999.999.999.999")
    assert not is_valid_ipv4("192.168.1")
    assert not is_valid_ipv4("192.168.1.256")
    assert not is_valid_ipv4("")


def test_port_validation():
    series = pd.Series(["80", "", "0", "65536", "abc", "-1", "443"])
    result = validate_port(series)
    assert list(result) == [True, False, False, False, False, False, True]


def test_bytes_validation():
    series = pd.Series(["", "0", "100", "-5"])
    result = validate_bytes(series)
    assert list(result) == [True, True, True, False]


def test_timestamp_validation():
    series = pd.Series(
        [
            "2024-01-01 00:00:00",
            "",
            "not-a-timestamp",
            "2023-12-31 23:59:59",
            "2024-13-01 00:00:00",
        ]
    )
    details = validate_timestamp(series, return_details=True)
    assert list(details["valid"]) == [True, False, False, False, False]
    assert details["invalid"].sum() == 3
    assert details["out_of_range"].sum() == 1


def test_validation_priority_and_conflicting_duplicate():
    frame = make_frame(
        [
            ["2024-01-01 00:00:00", "10.0.0.1", "10.0.0.2", "80", "-10", "TCP", "SUCCESS", "benign", ""],
            ["2024-01-01 00:00:00", "10.0.0.1", "10.0.0.2", "80", "100", "TCP", "SUCCESS", "benign", ""],
        ]
    )
    clean, quarantine, scorecard, metrics = clean_data(frame, batch_id="test-batch")
    assert metrics["clean_rows"] == 1
    assert metrics["quarantine_rows"] == 1
    assert quarantine.iloc[0]["rejection_reason"] == "NEGATIVE_BYTES"
    assert metrics["median_bytes"] == 100


def test_missing_bytes_imputation():
    frame = make_frame(
        [
            ["2024-01-01 00:00:00", "10.0.0.1", "10.0.0.2", "80", "100", "TCP", "SUCCESS", "benign", ""],
            ["2024-01-02 00:00:00", "10.0.0.3", "10.0.0.4", "443", "", "TCP", "SUCCESS", "benign", ""],
        ]
    )
    clean, quarantine, scorecard, metrics = clean_data(frame, batch_id="test-batch")
    assert len(clean) == 2
    assert clean.loc[clean["src_ip"] == "10.0.0.3", "bytes"].iloc[0] == 100
    assert metrics["imputed_count"] == 1
    assert metrics["median_bytes"] == 100


def test_stop_threshold_inclusive_boundary():
    # Exactly 5% invalid timestamps must not trigger STOP.
    rows = []
    for i in range(95):
        rows.append(["2024-01-01 00:00:00", f"10.0.0.{i % 250 + 1}", "10.0.0.2", "80", "10", "TCP", "SUCCESS", "benign", ""])
    for i in range(5):
        rows.append(["", f"10.0.0.{i + 1}", "10.0.0.2", "80", "10", "TCP", "SUCCESS", "benign", ""])
    frame = make_frame(rows)
    _, _, _, metrics = clean_data(frame, batch_id="boundary")
    assert metrics["invalid_timestamp_count"] == 5
    assert metrics["missing_unparseable_rate"] == 0.05
    assert metrics["stop_triggered"] is False


def test_stop_threshold_above_five_percent():
    rows = []
    for i in range(94):
        rows.append(["2024-01-01 00:00:00", f"10.0.0.{i % 250 + 1}", "10.0.0.2", "80", "10", "TCP", "SUCCESS", "benign", ""])
    for i in range(6):
        rows.append(["", f"10.0.0.{i + 1}", "10.0.0.2", "80", "10", "TCP", "SUCCESS", "benign", ""])
    frame = make_frame(rows)
    _, _, _, metrics = clean_data(frame, batch_id="above")
    assert metrics["stop_triggered"] is True


def test_atomic_write_outputs(tmp_path):
    frame = make_frame(
        [["2024-01-01 00:00:00", "10.0.0.1", "10.0.0.2", "80", "10", "TCP", "SUCCESS", "benign", ""]]
    )
    clean, quarantine, _, _ = clean_data(frame, batch_id="atomic")
    clean_path = tmp_path / "clean.parquet"
    quarantine_path = tmp_path / "quarantine.parquet"
    write_outputs(clean, quarantine, clean_path, quarantine_path)
    assert clean_path.exists() and quarantine_path.exists()
    assert len(pd.read_parquet(clean_path)) == 1
    assert len(pd.read_parquet(quarantine_path)) == 0


def test_actual_dataset_counts():
    raw = load_raw(RAW_PATH)
    assert len(raw) == 10300
    batch_id = compute_batch_id(RAW_PATH)
    clean, quarantine, scorecard, metrics = clean_data(raw, batch_id=batch_id)
    assert metrics["clean_rows"] == 9382
    assert metrics["quarantine_rows"] == 918
    assert metrics["clean_rows"] + metrics["quarantine_rows"] == 10300
    assert metrics["median_bytes"] == 5187972
    assert metrics["imputed_count"] == 35
    assert metrics["stop_triggered"] is False
    assert metrics["invalid_timestamp_count"] == 190
    assert metrics["out_of_range_count"] == 100
    assert metrics["combined_timestamp_rate"] == pytest.approx(0.028155339805825243)
    assert metrics["missing_unparseable_rate"] == pytest.approx(0.018446601941747573)


def test_actual_dataset_no_invalid_clean_rows():
    raw = load_raw(RAW_PATH)
    clean, quarantine, _, _ = clean_data(raw, batch_id=compute_batch_id(RAW_PATH))
    assert (clean["bytes"] >= 0).all()
    assert clean["port"].between(1, 65535).all()
    assert clean["src_ip"].map(is_valid_ipv4).all()
    assert clean["dst_ip"].map(is_valid_ipv4).all()
    assert clean.duplicated(["timestamp", "src_ip", "dst_ip", "port"]).sum() == 0
    quarantine_counts = quarantine["rejection_reason"].value_counts().to_dict()
    assert quarantine_counts == {
        "INVALID_TIMESTAMP": 190,
        "INVALID_PORT": 125,
        "TIMESTAMP_OUT_OF_RANGE": 100,
        "INVALID_IP": 85,
        "MISSING_REQUIRED_FIELD": 81,
        "NEGATIVE_BYTES": 50,
        "DUPLICATE_RECORD": 287,
    }


def test_scorecard_occurrences():
    raw = load_raw(RAW_PATH)
    _, _, scorecard, _ = clean_data(raw, batch_id=compute_batch_id(RAW_PATH))
    by_issue = scorecard.set_index("issue")["occurrence_count"].to_dict()
    assert by_issue["INVALID_TIMESTAMP"] == 190
    assert by_issue["TIMESTAMP_OUT_OF_RANGE"] == 100
    assert by_issue["MISSING_REQUIRED_FIELD"] == 81
    assert by_issue["INVALID_IP"] == 85
    assert by_issue["INVALID_PORT"] == 125
    assert by_issue["NEGATIVE_BYTES"] == 50
    assert by_issue["DUPLICATE_RECORD"] == 288
    assert by_issue["MISSING_BYTES"] == 35
    assert by_issue["EMPTY_STATUS"] == 234
```

### tests/test_integration.py
```
import sys
from pathlib import Path

import duckdb
import pandas as pd
import pytest
import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def test_parquet_roundtrip_and_counts():
    clean = pd.read_parquet(PROJECT_ROOT / "data" / "clean_network_logs.parquet")
    quarantine = pd.read_parquet(PROJECT_ROOT / "data" / "quarantine_logs.parquet")
    assert len(clean) == 9382
    assert len(quarantine) == 918
    assert len(clean) + len(quarantine) == 10300
    assert clean["source_record_id"].is_unique
    assert quarantine["rejection_reason"].notna().all()


def test_sql_schema_staging_analytics():
    con = duckdb.connect()
    for name in ["schema.sql", "staging.sql", "analytics.sql"]:
        con.execute((PROJECT_ROOT / "sql" / name).read_text(encoding="utf-8"))
    assert con.execute("SELECT COUNT(*) FROM stg_network_logs").fetchone()[0] == 9382
    assert con.execute("SELECT COUNT(*) FROM rejected_network_logs").fetchone()[0] == 918
    assert con.execute("SELECT COUNT(*) FROM mart_daily_network_stats").fetchone()[0] == 9382
    con.close()


def test_sql_vs_pandas_reconciliation():
    clean = pd.read_parquet(PROJECT_ROOT / "data" / "clean_network_logs.parquet")
    con = duckdb.connect()
    for name in ["schema.sql", "staging.sql"]:
        con.execute((PROJECT_ROOT / "sql" / name).read_text(encoding="utf-8"))
    mart_events, mart_bytes, mart_errors = con.execute(
        "SELECT SUM(total_events), SUM(total_bytes), SUM(error_events) FROM mart_daily_network_stats"
    ).fetchone()
    con.close()
    assert mart_events == len(clean)
    assert mart_bytes == int(clean["bytes"].sum())
    assert mart_errors == int(clean["status"].isin(["TIMEOUT", "RESET"]).sum())


def test_metrics_yaml_valid():
    doc = yaml.safe_load((PROJECT_ROOT / "metrics" / "definitions.yml").read_text(encoding="utf-8"))
    assert "metrics" in doc
    assert len(doc["metrics"]) >= 8
    names = {m["name"] for m in doc["metrics"]}
    assert {"total_events", "error_rate", "total_bytes"}.issubset(names)


def test_examples_sql_runs():
    con = duckdb.connect()
    for name in ["schema.sql", "staging.sql"]:
        con.execute((PROJECT_ROOT / "sql" / name).read_text(encoding="utf-8"))
    sql = (PROJECT_ROOT / "metrics" / "examples.sql").read_text(encoding="utf-8")
    for stmt in [s.strip() for s in sql.split(";") if s.strip()]:
        con.execute(stmt)
    con.close()


def test_dashboard_module_imports():
    import dashboards.app as app

    assert hasattr(app, "load_data")
    assert hasattr(app, "main")
```

### tests/test_regression_validation.py
```
import sys
from pathlib import Path
import pandas as pd
import pytest
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
from data.cleaning import clean_data, enforce_stop_condition, validate_bytes, validate_port
import dashboards.app as app

def make_frame(rows):
    cols = ["timestamp","src_ip","dst_ip","port","bytes","protocol","status","label","anomaly_type"]
    return pd.DataFrame(rows, columns=cols)

def test_stop_499():
    rows = [["2024-01-01 00:00:00", f"10.0.0.{i%250+1}", "10.0.0.2", "80", "10", "TCP", "SUCCESS", "benign", ""] for i in range(9501)] + \
           [["", f"10.0.0.{i+1}", "10.0.0.2", "80", "10", "TCP", "SUCCESS", "benign", ""] for i in range(499)]
    _, _, _, m = clean_data(make_frame(rows), batch_id="b")
    assert m["combined_timestamp_rate"] == pytest.approx(0.0499)
    assert m["stop_triggered"] is False

def test_stop_500():
    rows = [["2024-01-01 00:00:00", f"10.0.0.{i%250+1}", "10.0.0.2", "80", "10", "TCP", "SUCCESS", "benign", ""] for i in range(9500)] + \
           [["", f"10.0.0.{i+1}", "10.0.0.2", "80", "10", "TCP", "SUCCESS", "benign", ""] for i in range(500)]
    _, _, _, m = clean_data(make_frame(rows), batch_id="b")
    assert m["combined_timestamp_rate"] == pytest.approx(0.05)
    assert m["stop_triggered"] is False

def test_stop_501():
    rows = [["2024-01-01 00:00:00", f"10.0.0.{i%250+1}", "10.0.0.2", "80", "10", "TCP", "SUCCESS", "benign", ""] for i in range(9499)] + \
           [["", f"10.0.0.{i+1}", "10.0.0.2", "80", "10", "TCP", "SUCCESS", "benign", ""] for i in range(501)]
    _, _, _, m = clean_data(make_frame(rows), batch_id="b")
    assert m["combined_timestamp_rate"] == pytest.approx(0.0501)
    assert m["stop_triggered"] is True

def test_empty_input():
    _, _, _, m = clean_data(make_frame([]), batch_id="e")
    assert m["input_rows"] == 0
    assert m["combined_timestamp_rate"] == 0.0
    assert m["stop_triggered"] is False

def test_enforce_stop():
    with pytest.raises(RuntimeError):
        enforce_stop_condition({"stop_triggered": True, "combined_timestamp_rate": 0.06})

def test_port_bounds():
    r = validate_port(pd.Series(["0","1","65535","65536","abc","1.5"]))
    assert list(r) == [False, True, True, False, False, False]

def test_bytes_invalid():
    r = validate_bytes(pd.Series(["","1.5","abc","100","-5","99999999999999999999999"]))
    assert list(r) == [True, False, False, True, False, False]

def test_nonnumeric_bytes():
    _, q, _, _ = clean_data(make_frame([["2024-01-01 00:00:00","10.0.0.1","10.0.0.2","80","abc","TCP","SUCCESS","benign",""]]), batch_id="b")
    assert q.iloc[0]["rejection_reason"] == "INVALID_BYTES"

def test_negative_bytes():
    c, q, _, _ = clean_data(make_frame([
        ["2024-01-01 00:00:00","10.0.0.1","10.0.0.2","80","-4654","TCP","SUCCESS","benign",""],
        ["2024-01-01 00:00:00","10.0.0.3","10.0.0.4","80","6147409","TCP","SUCCESS","benign",""],
    ]), batch_id="b")
    assert q.iloc[0]["rejection_reason"] == "NEGATIVE_BYTES"
    assert (c["bytes"] == 6147409).any()

def test_raw_port_preserved():
    _, q, _, _ = clean_data(make_frame([["2024-01-01 00:00:00","10.0.0.1","10.0.0.2","abc","10","TCP","SUCCESS","benign",""]]), batch_id="b")
    assert q.iloc[0]["port"] == "abc"

def test_missing_port():
    _, q, _, _ = clean_data(make_frame([["2024-01-01 00:00:00","10.0.0.1","10.0.0.2","","10","TCP","SUCCESS","benign",""]]), batch_id="b")
    assert q.iloc[0]["rejection_reason"] == "INVALID_PORT"

def test_dup_smallest_id():
    f = make_frame([["2024-01-01 00:00:00","10.0.0.1","10.0.0.2","80","10","TCP","SUCCESS","benign",""],
                    ["2024-01-01 00:00:00","10.0.0.1","10.0.0.2","80","10","TCP","SUCCESS","benign",""]])
    f.insert(0, "source_record_id", [2, 1])
    c, _, _, _ = clean_data(f, batch_id="b")
    assert len(c) == 1 and int(c.iloc[0]["source_record_id"]) == 1

def test_dashboard_empty():
    clean = pd.DataFrame({
        "event_date": [pd.Timestamp("2024-01-01").date(), pd.Timestamp("2024-01-02").date()],
        "protocol": ["TCP", "UDP"],
        "status": ["SUCCESS", "SUCCESS"],
        "anomaly_label": ["benign", "port_scan"],
    })
    filtered = app.filter_data(clean, clean["event_date"].min(), clean["event_date"].max(), ["TCP", "UDP"], ["SUCCESS"], [])
    assert len(filtered) == 0

def test_sql_per_group():
    import duckdb
    clean = pd.read_parquet(PROJECT_ROOT / "data" / "clean_network_logs.parquet")
    con = duckdb.connect()
    for name in ["schema.sql", "staging.sql"]:
        con.execute((PROJECT_ROOT / "sql" / name).read_text(encoding="utf-8"))
    mart = con.execute("SELECT event_date, src_ip, total_events, total_bytes, error_events FROM mart_daily_network_stats").df()
    con.close()
    expected = (clean.assign(event_date=pd.to_datetime(clean["timestamp"]).dt.date.astype(str))
        .groupby(["event_date", "src_ip"])
        .agg(total_events=("source_record_id", "count"),
             total_bytes=("bytes", "sum"),
             error_events=("status", lambda s: int(s.isin(["TIMEOUT", "RESET"]).sum())))
        .reset_index())
    mart["event_date"] = mart["event_date"].astype(str)
    expected["event_date"] = expected["event_date"].astype(str)
    merged = mart.merge(expected, on=["event_date", "src_ip"], suffixes=("_sql", "_pd"))
    assert (merged["total_events_sql"] == merged["total_events_pd"]).all()
    assert (merged["total_bytes_sql"] == merged["total_bytes_pd"]).all()
    assert (merged["error_events_sql"] == merged["error_events_pd"]).all()
    assert len(mart) == len(expected)
```

### reports/data_quality_report.md
```
# Data Quality Report: Network Traffic Logs

## 1. Source and scope

- Raw input: `network_logs_dirty.csv`
- Rows: 10,300
- Columns: 9 (`timestamp`, `src_ip`, `dst_ip`, `port`, `bytes`, `protocol`, `status`, `label`, `anomaly_type`)
- Batch ID (SHA-256 of the raw file): `c9d80a0be9cb4006a5cae9f05986b6f33a13ee97c64a4111feea881a0830b4db`
- Output rows: 9,382 clean + 918 quarantined = 10,300 (exact reconciliation)

## 2. Pipeline stop condition

Denominator: all 10,300 input rows. Threshold: strictly greater than 5%.

| Timestamp issue | Count | Rate |
|---|---:|---:|
| Missing | 62 | 0.60% |
| Unparseable | 128 | 1.24% |
| Missing + unparseable | 190 | 1.84% |
| Out of range (outside 2024) | 100 | 0.97% |
| Combined | 290 | 2.82% |

The conservative combined rate is 2.82%, below the 5% threshold. **STOP is not triggered**, and the pipeline continues. The 1.84% missing/unparseable rate is also reported separately.

## 3. Cleaning rule order and rejection priority

1. `INVALID_TIMESTAMP` (missing or unparseable timestamp)
2. `TIMESTAMP_OUT_OF_RANGE` (valid parse but outside 2024-01-01 00:00:00 to 2024-12-31 23:59:59 UTC)
3. `MISSING_REQUIRED_FIELD` (empty `src_ip` or `dst_ip`)
4. `INVALID_IP` (malformed IPv4)
5. `INVALID_PORT` (empty, non-integer, or outside 1..65535)
6. `NEGATIVE_BYTES` (bytes present and less than 0)
7. `DUPLICATE_RECORD` (duplicate composite key `timestamp + src_ip + dst_ip + port` among otherwise valid rows)

Each quarantined row receives exactly one primary `rejection_reason` using this order. Validation happens before deduplication, so an invalid earlier row cannot remove a later valid row.

## 4. Quality scorecard (non-exclusive occurrence counts)

One row can contribute to more than one issue. Occurrence counts therefore do not sum to the quarantine count.

| Issue | Occurrences | Rate | Quarantined | Affected bytes | Byte share |
|---|---:|---:|---:|---:|---:|
| INVALID_TIMESTAMP | 190 | 1.84% | 190 | 944,021,911 | 1.78% |
| TIMESTAMP_OUT_OF_RANGE | 100 | 0.97% | 100 | 501,046,352 | 0.94% |
| MISSING_REQUIRED_FIELD | 81 | 0.79% | 81 | 457,330,599 | 0.86% |
| INVALID_IP | 85 | 0.83% | 85 | 438,976,980 | 0.83% |
| INVALID_PORT | 125 | 1.21% | 125 | 676,109,042 | 1.27% |
| NEGATIVE_BYTES | 50 | 0.49% | 50 | -251,354 | ~0.00% |
| DUPLICATE_RECORD | 288 | 2.80% | 287 | 1,518,582,028 | 2.86% |
| MISSING_BYTES (imputed, not quarantined) | 35 | 0.34% | 0 | 0 (unknown) | 0.00% |
| EMPTY_STATUS (set to UNKNOWN) | 234 | 2.27% | 0 | 1,209,644,082 | 2.28% |

Quarantine counts by primary reason:

| Rejection reason | Count |
|---|---:|
| INVALID_TIMESTAMP | 190 |
| INVALID_PORT | 125 |
| TIMESTAMP_OUT_OF_RANGE | 100 |
| INVALID_IP | 85 |
| MISSING_REQUIRED_FIELD | 81 |
| NEGATIVE_BYTES | 50 |
| DUPLICATE_RECORD | 287 |
| Total | 918 |

The duplicate occurrence count is 288, while the quarantined duplicate count is 287. The difference of one row is the conflicting duplicate group where the first row has negative bytes and is already removed by `NEGATIVE_BYTES`; only the second, valid row remains, so no duplicate is quarantined from that group.

## 5. Imputation

- Missing `bytes`: 35 rows, all in otherwise valid records.
- Imputation value: median of non-negative bytes among clean-eligible records = 5,187,972 bytes.
- Imputed volume: 35 x 5,187,972 = 181,579,020 bytes.
- Rejected and negative-byte records are excluded from the median calculation.

## 6. Normalization

- Empty `status` (234 rows) is set to `UNKNOWN`. `UNKNOWN` is not an error event.
- `protocol` values are preserved as observed: TCP, UDP, HTTP, DNS, FTP, SSH, HTTPS, ICMP.

## 7. Impact on downstream analysis

- Rows removed from analysis: 918 (8.91% of input).
- Traffic volume removed: 4,529,668,149 observed bytes from quarantined rows.
- Clean dataset contains 9,382 events and 48,800,398,389 bytes.
- Error rate and KPIs are calculated on the clean dataset only. Quarantined rows are reported separately and are never silently mixed into KPIs.

## 8. Determinism

- `source_record_id` is the 1-based physical data row number from the raw CSV.
- `batch_id` is the SHA-256 hash of the raw input file.
- Deduplication keeps the row with the smallest `source_record_id`.
- Both Parquet files are written to temporary files, validated, then published with `os.replace`.
- Reruns are idempotent: the same input file produces the same outputs.
```

### reports/analysis_summary.md
```
# Analysis Summary: Network Traffic Analytics

## 1. Dataset used

- Clean events: 9,382 (from 10,300 raw rows after removing 918 quarantined rows)
- Date range (UTC): 2024-01-01 01:15:45 to 2024-12-31 23:14:19
- Total bytes: 48,800,398,389
- Overall error rate: 32.54% (error = status TIMEOUT or RESET)
- Malicious share: 4.86% (456 events)

## 2. KPI definitions

- Total events: count of clean events.
- Total bytes: sum of `bytes` (35 missing values imputed with the batch median 5,187,972).
- Avg bytes/event: total bytes / total events.
- Error rate: (TIMEOUT + RESET) / all clean events. `UNKNOWN` stays in the denominator and is not an error.
- Distinct source IPs: count of distinct `src_ip`.
- Malicious share: events with `label = malicious` / all clean events, reported descriptively only.

## 3. Trends and seasonality

- Events are spread across the year (362 to 421 per UTC hour of day in aggregate; daily totals vary moderately).
- Weekday and hour distributions are close to uniform; no strong weekday/weekend effect is visible.
- The 7-day moving average is flat around the daily mean, with no sustained spike or outage in the clean data.
- Date coverage spans all 366 days of 2024, so moving averages use a complete date spine.

## 4. Segment profiling

Protocol counts are balanced (TCP 1,200, DNS 1,199, HTTP 1,193, UDP 1,189, FTP 1,170, SSH 1,161, HTTPS 1,161, ICMP 1,109). Error rates by protocol are similar, so protocol alone is not a strong error driver.

Port buckets: well-known (1-1023) 3,160 events; registered (1024-49151) 4,856; ephemeral (49152-65535) 1,366.

Status mix: SUCCESS 1,600, RESET 1,574, UNREACHABLE 1,532, ERROR 1,494, TIMEOUT 1,479, REFUSED 1,471, UNKNOWN 232. Error rate is 32.54%.

Top talkers: because `src_ip` is nearly unique (9,340 distinct of 9,382 rows, 99.55%), even the top source IP by bytes has only 3 events. Source-level rankings are therefore not reliable operational attribution.

## 5. Diagnostic profiles: anomaly types vs benign

| Anomaly type | Count | Median bytes | Benign median bytes | Error rate | Mann-Whitney p |
|---|---:|---:|---:|---:|---:|
| port_scan | 80 | 4,587,031 | 5,187,972 | 31.25% | 0.385 |
| ddos | 95 | 5,546,799 | 5,187,972 | 26.32% | 0.720 |
| brute_force | 103 | 5,364,190 | 5,187,972 | 31.07% | 0.541 |
| data_exfil | 87 | 5,369,105 | 5,187,972 | 33.33% | 0.929 |

No anomaly type shows a statistically significant byte difference from benign traffic (all p-values above 0.05). Error rates across anomaly types are close to the overall 32.54%.

Cross-tab of `label` and `anomaly_type`:

| | brute_force | data_exfil | ddos | port_scan |
|---|---:|---:|---:|---:|
| benign | 98 | 85 | 90 | 79 |
| malicious | 5 | 2 | 5 | 1 |

Most malicious events (443 of 456) have no anomaly type. Most anomaly-typed events (352 of 365) are labeled benign. This is a documented inconsistency in the source data.

## 6. Statistical soundness

- Malicious vs benign bytes: Mann-Whitney U p = 0.222. No significant difference in byte distributions.
- Status mix by label: chi-square p = 0.528, dof = 6. No significant association.
- All anomaly-type comparisons have p-values above 0.05, so differences are not statistically supported.

## 7. Data caveat (important finding)

- `src_ip` is 99.55% unique in the clean data. Source-level segmentation and top-talker analysis are therefore degenerate: the top source has only 3 events.
- `label` and `anomaly_type` are inconsistent: 443 malicious events have no anomaly type, and 352 anomaly-typed events are labeled benign. Labels appear to be generated independently of observable traffic features.
- These are reported as findings, not failures. No segmentation or model is forced on degenerate data.

## 8. Limitations

- Analysis is limited to the 2024 UTC window.
- 918 quarantined rows (8.91% of input) are excluded from all KPIs.
- 35 missing `bytes` values were imputed with the batch median.
- 232 empty statuses were set to `UNKNOWN` and are not counted as errors.
- Statistical tests are exploratory; small anomaly groups (80 to 103 events) limit power.
```

### reports/executive_summary.md
```
# Executive Summary: Network Traffic Analytics

**What happened:** We cleaned 10,300 raw network events and kept 9,382 trustworthy events (8.91% removed for data quality issues). The cleaned traffic totals 48.8 billion bytes across 2024, with an error rate of 32.5%.

**Key findings**

1. **One in three events fail.** 32.5% of clean events are TIMEOUT or RESET. This is the largest operational issue and should be investigated by destination port and protocol before adding capacity.
2. **Data quality costs 8.9% of input.** 918 rows were quarantined for bad timestamps, IPs, ports, negative bytes, or duplicates. Adding validation at ingestion would reduce this.
3. **Security labels are unreliable.** 443 of 456 malicious events have no anomaly type, and 352 of 365 anomaly-typed events are labeled benign. Do not use these labels for automated decisions.
4. **Source IPs are almost unique.** 9,340 distinct source IPs among 9,382 events. Top-source rankings are not meaningful; use port and protocol segments instead.
5. **No significant traffic differences by anomaly type.** Byte distributions and error rates are similar across anomaly types (all statistical tests above 0.05).

**Recommended actions**

- Monitor error rate daily with a 30% warning threshold.
- Add ingestion validation for timestamp, IP, port, and bytes.
- Fix the labeling pipeline before using labels for security decisions.
- Use port and protocol segments, not source IP rankings, for operational analysis.

**Caveats:** Analysis covers 2024 UTC only. 35 missing byte values were estimated. 232 unknown statuses are not counted as errors.
```

### reports/recommendations.md
```
# Recommendations

## Finding 1: Error rate is high (32.54%)

- Evidence: 3,053 of 9,382 clean events are TIMEOUT or RESET.
- Action: Add an error-rate monitor on the daily mart with a 30% warning threshold and 40% critical threshold. Investigate TIMEOUT/RESET by destination port and protocol before adding capacity.
- Expected impact: Catch regressions within one day; reduce time spent on unexplained failures.
- Trade-off: Thresholds are based on one year of data; seasonal traffic may require recalibration.

## Finding 2: Data quality removes 8.91% of input rows

- Evidence: 918 of 10,300 rows are quarantined; 35 bytes values are imputed; 234 statuses are set to UNKNOWN.
- Action: Add validation at ingestion for timestamp, IP, port, and bytes. Reject or repair bad records before they reach analytics.
- Expected impact: Reduce quarantine volume below 3% and make KPIs more stable.
- Trade-off: Stricter ingestion rules may delay data availability until repairs are made.

## Finding 3: Labels and anomaly types are inconsistent

- Evidence: 443 of 456 malicious events have no anomaly type; 352 of 365 anomaly-typed events are labeled benign.
- Action: Do not use `label` or `anomaly_type` for automated blocking or scoring. Fix the labeling pipeline and document the labeling rule.
- Expected impact: Prevents false confidence in security metrics.
- Trade-off: Requires coordination with the team that produces labels; analysis remains descriptive until fixed.

## Finding 4: Source IP is nearly unique

- Evidence: 9,340 distinct source IPs among 9,382 events (99.55%).
- Action: Use destination, port, and protocol segments for operational analysis instead of source IP rankings.
- Expected impact: Avoids misleading top-talker dashboards.
- Trade-off: Loses per-source attribution until richer identifiers are collected.
```

### reports/metric_governance.md
```
# Metric Governance and Data Quality SLAs

## 1. KPI definitions (single source of truth)

| Metric | Formula | Grain | Source | Owner |
|---|---|---|---|---|
| total_events | COUNT(*) | event_date, src_ip | mart_daily_network_stats | Data analyst |
| total_bytes | SUM(bytes) | event_date, src_ip | mart_daily_network_stats | Data analyst |
| avg_bytes | AVG(bytes) | event_date, src_ip | mart_daily_network_stats | Data analyst |
| error_events | COUNT(*) FILTER (status IN ('TIMEOUT','RESET')) | event_date, src_ip | mart_daily_network_stats | Data analyst |
| error_rate | error_events / total_events | event_date or rollup | mart_daily_network_stats | Data analyst |
| distinct_src_ips | COUNT(DISTINCT src_ip) | event_date or rollup | stg_network_logs | Data analyst |
| malicious_share | malicious events / all events | event_date or segment | stg_network_logs | Data analyst |
| moving_avg_7d_events | 7-day moving average of daily events | event_date | mart_daily_network_stats | Data analyst |

## 2. Rules

- Error event = status TIMEOUT or RESET only. UNKNOWN is not an error.
- Error rate denominator includes all clean events, including UNKNOWN.
- Dates are UTC.
- avg_bytes ignores NULL bytes; 35 missing values were imputed with the batch median.
- Use the mart for daily KPIs; do not recompute from raw.
- Do not mix raw and mart grains in one query.

## 3. Data quality SLAs and monitoring plan

| Dimension | Metric | Warn | Critical/STOP | Action |
|---|---|---|---|---|
| Completeness | Missing timestamp rate | >1% | >5% STOP | Block pipeline and report |
| Validity | Invalid timestamp rate | >1% | >5% STOP | Block pipeline and report |
| Validity | Invalid IP or port rate | >0.5% | >2% | Quarantine and alert |
| Validity | Negative bytes rate | >0.1% | >1% | Quarantine and alert |
| Uniqueness | Duplicate rate | >3% | >5% | Quarantine and alert |
| Completeness | NULL status rate | >5% | >10% | Set to UNKNOWN and alert |
| Completeness | Missing bytes rate | >3% | >10% | Impute and alert |

Regressions are detected by comparing each batch scorecard to the baseline in `reports/data_quality_report.md` and alerting on threshold breaches.

## 4. Assumption and limitation register

- `src_ip` is 99.55% unique, so source-level analysis is degenerate.
- `label` and `anomaly_type` are inconsistent and may be generated independently of observable features.
- Quarantined rows (918) are excluded from all KPIs.
- 35 missing `bytes` values were imputed with the median of clean-eligible records.
- Analysis is limited to the 2024 UTC window.
- Statistical tests are exploratory; anomaly groups are small (80 to 103 events).
- Median imputation assumes missing bytes are similar to observed bytes in clean records.
```

### reports/final_implementation_report.md
```
# Final Implementation Report

## 1. Overall completion status

All six Parts of the employer specification are implemented and executed. The project is submission-ready pending the employer's packaging requirements.

## 2. Status by Part

| Part | Status | Key outputs |
|---|---|---|
| Part 1: Data Profiling & Quality | Implemented and executed | `data/cleaning.py`, `notebooks/01_profiling_cleaning.ipynb`, two Parquet files, `reports/data_quality_report.md` |
| Part 2: SQL Analytics Layer | Implemented and executed | `sql/schema.sql`, `sql/staging.sql`, `sql/analytics.sql`, `notebooks/02_kpi_analysis.ipynb` |
| Part 3: Descriptive & Diagnostic Analysis | Implemented and executed | `notebooks/03_segmentation_trends.ipynb`, `reports/analysis_summary.md` |
| Part 4: Reporting & Visualization | Implemented and executed | `notebooks/04_dashboard_reporting.ipynb`, `dashboards/app.py`, `reports/executive_summary.md` |
| Part 5: Decision Support & Governance | Implemented | `reports/recommendations.md`, `reports/metric_governance.md` |
| Part 6: Semantic Layer | Implemented | `metrics/definitions.yml`, `metrics/examples.sql`, README section |

## 3. Files created and modified

- Created: `data/cleaning.py`, `tests/test_cleaning.py`, `tests/test_integration.py`
- Created: `sql/schema.sql`, `sql/staging.sql`, `sql/analytics.sql`
- Implemented: `notebooks/01_profiling_cleaning.ipynb` through `04_dashboard_reporting.ipynb`
- Implemented: `dashboards/app.py`
- Created: `reports/data_quality_report.md`, `reports/analysis_summary.md`, `reports/executive_summary.md`, `reports/recommendations.md`, `reports/metric_governance.md`, `reports/final_implementation_report.md`, `reports/figures/*.png`
- Created: `metrics/definitions.yml`, `metrics/examples.sql`
- Modified: `README.md`, `.gitignore`

## 4. Data cleaning results

- Input rows: 10,300
- Clean rows: 9,382
- Quarantined rows: 918
- Reconciliation: 9,382 + 918 = 10,300
- Median bytes (imputation): 5,187,972
- Imputed rows: 35
- Combined timestamp issue rate: 2.82% (STOP not triggered)
- Batch ID: `c9d80a0be9cb4006a5cae9f05986b6f33a13ee97c64a4111feea881a0830b4db`

## 5. Quality scorecard

See `reports/data_quality_report.md`. Non-exclusive occurrence counts include INVALID_TIMESTAMP 190, TIMESTAMP_OUT_OF_RANGE 100, MISSING_REQUIRED_FIELD 81, INVALID_IP 85, INVALID_PORT 125, NEGATIVE_BYTES 50, DUPLICATE_RECORD 288, MISSING_BYTES 35, EMPTY_STATUS 234. Exclusive quarantine counts total 918.

## 6. SQL architecture

- Engine: DuckDB (zero setup, Parquet native, full window functions)
- Tables: `raw_network_logs` (10,300), `stg_network_logs` (9,382), `rejected_network_logs` (918), `mart_daily_network_stats` (9,382)
- Mart grain: one row per `(event_date, src_ip)`
- Required queries: top 5 error sources, daily ranking with RANK(), 7-day moving average on a complete date spine

## 7. SQL and pandas reconciliation

- Mart total events = 9,382 (matches pandas)
- Mart total bytes = 48,800,398,389 (matches pandas)
- Mart error events = 3,053 (matches pandas)
- Result: PASS

## 8. Analytical findings

- Overall error rate: 32.54%
- Malicious share: 4.86% (456 events)
- Protocol counts are balanced; no protocol is a strong error driver
- `src_ip` is 99.55% unique, so source-level segmentation is degenerate
- Labels and anomaly types are inconsistent (443 malicious events without anomaly type; 352 anomaly-typed events labeled benign)
- No anomaly type shows a statistically significant byte difference from benign traffic (all p > 0.05)

## 9. Test results

- Total tests: 18
- Passed: 18
- Failed: 0
- Skipped: 0
- Tests cover cleaning rules, validation priority, STOP threshold, duplicate handling, imputation, Parquet round-trip, SQL reconciliation, YAML validation, SQL examples, and dashboard import.

## 10. Notebook execution status

- Notebook 01: executed successfully
- Notebook 02: executed successfully
- Notebook 03: executed successfully
- Notebook 04: executed successfully

## 11. Dashboard smoke test

- Command: `streamlit run dashboards/app.py`
- Health endpoint: `http://127.0.0.1:8501/_stcore/health` returned HTTP 200
- Status: PASS

## 12. Metric and semantic layer status

- `metrics/definitions.yml` validates as YAML and defines 8 metrics
- `metrics/examples.sql` runs successfully on DuckDB
- README documents the semantic layer and guardrails

## 13. Requirement traceability matrix

| Requirement | Source | Implementation file | Test | Status |
|---|---|---|---|---|
| Raw profiling | Spec Part 1 | notebooks/01_profiling_cleaning.ipynb | test_cleaning.py | PASS |
| Cleaning policy | DATA_DICTIONARY.md | data/cleaning.py | test_cleaning.py | PASS |
| Quarantine with rejection_reason | Spec Part 1 | data/cleaning.py | test_cleaning.py | PASS |
| STOP threshold | Spec Part 1 | data/cleaning.py | test_cleaning.py | PASS |
| Median imputation | Spec Part 1 | data/cleaning.py | test_cleaning.py | PASS |
| DQ scorecard (rows and bytes) | Spec Part 1 | reports/data_quality_report.md | test_cleaning.py | PASS |
| SQL staging and mart | Spec Part 2 | sql/staging.sql | test_integration.py | PASS |
| Required SQL queries | Spec Part 2 | sql/analytics.sql | test_integration.py | PASS |
| SQL vs pandas reconciliation | Spec Part 2 | notebooks/02_kpi_analysis.ipynb | test_integration.py | PASS |
| Daily KPIs | Spec Part 3 | notebooks/03_segmentation_trends.ipynb | manual review | PASS |
| Trends and seasonality | Spec Part 3 | notebooks/03_segmentation_trends.ipynb | manual review | PASS |
| Segment profiling | Spec Part 3 | notebooks/03_segmentation_trends.ipynb | manual review | PASS |
| Anomaly profiles | Spec Part 3 | notebooks/03_segmentation_trends.ipynb | manual review | PASS |
| Statistical tests | Spec Part 3 | notebooks/03_segmentation_trends.ipynb | manual review | PASS |
| Label/anomaly caveat | Spec Part 3 | notebooks/03_segmentation_trends.ipynb | manual review | PASS |
| Dashboard | Spec Part 4 | dashboards/app.py | test_integration.py | PASS |
| Executive summary | Spec Part 4 | reports/executive_summary.md | manual review | PASS |
| Analysis summary | Spec Part 4 | reports/analysis_summary.md | manual review | PASS |
| Recommendations | Spec Part 5 | reports/recommendations.md | manual review | PASS |
| Metric governance | Spec Part 5 | reports/metric_governance.md | manual review | PASS |
| Semantic layer | Spec Part 6 | metrics/definitions.yml, metrics/examples.sql | test_integration.py | PASS |
| README | Spec Part 6 | README.md | manual review | PASS |

## 14. Known limitations

- `src_ip` is nearly unique, so source-level segmentation is degenerate.
- Labels and anomaly types are inconsistent.
- Analysis is limited to the 2024 UTC window.
- Statistical tests are exploratory; anomaly groups are small (80 to 103 events).
- 35 missing `bytes` values were imputed with the batch median.

## 15. Final deliverable location

- Project directory: `E:\freelancer\stinace\task1_0926_reviewed\data-analyst`
- No Git repository was initialized, per approved constraints.
- No submission ZIP was created because packaging requirements were not specified.
```

### notebooks (source cells extracted)
```
================================================================================
NOTEBOOK: 01_profiling_cleaning.ipynb
================================================================================

--- CELL 0 (markdown) ---
# Part 1: Data Profiling, Cleaning, and Data Quality Report

--- CELL 1 (code) ---
from pathlib import Path
import sys
PROJECT_ROOT = Path.cwd()
if PROJECT_ROOT.name == "notebooks":
    PROJECT_ROOT = PROJECT_ROOT.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
import numpy as np
import pandas as pd
from data.cleaning import (
    build_scorecard,
    clean_data,
    compute_batch_id,
    load_raw,
    validate_ip,
    validate_port,
    validate_timestamp,
    write_outputs,
)
RAW_PATH = PROJECT_ROOT / "network_logs_dirty.csv"
CLEAN_PATH = PROJECT_ROOT / "data" / "clean_network_logs.parquet"
QUARANTINE_PATH = PROJECT_ROOT / "data" / "quarantine_logs.parquet"


--- CELL 2 (code) ---
raw = load_raw(RAW_PATH)
batch_id = compute_batch_id(RAW_PATH)
print("Input rows:", len(raw))
print("Columns:", list(raw.columns))
print("Batch ID (SHA-256):", batch_id)
raw.head()


--- CELL 3 (code) ---
print("Raw dtypes:")
print(raw.dtypes)
print("Empty-string counts:")
print({col: int((raw[col].astype(str).str.strip() == "").sum()) for col in raw.columns if col != "source_record_id"})
print("Distinct counts:")
print({col: int(raw[col].nunique(dropna=False)) for col in raw.columns if col != "source_record_id"})


--- CELL 4 (code) ---
print("Protocol counts:")
print(raw["protocol"].value_counts(dropna=False).to_string())
print("Status counts:")
print(raw["status"].value_counts(dropna=False).to_string())
print("Label counts:")
print(raw["label"].value_counts(dropna=False).to_string())
print("Anomaly type counts:")
print(raw["anomaly_type"].value_counts(dropna=False).to_string())


--- CELL 5 (code) ---
print("Port range:", pd.to_numeric(raw["port"].replace("", pd.NA), errors="coerce").min(), pd.to_numeric(raw["port"].replace("", pd.NA), errors="coerce").max())
numeric_bytes = pd.to_numeric(raw["bytes"].replace("", pd.NA), errors="coerce")
print("Bytes min/max:", numeric_bytes.min(), numeric_bytes.max())
print("Bytes missing:", int(raw["bytes"].astype(str).str.strip().eq("").sum()))
print("Bytes negative:", int((numeric_bytes < 0).sum()))


--- CELL 6 (code) ---
ts_details = validate_timestamp(raw["timestamp"], return_details=True)
invalid_ts = ts_details["invalid"]
out_of_range = ts_details["out_of_range"]
total_rows = len(raw)
missing_unparseable_rate = float(invalid_ts.mean())
combined_rate = float((invalid_ts | out_of_range).mean())
print("Missing/unparseable timestamps:", int(invalid_ts.sum()))
print("Out-of-range timestamps:", int(out_of_range.sum()))
print("Combined timestamp issue rate:", f"{combined_rate:.4%}")
print("STOP triggered (>5%):", combined_rate > 0.05)


--- CELL 7 (code) ---
clean, quarantine, scorecard, metrics = clean_data(raw, batch_id=batch_id)
from data.cleaning import enforce_stop_condition
enforce_stop_condition(metrics)
write_outputs(clean, quarantine, CLEAN_PATH, QUARANTINE_PATH)
print("Clean rows:", len(clean))
print("Quarantine rows:", len(quarantine))
print("Reconciliation:", len(clean) + len(quarantine), "vs input", len(raw))
print("Median bytes used for imputation:", metrics["median_bytes"])
print("Imputed bytes rows:", metrics["imputed_count"])


--- CELL 8 (code) ---
scorecard


--- CELL 9 (code) ---
print("Quarantine reason counts:")
print(quarantine["rejection_reason"].value_counts().to_string())
print("Clean validation checks:")
print("negative bytes:", int((clean["bytes"] < 0).sum()))
print("invalid ports:", int((~clean["port"].between(1, 65535)).sum()))
print("invalid src_ip:", int((~validate_ip(clean["src_ip"])).sum()))
print("invalid dst_ip:", int((~validate_ip(clean["dst_ip"])).sum()))
print("duplicate composite keys:", int(clean.duplicated(["timestamp", "src_ip", "dst_ip", "port"]).sum()))
print("missing bytes:", int(clean["bytes"].isna().sum()))


--- CELL 10 (code) ---
print("Clean parquet:", CLEAN_PATH)
print("Quarantine parquet:", QUARANTINE_PATH)
print("Clean schema:")
print(clean.dtypes)
print("Quarantine schema:")
print(quarantine.dtypes)

================================================================================
NOTEBOOK: 02_kpi_analysis.ipynb
================================================================================

--- CELL 0 (markdown) ---
# Part 2: SQL Analytics Layer

--- CELL 1 (code) ---
from pathlib import Path
import sys
PROJECT_ROOT = Path.cwd()
if PROJECT_ROOT.name == "notebooks":
    PROJECT_ROOT = PROJECT_ROOT.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
import duckdb
import os
os.chdir(PROJECT_ROOT)
import pandas as pd
con = duckdb.connect()
for name in ["schema.sql", "staging.sql"]:
    sql = (PROJECT_ROOT / "sql" / name).read_text(encoding="utf-8")
    con.execute(sql)
    print("Executed", name)
for table in ["raw_network_logs", "stg_network_logs", "rejected_network_logs", "mart_daily_network_stats"]:
    print(table, con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])


--- CELL 2 (code) ---
sql = (PROJECT_ROOT / "sql" / "analytics.sql").read_text(encoding="utf-8")
statements = [s.strip() for s in sql.split(";") if s.strip()]
for i, stmt in enumerate(statements, 1):
    lines = [ln for ln in stmt.splitlines() if ln.strip() and not ln.strip().startswith("--")]
    if not lines:
        continue
    print("Statement", i)
    result = con.execute(stmt)
    try:
        df = result.df()
        print(df.head(10).to_string(index=False))
        print("rows:", len(df))
    except Exception as exc:
        print("executed (no result set):", exc)


--- CELL 3 (code) ---
clean = pd.read_parquet(PROJECT_ROOT / "data" / "clean_network_logs.parquet")
expected_events = len(clean)
expected_bytes = int(clean["bytes"].sum())
expected_errors = int((clean["status"].isin(["TIMEOUT", "RESET"])).sum())
mart = con.execute("SELECT SUM(total_events), SUM(total_bytes), SUM(error_events) FROM mart_daily_network_stats").fetchone()
print("Expected (pandas):", expected_events, expected_bytes, expected_errors)
print("Mart (SQL):       ", mart)
assert mart[0] == expected_events
assert mart[1] == expected_bytes
assert mart[2] == expected_errors
print("Mart reconciles with pandas.")


--- CELL 4 (code) ---
top5 = con.execute('''
SELECT src_ip, SUM(error_events) AS total_error_events
FROM mart_daily_network_stats
GROUP BY src_ip
ORDER BY total_error_events DESC, src_ip
LIMIT 5
''').df()
top5


--- CELL 5 (code) ---
daily_rank = con.execute('''
SELECT event_date, src_ip, total_bytes,
       RANK() OVER (PARTITION BY event_date ORDER BY total_bytes DESC) AS daily_rank
FROM mart_daily_network_stats
ORDER BY event_date, daily_rank, src_ip
LIMIT 10
''').df()
daily_rank


--- CELL 6 (code) ---
weekly = con.execute('''
WITH daily_totals AS (
    SELECT event_date, SUM(total_events) AS daily_events
    FROM mart_daily_network_stats
    GROUP BY event_date
),
date_spine AS (
    SELECT CAST(d AS DATE) AS event_date
    FROM (
        SELECT UNNEST(generate_series(
            (SELECT MIN(event_date) FROM daily_totals),
            (SELECT MAX(event_date) FROM daily_totals),
            INTERVAL 1 DAY
        )) AS d
    )
),
filled AS (
    SELECT s.event_date, COALESCE(d.daily_events, 0) AS daily_events
    FROM date_spine AS s
    LEFT JOIN daily_totals AS d USING (event_date)
)
SELECT event_date, daily_events,
       AVG(daily_events) OVER (ORDER BY event_date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW) AS moving_avg_7d_events
FROM filled
ORDER BY event_date
LIMIT 10
''').df()
weekly


--- CELL 7 (code) ---
con.close()
print("Notebook 02 complete.")

================================================================================
NOTEBOOK: 03_segmentation_trends.ipynb
================================================================================

--- CELL 0 (markdown) ---
# Part 3: Descriptive and Diagnostic Analysis

--- CELL 1 (code) ---
%matplotlib inline
from pathlib import Path
import sys
PROJECT_ROOT = Path.cwd()
if PROJECT_ROOT.name == "notebooks":
    PROJECT_ROOT = PROJECT_ROOT.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
import os
os.chdir(PROJECT_ROOT)
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
clean = pd.read_parquet(PROJECT_ROOT / "data" / "clean_network_logs.parquet")
print("Clean rows:", len(clean))
print("Date range:", clean["timestamp"].min(), "to", clean["timestamp"].max())


--- CELL 2 (code) ---
# Daily KPIs
clean["event_date"] = pd.to_datetime(clean["timestamp"]).dt.date
daily = clean.groupby("event_date").agg(
    total_events=("source_record_id", "count"),
    total_bytes=("bytes", "sum"),
    error_events=("status", lambda s: (s.isin(["TIMEOUT", "RESET"])).sum()),
    distinct_src_ips=("src_ip", "nunique"),
    malicious_events=("label", lambda s: (s == "malicious").sum()),
).reset_index()
daily["avg_bytes_per_event"] = daily["total_bytes"] / daily["total_events"]
daily["error_rate"] = daily["error_events"] / daily["total_events"]
daily["malicious_share"] = daily["malicious_events"] / daily["total_events"]
print(daily.describe().T.to_string())
print("Overall error rate:", daily["error_events"].sum() / daily["total_events"].sum())
print("Overall malicious share:", daily["malicious_events"].sum() / daily["total_events"].sum())


--- CELL 3 (code) ---
# Hourly and weekday patterns
clean["hour"] = pd.to_datetime(clean["timestamp"]).dt.hour
clean["weekday"] = pd.to_datetime(clean["timestamp"]).dt.day_name()
hourly = clean.groupby("hour").size()
print("Hourly counts (min/max):", int(hourly.min()), int(hourly.max()))
print(hourly.to_string())
weekday = clean.groupby("weekday").size()
print("Weekday counts:")
print(weekday.to_string())
fig, ax = plt.subplots(1, 2, figsize=(12, 4))
hourly.plot(kind="bar", ax=ax[0], title="Events by UTC hour")
ax[0].set_xlabel("Hour"); ax[0].set_ylabel("Events")
weekday.plot(kind="bar", ax=ax[1], title="Events by weekday")
ax[1].set_xlabel("Weekday"); ax[1].set_ylabel("Events")
plt.tight_layout(); plt.show()


--- CELL 4 (code) ---
# Heatmap hour x weekday
heat = clean.pivot_table(index="weekday", columns="hour", values="source_record_id", aggfunc="count", fill_value=0)
order = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
heat = heat.reindex([d for d in order if d in heat.index])
fig, ax = plt.subplots(figsize=(12, 4))
sns.heatmap(heat, cmap="YlGnBu", ax=ax)
ax.set_title("Events by weekday and UTC hour")
plt.tight_layout(); plt.show()


--- CELL 5 (code) ---
# Segment profiling: protocol
proto = clean.groupby("protocol").agg(
    events=("source_record_id","count"),
    total_bytes=("bytes","sum"),
    error_events=("status", lambda s: s.isin(["TIMEOUT","RESET"]).sum()),
).reset_index()
proto["error_rate"] = proto["error_events"] / proto["events"]
proto["bytes_share"] = proto["total_bytes"] / clean["bytes"].sum()
print(proto.sort_values("events", ascending=False).to_string(index=False))


--- CELL 6 (code) ---
# Port buckets
def port_bucket(p):
    if p <= 1023: return "well-known (1-1023)"
    if p <= 49151: return "registered (1024-49151)"
    return "ephemeral (49152-65535)"
clean["port_bucket"] = clean["port"].map(port_bucket)
pb = clean.groupby("port_bucket").agg(events=("source_record_id","count"), total_bytes=("bytes","sum")).reset_index()
print(pb.to_string(index=False))
print("Top 10 ports by events:")
print(clean["port"].value_counts().head(10).to_string())


--- CELL 7 (code) ---
# Status mix
print(clean["status"].value_counts().to_string())
print("Error rate (TIMEOUT+RESET / all):", (clean["status"].isin(["TIMEOUT","RESET"]).sum()) / len(clean))


--- CELL 8 (code) ---
# Top talkers
print("Top 10 source IPs by bytes:")
print(clean.groupby("src_ip").agg(events=("source_record_id","count"), bytes=("bytes","sum")).sort_values("bytes", ascending=False).head(10).to_string())
print("Top 10 source IPs by events:")
print(clean["src_ip"].value_counts().head(10).to_string())


--- CELL 9 (code) ---
# Anomaly profiles
print("Label counts:")
print(clean["label"].value_counts().to_string())
print("Anomaly type counts:")
print(clean["anomaly_type"].value_counts().to_string())
print("Cross-tab label x anomaly_type:")
print(pd.crosstab(clean["label"], clean["anomaly_type"], margins=True).to_string())


--- CELL 10 (code) ---
# Profile each anomaly type vs benign
for atype in ["port_scan", "ddos", "brute_force", "data_exfil"]:
    sub = clean[clean["anomaly_type"] == atype]
    base = clean[clean["label"] == "benign"]
    print("===", atype, "n=", len(sub), "===")
    print("bytes median:", sub["bytes"].median(), "vs benign median:", base["bytes"].median())
    print("bytes mean:", round(sub["bytes"].mean(), 1), "vs benign mean:", round(base["bytes"].mean(), 1))
    print("top ports:", sub["port"].value_counts().head(5).to_dict())
    print("top protocols:", sub["protocol"].value_counts().head(5).to_dict())
    print("status mix:", sub["status"].value_counts(normalize=True).round(3).to_dict())
    print("error rate:", round(sub["status"].isin(["TIMEOUT","RESET"]).mean(), 4))


--- CELL 11 (code) ---
# Statistical tests
# Mann-Whitney bytes: malicious vs benign
mal = clean.loc[clean["label"] == "malicious", "bytes"]
ben = clean.loc[clean["label"] == "benign", "bytes"]
u, p = stats.mannwhitneyu(mal, ben, alternative="two-sided")
print("Mann-Whitney bytes (malicious vs benign): U=", u, "p=", p)
print("Cliff-like median ratio:", mal.median() / ben.median())
# Chi-square: status mix by label
ct = pd.crosstab(clean["label"], clean["status"])
chi2, p, dof, _ = stats.chi2_contingency(ct)
print("Chi-square status x label: chi2=", chi2, "p=", p, "dof=", dof)
# Anomaly vs benign bytes for each type
for atype in ["port_scan", "ddos", "brute_force", "data_exfil"]:
    sub = clean.loc[clean["anomaly_type"] == atype, "bytes"]
    u, p = stats.mannwhitneyu(sub, ben, alternative="two-sided")
    print(atype, "Mann-Whitney vs benign: U=", u, "p=", p, "median_sub=", sub.median(), "median_benign=", ben.median())


--- CELL 12 (code) ---
# Data caveat checks
print("Distinct src_ip:", clean["src_ip"].nunique(), "of", len(clean), "=", clean["src_ip"].nunique() / len(clean))
print("Distinct dst_ip:", clean["dst_ip"].nunique(), "of", len(clean))
# Label vs observable features: compare means by label
print(clean.groupby("label")[["bytes", "port"]].median().to_string())
# anomaly types median bytes
print(clean.groupby("anomaly_type")[["bytes", "port"]].median().to_string())


--- CELL 13 (code) ---
# Save a few figures for the report
import matplotlib
figdir = PROJECT_ROOT / "reports" / "figures"
figdir.mkdir(parents=True, exist_ok=True)
# Daily trend
fig, ax = plt.subplots(figsize=(10, 4))
daily_sorted = daily.sort_values("event_date")
ax.plot(daily_sorted["event_date"].astype(str), daily_sorted["total_events"], marker="o", markersize=2)
ax.set_title("Daily events (clean data)")
ax.set_xlabel("Date"); ax.set_ylabel("Events")
plt.xticks(rotation=45, ha="right")
plt.tight_layout()
fig.savefig(figdir / "daily_events.png", dpi=120)
plt.show()
print("Saved figure.")

================================================================================
NOTEBOOK: 04_dashboard_reporting.ipynb
================================================================================

--- CELL 0 (markdown) ---
# Part 4: Reporting and Visualization

--- CELL 1 (code) ---
%matplotlib inline
from pathlib import Path
import sys
PROJECT_ROOT = Path.cwd()
if PROJECT_ROOT.name == "notebooks":
    PROJECT_ROOT = PROJECT_ROOT.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
import os
os.chdir(PROJECT_ROOT)
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
clean = pd.read_parquet(PROJECT_ROOT / "data" / "clean_network_logs.parquet")
figdir = PROJECT_ROOT / "reports" / "figures"
figdir.mkdir(parents=True, exist_ok=True)
clean["event_date"] = pd.to_datetime(clean["timestamp"]).dt.date
clean["hour"] = pd.to_datetime(clean["timestamp"]).dt.hour
print("Clean rows:", len(clean))


--- CELL 2 (code) ---
# Daily trend with moving average
daily = clean.groupby("event_date").size().reset_index(name="events")
daily["ma7"] = daily["events"].rolling(7, min_periods=1).mean()
fig, ax = plt.subplots(figsize=(10,4))
ax.plot(daily["event_date"].astype(str), daily["events"], alpha=0.4, label="Daily events")
ax.plot(daily["event_date"].astype(str), daily["ma7"], color="red", label="7-day MA")
ax.set_title("Daily events (clean data)")
ax.set_xlabel("Date (UTC)"); ax.set_ylabel("Events")
ax.legend()
plt.xticks(rotation=45, ha="right")
plt.tight_layout()
fig.savefig(figdir / "daily_trend.png", dpi=120)
plt.show()


--- CELL 3 (code) ---
# Hour x weekday heatmap
clean["weekday"] = pd.to_datetime(clean["timestamp"]).dt.day_name()
heat = clean.pivot_table(index="weekday", columns="hour", values="source_record_id", aggfunc="count", fill_value=0)
order = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
heat = heat.reindex([d for d in order if d in heat.index])
fig, ax = plt.subplots(figsize=(12,4))
sns.heatmap(heat, cmap="YlGnBu", ax=ax)
ax.set_title("Events by weekday and UTC hour")
plt.tight_layout()
fig.savefig(figdir / "heatmap_hour_weekday.png", dpi=120)
plt.show()


--- CELL 4 (code) ---
# Protocol and port bucket charts
fig, ax = plt.subplots(1,2,figsize=(12,4))
clean["protocol"].value_counts().plot(kind="bar", ax=ax[0], title="Events by protocol")
ax[0].set_ylabel("Events")
clean["port"].map(lambda p: "well-known" if p<=1023 else ("registered" if p<=49151 else "ephemeral")).value_counts().plot(kind="bar", ax=ax[1], title="Events by port bucket")
ax[1].set_ylabel("Events")
plt.tight_layout()
fig.savefig(figdir / "protocol_port.png", dpi=120)
plt.show()


--- CELL 5 (code) ---
# Error rate by status
fig, ax = plt.subplots(figsize=(8,4))
clean["status"].value_counts().plot(kind="bar", ax=ax, title="Events by status")
ax.set_ylabel("Events")
plt.tight_layout()
fig.savefig(figdir / "status.png", dpi=120)
plt.show()


--- CELL 6 (code) ---
# Anomaly type bytes comparison (box, log scale)
anom = clean[clean["anomaly_type"] != ""]
fig, ax = plt.subplots(figsize=(8,4))
anom.boxplot(column="bytes", by="anomaly_type", ax=ax)
ax.set_yscale("log")
ax.set_title("Bytes by anomaly type (log scale)")
plt.suptitle("")
plt.tight_layout()
fig.savefig(figdir / "anomaly_bytes.png", dpi=120)
plt.show()


--- CELL 7 (code) ---
# Top source IPs by bytes
top = clean.groupby("src_ip")["bytes"].sum().sort_values(ascending=False).head(10)
fig, ax = plt.subplots(figsize=(10,4))
top.plot(kind="bar", ax=ax, title="Top 10 source IPs by bytes")
ax.set_ylabel("Bytes")
plt.tight_layout()
fig.savefig(figdir / "top_sources.png", dpi=120)
plt.show()
print("Figures saved to", figdir)
```
