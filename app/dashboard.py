"""Interactive Streamlit Antitrust, Marketplace Pricing and Algorithmic Collusion Lab.

Run locally with:
    streamlit run app/dashboard.py
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "outputs"
TABLES_DIR = OUT_DIR / "tables"
CHARTS_DIR = OUT_DIR / "charts"

st.set_page_config(
    page_title="Antitrust and Marketplace Pricing Lab",
    layout="wide",
)

st.title("Antitrust, Two-Sided Marketplace Pricing and Algorithmic Collusion Lab")
st.caption(
    "40M Real NYC Uber and Lyft Trips (Jan 2024 and Jan 2025) | Congestion Toll Pass-Through DiD | "
    "Bayesian Online Changepoints | Q-Learning Algorithmic Collusion"
)

summary_path = OUT_DIR / "summary_metrics.json"
if not summary_path.exists():
    st.error("Run `python scripts/run_pipeline.py` first to generate outputs.")
    st.stop()

summary = json.loads(summary_path.read_text(encoding="utf-8"))
tlc = summary.get("tlc_40m_real_track")
marl = summary.get("marl_collusion_simulation", {})

cols = st.columns(4)
if tlc:
    cols[0].metric("Real NYC Trips Queried", f"{tlc['total_trips_queried']:,}")
    d25 = [r for r in tlc["duopoly_hhi"] if r["trip_year"] == 2025]
    if d25:
        cols[1].metric("NYC Market HHI (2025)", f"{int(d25[0]['market_hhi']):,}", "DOJ threshold: 1,800")
    did_rows = {r["col"]: r for r in tlc["congestion_did"]}
    if "avg_total_rider_cost_usd" in did_rows:
        cols[2].metric("Rider Cost Triple-Diff", f"${did_rows['avg_total_rider_cost_usd']['triple_diff_seasonally_adjusted']:+.2f}/trip")
if marl:
    cols[3].metric("Q-Learning Cartel Gap (Delta)", f"{marl['mean_delta_pct']:.1f}%", "0% = Nash, 100% = Monopoly")

t1, t2, t3 = st.tabs(["1. 40M-Row Duopoly & Surge Sync", "2. Congestion Toll DiD & BOCPD", "3. Q-Learning Collusion Lab"])
with t1:
    p = CHARTS_DIR / "01_nyc_duopoly_hhi_and_surge_sync.png"
    if p.exists():
        st.image(str(p), use_container_width=True)
    if (TABLES_DIR / "tlc_01_duopoly_hhi_and_takerate.csv").exists():
        st.dataframe(pd.read_csv(TABLES_DIR / "tlc_01_duopoly_hhi_and_takerate.csv"), use_container_width=True)

with t2:
    p = CHARTS_DIR / "02_congestion_did_and_bocpd_monitor.png"
    if p.exists():
        st.image(str(p), use_container_width=True)
    if (TABLES_DIR / "tlc_03_congestion_did_summary.csv").exists():
        st.dataframe(pd.read_csv(TABLES_DIR / "tlc_03_congestion_did_summary.csv"), use_container_width=True)

with t3:
    p = CHARTS_DIR / "03_marl_algorithmic_collusion.png"
    if p.exists():
        st.image(str(p), use_container_width=True)
    if (TABLES_DIR / "marl_collusion_seeds.csv").exists():
        st.dataframe(pd.read_csv(TABLES_DIR / "marl_collusion_seeds.csv"), use_container_width=True)
