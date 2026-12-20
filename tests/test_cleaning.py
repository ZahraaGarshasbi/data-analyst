import sys
from pathlib import Path

import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from data.cleaning import (
    clean_data,
    compute_batch_id,
    is_valid_ipv4,
    load_raw,
    validate_bytes,
    validate_ip,
    validate_port,
    validate_timestamp,
    write_outputs,
)

RAW_PATH = PROJECT_ROOT / "network_logs_dirty.csv"


def make_frame(rows):
    columns = [
        "timestamp",
        "src_ip",
        "dst_ip",
        "port",
        "bytes",
        "protocol",
        "status",
        "label",
        "anomaly_type",
    ]
    return pd.DataFrame(rows, columns=columns)


def test_ipv4_validation():
    assert is_valid_ipv4("192.168.1.1")
    assert is_valid_ipv4("10.0.0.1")
    assert not is_valid_ipv4("999.999.999.999")
    assert not is_valid_ipv4("192.168.1")
    assert not is_valid_ipv4("192.168.1.256")
    assert not is_valid_ipv4("")


def test_port_validation():
    series = pd.Series(["80", "", "0", "65536", "abc", "-1", "443"])
    result = validate_port(series)
    assert list(result) == [True, False, False, False, False, False, True]


def test_bytes_validation():
    series = pd.Series(["", "0", "100", "-5"])
    result = validate_bytes(series)
    assert list(result) == [True, True, True, False]


def test_timestamp_validation():
    series = pd.Series(
        [
            "2024-01-01 00:00:00",
            "",
            "not-a-timestamp",
            "2023-12-31 23:59:59",
            "2024-13-01 00:00:00",
        ]
    )
    details = validate_timestamp(series, return_details=True)
    assert list(details["valid"]) == [True, False, False, False, False]
    assert details["invalid"].sum() == 3
    assert details["out_of_range"].sum() == 1


def test_validation_priority_and_conflicting_duplicate():
    frame = make_frame(
        [
            ["2024-01-01 00:00:00", "10.0.0.1", "10.0.0.2", "80", "-10", "TCP", "SUCCESS", "benign", ""],
            ["2024-01-01 00:00:00", "10.0.0.1", "10.0.0.2", "80", "100", "TCP", "SUCCESS", "benign", ""],
        ]
    )
    clean, quarantine, scorecard, metrics = clean_data(frame, batch_id="test-batch")
    assert metrics["clean_rows"] == 1
    assert metrics["quarantine_rows"] == 1
    assert quarantine.iloc[0]["rejection_reason"] == "NEGATIVE_BYTES"
    assert metrics["median_bytes"] == 100


def test_missing_bytes_imputation():
    frame = make_frame(
        [
            ["2024-01-01 00:00:00", "10.0.0.1", "10.0.0.2", "80", "100", "TCP", "SUCCESS", "benign", ""],
            ["2024-01-02 00:00:00", "10.0.0.3", "10.0.0.4", "443", "", "TCP", "SUCCESS", "benign", ""],
        ]
    )
    clean, quarantine, scorecard, metrics = clean_data(frame, batch_id="test-batch")
    assert len(clean) == 2
    assert clean.loc[clean["src_ip"] == "10.0.0.3", "bytes"].iloc[0] == 100
    assert metrics["imputed_count"] == 1
    assert metrics["median_bytes"] == 100


def test_stop_threshold_inclusive_boundary():
    # Exactly 5% invalid timestamps must not trigger STOP.
    rows = []
    for i in range(95):
        rows.append(["2024-01-01 00:00:00", f"10.0.0.{i % 250 + 1}", "10.0.0.2", "80", "10", "TCP", "SUCCESS", "benign", ""])
    for i in range(5):
        rows.append(["", f"10.0.0.{i + 1}", "10.0.0.2", "80", "10", "TCP", "SUCCESS", "benign", ""])
    frame = make_frame(rows)
    _, _, _, metrics = clean_data(frame, batch_id="boundary")
    assert metrics["invalid_timestamp_count"] == 5
    assert metrics["missing_unparseable_rate"] == 0.05
    assert metrics["stop_triggered"] is False


def test_stop_threshold_above_five_percent():
    rows = []
    for i in range(94):
        rows.append(["2024-01-01 00:00:00", f"10.0.0.{i % 250 + 1}", "10.0.0.2", "80", "10", "TCP", "SUCCESS", "benign", ""])
    for i in range(6):
        rows.append(["", f"10.0.0.{i + 1}", "10.0.0.2", "80", "10", "TCP", "SUCCESS", "benign", ""])
    frame = make_frame(rows)
    _, _, _, metrics = clean_data(frame, batch_id="above")
    assert metrics["stop_triggered"] is True


def test_atomic_write_outputs(tmp_path):
    frame = make_frame(
        [["2024-01-01 00:00:00", "10.0.0.1", "10.0.0.2", "80", "10", "TCP", "SUCCESS", "benign", ""]]
    )
    clean, quarantine, _, _ = clean_data(frame, batch_id="atomic")
    clean_path = tmp_path / "clean.parquet"
    quarantine_path = tmp_path / "quarantine.parquet"
    write_outputs(clean, quarantine, clean_path, quarantine_path)
    assert clean_path.exists() and quarantine_path.exists()
    assert len(pd.read_parquet(clean_path)) == 1
    assert len(pd.read_parquet(quarantine_path)) == 0


def test_actual_dataset_counts():
    raw = load_raw(RAW_PATH)
    assert len(raw) == 10300
    batch_id = compute_batch_id(RAW_PATH)
    clean, quarantine, scorecard, metrics = clean_data(raw, batch_id=batch_id)
    assert metrics["clean_rows"] == 9382
    assert metrics["quarantine_rows"] == 918
    assert metrics["clean_rows"] + metrics["quarantine_rows"] == 10300
    assert metrics["median_bytes"] == 5187972
    assert metrics["imputed_count"] == 35
    assert metrics["stop_triggered"] is False
    assert metrics["invalid_timestamp_count"] == 190
    assert metrics["out_of_range_count"] == 100
    assert metrics["combined_timestamp_rate"] == pytest.approx(0.028155339805825243)
    assert metrics["missing_unparseable_rate"] == pytest.approx(0.018446601941747573)


def test_actual_dataset_no_invalid_clean_rows():
    raw = load_raw(RAW_PATH)
    clean, quarantine, _, _ = clean_data(raw, batch_id=compute_batch_id(RAW_PATH))
    assert (clean["bytes"] >= 0).all()
    assert clean["port"].between(1, 65535).all()
    assert clean["src_ip"].map(is_valid_ipv4).all()
    assert clean["dst_ip"].map(is_valid_ipv4).all()
    assert clean.duplicated(["timestamp", "src_ip", "dst_ip", "port"]).sum() == 0
    quarantine_counts = quarantine["rejection_reason"].value_counts().to_dict()
    assert quarantine_counts == {
        "INVALID_TIMESTAMP": 190,
        "INVALID_PORT": 125,
        "TIMESTAMP_OUT_OF_RANGE": 100,
        "INVALID_IP": 85,
        "MISSING_REQUIRED_FIELD": 81,
        "NEGATIVE_BYTES": 50,
        "DUPLICATE_RECORD": 287,
    }


def test_scorecard_occurrences():
    raw = load_raw(RAW_PATH)
    _, _, scorecard, _ = clean_data(raw, batch_id=compute_batch_id(RAW_PATH))
    by_issue = scorecard.set_index("issue")["occurrence_count"].to_dict()
    assert by_issue["INVALID_TIMESTAMP"] == 190
    assert by_issue["TIMESTAMP_OUT_OF_RANGE"] == 100
    assert by_issue["MISSING_REQUIRED_FIELD"] == 81
    assert by_issue["INVALID_IP"] == 85
    assert by_issue["INVALID_PORT"] == 125
    assert by_issue["NEGATIVE_BYTES"] == 50
    assert by_issue["DUPLICATE_RECORD"] == 288
    assert by_issue["MISSING_BYTES"] == 35
    assert by_issue["EMPTY_STATUS"] == 234
