# 01. Baseline and Confirmed Findings

## Source
- Input: `E:\freelancer\stinace\task1_0926_reviewed_1` (archive snapshot folder)
- Working copy: `E:\freelancer\stinace\task1_0926_validation_work`
- Original file hashes recorded in `00_baseline_hashes.txt` (57 files); rechecked at end: IDENTICAL.

## Environment
- Python: 3.11.15 (`task1_0926_reviewed_1/.venv/Scripts/python.exe`)
- pandas 2.2.0, numpy 1.26.0, duckdb 0.10.0, pyarrow available
- pytest 8.0.0, streamlit available, nbclient/nbconvert available, scipy available

## Baseline test result (before changes)
- Command: `python -m pytest tests -v --tb=short -p no:cacheprovider`
- Result: 18 passed in 4.06s.

## Confirmed findings (from previous audit)
- HIGH-1: cross-tab label/anomaly_type reported as 386/402; actual 352/365. FIXED in reports.
- MEDIUM-1: dashboard anomaly filter empty selection kept benign rows. FIXED via explicit anomaly_label + filter_data (empty -> no rows).
- MEDIUM-2: quarantine port converted to numeric, losing "abc". FIXED: port kept as raw text in quarantine.
- MEDIUM-3: top talker claim "one event" wrong; top source has 3 events. FIXED in reports.
- MEDIUM-4: tests lacked per-group reconciliation and filter tests. FIXED: added test_regression_validation.py (14 tests).
- MEDIUM-5: effect size not reported. (Notebook/report narrative; not fully added; flagged.)
- Additional: bytes validation accepted fractional/non-numeric; now rejected as INVALID_BYTES. Non-numeric bytes no longer counted as NEGATIVE_BYTES.
- STOP enforcement present at metric level; added enforce_stop_condition + run_pipeline boundary and empty-input safety.
- Output publication uses unique temp files; documented partial-replacement recovery.

## Key measured metrics
- Input rows: 10,300
- Clean rows: 9,382
- Quarantine rows: 918
- Imputation median: 5,187,972
- Imputed rows: 35
- Invalid timestamps: 190; out-of-range: 100; combined rate 2.8155% (below 5%, no STOP)
- Error events: 3,053; error rate 32.54%
- Malicious rows: 456 (4.86%)
- Nonempty anomaly_type: 365; benign with nonempty anomaly_type: 352
- Distinct source IPs: 9,340 (99.55% unique)
- Top source IP by bytes: 192.168.213.49 with 3 events and 20,500,028 bytes
