-- schema.sql
-- DuckDB DDL for the network traffic analytics model.
-- Grain and keys follow DATA_DICTIONARY.md.

CREATE TABLE IF NOT EXISTS raw_network_logs (
    source_record_id BIGINT NOT NULL,
    batch_id VARCHAR NOT NULL,
    timestamp TIMESTAMP,
    src_ip VARCHAR,
    dst_ip VARCHAR,
    port INTEGER,
    bytes BIGINT,
    protocol VARCHAR,
    status VARCHAR,
    label VARCHAR,
    anomaly_type VARCHAR,
    is_quarantined BOOLEAN NOT NULL,
    -- Idempotency: one physical row per input row within a batch.
    PRIMARY KEY (batch_id, source_record_id)
);

CREATE TABLE IF NOT EXISTS stg_network_logs (
    source_record_id BIGINT NOT NULL,
    batch_id VARCHAR NOT NULL,
    timestamp TIMESTAMP NOT NULL,
    src_ip VARCHAR NOT NULL,
    dst_ip VARCHAR NOT NULL,
    port INTEGER NOT NULL,
    bytes BIGINT,
    protocol VARCHAR,
    status VARCHAR NOT NULL,
    label VARCHAR,
    anomaly_type VARCHAR,
    -- Grain: one row per valid network event.
    PRIMARY KEY (batch_id, source_record_id)
);

CREATE TABLE IF NOT EXISTS rejected_network_logs (
    source_record_id BIGINT NOT NULL,
    batch_id VARCHAR NOT NULL,
    timestamp VARCHAR,
    src_ip VARCHAR,
    dst_ip VARCHAR,
    port VARCHAR,
    bytes BIGINT,
    bytes_raw VARCHAR,
    protocol VARCHAR,
    status VARCHAR,
    label VARCHAR,
    anomaly_type VARCHAR,
    rejection_reason VARCHAR NOT NULL,
    -- Grain: one row per quarantined input row.
    PRIMARY KEY (batch_id, source_record_id)
);

CREATE TABLE IF NOT EXISTS mart_daily_network_stats (
    event_date DATE NOT NULL,
    src_ip VARCHAR NOT NULL,
    total_events BIGINT NOT NULL,
    total_bytes BIGINT,
    avg_bytes DOUBLE,
    error_events BIGINT NOT NULL,
    -- Grain: one row per (event_date, src_ip).
    PRIMARY KEY (event_date, src_ip)
);
