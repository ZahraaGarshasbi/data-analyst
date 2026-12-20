-- Example consumer queries for the semantic layer.
-- Run after sql/schema.sql and sql/staging.sql.

-- Daily KPI summary
SELECT
    event_date,
    SUM(total_events) AS total_events,
    SUM(total_bytes) AS total_bytes,
    SUM(error_events) * 1.0 / NULLIF(SUM(total_events), 0) AS error_rate,
    COUNT(DISTINCT src_ip) AS distinct_src_ips
FROM mart_daily_network_stats
GROUP BY event_date
ORDER BY event_date;

-- Top 5 error sources
SELECT
    src_ip,
    SUM(error_events) AS total_error_events
FROM mart_daily_network_stats
GROUP BY src_ip
ORDER BY total_error_events DESC
LIMIT 5;

-- 7-day moving average of daily events
WITH daily_totals AS (
    SELECT event_date, SUM(total_events) AS daily_events
    FROM mart_daily_network_stats
    GROUP BY event_date
),
date_spine AS (
    SELECT CAST(d AS DATE) AS event_date
    FROM (
        SELECT UNNEST(generate_series(
            (SELECT MIN(event_date) FROM daily_totals),
            (SELECT MAX(event_date) FROM daily_totals),
            INTERVAL 1 DAY
        )) AS d
    )
)
SELECT
    s.event_date,
    COALESCE(d.daily_events, 0) AS daily_events,
    AVG(COALESCE(d.daily_events, 0)) OVER (
        ORDER BY s.event_date
        ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
    ) AS moving_avg_7d_events
FROM date_spine AS s
LEFT JOIN daily_totals AS d USING (event_date)
ORDER BY s.event_date;

-- Error rate by protocol (from stg_network_logs, do not mix with mart_daily_network_stats)
SELECT
    protocol,
    COUNT(*) AS total_events,
    COUNT(*) FILTER (WHERE status IN ('TIMEOUT', 'RESET')) AS error_events,
    COUNT(*) FILTER (WHERE status IN ('TIMEOUT', 'RESET')) * 1.0 / NULLIF(COUNT(*), 0) AS error_rate
FROM stg_network_logs
GROUP BY protocol
ORDER BY total_events DESC, protocol;
