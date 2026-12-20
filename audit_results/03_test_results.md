# 03. Test Results

## Baseline (before changes)
- Command: `python -m pytest tests -v --tb=short -p no:cacheprovider`
- Result: 18 passed, 0 failed, 0 skipped. Duration 4.06s.

## After changes
- Command: `PYTHONDONTWRITEBYTECODE=1 python -m pytest tests -v --tb=short -p no:cacheprovider`
- Result: 32 passed, 0 failed, 0 skipped. Duration 5.34s.
- Breakdown: test_cleaning 12, test_integration 6, test_regression_validation 14.

## Notebooks executed (fresh kernels, in order)
- 01_profiling_cleaning.ipynb: exit 0
- 02_kpi_analysis.ipynb: exit 0
- 03_segmentation_trends.ipynb: exit 0
- 04_dashboard_reporting.ipynb: exit 0

## Dashboard smoke
- Streamlit started on 127.0.0.1:8501, health endpoint returned HTTP 200.
- Process started and stopped by this agent (PID 18116).

## Determinism
- Pipeline rerun produced identical logical data and schemas (counts, dtypes, sums). MATCH: True.

## Not run
- Full browser/E2E interaction tests (out of scope).
- Effect-size statistical additions (flagged as optional improvement).
