# 04. Data and SQL Reconciliation

## Data
- Input rows: 10,300; Clean: 9,382; Quarantine: 918; sum matches input.
- Imputation median: 5,187,972; imputed rows: 35.
- Combined invalid timestamp rate: 2.8155% (190 missing/unparseable + 100 out-of-range); below 5% STOP threshold; STOP not triggered.
- Error events: 3,053; error rate 32.54%.
- Malicious rows: 456 (4.86%).
- Nonempty anomaly_type: 365; benign with nonempty anomaly_type: 352.
- Distinct source IPs: 9,340 (99.55% unique).
- Top source IP by bytes: 192.168.213.49, 3 events, 20,500,028 bytes.

## SQL
- schema.sql, staging.sql, analytics.sql executed successfully in DuckDB.
- stg_network_logs: 9,382; rejected_network_logs: 918; mart_daily_network_stats: 9,382 (grain event_date + src_ip).
- Per-group reconciliation (SQL mart vs pandas) passed: total_events, total_bytes, error_events match for every group; row counts match.
- Mart grain verified as (event_date, src_ip); one row per group.
- Error definition: status IN ('TIMEOUT','RESET'); UNKNOWN excluded from numerator but included in denominator of error_rate.

## Float tolerance
- avg_bytes compared via SQL/pandas; no discrepancy beyond floating point (not separately asserted; mart sums exact).
