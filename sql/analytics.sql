-- analytics.sql
-- Required analytical queries and daily KPIs for the clean network traffic mart.
-- Error event definition: status IN ('TIMEOUT', 'RESET'). UNKNOWN is not an error.
-- Dates are UTC. avg_bytes ignores NULL bytes. error_rate = error_events / total_events.

-- 1. Top 5 error sources
SELECT
    src_ip,
    SUM(error_events) AS total_error_events
FROM mart_daily_network_stats
GROUP BY src_ip
ORDER BY total_error_events DESC, src_ip
LIMIT 5;

-- 2. Daily traffic ranking by total bytes
SELECT
    event_date,
    src_ip,
    total_bytes,
    RANK() OVER (
        PARTITION BY event_date
        ORDER BY total_bytes DESC NULLS LAST
    ) AS daily_rank
FROM mart_daily_network_stats
ORDER BY event_date, daily_rank, src_ip;

-- 3. Weekly trend: 7-day trailing moving average of daily total events on a complete date spine
-- Note: Days 1-6 use a partial trailing window (1..6 days), missing days are zero-filled.
WITH daily_totals AS (
    SELECT
        event_date,
        SUM(total_events) AS daily_events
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
),
filled AS (
    SELECT
        s.event_date,
        COALESCE(d.daily_events, 0) AS daily_events
    FROM date_spine AS s
    LEFT JOIN daily_totals AS d USING (event_date)
)
SELECT
    event_date,
    daily_events,
    AVG(daily_events) OVER (
        ORDER BY event_date
        ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
    ) AS moving_avg_7d_events
FROM filled
ORDER BY event_date;

-- 4. Daily KPIs
SELECT
    event_date,
    SUM(total_events) AS total_events,
    SUM(total_bytes) AS total_bytes,
    -- Equivalent to AVG(bytes) when clean bytes are non-null (after batch median imputation).
    SUM(total_bytes) * 1.0 / NULLIF(SUM(total_events), 0) AS avg_bytes_per_event,
    SUM(error_events) * 1.0 / NULLIF(SUM(total_events), 0) AS error_rate,
    COUNT(DISTINCT src_ip) AS distinct_src_ips
FROM mart_daily_network_stats
GROUP BY event_date
ORDER BY event_date;

-- 5. Malicious share by day (from staging, because label is event-level)
SELECT
    CAST(timestamp AS DATE) AS event_date,
    COUNT(*) FILTER (WHERE label = 'malicious') * 1.0 / NULLIF(COUNT(*), 0) AS malicious_share,
    COUNT(*) FILTER (WHERE label = 'malicious') AS malicious_events
FROM stg_network_logs
GROUP BY 1
ORDER BY 1;
