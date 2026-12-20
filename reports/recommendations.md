# Recommendations

## Finding 1: Error rate is high (32.54%)

- Evidence: 3,053 of 9,382 clean events are TIMEOUT or RESET.
- Action: Add an error-rate monitor on the daily mart with a 30% warning threshold and 40% critical threshold. Investigate TIMEOUT/RESET by destination port and protocol before adding capacity.
- Expected impact: Catch regressions within one day; reduce time spent on unexplained failures.
- Trade-off: Thresholds are based on one year of data; seasonal traffic may require recalibration.

## Finding 2: Data quality removes 8.91% of input rows

- Evidence: 918 of 10,300 rows are quarantined; 35 bytes values are imputed; 234 raw statuses (232 in the clean dataset) are set to UNKNOWN.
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
