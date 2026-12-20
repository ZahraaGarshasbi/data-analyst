"""Streamlit dashboard for the cleaned network traffic dataset."""

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CLEAN_PATH = PROJECT_ROOT / "data" / "clean_network_logs.parquet"
QUARANTINE_PATH = PROJECT_ROOT / "data" / "quarantine_logs.parquet"


@st.cache_data
def load_data() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load clean and quarantine Parquet deliverables and derive UTC time/label helpers."""
    clean = pd.read_parquet(CLEAN_PATH)
    quarantine = pd.read_parquet(QUARANTINE_PATH)
    ts = pd.to_datetime(clean["timestamp"], utc=True)
    clean["event_date"] = ts.dt.date
    clean["hour"] = ts.dt.hour
    # Keep empty anomaly_type distinct from 'benign' because malicious rows can lack anomaly_type.
    clean["anomaly_label"] = clean["anomaly_type"].replace("", "unspecified")
    return clean, quarantine


def normalize_date_range(date_range, min_date, max_date):
    """Normalize Streamlit date_input return values (single date, 1-tuple, 2-tuple, or empty)."""
    if isinstance(date_range, (tuple, list)):
        if len(date_range) == 2:
            start_date, end_date = date_range
        elif len(date_range) == 1:
            start_date = end_date = date_range[0]
        else:
            return min_date, max_date
    else:
        start_date = end_date = date_range
    if start_date > end_date:
        start_date, end_date = end_date, start_date
    return start_date, end_date


def filter_data(
    clean: pd.DataFrame,
    start_date,
    end_date,
    protocols: list[str],
    statuses: list[str],
    anomalies: list[str],
    labels: list[str] | None = None,
) -> pd.DataFrame:
    """Apply dashboard filters. Empty selections return zero rows."""
    mask = (
        (clean["event_date"] >= start_date)
        & (clean["event_date"] <= end_date)
        & (clean["protocol"].isin(protocols))
        & (clean["status"].isin(statuses))
        & (clean["anomaly_label"].isin(anomalies))
    )
    if labels is not None and "label" in clean.columns:
        mask = mask & clean["label"].isin(labels)
    return clean.loc[mask]


def main() -> None:
    """Render the Streamlit network traffic analytics dashboard."""
    st.set_page_config(page_title="Network Traffic Analytics", layout="wide")
    st.title("Network Traffic Analytics Dashboard")
    st.caption("Cleaned data only. Quarantined rows are reported separately.")

    clean, quarantine = load_data()

    st.sidebar.header("Filters")
    min_date = clean["event_date"].min()
    max_date = clean["event_date"].max()
    date_range = st.sidebar.date_input(
        "Date range (UTC)",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
    )
    start_date, end_date = normalize_date_range(date_range, min_date, max_date)

    protocols = sorted(clean["protocol"].dropna().unique().tolist())
    selected_protocols = st.sidebar.multiselect("Protocol", protocols, default=protocols)
    statuses = sorted(clean["status"].dropna().unique().tolist())
    selected_statuses = st.sidebar.multiselect("Status", statuses, default=statuses)
    labels = sorted(clean["label"].dropna().unique().tolist())
    selected_labels = st.sidebar.multiselect("Traffic label (descriptive)", labels, default=labels)
    anomaly_options = sorted(clean["anomaly_label"].dropna().unique().tolist())
    selected_anomalies = st.sidebar.multiselect(
        "Anomaly type (empty selection returns no rows)",
        anomaly_options,
        default=anomaly_options,
    )

    filtered = filter_data(
        clean,
        start_date,
        end_date,
        selected_protocols,
        selected_statuses,
        selected_anomalies,
        labels=selected_labels,
    )

    total_events = len(filtered)
    total_bytes = int(filtered["bytes"].sum()) if total_events else 0
    error_events = int(filtered["status"].isin(["TIMEOUT", "RESET"]).sum()) if total_events else 0
    error_rate = error_events / total_events if total_events else 0.0
    distinct_src = int(filtered["src_ip"].nunique()) if total_events else 0
    avg_bytes = total_bytes / total_events if total_events else 0.0
    malicious_share = float((filtered["label"] == "malicious").mean()) if total_events else 0.0

    col1, col2, col3, col4, col5, col6 = st.columns(6)
    col1.metric("Total events", f"{total_events:,}")
    col2.metric("Total bytes", f"{total_bytes:,}")
    col3.metric("Error rate", f"{error_rate:.2%}")
    col4.metric("Distinct source IPs", f"{distinct_src:,}")
    col5.metric("Avg bytes/event", f"{avg_bytes:,.0f}")
    col6.metric("Malicious share", f"{malicious_share:.2%}")

    st.caption(
        f"Data quality: {len(clean):,} clean events, {len(quarantine):,} quarantined events "
        f"({len(quarantine) / (len(clean) + len(quarantine)):.1%} of input). "
        "Note: src_ip is 99.55% unique and labels are descriptive only."
    )

    if total_events == 0:
        st.warning("No data matches the selected filters.")
        return

    daily = (
        filtered.groupby("event_date")
        .agg(total_events=("source_record_id", "count"), total_bytes=("bytes", "sum"))
        .reindex(pd.date_range(start_date, end_date, freq="D").date, fill_value=0)
        .rename_axis("event_date")
        .reset_index()
    )
    fig_daily = px.line(daily, x="event_date", y="total_events", title="Daily events (UTC, complete date spine)")
    fig_daily.update_layout(xaxis_title="Date (UTC)", yaxis_title="Events")
    st.plotly_chart(fig_daily, use_container_width=True)

    col_a, col_b = st.columns(2)
    proto = (
        filtered.groupby("protocol", as_index=False)
        .size()
        .rename(columns={"size": "events"})
        .sort_values("events", ascending=False)
    )
    fig_proto = px.bar(proto, x="protocol", y="events", title="Events by protocol")
    fig_proto.update_layout(xaxis_title="Protocol", yaxis_title="Events")
    col_a.plotly_chart(fig_proto, use_container_width=True)

    status = (
        filtered.groupby("status", as_index=False)
        .size()
        .rename(columns={"size": "events"})
        .sort_values("events", ascending=False)
    )
    fig_status = px.bar(status, x="status", y="events", title="Events by status")
    fig_status.update_layout(xaxis_title="Status", yaxis_title="Events")
    col_b.plotly_chart(fig_status, use_container_width=True)

    hourly = (
        filtered.groupby("hour")
        .size()
        .reindex(range(24), fill_value=0)
        .rename_axis("hour")
        .reset_index(name="events")
    )
    fig_hour = px.bar(hourly, x="hour", y="events", title="Events by UTC hour")
    fig_hour.update_layout(xaxis_title="Hour (UTC, 0-23)", yaxis_title="Events")
    st.plotly_chart(fig_hour, use_container_width=True)


if __name__ == "__main__":
    main()
