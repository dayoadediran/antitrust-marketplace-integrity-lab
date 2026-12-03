"""Real ~40M-Row NYC TLC Uber and Lyft Duopoly, DiD Pass-Through & BOCPD Pipeline.

Queries January 2024 (19.66M trips) and January 2025 (20.41M trips) out-of-core in DuckDB:
1. Duopoly market share, HHI concentration, platform take-rate, and driver hourly pay
2. Hour-by-hour Uber vs Lyft parallel fare and take-rate correlation across Manhattan & outer boroughs
3. Causal Difference-in-Differences (DiD) on the Jan 5, 2025 NYC Congestion Relief Zone toll
   paired with a Jan 2024 Placebo DiD (Triple-Difference seasonal adjustment)
4. Online Bayesian Changepoint Detection (BOCPD) on real Jan 2025 hourly pricing & congestion fee
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

import duckdb
import numpy as np
import pandas as pd

from antitrust_lab.changepoint_bocpd import run_bocpd


def compute_did_and_placebo(did_cells: pd.DataFrame) -> pd.DataFrame:
    """Compute 2025 DiD, 2024 Placebo DiD, and Triple-Difference (2025 minus 2024 Placebo)."""
    metrics = [
        ("avg_cbd_fee_usd", "CBD Congestion Fee ($/trip)"),
        ("avg_total_rider_cost_usd", "Total Rider Cost ($/trip)"),
        ("avg_base_fare_usd", "Base Passenger Fare ($/trip)"),
        ("avg_driver_pay_usd", "Driver Pay ($/trip)"),
        ("avg_take_rate_pct", "Platform Take-Rate (% of base fare)"),
        ("avg_trip_minutes", "Average Trip Duration (minutes)"),
    ]

    def _get(yr: int, grp: str, per: str, col: str) -> float:
        sub = did_cells[
            (did_cells["study_year"] == yr)
            & (did_cells["group_name"] == grp)
            & (did_cells["period"] == per)
        ]
        return float(sub[col].iloc[0])

    rows = []
    for col, label in metrics:
        d_tr_25 = _get(2025, "Treated_CBD", "1_Post_Jan6_31", col) - _get(2025, "Treated_CBD", "0_Pre_Jan1_4", col)
        d_ct_25 = _get(2025, "Control_Outer_NonCBD", "1_Post_Jan6_31", col) - _get(2025, "Control_Outer_NonCBD", "0_Pre_Jan1_4", col)
        did_25 = d_tr_25 - d_ct_25

        d_tr_24 = _get(2024, "Treated_CBD", "1_Post_Jan6_31", col) - _get(2024, "Treated_CBD", "0_Pre_Jan1_4", col)
        d_ct_24 = _get(2024, "Control_Outer_NonCBD", "1_Post_Jan6_31", col) - _get(2024, "Control_Outer_NonCBD", "0_Pre_Jan1_4", col)
        placebo_24 = d_tr_24 - d_ct_24

        triple_diff = did_25 - placebo_24
        rows.append(
            {
                "metric": label,
                "col": col,
                "did_2025_real_shock": round(did_25, 3),
                "placebo_did_2024_no_toll": round(placebo_24, 3),
                "triple_diff_seasonally_adjusted": round(triple_diff, 3),
            }
        )
    return pd.DataFrame(rows)


def run_tlc_40m_empirical_suite(
    processed_dir: Path,
    raw_dir: Path,
    sql_dir: Path,
) -> Dict[str, Any]:
    """Run all DuckDB SQL antitrust queries, DiD pass-through, and online BOCPD on ~40M trips."""
    p24 = processed_dir / "fhvhv_2024_01.parquet"
    p25 = processed_dir / "fhvhv_2025_01.parquet"
    zones_csv = raw_dir / "taxi_zone_lookup.csv"
    if not (p24.exists() and p25.exists() and zones_csv.exists()):
        raise FileNotFoundError("Missing NYC TLC Parquet files or taxi_zone_lookup.csv")

    con = duckdb.connect(":memory:")
    con.execute("PRAGMA threads=4;")
    con.execute(f"CREATE VIEW tlc_2024 AS SELECT * FROM read_parquet('{p24.as_posix()}');")
    con.execute(f"CREATE VIEW tlc_2025 AS SELECT * FROM read_parquet('{p25.as_posix()}');")
    con.execute(f"CREATE VIEW taxi_zones AS SELECT * FROM read_csv('{zones_csv.as_posix()}', header=true);")

    n_2024 = int(con.execute("SELECT COUNT(*) FROM tlc_2024").fetchone()[0])
    n_2025 = int(con.execute("SELECT COUNT(*) FROM tlc_2025").fetchone()[0])

    duopoly_df = con.execute((sql_dir / "tlc_01_duopoly_hhi_and_takerate.sql").read_text()).df()
    hourly_df = con.execute((sql_dir / "tlc_02_hourly_price_synchronization.sql").read_text()).df()
    did_cells_df = con.execute((sql_dir / "tlc_03_congestion_pricing_did.sql").read_text()).df()
    con.close()

    # Hourly parallel-pricing synchronization metrics (Uber vs Lyft)
    sync_rows = []
    for zg, sub in hourly_df.groupby("zone_group"):
        fare_corr = float(sub["uber_fare_per_mile"].corr(sub["lyft_fare_per_mile"]))
        tr_corr = float(sub["uber_take_rate_pct"].corr(sub["lyft_take_rate_pct"]))
        spread = float((sub["uber_fare_per_mile"] - sub["lyft_fare_per_mile"]).mean())
        sync_rows.append(
            {
                "zone_group": zg,
                "hours_observed": int(len(sub)),
                "uber_lyft_fare_per_mile_corr": round(fare_corr, 4),
                "uber_lyft_take_rate_corr": round(tr_corr, 4),
                "mean_uber_minus_lyft_fare_per_mile_usd": round(spread, 3),
                "mean_uber_take_rate_pct": round(float(sub["uber_take_rate_pct"].mean()), 2),
                "mean_lyft_take_rate_pct": round(float(sub["lyft_take_rate_pct"].mean()), 2),
            }
        )
    sync_summary_df = pd.DataFrame(sync_rows)

    # Causal DiD & 2024 Placebo Triple-Diff
    did_summary_df = compute_did_and_placebo(did_cells_df)

    # Bayesian Online Changepoint Detection on Manhattan Jan 2025 hourly congestion fee & spread
    manh = hourly_df[hourly_df["zone_group"] == "Manhattan"].sort_values("pickup_hour").reset_index(drop=True)
    bocpd_fee = run_bocpd(manh["avg_cbd_fee"].to_numpy(dtype=float), hazard_rate=1.0 / 168.0, alert_threshold=0.50)
    manh["uber_minus_lyft_cost"] = manh["uber_total_cost"] - manh["lyft_total_cost"]
    bocpd_spread = run_bocpd(
        manh["uber_minus_lyft_cost"].to_numpy(dtype=float),
        hazard_rate=1.0 / 168.0,
        alert_threshold=0.50,
    )

    manh["cp_prob_cbd_fee"] = np.round(bocpd_fee.cp_probabilities, 4)
    manh["cp_prob_price_spread"] = np.round(bocpd_spread.cp_probabilities, 4)

    fee_alert_times = [str(manh["pickup_hour"].iloc[idx]) for idx in bocpd_fee.detected_indices[:5]]
    spread_alert_times = [str(manh["pickup_hour"].iloc[idx]) for idx in bocpd_spread.detected_indices[:5]]

    return {
        "n_trips_2024": n_2024,
        "n_trips_2025": n_2025,
        "total_trips_queried": n_2024 + n_2025,
        "duopoly_df": duopoly_df,
        "sync_summary_df": sync_summary_df,
        "did_cells_df": did_cells_df,
        "did_summary_df": did_summary_df,
        "manhattan_hourly": manh,
        "bocpd_fee_alerts": fee_alert_times,
        "bocpd_spread_alerts": spread_alert_times,
    }
