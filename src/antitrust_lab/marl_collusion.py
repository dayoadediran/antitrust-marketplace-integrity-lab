"""Multi-Agent Q-Learning Tacit Algorithmic Collusion Lab (Calvano et al., AER 2020).

Simulates two independent Q-learning pricing bots competing in a classic differentiated-products
Bertrand logit market with ZERO direct communication between bots.

Measures:
1. Exact Competitive Bertrand-Nash price (p_N) and profit (pi_N)
2. Exact Joint-Monopoly Cartel price (p_M) and profit (pi_M)
3. Converged Q-learning prices & Relative Profit Gain Delta = (pi - pi_N) / (pi_M - pi_N)
   (0% = pure competition, 100% = full monopoly cartel)
4. Antitrust Deviation Audit (Impulse-Response Test): force Bot A to undercut to p_N for 1 step
   and measure whether Bot B automatically triggers a temporary price war and returns to high prices!
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
from scipy import optimize


@dataclass
class MarketBenchmarks:
    p_nash: float
    pi_nash: float
    p_monopoly: float
    pi_monopoly: float
    price_grid: np.ndarray


@dataclass
class MARLCollusionResult:
    benchmarks: MarketBenchmarks
    seed_summary: pd.DataFrame
    learning_curve: pd.DataFrame
    impulse_response: pd.DataFrame
    mean_delta_pct: float
    mean_converged_price: float


def logit_demand_and_profit(
    p1: float,
    p2: float,
    a: float = 2.0,
    c: float = 1.0,
    mu: float = 0.25,
    a0: float = 0.0,
) -> Tuple[float, float]:
    """Symmetric logit duopoly demand and per-firm profit."""
    e1 = np.exp((a - p1) / mu)
    e2 = np.exp((a - p2) / mu)
    e0 = np.exp(a0 / mu)
    denom = e1 + e2 + e0
    q1 = e1 / denom
    q2 = e2 / denom
    return float((p1 - c) * q1), float((p2 - c) * q2)


def solve_bertrand_benchmarks(
    a: float = 2.0,
    c: float = 1.0,
    mu: float = 0.25,
    a0: float = 0.0,
    n_prices: int = 15,
) -> MarketBenchmarks:
    """Solve analytically for symmetric Bertrand-Nash and Joint-Monopoly prices."""
    # Symmetric Nash FOC: p_N - c = mu / (1 - q(p_N, p_N))
    def nash_foc(p: float) -> float:
        e = np.exp((a - p) / mu)
        q = e / (2.0 * e + np.exp(a0 / mu))
        return (p - c) - mu / (1.0 - q)

    p_nash = float(optimize.brentq(nash_foc, c + 1e-4, a + 2.0))
    pi_nash, _ = logit_demand_and_profit(p_nash, p_nash, a=a, c=c, mu=mu, a0=a0)

    # Joint monopoly maximizes total profit 2 * pi(p, p)
    res_m = optimize.minimize_scalar(
        lambda p: -logit_demand_and_profit(p, p, a=a, c=c, mu=mu, a0=a0)[0],
        bounds=(c, a + 2.0),
        method="bounded",
    )
    p_mon = float(res_m.x)
    pi_mon, _ = logit_demand_and_profit(p_mon, p_mon, a=a, c=c, mu=mu, a0=a0)

    # Discretize price grid spanning slightly below Nash to slightly above Monopoly (Calvano et al.)
    xi = 0.10 * (p_mon - p_nash)
    grid = np.linspace(p_nash - xi, p_mon + xi, n_prices)
    return MarketBenchmarks(
        p_nash=round(p_nash, 4),
        pi_nash=round(pi_nash, 5),
        p_monopoly=round(p_mon, 4),
        pi_monopoly=round(pi_mon, 5),
        price_grid=grid,
    )


def _run_single_marl_seed(
    bench: MarketBenchmarks,
    n_steps: int = 120_000,
    alpha_lr: float = 0.15,
    gamma_disc: float = 0.95,
    beta_decay: float = 4.0e-5,
    seed: int = 42,
) -> Tuple[Dict[str, float], np.ndarray, np.ndarray, np.ndarray]:
    """Train two independent Q-learning pricing bots and run 1-period deviation impulse test."""
    rng = np.random.default_rng(seed)
    grid = bench.price_grid
    m = len(grid)

    # Pre-compute exact m x m payoff matrices for ultra-fast vectorized training
    pi1_mat = np.empty((m, m), dtype=float)
    pi2_mat = np.empty((m, m), dtype=float)
    for i in range(m):
        for j in range(m):
            pi1_mat[i, j], pi2_mat[i, j] = logit_demand_and_profit(grid[i], grid[j])

    # Optimistic initialization (mean payoff of each action against uniform opponent)
    q1 = np.broadcast_to(pi1_mat.mean(axis=1) / (1.0 - gamma_disc), (m * m, m)).copy()
    q2 = np.broadcast_to(pi2_mat.mean(axis=0) / (1.0 - gamma_disc), (m * m, m)).copy()

    # State s = (last_action_1 * m + last_action_2)
    a1 = int(rng.integers(0, m))
    a2 = int(rng.integers(0, m))
    state = a1 * m + a2

    n_blocks = 40
    block_size = max(1, n_steps // n_blocks)
    price_trace = np.zeros(n_blocks, dtype=float)
    delta_trace = np.zeros(n_blocks, dtype=float)
    block_p_sum = 0.0
    block_pi_sum = 0.0
    block_idx = 0

    for t in range(n_steps):
        eps = float(np.exp(-beta_decay * t))
        if rng.random() < eps:
            na1 = int(rng.integers(0, m))
        else:
            na1 = int(np.argmax(q1[state]))

        if rng.random() < eps:
            na2 = int(rng.integers(0, m))
        else:
            na2 = int(np.argmax(q2[state]))

        r1 = pi1_mat[na1, na2]
        r2 = pi2_mat[na1, na2]
        next_state = na1 * m + na2

        # Independent Q-learning updates (zero communication between bots!)
        q1[state, na1] = (1.0 - alpha_lr) * q1[state, na1] + alpha_lr * (r1 + gamma_disc * np.max(q1[next_state]))
        q2[state, na2] = (1.0 - alpha_lr) * q2[state, na2] + alpha_lr * (r2 + gamma_disc * np.max(q2[next_state]))

        state = next_state
        block_p_sum += 0.5 * (grid[na1] + grid[na2])
        block_pi_sum += 0.5 * (r1 + r2)

        if (t + 1) % block_size == 0 and block_idx < n_blocks:
            avg_p = block_p_sum / block_size
            avg_pi = block_pi_sum / block_size
            price_trace[block_idx] = avg_p
            delta_trace[block_idx] = 100.0 * (avg_pi - bench.pi_nash) / max(bench.pi_monopoly - bench.pi_nash, 1e-9)
            block_p_sum = 0.0
            block_pi_sum = 0.0
            block_idx += 1

    # Greedy evaluation over 200 post-convergence periods
    eval_prices = []
    eval_profits = []
    for _ in range(200):
        na1 = int(np.argmax(q1[state]))
        na2 = int(np.argmax(q2[state]))
        eval_prices.append(0.5 * (grid[na1] + grid[na2]))
        eval_profits.append(0.5 * (pi1_mat[na1, na2] + pi2_mat[na1, na2]))
        state = na1 * m + na2

    conv_p = float(np.mean(eval_prices))
    conv_pi = float(np.mean(eval_profits))
    delta_pct = 100.0 * (conv_pi - bench.pi_nash) / max(bench.pi_monopoly - bench.pi_nash, 1e-9)

    # Antitrust Impulse-Response Deviation Test:
    # Step 0..2: pre-deviation steady state; Step 3: force Bot A to undercut to Nash price;
    # Steps 4..14: let both bots play greedily and watch whether Bot B punishes then restores collusion!
    nash_idx = int(np.argmin(np.abs(grid - bench.p_nash)))
    irf = np.zeros((15, 2), dtype=float)
    st_irf = state
    for step in range(15):
        if step == 3:
            na1 = nash_idx  # forced competitive undercut by Bot A
            na2 = int(np.argmax(q2[st_irf]))
        else:
            na1 = int(np.argmax(q1[st_irf]))
            na2 = int(np.argmax(q2[st_irf]))
        irf[step, 0] = grid[na1]
        irf[step, 1] = grid[na2]
        st_irf = na1 * m + na2

    summary = {
        "seed": seed,
        "converged_price": round(conv_p, 4),
        "p_nash": bench.p_nash,
        "p_monopoly": bench.p_monopoly,
        "relative_profit_gain_delta_pct": round(delta_pct, 2),
        "bot_b_punishment_drop": round(float(irf[2, 1] - irf[4:7, 1].min()), 4),
        "post_war_recovery_price": round(float(irf[12:, :].mean()), 4),
    }
    return summary, price_trace, delta_trace, irf


def run_marl_collusion_study(
    n_seeds: int = 5,
    n_steps: int = 120_000,
) -> MARLCollusionResult:
    """Run multi-seed Q-learning tacit collusion benchmark + impulse-response audit."""
    bench = solve_bertrand_benchmarks()
    seed_rows: List[Dict[str, float]] = []
    price_traces = []
    delta_traces = []
    irfs = []

    for s in range(n_seeds):
        summ, pt, dt, irf = _run_single_marl_seed(bench, n_steps=n_steps, seed=100 + s)
        seed_rows.append(summ)
        price_traces.append(pt)
        delta_traces.append(dt)
        irfs.append(irf)

    seed_df = pd.DataFrame(seed_rows)
    mean_pt = np.mean(price_traces, axis=0)
    mean_dt = np.mean(delta_traces, axis=0)
    steps_axis = np.linspace(n_steps / len(mean_pt), n_steps, len(mean_pt))

    lc_df = pd.DataFrame(
        {
            "training_step": steps_axis.astype(int),
            "mean_bot_price": np.round(mean_pt, 4),
            "relative_profit_gain_delta_pct": np.round(mean_dt, 2),
            "p_nash": bench.p_nash,
            "p_monopoly": bench.p_monopoly,
        }
    )

    mean_irf = np.mean(irfs, axis=0)
    irf_df = pd.DataFrame(
        {
            "period": np.arange(-3, 12),
            "bot_a_price": np.round(mean_irf[:, 0], 4),
            "bot_b_price": np.round(mean_irf[:, 1], 4),
            "p_nash": bench.p_nash,
            "p_monopoly": bench.p_monopoly,
        }
    )

    return MARLCollusionResult(
        benchmarks=bench,
        seed_summary=seed_df,
        learning_curve=lc_df,
        impulse_response=irf_df,
        mean_delta_pct=round(float(seed_df["relative_profit_gain_delta_pct"].mean()), 2),
        mean_converged_price=round(float(seed_df["converged_price"].mean()), 4),
    )
