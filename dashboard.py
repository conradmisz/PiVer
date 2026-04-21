import time
import streamlit as st
import pandas as pd
from db import fetch_history

st.set_page_config(
    page_title="Factory Health Analytics",
    page_icon="🏭",
    layout="wide"
)

# ── Custom styling ────────────────────────────────────────────────────────────
st.markdown("""
<style>
    [data-testid="stMetricValue"] { font-size: 2.2rem; font-weight: 700; }
    .stDataFrame { border-radius: 8px; }
    .section-header {
        font-size: 1.1rem; font-weight: 600; letter-spacing: 0.05em;
        text-transform: uppercase; color: #888; margin-top: 1.5rem;
    }
</style>
""", unsafe_allow_html=True)

# ── Header ────────────────────────────────────────────────────────────────────
col_title, col_refresh = st.columns([5, 1])
with col_title:
    st.title("🏭 Factory Yield & Health Dashboard")
with col_refresh:
    st.write("")
    auto_refresh = st.toggle("Auto-refresh", value=True)

st.divider()

# ── Fetch data ────────────────────────────────────────────────────────────────
df = fetch_history(limit=500)

if df is None or df.empty:
    st.info("⏳ Waiting for simulation data... Run `simulate_factory.sh` to start collecting results.")

    if auto_refresh:
        time.sleep(3)
        st.rerun()
    st.stop()

# ── Normalise column names (tolerant of schema variations) ───────────────────
df.columns = [c.lower() for c in df.columns]
status_col    = next((c for c in df.columns if "status" in c), None)
test_col      = next((c for c in df.columns if "test" in c and "name" in c), "test_name")
time_col      = next((c for c in df.columns if "time" in c or "stamp" in c), None)
msg_col       = next((c for c in df.columns if "msg" in c or "message" in c), None)

# ── Top-level KPIs ────────────────────────────────────────────────────────────
total   = len(df)
passed  = len(df[df[status_col] == "PASS"]) if status_col else 0
failed  = total - passed
yield_r = (passed / total * 100) if total else 0

k1, k2, k3, k4 = st.columns(4)
k1.metric("Total Tests Run",  f"{total:,}")
k2.metric("Passed",           f"{passed:,}")
k3.metric("Failed",           f"{failed:,}",  delta=f"-{failed}" if failed else None,
          delta_color="inverse")
k4.metric("Aggregate Yield",  f"{yield_r:.1f}%",
          delta="Target: 90%" if yield_r < 90 else "✓ On target")

st.divider()

# ── Failure analysis ──────────────────────────────────────────────────────────
st.markdown('<p class="section-header">⚠️ Top Failure Modes</p>', unsafe_allow_html=True)

if status_col:
    fail_df = df[df[status_col] == "FAIL"]
    if not fail_df.empty:
        failure_counts = fail_df[test_col].value_counts().rename_axis("Test").reset_index(name="Failures")
        col_chart, col_table = st.columns([3, 2])
        with col_chart:
            st.bar_chart(failure_counts.set_index("Test"))
        with col_table:
            st.dataframe(failure_counts, use_container_width=True, hide_index=True)
    else:
        st.success("✅ No failures detected in current dataset.")

# ── Yield over time ───────────────────────────────────────────────────────────
if time_col:
    st.markdown('<p class="section-header">📈 Yield Over Time</p>', unsafe_allow_html=True)
    try:
        time_df = df.copy()
        time_df[time_col] = pd.to_datetime(time_df[time_col])
        time_df = time_df.sort_values(time_col)
        time_df["pass_int"] = (time_df[status_col] == "PASS").astype(int)
        time_df["rolling_yield"] = (
            time_df["pass_int"]
            .rolling(window=20, min_periods=1)
            .mean() * 100
        )
        st.line_chart(time_df.set_index(time_col)["rolling_yield"],
                      use_container_width=True)
    except Exception:
        pass  # Skip chart if timestamps can't be parsed

# ── Per-test breakdown ────────────────────────────────────────────────────────
st.markdown('<p class="section-header">🔬 Per-Test Pass Rate</p>', unsafe_allow_html=True)
if status_col:
    breakdown = (
        df.groupby(test_col)[status_col]
        .value_counts()
        .unstack(fill_value=0)
        .reset_index()
    )
    for col in ["PASS", "FAIL", "SKIP"]:
        if col not in breakdown.columns:
            breakdown[col] = 0
    breakdown["Total"]     = breakdown[["PASS", "FAIL", "SKIP"]].sum(axis=1)
    breakdown["Yield (%)"] = (breakdown["PASS"] / breakdown["Total"] * 100).round(1)
    st.dataframe(
        breakdown[[test_col, "PASS", "FAIL", "SKIP", "Total", "Yield (%)"]],
        use_container_width=True,
        hide_index=True
    )

# ── Raw telemetry ─────────────────────────────────────────────────────────────
st.markdown('<p class="section-header">📋 Raw Telemetry</p>', unsafe_allow_html=True)
st.dataframe(df, use_container_width=True, hide_index=True)

# ── Footer / auto-refresh ─────────────────────────────────────────────────────
st.divider()
last_updated = time.strftime("%H:%M:%S")
st.caption(f"Last updated: {last_updated}  |  Showing latest {total} records")

if auto_refresh:
    time.sleep(5)
    st.rerun()