"""End-to-end runner for Antitrust, Marketplace Pricing & Algorithmic Collusion Lab.

Runs two clearly separated tracks:
- Real data (~40M NYC TLC Uber and Lyft trips across Jan 2024 and Jan 2025):
  Duopoly HHI concentration, platform take-rates, hourly parallel surge correlation,
  Jan 5, 2025 Congestion Pricing DiD + 2024 Placebo check, and Bayesian Online Changepoints.
- Simulated lab (Multi-Agent Q-Learning pricing bots):
  Independent RL bots learning tacit collusion and price-war punishment without communicating.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from antitrust_lab.marl_collusion import run_marl_collusion_study
from antitrust_lab.reporting import (
    plot_congestion_did_and_bocpd,
    plot_duopoly_hhi_and_sync,
    plot_marl_algorithmic_collusion,
)
from antitrust_lab.tlc_pipeline import run_tlc_40m_empirical_suite


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Antitrust & Marketplace Integrity pipeline.")
    parser.add_argument("--marl-seeds", type=int, default=5)
    parser.add_argument("--marl-steps", type=int, default=120_000)
    parser.add_argument("--skip-tlc", action="store_true")
    parser.add_argument("--skip-plots", action="store_true")
    args = parser.parse_args()

    proc_dir = ROOT / "data" / "processed"
    raw_dir = ROOT / "data" / "raw"
    sql_dir = ROOT / "sql"
    out_dir = ROOT / "outputs"
    tables_dir = out_dir / "tables"
    charts_dir = out_dir / "charts"
    tables_dir.mkdir(parents=True, exist_ok=True)
    charts_dir.mkdir(parents=True, exist_ok=True)

    summary: dict = {}

    # 1. Simulated Multi-Agent Q-Learning Tacit Algorithmic Collusion Lab
    print(f"[1/2] Running Multi-Agent Q-Learning Tacit Collusion Lab ({args.marl_seeds} seeds x {args.marl_steps:,} steps)...")
    marl = run_marl_collusion_study(n_seeds=args.marl_seeds, n_steps=args.marl_steps)
    marl.seed_summary.to_csv(tables_dir / "marl_collusion_seeds.csv", index=False)
    marl.learning_curve.to_csv(tables_dir / "marl_learning_curve.csv", index=False)
    marl.impulse_response.to_csv(tables_dir / "marl_impulse_response.csv", index=False)

    print(
        f"  -> Benchmarks: Nash price={marl.benchmarks.p_nash:.4f}, Monopoly price={marl.benchmarks.p_monopoly:.4f} | "
        f"Converged avg={marl.mean_converged_price:.4f}, Relative Profit Gain Delta={marl.mean_delta_pct:.1f}%"
    )
    print(marl.seed_summary.to_string(index=False))

    summary["marl_collusion_simulation"] = {
        "p_nash": marl.benchmarks.p_nash,
        "pi_nash": marl.benchmarks.pi_nash,
        "p_monopoly": marl.benchmarks.p_monopoly,
        "pi_monopoly": marl.benchmarks.pi_monopoly,
        "mean_converged_price": marl.mean_converged_price,
        "mean_delta_pct": marl.mean_delta_pct,
        "seeds": marl.seed_summary.to_dict(orient="records"),
    }

    # 2. Real ~40M-Row NYC TLC Uber and Lyft Marketplace Antitrust Engine
    has_tlc = (
        (not args.skip_tlc)
        and (proc_dir / "fhvhv_2024_01.parquet").exists()
        and (proc_dir / "fhvhv_2025_01.parquet").exists()
    )
    tlc = None
    if has_tlc:
        print("\n[2/2] Running Real ~40M-Row NYC TLC Uber/Lyft Antitrust, DiD & BOCPD Engine...")
        tlc = run_tlc_40m_empirical_suite(proc_dir, raw_dir, sql_dir)
        tlc["duopoly_df"].to_csv(tables_dir / "tlc_01_duopoly_hhi_and_takerate.csv", index=False)
        tlc["sync_summary_df"].to_csv(tables_dir / "tlc_02_parallel_pricing_sync.csv", index=False)
        tlc["did_cells_df"].to_csv(tables_dir / "tlc_03_did_raw_cells.csv", index=False)
        tlc["did_summary_df"].to_csv(tables_dir / "tlc_03_congestion_did_summary.csv", index=False)

        print(f"  -> Queried {tlc['total_trips_queried']:,} REAL NYC Uber/Lyft trips (2024: {tlc['n_trips_2024']:,}, 2025: {tlc['n_trips_2025']:,})!")
        print("\n  -> Duopoly Market Share, HHI Concentration & Platform Take-Rate:")
        print(tlc["duopoly_df"].to_string(index=False))
        print("\n  -> Hourly Parallel Pricing Synchronization (Jan 2025):")
        print(tlc["sync_summary_df"].to_string(index=False))
        print("\n  -> Causal DiD vs 2024 Placebo (Jan 5, 2025 NYC Congestion Toll Launch):")
        print(tlc["did_summary_df"].to_string(index=False))
        print("  -> BOCPD Real-Time Alerts (CBD Fee):", tlc["bocpd_fee_alerts"])
        print("  -> BOCPD Real-Time Alerts (Uber-Lyft Spread):", tlc["bocpd_spread_alerts"])

        summary["tlc_40m_real_track"] = {
            "n_trips_2024": tlc["n_trips_2024"],
            "n_trips_2025": tlc["n_trips_2025"],
            "total_trips_queried": tlc["total_trips_queried"],
            "duopoly_hhi": tlc["duopoly_df"].to_dict(orient="records"),
            "parallel_pricing": tlc["sync_summary_df"].to_dict(orient="records"),
            "congestion_did": tlc["did_summary_df"].to_dict(orient="records"),
            "bocpd_fee_alerts": tlc["bocpd_fee_alerts"],
            "bocpd_spread_alerts": tlc["bocpd_spread_alerts"],
        }
    else:
        print("\n[2/2] NYC TLC Parquet files not present (or --skip-tlc set); skipped real data track.")

    if not args.skip_plots:
        plot_marl_algorithmic_collusion(
            marl.learning_curve,
            marl.impulse_response,
            charts_dir / "03_marl_algorithmic_collusion.png",
        )
        if tlc is not None:
            plot_duopoly_hhi_and_sync(
                tlc["duopoly_df"],
                tlc["manhattan_hourly"],
                charts_dir / "01_nyc_duopoly_hhi_and_surge_sync.png",
            )
            plot_congestion_did_and_bocpd(
                tlc["did_summary_df"],
                tlc["manhattan_hourly"],
                charts_dir / "02_congestion_did_and_bocpd_monitor.png",
            )

    (out_dir / "summary_metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\n[complete] Saved all outputs to {out_dir}")


if __name__ == "__main__":
    main()
