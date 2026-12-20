# Analysis Summary: Network Traffic Analytics

## 1. Dataset used

- Clean events: 9,382 (from 10,300 raw rows after removing 918 quarantined rows)
- Date range (UTC): 2024-01-01 01:15:45 to 2024-12-31 23:14:19
- Total bytes: 48,800,398,389
- Overall error rate: 32.54% (95% Wilson CI: 31.60% to 33.50%; error = status TIMEOUT or RESET)
- Malicious share: 4.86% (456 events; 95% Wilson CI: 4.44% to 5.31%)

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

![Daily events](figures/daily_events.png)
*Figure 1. Daily event counts across 2024.*

![Daily trend](figures/daily_trend.png)
*Figure 2. 7-day moving average of daily events (flat, no sustained spike).*

![Events by weekday and UTC hour](figures/heatmap_hour_weekday.png)
*Figure 3. Event counts by weekday and UTC hour (near-uniform).*

## 4. Segment profiling

Protocol counts are balanced (TCP 1,200, DNS 1,199, HTTP 1,193, UDP 1,189, FTP 1,170, SSH 1,161, HTTPS 1,161, ICMP 1,109). Error rates by protocol are similar, so protocol alone is not a strong error driver.

Port buckets: well-known (1-1023) 3,160 events; registered (1024-49151) 4,856; ephemeral (49152-65535) 1,366.

Status mix: SUCCESS 1,600, RESET 1,574, UNREACHABLE 1,532, ERROR 1,494, TIMEOUT 1,479, REFUSED 1,471, UNKNOWN 232. Error rate is 32.54%.

Top talkers: because `src_ip` is nearly unique (9,340 distinct of 9,382 rows, 99.55%), even the top source IP by bytes has only 3 events. Source-level rankings are therefore not reliable operational attribution.

![Protocol and port](figures/protocol_port.png)
*Figure 4. Protocol counts and port-bucket distribution.*

![Status mix](figures/status.png)
*Figure 5. Status mix (error rate 32.54%).*

![Top sources](figures/top_sources.png)
*Figure 6. Top source IPs by bytes (degenerate: only 3 events each).*

## 5. Diagnostic profiles: anomaly types vs disjoint reference group

Reference group: `label = benign` **and** empty `anomaly_type` (n = 8,574). Each anomaly type group is compared with this group, and the two samples share no rows (anomaly-typed rows are never in the reference group).

| Anomaly type | Count | Median bytes | Reference median bytes | Error rate | Mann-Whitney p (raw) | Holm-adjusted p | Rank-biserial r |
|---|---:|---:|---:|---:|---:|---:|---:|
| port_scan | 80 | 4,587,031 | 5,187,972 | 31.25% | 0.378 | 1.000 | -0.057 |
| ddos | 95 | 5,546,799 | 5,187,972 | 26.32% | 0.732 | 1.000 | 0.020 |
| brute_force | 103 | 5,364,190 | 5,187,972 | 31.07% | 0.530 | 1.000 | -0.036 |
| data_exfil | 87 | 5,369,105 | 5,187,972 | 33.33% | 0.943 | 1.000 | 0.004 |

No anomaly type shows a statistically significant byte difference from untyped benign records (all raw p-values above 0.05, Holm-adjusted p = 1.000, and near-zero effect sizes |r| <= 0.057). Error rates across anomaly types are close to the overall 32.54%. Because most anomaly-typed records carry `label = benign` (352 of 365), these tests compare typed vs untyped records and do not validate the `label` column.

![Anomaly bytes](figures/anomaly_bytes.png)
*Figure 7. Median bytes by anomaly type vs untyped benign reference.*

Cross-tab of `label` and `anomaly_type`:

| | brute_force | data_exfil | ddos | port_scan |
|---|---:|---:|---:|---:|
| benign | 98 | 85 | 90 | 79 |
| malicious | 5 | 2 | 5 | 1 |

Most malicious events (443 of 456) have no anomaly type. Most anomaly-typed events (352 of 365) are labeled benign. This is a documented inconsistency in the source data.

## 6. Statistical soundness

- Malicious vs benign bytes: Mann-Whitney U = 2,103,991.0, p = 0.222, rank-biserial r = 0.034 (negligible effect; no significant difference in byte distributions).
- Status mix by label: chi-square = 5.126, p = 0.528, dof = 6, Cramér's V = 0.023 (no significant association).
- Proportions: 95% Wilson CIs are 31.60%–33.50% for overall error rate and 4.44%–5.31% for malicious share.
- All anomaly-type comparisons use disjoint samples (anomaly-typed group vs benign records with empty `anomaly_type`), have raw p-values above 0.05, Holm-Bonferroni adjusted p = 1.000, and |r| <= 0.057, so differences are not statistically supported.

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
- The reference group (n = 8,574) contains only benign records without an anomaly type; comparisons describe typed vs untyped traffic, not attack vs normal traffic.
