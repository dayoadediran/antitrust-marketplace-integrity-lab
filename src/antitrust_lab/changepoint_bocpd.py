"""Bayesian Online Changepoint Detection (BOCPD, Adams and MacKay 2007).

Detects sudden structural breaks in real-time marketplace pricing or fee series
without needing a fixed lookback threshold or future data. Uses an exact conjugate
Normal-Inverse-Gamma prior (producing a Student-t predictive distribution at each step).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List

import numpy as np
from scipy.special import gammaln


@dataclass
class BOCPDResult:
    cp_probabilities: np.ndarray
    expected_run_length: np.ndarray
    detected_indices: List[int]


def _student_t_logpdf(x: float, df: np.ndarray, loc: np.ndarray, scale: np.ndarray) -> np.ndarray:
    """Vectorized log PDF of non-standardized Student-t predictive distribution."""
    z = (x - loc) / np.maximum(scale, 1e-6)
    return (
        gammaln(0.5 * (df + 1.0))
        - gammaln(0.5 * df)
        - 0.5 * np.log(df * np.pi)
        - np.log(np.maximum(scale, 1e-6))
        - 0.5 * (df + 1.0) * np.log1p((z ** 2) / df)
    )


def run_bocpd(
    series: np.ndarray,
    hazard_rate: float = 1.0 / 120.0,
    alert_threshold: float = 0.45,
    min_gap: int = 18,
    max_run_length: int = 240,
) -> BOCPDResult:
    """Run exact online Bayesian Changepoint Detection on a standardized 1D stream.

    Returns the probability at each step that a regime shift occurred within the last
    short window (`run_length <= 3`) plus filtered alert indices.
    """
    x_raw = np.asarray(series, dtype=float)
    mu0_init = float(np.median(x_raw[: max(12, min(48, len(x_raw)))]))
    sd0_init = max(float(np.std(x_raw)), 1e-4)
    x = (x_raw - mu0_init) / sd0_init
    T = len(x)

    # Normal-Inverse-Gamma prior hyperparameters
    mu0 = 0.0
    kappa0 = 0.5
    alpha0 = 1.5
    beta0 = 0.5

    # Active run-length posterior and sufficient statistics
    R = np.array([1.0], dtype=float)
    mu = np.array([mu0], dtype=float)
    kappa = np.array([kappa0], dtype=float)
    alpha = np.array([alpha0], dtype=float)
    beta = np.array([beta0], dtype=float)

    cp_prob = np.zeros(T, dtype=float)
    exp_rl = np.zeros(T, dtype=float)

    for t in range(T):
        xt = float(x[t])
        # Predictive Student-t parameters for each candidate run length
        df = 2.0 * alpha
        scale = np.sqrt(beta * (kappa + 1.0) / (alpha * kappa))
        log_pred = _student_t_logpdf(xt, df, mu, scale)
        # Stabilize exponentials
        pred = np.exp(log_pred - np.max(log_pred))

        # Growth probabilities (no changepoint) & changepoint probability (run length resets to 0)
        growth = R * pred * (1.0 - hazard_rate)
        cp_mass = float(np.sum(R * pred * hazard_rate))

        R_new = np.empty(len(R) + 1, dtype=float)
        R_new[0] = cp_mass
        R_new[1:] = growth
        R_new /= max(float(R_new.sum()), 1e-15)

        # Truncate tail beyond max_run_length for O(1) memory per step
        if len(R_new) > max_run_length:
            R_new = R_new[:max_run_length]
            R_new /= R_new.sum()

        # Probability of a recent structural break (run length <= 3 steps)
        cp_prob[t] = float(R_new[: min(4, len(R_new))].sum())
        exp_rl[t] = float(np.dot(np.arange(len(R_new)), R_new))

        # Conjugate Normal-Inverse-Gamma posterior updates
        kappa_new = np.concatenate([[kappa0], kappa + 1.0])[: len(R_new)]
        mu_new = np.concatenate([[mu0], (kappa * mu + xt) / (kappa + 1.0)])[: len(R_new)]
        alpha_new = np.concatenate([[alpha0], alpha + 0.5])[: len(R_new)]
        beta_new = np.concatenate(
            [[beta0], beta + (kappa * ((xt - mu) ** 2)) / (2.0 * (kappa + 1.0))]
        )[: len(R_new)]

        R, mu, kappa, alpha, beta = R_new, mu_new, kappa_new, alpha_new, beta_new

    # Extract non-overlapping changepoint alerts (skip initial warmup 12 steps)
    alerts: List[int] = []
    for t in range(12, T):
        if cp_prob[t] >= alert_threshold:
            if not alerts or (t - alerts[-1]) >= min_gap:
                alerts.append(int(t))

    return BOCPDResult(
        cp_probabilities=cp_prob,
        expected_run_length=exp_rl,
        detected_indices=alerts,
    )
