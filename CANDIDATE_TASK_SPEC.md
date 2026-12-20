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
