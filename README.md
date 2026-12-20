# Network Traffic Analytics & Reporting

Analytics and reporting project for network traffic. Focus on data quality, SQL, descriptive and diagnostic analysis, visualization, and stakeholder communication.

## What is in this repository

This repository contains the full take-home deliverable: the task specification, the data dictionary, the cleaning code, the SQL analytics layer, the notebooks, the dashboard, the reports, the metric definitions, and the tests.

- Problem description and requirements: `CANDIDATE_TASK_SPEC.md`.
- Dataset schema, cleaning rules, and required queries: `DATA_DICTIONARY.md`.
- The raw input file `network_logs_dirty.csv` is **not** committed, per the task rules (see `.gitignore`). The cleaned outputs and the notebooks reproduce the pipeline from that file.
- Optional audit trail: `audit_results/` (packaged with the code).

## Repository structure

```
data-analyst/
├── data/                 # cleaning.py + clean/quarantine Parquet outputs
├── sql/                  # schema.sql, staging.sql, analytics.sql
├── notebooks/            # 01 profiling/cleaning, 02 KPI, 03 segmentation, 04 dashboard/reporting
├── dashboards/           # Streamlit app (app.py)
├── metrics/              # definitions.yml + examples.sql (semantic layer)
├── reports/              # data quality, analysis, executive summary, recommendations, governance, figures/
├── tests/                # pytest suite
├── audit_results/        # audit trail and execution logs
├── requirements.txt
├── requirements-dev.txt
├── CANDIDATE_TASK_SPEC.md
├── DATA_DICTIONARY.md
└── README.md
```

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
- Both Parquet files are written to temporary files, validated, then published. Both previous files are backed up first; if either publish step fails, both files are restored to the previous run (or removed when no previous file existed).
- Quarantine output keeps `bytes_raw` (original text) and `bytes` (nullable parsed integer).
- SQL loading is a full refresh inside one transaction (see `DATA_DICTIONARY.md`).
- Median imputation rounds half up for even counts (10 and 11 give 11).
- Reruns are idempotent: the same input file produces the same outputs.
- The raw CSV is never committed (see `.gitignore`).

## Key results

- Input rows: 10,300; clean: 9,382; quarantined: 918
- Median bytes for imputation: 5,187,972
- Imputed bytes rows: 35
- Combined timestamp issue rate: 2.82% (STOP not triggered)
- Overall error rate: 32.54%
- Malicious share: 4.86%
