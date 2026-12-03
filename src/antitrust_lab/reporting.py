"""Dark-theme charts for Antitrust, Marketplace Pricing & Algorithmic Collusion Lab."""

from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

plt.rcParams.update(
    {
        "figure.facecolor": "#0F172A",
        "axes.facecolor": "#1E293B",
        "axes.edgecolor": "#334155",
        "axes.labelcolor": "#E2E8F0",
        "text.color": "#F8FAFC",
        "xtick.color": "#CBD5E1",
        "ytick.color": "#CBD5E1",
        "grid.color": "#334155",
        "grid.alpha": 0.45,
        "font.size": 10.2,
        "axes.titlesize": 12.0,
        "axes.titleweight": "bold",
    }
)


def plot_duopoly_hhi_and_sync(
    duopoly_df: pd.DataFrame,
    manhattan_hourly: pd.DataFrame,
    out_path: Path,
) -> None:
    """Two-panel chart: NYC Ride-Hailing Duopoly Share/Take-Rate & Hourly Surge Synchronization."""
    fig, axes = plt.subplots(1, 2, figsize=(13.8, 5.2), dpi=180)

    # Panel A: Uber vs Lyft Market Share & Platform Take-Rate (2024 vs 2025)
    ax = axes[0]
    d25 = duopoly_df[duopoly_df["trip_year"] == 2025]
    plats = d25["platform"].tolist()
    shares = d25["market_share_pct"].to_numpy()
    takes = d25["avg_take_rate_pct"].to_numpy()
    hhi = int(d25["market_hhi"].iloc[0])

    x = np.arange(len(plats))
    w = 0.34
    b1 = ax.bar(x - w / 2, shares, width=w, color="#38BDF8", label="Market Share (%)")
    b2 = ax.bar(x + w / 2, takes, width=w, color="#F59E0B", label="Platform Take-Rate (%)")
    ax.set_xticks(x)
    ax.set_xticklabels(plats)
    ax.set_ylim(0, 96)
    ax.set_ylabel("Percentage (%)")
    ax.set_title(f"A. NYC Duopoly Share and Take-Rate (Jan 2025, HHI = {hhi:,})")
    ax.grid(axis="y", linestyle="--")
    ax.legend(loc="upper right", frameon=True, facecolor="#0F172A", edgecolor="#334155")
    for bars in (b1, b2):
        for b in bars:
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 1.8, f"{b.get_height():.1f}%", ha="center", fontweight="bold", fontsize=9.2)

    # Panel B: Hourly Uber vs Lyft Per-Mile Fare Co-Movement (Manhattan Jan 2025)
    ax2 = axes[1]
    ax2.scatter(
        manhattan_hourly["uber_fare_per_mile"],
        manhattan_hourly["lyft_fare_per_mile"],
        color="#34D399",
        alpha=0.45,
        s=20,
        edgecolors="none",
        label="Hourly Manhattan Averages (744 hrs)",
    )
    lo = min(manhattan_hourly["uber_fare_per_mile"].min(), manhattan_hourly["lyft_fare_per_mile"].min())
    hi = max(manhattan_hourly["uber_fare_per_mile"].max(), manhattan_hourly["lyft_fare_per_mile"].max())
    ax2.plot([lo, hi], [lo, hi], color="#FACC15", linestyle="--", linewidth=1.8, label="Exact Price Parity (y = x)")
    corr = float(manhattan_hourly["uber_fare_per_mile"].corr(manhattan_hourly["lyft_fare_per_mile"]))
    ax2.set_xlabel("Uber Base Fare per Mile ($)")
    ax2.set_ylabel("Lyft Base Fare per Mile ($)")
    ax2.set_title(f"B. Parallel Hourly Surge Pricing (Corr = {corr:.3f})")
    ax2.grid(True, linestyle="--")
    ax2.legend(loc="upper left", frameon=True, facecolor="#0F172A", edgecolor="#334155", fontsize=8.8)

    fig.tight_layout(pad=2.0)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def plot_congestion_did_and_bocpd(
    did_summary: pd.DataFrame,
    manhattan_hourly: pd.DataFrame,
    out_path: Path,
) -> None:
    """Two-panel chart: Real Jan 5 2025 DiD vs 2024 Placebo & Online BOCPD Detection."""
    fig, axes = plt.subplots(1, 2, figsize=(13.8, 5.2), dpi=180)

    # Panel A: Dollar Outcomes in 2025 Real Toll DiD vs 2024 No-Toll Placebo
    ax = axes[0]
    keep = ["avg_cbd_fee_usd", "avg_total_rider_cost_usd", "avg_base_fare_usd", "avg_driver_pay_usd"]
    sub = did_summary[did_summary["col"].isin(keep)].copy()
    labels = ["CBD Toll\nFee", "Total Rider\nCost", "Base\nFare", "Driver\nPay"]
    x = np.arange(len(labels))
    w = 0.27
    v25 = sub["did_2025_real_shock"].to_numpy()
    v24 = sub["placebo_did_2024_no_toll"].to_numpy()
    v3 = sub["triple_diff_seasonally_adjusted"].to_numpy()

    b1 = ax.bar(x - w, v25, width=w, color="#38BDF8", label="2025 Real Toll DiD")
    b2 = ax.bar(x, v24, width=w, color="#94A3B8", label="2024 Placebo DiD (No Toll)")
    b3 = ax.bar(x + w, v3, width=w, color="#34D399", label="Triple-Diff (2025 minus 2024)")
    ax.axhline(0.0, color="#E2E8F0", linewidth=1.0)
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    lo = min(float(min(v25.min(), v24.min(), v3.min())), -0.5)
    hi = max(float(max(v25.max(), v24.max(), v3.max())), 1.5)
    span = hi - lo
    ax.set_ylim(lo - 0.18 * span, hi + 0.26 * span)
    ax.set_ylabel("Estimated Change per Trip ($)")
    ax.set_title("A. Jan 5, 2025 Congestion Toll Pass-Through (DiD vs Placebo)")
    ax.grid(axis="y", linestyle="--")
    ax.legend(loc="upper right", frameon=True, facecolor="#0F172A", edgecolor="#334155", fontsize=8.2)
    for b in b3:
        off = 0.04 * span if b.get_height() >= 0 else -0.09 * span
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + off, f"${b.get_height():+.2f}", ha="center", fontweight="bold", fontsize=8.4)

    # Panel B: Bayesian Online Changepoint Detection on Manhattan Hourly CBD Fee (Jan 2025)
    ax2 = axes[1]
    t_days = np.arange(len(manhattan_hourly)) / 24.0 + 1.0
    ax2.plot(t_days, manhattan_hourly["avg_cbd_fee"], color="#38BDF8", linewidth=2.0, label="Manhattan Avg CBD Fee ($/trip)")
    ax2.axvline(5.0, color="#FACC15", linestyle="--", linewidth=1.8, label="Actual Policy Launch (Jan 5)")
    ax2.set_xlabel("Day of January 2025")
    ax2.set_ylabel("Avg CBD Congestion Fee ($)", color="#38BDF8")
    ax2.set_title("B. Bayesian Online Changepoint Monitor (Real-Time Alert)")
    ax2.grid(True, linestyle="--")

    ax2_r = ax2.twinx()
    ax2_r.fill_between(t_days, 0, manhattan_hourly["cp_prob_cbd_fee"], color="#FB7185", alpha=0.45, label="BOCPD Break Probability")
    ax2_r.set_ylabel("Changepoint Probability", color="#FB7185")
    ax2_r.tick_params(axis="y", colors="#FB7185")
    ax2_r.set_ylim(0, 1.15)
    ax2.legend(loc="upper left", frameon=True, facecolor="#0F172A", edgecolor="#334155", fontsize=8.2)

    fig.tight_layout(pad=2.0)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def plot_marl_algorithmic_collusion(
    lc_df: pd.DataFrame,
    irf_df: pd.DataFrame,
    out_path: Path,
) -> None:
    """Two-panel chart: Q-Learning Tacit Collusion Convergence & Punishment Impulse Response."""
    fig, axes = plt.subplots(1, 2, figsize=(13.8, 5.2), dpi=180)

    # Panel A: Pricing Convergence from Competition toward Monopoly Cartel
    ax = axes[0]
    steps_k = lc_df["training_step"] / 1000.0
    p_nash = float(lc_df["p_nash"].iloc[0])
    p_mon = float(lc_df["p_monopoly"].iloc[0])
    ax.plot(steps_k, lc_df["mean_bot_price"], color="#34D399", linewidth=2.5, label="Independent Q-Learning Bots (Avg Price)")
    ax.axhline(p_mon, color="#FB7185", linestyle="--", linewidth=2.0, label=f"Full Monopoly Cartel Price ({p_mon:.2f})")
    ax.axhline(p_nash, color="#38BDF8", linestyle=":", linewidth=2.0, label=f"Competitive Nash Price ({p_nash:.2f})")
    ax.set_xlabel("Training Periods (Thousands)")
    ax.set_ylabel("Market Price")
    ax.set_ylim(p_nash - 0.08, p_mon + 0.12)
    ax.set_title("A. Independent Pricing Bots Learn Supra-Competitive Prices")
    ax.grid(True, linestyle="--")
    ax.legend(loc="lower right", frameon=True, facecolor="#0F172A", edgecolor="#334155", fontsize=8.4)

    # Panel B: Antitrust Deviation Audit (Forced Undercut at Period 0 triggers Price War & Recovery)
    ax2 = axes[1]
    per = irf_df["period"]
    ax2.plot(per, irf_df["bot_a_price"], color="#38BDF8", marker="o", linewidth=2.2, label="Bot A (Forced Undercut at t=0)")
    ax2.plot(per, irf_df["bot_b_price"], color="#FB7185", marker="s", linewidth=2.2, label="Bot B (Automatic Retaliation)")
    ax2.axhline(p_mon, color="#94A3B8", linestyle="--", linewidth=1.2, alpha=0.7)
    ax2.axhline(p_nash, color="#94A3B8", linestyle=":", linewidth=1.2, alpha=0.7)
    ax2.axvline(0, color="#FACC15", linestyle="--", linewidth=1.5, label="Forced Competitive Undercut")
    ax2.set_xlabel("Periods Relative to Forced Undercut (t = 0)")
    ax2.set_ylabel("Bot Price")
    ax2.set_ylim(p_nash - 0.10, p_mon + 0.12)
    ax2.set_title("B. Antitrust Audit: Automatic Price-War Punishment")
    ax2.grid(True, linestyle="--")
    ax2.legend(loc="lower right", frameon=True, facecolor="#0F172A", edgecolor="#334155", fontsize=8.2)

    fig.tight_layout(pad=2.0)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)
