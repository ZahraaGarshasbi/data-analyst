# Data Quality Report: Network Traffic Logs

## 1. Source and scope

- Raw input: `network_logs_dirty.csv`
- Rows: 10,300
- Columns: 9 (`timestamp`, `src_ip`, `dst_ip`, `port`, `bytes`, `protocol`, `status`, `label`, `anomaly_type`)
- Batch ID (SHA-256 of the raw file): `c9d80a0be9cb4006a5cae9f05986b6f33a13ee97c64a4111feea881a0830b4db`
- Output rows: 9,382 clean + 918 quarantined = 10,300 (exact reconciliation)

## 2. Pipeline stop condition

Denominator: all 10,300 input rows. Threshold: strictly greater than 5%.

| Timestamp issue | Count | Rate |
|---|---:|---:|
| Missing | 62 | 0.60% |
| Unparseable | 128 | 1.24% |
| Missing + unparseable | 190 | 1.84% |
| Out of range (outside 2024) | 100 | 0.97% |
| Combined | 290 | 2.82% |

The conservative combined rate is 2.82%, below the 5% threshold. **STOP is not triggered**, and the pipeline continues. The 1.84% missing/unparseable rate is also reported separately.

## 3. Cleaning rule order and rejection priority

1. `INVALID_TIMESTAMP` (missing or unparseable timestamp)
2. `TIMESTAMP_OUT_OF_RANGE` (valid parse but outside 2024-01-01 00:00:00 to 2024-12-31 23:59:59 UTC)
3. `MISSING_REQUIRED_FIELD` (empty `src_ip` or `dst_ip`)
4. `INVALID_IP` (malformed IPv4)
5. `INVALID_PORT` (empty, non-integer, or outside 1..65535)
6. `INVALID_BYTES` (non-integer or outside `int64` range; 0 rows in this batch)
7. `NEGATIVE_BYTES` (bytes present and less than 0)
8. `DUPLICATE_RECORD` (duplicate composite key `timestamp + src_ip + dst_ip + port` among otherwise valid rows)

Each quarantined row receives exactly one primary `rejection_reason` using this order. Validation happens before deduplication, so an invalid earlier row cannot remove a later valid row.

## 4. Quality scorecard (non-exclusive occurrence counts)

One row can contribute to more than one issue. Occurrence counts therefore do not sum to the quarantine count.

Byte sums use exact integer (int64) arithmetic, not float64. `affected_abs_bytes` is the sum of absolute byte values; `affected_bytes_share` uses `affected_abs_bytes` divided by the total absolute bytes observed, so negative rows cannot hide their volume impact.

| Issue | Occurrences | Rate | Quarantined | Affected bytes (signed) | Affected abs bytes | Byte share |
|---|---:|---:|---:|---:|---:|---:|
| INVALID_TIMESTAMP | 190 | 1.84% | 190 | 944,021,911 | 944,021,911 | 1.78% |
| TIMESTAMP_OUT_OF_RANGE | 100 | 0.97% | 100 | 501,046,352 | 501,046,352 | 0.94% |
| MISSING_REQUIRED_FIELD | 81 | 0.79% | 81 | 457,330,599 | 457,330,599 | 0.86% |
| INVALID_IP | 85 | 0.83% | 85 | 438,976,980 | 438,976,980 | 0.83% |
| INVALID_PORT | 125 | 1.21% | 125 | 676,109,042 | 676,109,042 | 1.27% |
| NEGATIVE_BYTES | 50 | 0.49% | 50 | -251,354 | 251,354 | 0.0005% |
| DUPLICATE_RECORD | 288 | 2.80% | 287 | 1,518,582,028 | 1,518,582,028 | 2.86% |
| MISSING_BYTES (imputed, not quarantined) | 35 | 0.34% | 0 | 0 (unknown) | 0 | 0.00% |
| EMPTY_STATUS (set to UNKNOWN) | 234 | 2.27% | 0 | 1,209,644,082 | 1,209,644,082 | 2.28% |

Quarantine counts by primary reason:

| Rejection reason | Count |
|---|---:|
| INVALID_TIMESTAMP | 190 |
| INVALID_PORT | 125 |
| TIMESTAMP_OUT_OF_RANGE | 100 |
| INVALID_IP | 85 |
| MISSING_REQUIRED_FIELD | 81 |
| NEGATIVE_BYTES | 50 |
| DUPLICATE_RECORD | 287 |
| Total | 918 |

The duplicate occurrence count is 288, while the quarantined duplicate count is 287. The difference of one row is the conflicting duplicate group where the first row has negative bytes and is already removed by `NEGATIVE_BYTES`; only the second, valid row remains, so no duplicate is quarantined from that group.

## 5. Imputation

- Missing `bytes`: 35 rows, all in otherwise valid records.
- Imputation value: median of non-negative bytes among clean-eligible records = 5,187,972 bytes.
- Imputed volume: 35 x 5,187,972 = 181,579,020 bytes.
- Rejected and negative-byte records are excluded from the median calculation.
- Median rounding policy: for an even count, the mean of the two middle values is rounded half up to an integer (values 10 and 11 give 11). This keeps `bytes` an integer in the clean output.

## 6. Normalization

- Empty `status` (234 rows) is set to `UNKNOWN`. `UNKNOWN` is not an error event.
- `protocol` values are preserved as observed: TCP, UDP, HTTP, DNS, FTP, SSH, HTTPS, ICMP.

## 7. Impact on downstream analysis

- Rows removed from analysis: 918 (8.91% of input).
- Traffic volume removed: 4,529,668,149 observed bytes from quarantined rows.
- Clean dataset contains 9,382 events and 48,800,398,389 bytes.
- Error rate and KPIs are calculated on the clean dataset only. Quarantined rows are reported separately and are never silently mixed into KPIs.

## 8. Determinism and output safety

- `source_record_id` is the 1-based physical data row number from the raw CSV.
- `batch_id` is the SHA-256 hash of the raw input file.
- Deduplication keeps the row with the smallest `source_record_id`.
- Both Parquet files are written to temporary files and validated. Both previous files are backed up before publishing. If either `os.replace` fails, both files are restored to the previous run (or removed when no previous file existed), so clean and quarantine always come from one run.
- Quarantine keeps the original bytes text in `bytes_raw` (e.g. `abc` or an out-of-range integer). `bytes` is a nullable parsed integer.
- SQL loading is a full refresh inside one explicit transaction (`BEGIN TRANSACTION ... COMMIT`), not batch_id-based incremental loading. See `DATA_DICTIONARY.md`.
- Reruns are idempotent: the same input file produces the same outputs.