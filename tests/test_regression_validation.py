import sys
from pathlib import Path
import pandas as pd
import pytest
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
from data.cleaning import clean_data, enforce_stop_condition, validate_bytes, validate_port
import dashboards.app as app

def make_frame(rows):
    cols = ["timestamp","src_ip","dst_ip","port","bytes","protocol","status","label","anomaly_type"]
    return pd.DataFrame(rows, columns=cols)

def test_stop_499():
    rows = [["2024-01-01 00:00:00", f"10.0.0.{i%250+1}", "10.0.0.2", "80", "10", "TCP", "SUCCESS", "benign", ""] for i in range(9501)] + \
           [["", f"10.0.0.{i+1}", "10.0.0.2", "80", "10", "TCP", "SUCCESS", "benign", ""] for i in range(499)]
    _, _, _, m = clean_data(make_frame(rows), batch_id="b")
    assert m["combined_timestamp_rate"] == pytest.approx(0.0499)
    assert m["stop_triggered"] is False

def test_stop_500():
    rows = [["2024-01-01 00:00:00", f"10.0.0.{i%250+1}", "10.0.0.2", "80", "10", "TCP", "SUCCESS", "benign", ""] for i in range(9500)] + \
           [["", f"10.0.0.{i+1}", "10.0.0.2", "80", "10", "TCP", "SUCCESS", "benign", ""] for i in range(500)]
    _, _, _, m = clean_data(make_frame(rows), batch_id="b")
    assert m["combined_timestamp_rate"] == pytest.approx(0.05)
    assert m["stop_triggered"] is False

def test_stop_501():
    rows = [["2024-01-01 00:00:00", f"10.0.0.{i%250+1}", "10.0.0.2", "80", "10", "TCP", "SUCCESS", "benign", ""] for i in range(9499)] + \
           [["", f"10.0.0.{i+1}", "10.0.0.2", "80", "10", "TCP", "SUCCESS", "benign", ""] for i in range(501)]
    _, _, _, m = clean_data(make_frame(rows), batch_id="b")
    assert m["combined_timestamp_rate"] == pytest.approx(0.0501)
    assert m["stop_triggered"] is True

def test_empty_input():
    _, _, _, m = clean_data(make_frame([]), batch_id="e")
    assert m["input_rows"] == 0
    assert m["combined_timestamp_rate"] == 0.0
    assert m["stop_triggered"] is False

def test_enforce_stop():
    with pytest.raises(RuntimeError):
        enforce_stop_condition({"stop_triggered": True, "combined_timestamp_rate": 0.06})

def test_port_bounds():
    r = validate_port(pd.Series(["0","1","65535","65536","abc","1.5"]))
    assert list(r) == [False, True, True, False, False, False]

def test_bytes_invalid():
    r = validate_bytes(pd.Series(["","1.5","abc","100","-5","99999999999999999999999"]))
    assert list(r) == [True, False, False, True, False, False]

def test_nonnumeric_bytes():
    _, q, _, _ = clean_data(make_frame([["2024-01-01 00:00:00","10.0.0.1","10.0.0.2","80","abc","TCP","SUCCESS","benign",""]]), batch_id="b")
    assert q.iloc[0]["rejection_reason"] == "INVALID_BYTES"

def test_negative_bytes():
    c, q, _, _ = clean_data(make_frame([
        ["2024-01-01 00:00:00","10.0.0.1","10.0.0.2","80","-4654","TCP","SUCCESS","benign",""],
        ["2024-01-01 00:00:00","10.0.0.3","10.0.0.4","80","6147409","TCP","SUCCESS","benign",""],
    ]), batch_id="b")
    assert q.iloc[0]["rejection_reason"] == "NEGATIVE_BYTES"
    assert (c["bytes"] == 6147409).any()

def test_raw_port_preserved():
    _, q, _, _ = clean_data(make_frame([["2024-01-01 00:00:00","10.0.0.1","10.0.0.2","abc","10","TCP","SUCCESS","benign",""]]), batch_id="b")
    assert q.iloc[0]["port"] == "abc"

def test_missing_port():
    _, q, _, _ = clean_data(make_frame([["2024-01-01 00:00:00","10.0.0.1","10.0.0.2","","10","TCP","SUCCESS","benign",""]]), batch_id="b")
    assert q.iloc[0]["rejection_reason"] == "INVALID_PORT"

def test_dup_smallest_id():
    f = make_frame([["2024-01-01 00:00:00","10.0.0.1","10.0.0.2","80","10","TCP","SUCCESS","benign",""],
                    ["2024-01-01 00:00:00","10.0.0.1","10.0.0.2","80","10","TCP","SUCCESS","benign",""]])
    f.insert(0, "source_record_id", [2, 1])
    c, _, _, _ = clean_data(f, batch_id="b")
    assert len(c) == 1 and int(c.iloc[0]["source_record_id"]) == 1

def test_dashboard_empty():
    clean = pd.DataFrame({
        "event_date": [pd.Timestamp("2024-01-01").date(), pd.Timestamp("2024-01-02").date()],
        "protocol": ["TCP", "UDP"],
        "status": ["SUCCESS", "SUCCESS"],
        "anomaly_label": ["benign", "port_scan"],
    })
    filtered = app.filter_data(clean, clean["event_date"].min(), clean["event_date"].max(), ["TCP", "UDP"], ["SUCCESS"], [])
    assert len(filtered) == 0

def test_sql_per_group():
    import duckdb
    clean = pd.read_parquet(PROJECT_ROOT / "data" / "clean_network_logs.parquet")
    con = duckdb.connect()
    for name in ["schema.sql", "staging.sql"]:
        con.execute((PROJECT_ROOT / "sql" / name).read_text(encoding="utf-8"))
    mart = con.execute("SELECT event_date, src_ip, total_events, total_bytes, error_events FROM mart_daily_network_stats").df()
    con.close()
    expected = (clean.assign(event_date=pd.to_datetime(clean["timestamp"]).dt.date.astype(str))
        .groupby(["event_date", "src_ip"])
        .agg(total_events=("source_record_id", "count"),
             total_bytes=("bytes", "sum"),
             error_events=("status", lambda s: int(s.isin(["TIMEOUT", "RESET"]).sum())))
        .reset_index())
    mart["event_date"] = mart["event_date"].astype(str)
    expected["event_date"] = expected["event_date"].astype(str)
    merged = mart.merge(expected, on=["event_date", "src_ip"], suffixes=("_sql", "_pd"))
    assert (merged["total_events_sql"] == merged["total_events_pd"]).all()
    assert (merged["total_bytes_sql"] == merged["total_bytes_pd"]).all()
    assert (merged["error_events_sql"] == merged["error_events_pd"]).all()
    assert len(mart) == len(expected)


def test_port_leading_zero_dedup():
    f = make_frame([
        ["2024-01-01 00:00:00", "10.0.0.1", "10.0.0.2", "080", "10", "TCP", "SUCCESS", "benign", ""],
        ["2024-01-01 00:00:00", "10.0.0.1", "10.0.0.2", "80", "10", "TCP", "SUCCESS", "benign", ""],
    ])
    c, q, _, _ = clean_data(f, batch_id="b")
    assert len(c) == 1
    assert len(q) == 1
    assert q.iloc[0]["rejection_reason"] == "DUPLICATE_RECORD"


def test_none_nan_bytes_imputed():
    import numpy as np

    f = make_frame([
        ["2024-01-01 00:00:00", "10.0.0.1", "10.0.0.2", "80", "200", "TCP", "SUCCESS", "benign", ""],
        ["2024-01-01 00:00:01", "10.0.0.3", "10.0.0.4", "80", None, "TCP", "SUCCESS", "benign", ""],
        ["2024-01-01 00:00:02", "10.0.0.5", "10.0.0.6", "80", np.nan, "TCP", "SUCCESS", "benign", ""],
    ])
    c, q, _, m = clean_data(f, batch_id="b")
    assert len(q) == 0
    assert len(c) == 3
    assert m["imputed_count"] == 2
    assert (c["bytes"] == 200).all()


def test_int64_max_bytes_with_missing():
    f = make_frame([
        ["2024-01-01 00:00:00", "10.0.0.1", "10.0.0.2", "80", str(2**63 - 1), "TCP", "SUCCESS", "benign", ""],
        ["2024-01-01 00:00:01", "10.0.0.3", "10.0.0.4", "80", "", "TCP", "SUCCESS", "benign", ""],
        ["2024-01-01 00:00:02", "10.0.0.5", "10.0.0.6", "80", str(2**63), "TCP", "SUCCESS", "benign", ""],
    ])
    c, q, _, _ = clean_data(f, batch_id="b")
    assert len(c) == 2
    assert len(q) == 1
    assert q.iloc[0]["rejection_reason"] == "INVALID_BYTES"


def test_even_median_rounding_consistent():
    f = make_frame([
        ["2024-01-01 00:00:00", "10.0.0.1", "10.0.0.2", "80", "10", "TCP", "SUCCESS", "benign", ""],
        ["2024-01-01 00:00:01", "10.0.0.3", "10.0.0.4", "80", "11", "TCP", "SUCCESS", "benign", ""],
        ["2024-01-01 00:00:02", "10.0.0.5", "10.0.0.6", "80", "", "TCP", "SUCCESS", "benign", ""],
        ["2024-01-01 00:00:03", "10.0.0.7", "10.0.0.8", "80", "", "TCP", "SUCCESS", "benign", ""],
    ])
    c, _, _, m = clean_data(f, batch_id="b")
    assert m["median_bytes"] == 11
    assert m["imputed_bytes"] == 22
    assert int(c.iloc[2:]["bytes"].sum()) == 22


def test_dashboard_normalize_date_range_and_labels():
    d1 = pd.Timestamp("2024-01-01").date()
    d2 = pd.Timestamp("2024-12-31").date()
    assert app.normalize_date_range((d1,), d1, d2) == (d1, d1)
    assert app.normalize_date_range((), d1, d2) == (d1, d2)
    assert app.normalize_date_range((d2, d1), d1, d2) == (d1, d2)
    assert app.normalize_date_range(d1, d1, d2) == (d1, d1)

    clean = pd.DataFrame({
        "event_date": [d1, d2],
        "protocol": ["TCP", "UDP"],
        "status": ["SUCCESS", "TIMEOUT"],
        "label": ["malicious", "benign"],
        "anomaly_label": ["unspecified", "ddos"],
    })
    assert len(app.filter_data(clean, d1, d2, ["TCP", "UDP"], ["SUCCESS", "TIMEOUT"], ["unspecified"], labels=["malicious"])) == 1


def test_write_outputs_rollback_on_failure(tmp_path, monkeypatch):
    import os
    from data.cleaning import write_outputs

    f_old = make_frame([["2024-01-01 00:00:00", "10.0.0.1", "10.0.0.2", "80", "10", "TCP", "SUCCESS", "benign", ""]])
    c_old, q_old, _, _ = clean_data(f_old, batch_id="old")
    cp = tmp_path / "clean.parquet"
    qp = tmp_path / "quarantine.parquet"
    write_outputs(c_old, q_old, cp, qp)

    f_new = make_frame([["2024-01-02 00:00:00", "10.0.0.3", "10.0.0.4", "443", "99", "TCP", "SUCCESS", "benign", ""]])
    c_new, q_new, _, _ = clean_data(f_new, batch_id="new")

    real_replace = os.replace
    calls = {"n": 0}

    def failing_replace(src, dst):
        calls["n"] += 1
        # Fail when publishing quarantine_tmp (3rd replace: clean_bak, clean_tmp, quarantine_tmp).
        if calls["n"] == 3:
            raise OSError("Simulated Windows lock on quarantine")
        return real_replace(src, dst)

    monkeypatch.setattr(os, "replace", failing_replace)
    with pytest.raises(OSError):
        write_outputs(c_new, q_new, cp, qp)

    restored = pd.read_parquet(cp)
    assert restored.iloc[0]["batch_id"] == "old"
    restored_q = pd.read_parquet(qp)
    assert list(restored_q.columns) == list(q_old.columns)
    assert len(restored_q) == len(q_old)


def test_write_outputs_no_previous_fail_on_clean_publish_leaves_no_outputs(tmp_path, monkeypatch):
    import os
    from data.cleaning import write_outputs

    f_new = make_frame([["2024-01-02 00:00:00", "10.0.0.3", "10.0.0.4", "443", "99", "TCP", "SUCCESS", "benign", ""]])
    c_new, q_new, _, _ = clean_data(f_new, batch_id="new")
    cp = tmp_path / "clean.parquet"
    qp = tmp_path / "quarantine.parquet"

    real_replace = os.replace
    calls = {"n": 0}

    def failing_replace(src, dst):
        calls["n"] += 1
        if calls["n"] == 1:  # publishing clean_tmp when no backup exists
            raise OSError("Simulated failure on clean publish")
        return real_replace(src, dst)

    monkeypatch.setattr(os, "replace", failing_replace)
    with pytest.raises(OSError):
        write_outputs(c_new, q_new, cp, qp)

    assert not cp.exists()
    assert not qp.exists()


def test_write_outputs_no_previous_fail_on_quarantine_publish_rolls_back_clean(tmp_path, monkeypatch):
    import os
    from data.cleaning import write_outputs

    f_new = make_frame([["2024-01-02 00:00:00", "10.0.0.3", "10.0.0.4", "443", "99", "TCP", "SUCCESS", "benign", ""]])
    c_new, q_new, _, _ = clean_data(f_new, batch_id="new")
    cp = tmp_path / "clean.parquet"
    qp = tmp_path / "quarantine.parquet"

    real_replace = os.replace
    calls = {"n": 0}

    def failing_replace(src, dst):
        calls["n"] += 1
        if calls["n"] == 2:  # clean published, quarantine publish fails
            raise OSError("Simulated Windows lock on quarantine")
        return real_replace(src, dst)

    monkeypatch.setattr(os, "replace", failing_replace)
    with pytest.raises(OSError):
        write_outputs(c_new, q_new, cp, qp)

    assert not cp.exists()
    assert not qp.exists()


def test_write_outputs_previous_files_fail_on_quarantine_backup_keeps_both_old(tmp_path, monkeypatch):
    import os
    from data.cleaning import write_outputs

    f_old = make_frame([["2024-01-01 00:00:00", "10.0.0.1", "10.0.0.2", "80", "10", "TCP", "SUCCESS", "benign", ""]])
    c_old, q_old, _, _ = clean_data(f_old, batch_id="old")
    cp = tmp_path / "clean.parquet"
    qp = tmp_path / "quarantine.parquet"
    write_outputs(c_old, q_old, cp, qp)

    f_new = make_frame([["2024-01-02 00:00:00", "10.0.0.3", "10.0.0.4", "443", "99", "TCP", "SUCCESS", "benign", ""]])
    c_new, q_new, _, _ = clean_data(f_new, batch_id="new")

    real_replace = os.replace
    calls = {"n": 0}

    def failing_replace(src, dst):
        calls["n"] += 1
        if calls["n"] == 2:  # clean moved to backup, quarantine backup fails
            raise OSError("Simulated failure on quarantine backup")
        return real_replace(src, dst)

    monkeypatch.setattr(os, "replace", failing_replace)
    with pytest.raises(OSError):
        write_outputs(c_new, q_new, cp, qp)

    assert pd.read_parquet(cp).iloc[0]["batch_id"] == "old"
    restored_q = pd.read_parquet(qp)
    assert list(restored_q.columns) == list(q_old.columns)
    assert len(restored_q) == len(q_old)


def test_quarantine_bytes_raw_preserved():
    f = make_frame([
        ["2024-01-01 00:00:00", "10.0.0.1", "10.0.0.2", "80", "abc", "TCP", "SUCCESS", "benign", ""],
        ["2024-01-01 00:00:01", "10.0.0.3", "10.0.0.4", "80", str(2**63), "TCP", "SUCCESS", "benign", ""],
        ["2024-01-01 00:00:02", "10.0.0.5", "10.0.0.6", "80", "-4654", "TCP", "SUCCESS", "benign", ""],
    ])
    _, q, _, _ = clean_data(f, batch_id="b")
    by_id = q.set_index("source_record_id")
    assert by_id.loc[1, "bytes_raw"] == "abc"
    assert pd.isna(by_id.loc[1, "bytes"])
    assert by_id.loc[2, "bytes_raw"] == str(2**63)
    assert pd.isna(by_id.loc[2, "bytes"])
    assert by_id.loc[3, "bytes_raw"] == "-4654"
    assert int(by_id.loc[3, "bytes"]) == -4654


def test_scorecard_uses_exact_integer_bytes():
    f = make_frame([
        ["2024-01-01 00:00:00", "10.0.0.1", "10.0.0.2", "80", str(2**63 - 1), "TCP", "SUCCESS", "benign", ""],
        ["2024-01-01 00:00:01", "10.0.0.3", "10.0.0.4", "80", "-10", "TCP", "SUCCESS", "benign", ""],
    ])
    _, _, s, m = clean_data(f, batch_id="b")
    by_issue = s.set_index("issue")
    assert m["total_bytes_observed"] == int(2**63 - 1 - 10)
    neg = by_issue.loc["NEGATIVE_BYTES"]
    assert int(neg["affected_bytes"]) == -10
    assert int(neg["affected_abs_bytes"]) == 10
