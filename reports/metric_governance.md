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
