"""Data cleaning and quality helpers for the network traffic dataset.

This module is the single source of truth for turning the raw CSV into the
clean and quarantine Parquet deliverables. SQL staging reads those Parquet
files; it does not re-implement cleaning rules.
"""

from __future__ import annotations

import hashlib
import os
import re
import uuid
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

RAW_COLUMNS = [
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

REJECTION_PRIORITY = [
    "INVALID_TIMESTAMP",
    "TIMESTAMP_OUT_OF_RANGE",
    "MISSING_REQUIRED_FIELD",
    "INVALID_IP",
    "INVALID_PORT",
    "INVALID_BYTES",
    "NEGATIVE_BYTES",
    "DUPLICATE_RECORD",
]

TIMESTAMP_START = pd.Timestamp("2024-01-01 00:00:00")
TIMESTAMP_END = pd.Timestamp("2024-12-31 23:59:59")
TIMESTAMP_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$")

PORT_MIN = 1
PORT_MAX = 65535


def compute_batch_id(path: str | Path) -> str:
    """Return the SHA-256 hash of the raw input file."""
    path = Path(path)
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def load_raw(path: str | Path) -> pd.DataFrame:
    """Load the raw CSV as strings and add a 1-based physical source_record_id."""
    path = Path(path)
    frame = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8")
    missing = [column for column in RAW_COLUMNS if column not in frame.columns]
    if missing:
        raise ValueError(f"Raw CSV is missing required columns: {missing}")
    frame = frame[RAW_COLUMNS].copy()
    frame.insert(0, "source_record_id", np.arange(1, len(frame) + 1, dtype=np.int64))
    return frame


def _as_text(series: pd.Series) -> pd.Series:
    """Coerce a Series to stripped strings, turning null/NA values into ''."""
    return series.where(series.notna(), "").astype(str).str.strip()


def is_valid_ipv4(value: Any) -> bool:
    """Return True for a dotted-quad IPv4 address with octets in 0..255."""
    if not isinstance(value, str):
        value = "" if value is None else str(value)
    value = value.strip()
    parts = value.split(".")
    if len(parts) != 4:
        return False
    for part in parts:
        if not part.isdigit():
            return False
        # Reject leading zeros (e.g. '01') to avoid octal/ambiguous representations.
        if len(part) > 1 and part.startswith("0"):
            return False
        number = int(part)
        if number < 0 or number > 255:
            return False
    return True


def validate_ipv4_series(series: pd.Series) -> pd.Series:
    """Return a boolean Series indicating valid dotted-quad IPv4 addresses."""
    return _as_text(series).map(is_valid_ipv4).astype(bool)


def validate_timestamp(
    series: pd.Series, return_details: bool = False
) -> pd.Series | dict[str, pd.Series]:
    """Validate strict ``YYYY-MM-DD HH:MM:SS`` timestamps within the 2024 UTC range."""
    text = _as_text(series)
    pattern_ok = text.str.match(TIMESTAMP_PATTERN, na=False)
    parsed = pd.to_datetime(
        text.where(pattern_ok), format="%Y-%m-%d %H:%M:%S", errors="coerce", utc=True
    )
    invalid = (text == "") | (~pattern_ok) | parsed.isna()
    out_of_range = parsed.notna() & (
        (parsed < TIMESTAMP_START.tz_localize("UTC"))
        | (parsed > TIMESTAMP_END.tz_localize("UTC"))
    )
    valid = ~(invalid | out_of_range)
    if return_details:
        return {
            "text": text,
            "parsed": parsed,
            "invalid": invalid,
            "out_of_range": out_of_range,
            "valid": valid,
        }
    return valid


def validate_ip(series: pd.Series) -> pd.Series:
    """Return True where a required IP value is a valid IPv4 address."""
    text = _as_text(series)
    return text.ne("") & validate_ipv4_series(text)


def _ip_invalid_mask(series: pd.Series) -> pd.Series:
    """Return True where a non-empty IP value fails IPv4 validation."""
    text = _as_text(series)
    return text.ne("") & ~validate_ipv4_series(text)


def _parse_int64_series(
    series: pd.Series,
) -> tuple[pd.Series, pd.Series, pd.Series, pd.Series]:
    """Parse integer text into nullable Int64 without float64 precision loss at 2**63-1."""
    text = _as_text(series)
    empty = text.eq("")
    integer_form = text.str.match(r"^-?\d+$", na=False) & ~empty
    parsed = pd.Series(pd.NA, index=series.index, dtype="Int64")
    overflow = pd.Series(False, index=series.index, dtype=bool)
    min_i64, max_i64 = -(2**63), 2**63 - 1
    for idx in text.index[integer_form]:
        value = int(text.at[idx])
        if min_i64 <= value <= max_i64:
            parsed.at[idx] = value
        else:
            overflow.at[idx] = True
    invalid = text.ne("") & (~integer_form | overflow)
    negative = parsed.notna() & (parsed < 0)
    return parsed, empty, invalid, negative


def validate_port(series: pd.Series) -> pd.Series:
    """Return True where a required port is an integer in 1..65535."""
    parsed, _, invalid, _ = _parse_int64_series(series)
    valid = (~invalid) & parsed.notna() & (parsed >= PORT_MIN) & (parsed <= PORT_MAX)
    return valid.fillna(False).astype(bool)


def validate_bytes(series: pd.Series) -> pd.Series:
    """Return True where bytes is empty/NULL or a non-negative integer within int64 range."""
    _, empty, invalid, negative = _parse_int64_series(series)
    return (empty | (~invalid & ~negative)).fillna(False).astype(bool)


def classify_port_bucket(port: int) -> str:
    """Map a TCP/UDP port number to its IANA range bucket."""
    if port <= 1023:
        return "well-known (1-1023)"
    if port <= 49151:
        return "registered (1024-49151)"
    return "ephemeral (49152-65535)"


def _assign_primary_reasons(
    index: pd.Index,
    reason_masks: list[tuple[pd.Series, str]],
) -> pd.Series:
    """Assign the first matching rejection reason per row in priority order."""
    primary = pd.Series(pd.NA, index=index, dtype="object")
    for mask, reason in reason_masks:
        primary = primary.where(~(mask & primary.isna()), reason)
    return primary


def _build_scorecard_frame(
    occurrence_masks: dict[str, pd.Series],
    primary: pd.Series,
    bytes_numeric: pd.Series,
    total_rows: int,
    total_bytes_observed: int,
    total_abs_bytes_observed: int,
) -> pd.DataFrame:
    """Build the non-exclusive issue occurrence and byte-impact scorecard.

    Byte sums use exact int64 arithmetic (no float64 conversion). Negative-byte
    rows are signed in ``affected_bytes`` (algebraic sum) and also reported as a
    magnitude in ``affected_abs_bytes``. ``affected_bytes_share`` uses magnitudes
    so negative rows cannot hide their real volume impact.
    """
    zero_filled = bytes_numeric.fillna(0).astype("int64")
    scorecard_rows = []
    for issue, mask in occurrence_masks.items():
        affected = int(zero_filled.where(mask, 0).sum()) if total_rows else 0
        abs_affected = int(zero_filled.where(mask, 0).abs().sum()) if total_rows else 0
        quarantined_count = int((primary == issue).sum()) if issue in REJECTION_PRIORITY else 0
        scorecard_rows.append(
            {
                "issue": issue,
                "occurrence_count": int(mask.sum()),
                "occurrence_rate": float(mask.mean()) if total_rows else 0.0,
                "quarantined_count": quarantined_count,
                "quarantined_rate": float(quarantined_count / total_rows) if total_rows else 0.0,
                "affected_bytes": affected,
                "affected_abs_bytes": abs_affected,
                "affected_bytes_share": float(abs_affected / total_abs_bytes_observed)
                if total_abs_bytes_observed
                else 0.0,
            }
        )
    return pd.DataFrame(scorecard_rows)


def clean_data(
    raw_frame: pd.DataFrame,
    batch_id: str | None = None,
    raw_path: str | Path | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Apply the approved cleaning policy and return clean, quarantine, scorecard, metrics."""
    if batch_id is None:
        if raw_path is None:
            raise ValueError("Either batch_id or raw_path must be provided")
        batch_id = compute_batch_id(raw_path)

    frame = raw_frame.copy()
    if "source_record_id" not in frame.columns:
        frame.insert(0, "source_record_id", np.arange(1, len(frame) + 1, dtype=np.int64))
    frame = frame.sort_values("source_record_id", kind="mergesort").reset_index(drop=True)

    text_fields = ["timestamp", "src_ip", "dst_ip", "port", "protocol", "status", "label", "anomaly_type"]
    for column in text_fields:
        frame[column] = _as_text(frame[column])
    raw_port_text = frame["port"].copy()
    raw_bytes_text = _as_text(frame["bytes"])

    timestamp_details = validate_timestamp(frame["timestamp"], return_details=True)
    assert isinstance(timestamp_details, dict)
    invalid_timestamp = timestamp_details["invalid"]
    out_of_range = timestamp_details["out_of_range"]

    missing_required = frame["src_ip"].eq("") | frame["dst_ip"].eq("")
    invalid_ip = _ip_invalid_mask(frame["src_ip"]) | _ip_invalid_mask(frame["dst_ip"])

    port_parsed, _, port_invalid_int, _ = _parse_int64_series(frame["port"])
    invalid_port = port_invalid_int | port_parsed.isna() | (port_parsed < PORT_MIN) | (port_parsed > PORT_MAX)

    if "bytes" not in frame.columns:
        frame["bytes"] = ""
    bytes_numeric, missing_bytes, invalid_bytes, negative_bytes = _parse_int64_series(frame["bytes"])
    empty_status = frame["status"].eq("")

    # Canonicalize valid ports (e.g. '080' -> '80') before deduplication so equivalent integers dedup.
    canonical_port = port_parsed.astype(str).where(~invalid_port, raw_port_text)
    composite_key = (
        frame["timestamp"]
        + "|"
        + frame["src_ip"]
        + "|"
        + frame["dst_ip"]
        + "|"
        + canonical_port
    )
    frame["_composite_key"] = composite_key

    primary = _assign_primary_reasons(
        frame.index,
        [
            (invalid_timestamp, "INVALID_TIMESTAMP"),
            (out_of_range, "TIMESTAMP_OUT_OF_RANGE"),
            (missing_required, "MISSING_REQUIRED_FIELD"),
            (invalid_ip, "INVALID_IP"),
            (invalid_port, "INVALID_PORT"),
            (invalid_bytes, "INVALID_BYTES"),
            (negative_bytes, "NEGATIVE_BYTES"),
        ],
    )
    field_valid_mask = primary.isna()

    # Duplicate detection only among otherwise field-valid records.
    duplicate_extra = pd.Series(False, index=frame.index, dtype=bool)
    if field_valid_mask.any():
        valid_subset = frame.loc[field_valid_mask]
        duplicate_extra.loc[valid_subset.index] = valid_subset.duplicated(
            "_composite_key", keep="first"
        ).to_numpy()
    primary = primary.where(~(field_valid_mask & duplicate_extra & primary.isna()), "DUPLICATE_RECORD")

    quarantine_mask = primary.notna()
    clean_eligible_mask = field_valid_mask & ~duplicate_extra

    # Median from clean-eligible, non-missing, non-negative bytes; exact integer arithmetic avoids float64 overflow at 2**63-1.
    # Rounding policy: for an even count, the mean of the two middle values is rounded half up to an integer
    # (e.g. values 10 and 11 give median 11, not 10.5), because bytes are integer in the clean output.
    median_candidates = bytes_numeric.loc[clean_eligible_mask & ~missing_bytes & ~negative_bytes].dropna()
    if median_candidates.empty:
        median_bytes = 0
    else:
        sorted_vals = sorted(int(v) for v in median_candidates.tolist())
        n_vals = len(sorted_vals)
        if n_vals % 2 == 1:
            median_bytes = sorted_vals[n_vals // 2]
        else:
            median_bytes = (sorted_vals[n_vals // 2 - 1] + sorted_vals[n_vals // 2] + 1) // 2

    frame["bytes"] = bytes_numeric
    impute_mask = clean_eligible_mask & missing_bytes
    frame.loc[impute_mask, "bytes"] = median_bytes
    frame["status"] = frame["status"].where(frame["status"].ne(""), "UNKNOWN")
    frame["port"] = port_parsed.where(~invalid_port, pd.NA)
    frame["timestamp"] = timestamp_details["text"]

    raw_duplicate_occurrence = frame.duplicated("_composite_key", keep="first")
    occurrence_masks = {
        "INVALID_TIMESTAMP": invalid_timestamp,
        "TIMESTAMP_OUT_OF_RANGE": out_of_range,
        "MISSING_REQUIRED_FIELD": missing_required,
        "INVALID_IP": invalid_ip,
        "INVALID_PORT": invalid_port,
        "INVALID_BYTES": invalid_bytes,
        "NEGATIVE_BYTES": negative_bytes,
        "DUPLICATE_RECORD": raw_duplicate_occurrence,
        "MISSING_BYTES": missing_bytes,
        "EMPTY_STATUS": empty_status,
    }

    total_bytes_observed = int(bytes_numeric.fillna(0).sum()) if len(bytes_numeric) else 0
    total_abs_bytes_observed = int(bytes_numeric.fillna(0).abs().sum()) if len(bytes_numeric) else 0
    total_rows = len(frame)
    scorecard = _build_scorecard_frame(
        occurrence_masks=occurrence_masks,
        primary=primary,
        bytes_numeric=bytes_numeric,
        total_rows=total_rows,
        total_bytes_observed=total_bytes_observed,
        total_abs_bytes_observed=total_abs_bytes_observed,
    )

    clean_columns = [
        "source_record_id",
        "batch_id",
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
    quarantine_columns = [*clean_columns, "bytes_raw", "rejection_reason"]

    frame["batch_id"] = batch_id

    clean_frame = frame.loc[~quarantine_mask, clean_columns].copy()
    clean_frame["port"] = clean_frame["port"].astype("int64")
    clean_frame["bytes"] = clean_frame["bytes"].astype("int64")
    clean_frame["source_record_id"] = clean_frame["source_record_id"].astype("int64")

    quarantine_frame = frame.loc[quarantine_mask, clean_columns].copy()
    quarantine_frame["port"] = raw_port_text.loc[quarantine_mask].to_numpy()
    quarantine_frame["rejection_reason"] = primary.loc[quarantine_mask].to_numpy()
    # Preserve the original bytes text (e.g. 'abc' or an out-of-range integer) for audit;
    # parsed bytes stays a nullable int64 (NULL when the raw value could not be parsed).
    quarantine_frame["bytes_raw"] = raw_bytes_text.loc[quarantine_mask].to_numpy()
    quarantine_frame = quarantine_frame[quarantine_columns]
    quarantine_frame["source_record_id"] = quarantine_frame["source_record_id"].astype("int64")
    quarantine_frame["bytes"] = bytes_numeric.loc[quarantine_mask].astype("Int64").to_numpy()

    metrics: dict[str, Any] = {
        "batch_id": batch_id,
        "input_rows": int(total_rows),
        "clean_rows": int(len(clean_frame)),
        "quarantine_rows": int(len(quarantine_frame)),
        "median_bytes": median_bytes,
        "imputed_count": int(impute_mask.sum()),
        "imputed_bytes": int(median_bytes * int(impute_mask.sum())),
        "invalid_timestamp_count": int(invalid_timestamp.sum()),
        "out_of_range_count": int(out_of_range.sum()),
        "missing_unparseable_rate": float(invalid_timestamp.mean()) if total_rows else 0.0,
        "combined_timestamp_rate": float((invalid_timestamp | out_of_range).mean()) if total_rows else 0.0,
        "stop_triggered": bool((invalid_timestamp | out_of_range).mean() > 0.05) if total_rows else False,
        "duplicate_occurrence_count": int(raw_duplicate_occurrence.sum()),
        "duplicate_quarantined_count": int((primary == "DUPLICATE_RECORD").sum()),
        "total_bytes_observed": total_bytes_observed,
    }

    return clean_frame, quarantine_frame, scorecard, metrics


def write_outputs(
    clean_frame: pd.DataFrame,
    quarantine_frame: pd.DataFrame,
    clean_path: str | Path,
    quarantine_path: str | Path,
) -> None:
    """Write both Parquet files to temp files, validate schemas/counts, and publish with paired rollback.

    Both previous outputs are backed up before either new file is published. If any
    step fails, both paths are restored to their previous state (old files restored,
    or newly published files removed when no previous file existed), so the clean and
    quarantine files always belong to the same run.
    """
    clean_path = Path(clean_path)
    quarantine_path = Path(quarantine_path)
    clean_path.parent.mkdir(parents=True, exist_ok=True)
    quarantine_path.parent.mkdir(parents=True, exist_ok=True)

    token = uuid.uuid4().hex
    clean_tmp = clean_path.parent / f".{clean_path.name}.{token}.tmp"
    quarantine_tmp = quarantine_path.parent / f".{quarantine_path.name}.{token}.tmp"
    clean_bak = clean_path.parent / f".{clean_path.name}.{token}.bak"
    quarantine_bak = quarantine_path.parent / f".{quarantine_path.name}.{token}.bak"
    backed_up: dict[Path, Path] = {}
    replaced: list[Path] = []

    try:
        clean_frame.to_parquet(clean_tmp, index=False, engine="pyarrow")
        quarantine_frame.to_parquet(quarantine_tmp, index=False, engine="pyarrow")

        clean_check = pd.read_parquet(clean_tmp)
        quarantine_check = pd.read_parquet(quarantine_tmp)
        if len(clean_check) != len(clean_frame) or list(clean_check.columns) != list(clean_frame.columns):
            raise ValueError("Clean Parquet validation mismatch after temp write")
        if len(quarantine_check) != len(quarantine_frame) or list(quarantine_check.columns) != list(quarantine_frame.columns):
            raise ValueError("Quarantine Parquet validation mismatch after temp write")

        for target, backup in ((clean_path, clean_bak), (quarantine_path, quarantine_bak)):
            if target.exists():
                os.replace(target, backup)
                backed_up[target] = backup

        for tmp, target in ((clean_tmp, clean_path), (quarantine_tmp, quarantine_path)):
            os.replace(tmp, target)
            replaced.append(target)

        for backup in backed_up.values():
            if backup.exists():
                backup.unlink()
    except Exception:
        # Restore the previous state for both paths in reverse publish order.
        for target in reversed(replaced):
            backup = backed_up.pop(target, None)
            if backup is not None and backup.exists():
                os.replace(backup, target)
            elif target.exists():
                target.unlink()
        for target, backup in backed_up.items():
            if backup.exists():
                if target.exists():
                    target.unlink()
                os.replace(backup, target)
        raise
    finally:
        for leftover in (clean_tmp, quarantine_tmp, clean_bak, quarantine_bak):
            if leftover.exists():
                leftover.unlink()


def enforce_stop_condition(metrics: dict[str, Any]) -> None:
    """Raise RuntimeError when the combined invalid timestamp rate exceeds 5%."""
    if metrics.get("stop_triggered"):
        raise RuntimeError(
            "STOP: combined invalid timestamp rate "
            f"{metrics.get('combined_timestamp_rate', 0.0):.4%} exceeds 5%; "
            "pipeline must not publish outputs."
        )


def run_pipeline(
    raw_path: str | Path,
    clean_path: str | Path,
    quarantine_path: str | Path,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Load, clean, enforce STOP, and publish outputs."""
    raw = load_raw(raw_path)
    batch_id = compute_batch_id(raw_path)
    clean, quarantine, scorecard, metrics = clean_data(raw, batch_id=batch_id)
    enforce_stop_condition(metrics)
    write_outputs(clean, quarantine, clean_path, quarantine_path)
    return clean, quarantine, scorecard, metrics


def build_scorecard(
    raw_frame: pd.DataFrame,
    batch_id: str | None = None,
    raw_path: str | Path | None = None,
) -> pd.DataFrame:
    """Build and return the non-exclusive quality scorecard for a raw frame."""
    _, _, scorecard, _ = clean_data(raw_frame, batch_id=batch_id, raw_path=raw_path)
    return scorecard
