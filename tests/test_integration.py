import sys
from pathlib import Path

import duckdb
import pandas as pd
import pytest
import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def test_parquet_roundtrip_and_counts():
    clean = pd.read_parquet(PROJECT_ROOT / "data" / "clean_network_logs.parquet")
    quarantine = pd.read_parquet(PROJECT_ROOT / "data" / "quarantine_logs.parquet")
    assert len(clean) == 9382
    assert len(quarantine) == 918
    assert len(clean) + len(quarantine) == 10300
    assert clean["source_record_id"].is_unique
    assert quarantine["rejection_reason"].notna().all()


def test_sql_schema_staging_analytics():
    con = duckdb.connect()
    for name in ["schema.sql", "staging.sql", "analytics.sql"]:
        con.execute((PROJECT_ROOT / "sql" / name).read_text(encoding="utf-8"))
    assert con.execute("SELECT COUNT(*) FROM stg_network_logs").fetchone()[0] == 9382
    assert con.execute("SELECT COUNT(*) FROM rejected_network_logs").fetchone()[0] == 918
    assert con.execute("SELECT COUNT(*) FROM mart_daily_network_stats").fetchone()[0] == 9382
    port_type = con.execute(
        "SELECT data_type FROM information_schema.columns "
        "WHERE table_name = 'stg_network_logs' AND column_name = 'port'"
    ).fetchone()[0]
    assert port_type == "INTEGER"
    con.close()


def test_sql_vs_pandas_reconciliation():
    clean = pd.read_parquet(PROJECT_ROOT / "data" / "clean_network_logs.parquet")
    con = duckdb.connect()
    for name in ["schema.sql", "staging.sql"]:
        con.execute((PROJECT_ROOT / "sql" / name).read_text(encoding="utf-8"))
    mart_events, mart_bytes, mart_errors = con.execute(
        "SELECT SUM(total_events), SUM(total_bytes), SUM(error_events) FROM mart_daily_network_stats"
    ).fetchone()
    con.close()
    assert mart_events == len(clean)
    assert mart_bytes == int(clean["bytes"].sum())
    assert mart_errors == int(clean["status"].isin(["TIMEOUT", "RESET"]).sum())


def test_metrics_yaml_valid():
    doc = yaml.safe_load((PROJECT_ROOT / "metrics" / "definitions.yml").read_text(encoding="utf-8"))
    assert "metrics" in doc
    assert len(doc["metrics"]) >= 8
    names = {m["name"] for m in doc["metrics"]}
    assert {"total_events", "error_rate", "total_bytes"}.issubset(names)


def test_examples_sql_runs():
    con = duckdb.connect()
    for name in ["schema.sql", "staging.sql"]:
        con.execute((PROJECT_ROOT / "sql" / name).read_text(encoding="utf-8"))
    sql = (PROJECT_ROOT / "metrics" / "examples.sql").read_text(encoding="utf-8")
    for stmt in [s.strip() for s in sql.split(";") if s.strip()]:
        con.execute(stmt)
    con.close()


def test_dashboard_module_imports():
    import dashboards.app as app

    assert hasattr(app, "load_data")
    assert hasattr(app, "main")
