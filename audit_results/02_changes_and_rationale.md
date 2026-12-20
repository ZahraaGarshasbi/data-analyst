# 02. Changes and Rationale

## Files changed in working copy

### data/cleaning.py
- Finding: bytes validation accepted fractional/non-numeric/overflow; non-numeric bytes counted as NEGATIVE_BYTES.
  - Change: validate_bytes now requires integer form and int64 range; added invalid_bytes mask and INVALID_BYTES reason.
  - Test: test_bytes_invalid, test_nonnumeric_bytes.
- Finding: quarantine port converted to numeric, losing raw text like "abc".
  - Change: preserve raw port text in quarantine_frame["port"] (object column).
  - Test: test_raw_port_preserved.
- Finding: empty input could produce NaN rates.
  - Change: safe division by total_rows; stop_triggered False for empty input.
  - Test: test_empty_input.
- Finding: STOP only computed, not enforced at publication boundary.
  - Change: added enforce_stop_condition() and run_pipeline() (load -> clean -> enforce STOP -> write_outputs).
  - Test: test_enforce_stop.
- Finding: output temp files used fixed names.
  - Change: unique temp file names per write; documented partial-replacement recovery.
  - Test: test_atomic_write_outputs (existing).

### dashboards/app.py
- Finding: empty anomaly selection still showed benign rows.
  - Change: added anomaly_label ("benign" for empty), filter_data() function; empty selection returns no rows; label explains behavior.
  - Test: test_dashboard_empty.

### sql/schema.sql
- Finding: rejected_network_logs.port typed DOUBLE dropped invalid text.
  - Change: port column to VARCHAR to preserve raw values.

### reports/*.md
- Fixed 386/402 -> 352/365 (HIGH-1).
- Fixed top talker claim: top source has 3 events, not 1 (MEDIUM-3).

### notebooks/01_profiling_cleaning.ipynb
- Added enforce_stop_condition before write_outputs.

### tests/test_regression_validation.py (new)
- 14 focused tests: STOP boundaries 4.99/5.00/5.01, empty input, categories, port/bytes boundaries, non-numeric bytes, raw port, duplicate smallest id, dashboard filter, SQL per-group reconciliation.

## Requirement distinction
- Employer requirements preserved: cleaning policy, STOP >5%, mart grain, metrics definitions.
- Changes are corrections/robustness, not requirement weakening.
