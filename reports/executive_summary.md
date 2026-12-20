# Executive Summary: Network Traffic Analytics

**What happened:** We cleaned 10,300 raw network events and kept 9,382 trustworthy events (8.91% removed for data quality issues). The cleaned traffic totals 48.8 billion bytes across 2024, with an error rate of 32.5%.

**Key findings**

1. **One in three events fail.** 32.5% of clean events are TIMEOUT or RESET. This is the largest operational issue and should be investigated by destination port and protocol before adding capacity.
2. **Data quality costs 8.9% of input.** 918 rows were quarantined for bad timestamps, IPs, ports, negative bytes, or duplicates. Adding validation at ingestion would reduce this.
3. **Security labels are unreliable.** 443 of 456 malicious events have no anomaly type, and 352 of 365 anomaly-typed events are labeled benign. Do not use these labels for automated decisions.
4. **Source IPs are almost unique.** 9,340 distinct source IPs among 9,382 events. Top-source rankings are not meaningful; use port and protocol segments instead.
5. **No significant traffic differences by anomaly type.** Compared with benign records that have no anomaly type, byte distributions and error rates are similar across anomaly types (all statistical tests above 0.05).

**Recommended actions**

- Monitor error rate daily with a 30% warning threshold.
- Add ingestion validation for timestamp, IP, port, and bytes.
- Fix the labeling pipeline before using labels for security decisions.
- Use port and protocol segments, not source IP rankings, for operational analysis.

**Caveats:** Analysis covers 2024 UTC only. 35 missing byte values were estimated. 232 unknown statuses are not counted as errors.
