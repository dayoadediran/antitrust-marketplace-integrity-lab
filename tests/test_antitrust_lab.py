"""Unit and economic invariant tests for Antitrust & Marketplace Integrity Lab."""

from __future__ import annotations

import numpy as np

from antitrust_lab.changepoint_bocpd import run_bocpd
from antitrust_lab.marl_collusion import run_marl_collusion_study, solve_bertrand_benchmarks


def test_bertrand_benchmarks_order():
    b = solve_bertrand_benchmarks()
    assert b.p_monopoly > b.p_nash > 1.0
    assert b.pi_monopoly > b.pi_nash > 0.0


def test_bocpd_detects_step_changepoint():
    rng = np.random.default_rng(42)
    pre = rng.normal(0.0, 0.15, size=120)
    post = rng.normal(1.5, 0.15, size=120)
    series = np.concatenate([pre, post])

    res = run_bocpd(series, hazard_rate=1.0 / 100.0, alert_threshold=0.40)
    assert any(118 <= idx <= 128 for idx in res.detected_indices), f"Missed changepoint near 120: {res.detected_indices}"


def test_marl_bots_learn_supracompetitive_pricing():
    res = run_marl_collusion_study(n_seeds=2, n_steps=60_000)
    assert res.mean_converged_price > res.benchmarks.p_nash + 0.10
    assert res.mean_delta_pct > 35.0
