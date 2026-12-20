-- staging.sql
-- Populate the raw, staging, rejected, and analytics mart tables defined in schema.sql
-- from the Parquet deliverables, preserving PRIMARY KEY and column type constraints.
-- Run from the project root after schema.sql so relative Parquet paths resolve.
-- Load mode: FULL REFRESH. The four tables are emptied and reloaded from the
-- Parquet deliverables on every run. This makes a rerun on the same input file
-- reproducible, but it is not batch_id-based incremental loading. All statements
-- run in one explicit transaction so a failure leaves no partial state.

BEGIN TRANSACTION;

DELETE FROM mart_daily_network_stats;
DELETE FROM stg_network_logs;
DELETE FROM rejected_network_logs;
DELETE FROM raw_network_logs;

INSERT INTO raw_network_logs (
    source_record_id,
    batch_id,
    timestamp,
    src_ip,
    dst_ip,
    port,
    bytes,
    protocol,
    status,
    label,
    anomaly_type,
    is_quarantined
)
SELECT
    source_record_id,
    batch_id,
    CAST(timestamp AS TIMESTAMP) AS timestamp,
    src_ip,
    dst_ip,
    CAST(port AS INTEGER) AS port,
    CAST(bytes AS BIGINT) AS bytes,
    protocol,
    status,
    label,
    anomaly_type,
    FALSE AS is_quarantined
FROM read_parquet('data/clean_network_logs.parquet')
UNION ALL
SELECT
    source_record_id,
    batch_id,
    TRY_CAST(timestamp AS TIMESTAMP) AS timestamp,
    src_ip,
    dst_ip,
    TRY_CAST(port AS INTEGER) AS port,
    TRY_CAST(bytes AS BIGINT) AS bytes,
    protocol,
    status,
    label,
    anomaly_type,
    TRUE AS is_quarantined
FROM read_parquet('data/quarantine_logs.parquet');

INSERT INTO stg_network_logs (
    source_record_id,
    batch_id,
    timestamp,
    src_ip,
    dst_ip,
    port,
    bytes,
    protocol,
    status,
    label,
    anomaly_type
)
SELECT
    source_record_id,
    batch_id,
    timestamp,
    src_ip,
    dst_ip,
    port,
    bytes,
    protocol,
    status,
    label,
    anomaly_type
FROM raw_network_logs
WHERE is_quarantined = FALSE;

INSERT INTO rejected_network_logs (
    source_record_id,
    batch_id,
    timestamp,
    src_ip,
    dst_ip,
    port,
    bytes,
    protocol,
    status,
    label,
    anomaly_type,
    bytes_raw,
    rejection_reason
)
SELECT
    source_record_id,
    batch_id,
    timestamp,
    src_ip,
    dst_ip,
    port,
    bytes,
    protocol,
    status,
    label,
    anomaly_type,
    bytes_raw,
    rejection_reason
FROM read_parquet('data/quarantine_logs.parquet');

INSERT INTO mart_daily_network_stats (
    event_date,
    src_ip,
    total_events,
    total_bytes,
    avg_bytes,
    error_events
)
SELECT
    CAST(timestamp AS DATE) AS event_date,
    src_ip,
    COUNT(*)::BIGINT AS total_events,
    SUM(bytes)::BIGINT AS total_bytes,
    AVG(bytes) AS avg_bytes,
    COUNT(*) FILTER (WHERE status IN ('TIMEOUT', 'RESET'))::BIGINT AS error_events
FROM stg_network_logs
GROUP BY 1, 2;

COMMIT;
