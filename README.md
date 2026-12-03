# Antitrust, Marketplace Pricing and Algorithmic Collusion Lab

A competition economics and pricing integrity case study combining **40,069,596 real New York City Uber and Lyft trips** (January 2024 and January 2025 NYC TLC Parquet records, queried directly in DuckDB SQL) with a separate **simulated two-bot Q-learning market** testing algorithmic tacit collusion.

## Part 1: Real NYC Uber & Lyft marketplace audit (40.07M real trips)

### 1. Duopoly concentration is rising (real)
- Across January 2024 (19.66M rows) and January 2025 (20.41M rows), riders spent over **$1.17 billion**.
- Uber's share grew from **73.41%** to **75.29%** while Lyft slipped from **26.59%** to **24.71%**, pushing market **HHI** from **6,097** to **6,279** (+182 pts YoY, over 3.4x the 1,800 DOJ/FTC high-concentration threshold).
- Citywide take-rates looked close in January 2025 (Uber **22.17%** vs Lyft **23.76%**), hiding a sharp local split inside Manhattan.

### 2. Parallel surge correlation vs local pricing power (real, 744 hours)
- Uber and Lyft hourly fares per mile moved together with **0.8878** correlation in Manhattan and **0.8875** in outer boroughs, driven mainly by shared citywide rush-hour and weather demand.
- Over the same 744 hours, **take-rate correlation was nearly zero** (**0.0585** in Manhattan, **0.0188** outside Manhattan).
- Instead of identical fee rules, the data shows geographic pricing power: Uber kept **29.69%** of base fares in Manhattan (averaging **+$1.29/mile** above Lyft) vs **17.73%** in outer boroughs (**-$0.48/mile** below Lyft).

<p align="center"><img src="outputs/charts/01_nyc_duopoly_hhi_and_surge_sync.png" alt="NYC Uber and Lyft HHI concentration and hourly parallel pricing" width="740"></p>

### 3. January 5, 2025 Manhattan congestion toll pass-through & live monitor (real)
On January 5, 2025, NYC launched a **$1.50 congestion fee** on Manhattan CBD rides. Comparing Manhattan vs outer boroughs before and after January 5, and running a **January 2024 no-toll placebo check**:

| Metric (Real 40.07M Trips) | 2025 Real Toll DiD | 2024 Placebo DiD (No Toll) | Triple-Diff (2025 minus 2024) |
|---|---:|---:|---:|
| CBD Congestion Fee ($/trip) | **+$1.485** | $0.000 | **+$1.485** |
| Total Rider Cost ($/trip) | **+$1.923** | **-$2.266** | **+$4.188** |
| Base Passenger Fare ($/trip) | +$0.444 | -$1.899 | +$2.344 |
| Driver Pay ($/trip) | -$0.790 | -$1.715 | +$0.925 |
| Platform Take-Rate (% of base) | +3.540 pp | +1.224 pp | **+2.316 pp** |
| Trip Duration (minutes) | -0.47 min | -0.43 min | -0.04 min |

- **Why the 2024 placebo check matters:** Manhattan fares normally drop right after New Year's week (**-$2.27** in Jan 2024). A naive 2025-only study misses that baseline cooldown, though single-month comparisons can still reflect year-specific weather or transit shifts.
- **Online changepoint detection (BOCPD, real):** Running causal hourly BOCPD on Manhattan's fee stream flagged the exact midnight launch **`2025-01-05 00:00:00`** as its first alert with zero future look-ahead.

<p align="center"><img src="outputs/charts/02_congestion_did_and_bocpd_monitor.png" alt="Jan 5 2025 NYC congestion toll DiD and BOCPD changepoint monitor" width="740"></p>

---

## Part 2: Algorithmic collusion lab (simulated Q-learning bots)

Public trip files cannot reveal private pricing code. To demonstrate how regulators audit automated pricing algorithms, two independent tabular Q-learning bots traded in a logit-demand market for **120,000 steps across 5 seeds** with zero communication:
- **Converged 77% of the way to a cartel (simulated):** Analytical competitive Nash price is **1.4729** (profit 0.2229) and monopoly cartel price is **1.9250** (profit 0.3375). Independent bots settled at **1.7408**, capturing **77.0%** of monopoly profit gains (range **73.8% to 82.8%** across all 5 seeds).
- **Retaliation audit (simulated):** Forcing Bot A to cut price to competitive Nash for 1 round caused Bot B to retaliate with a **0.155 to 0.426** price drop across all 5 seeds before both climbed back to ~1.74 to 1.80. Auditing pricing software requires impulse-response price-cut tests, not just reading chat logs.

<p align="center"><img src="outputs/charts/03_marl_algorithmic_collusion.png" alt="Simulated Q-learning algorithmic collusion and retaliation audit" width="740"></p>

---

## Plain-English terms
- **HHI (Herfindahl-Hirschman Index):** Sum of squared market share percents (0 to 10,000; over 1,800 = highly concentrated).
- **Take-rate:** Share of base fare kept by the platform: `(base fare - driver pay) / base fare`.
- **Difference-in-Differences (DiD) & Placebo:** Compares before/after change in Manhattan against outer boroughs, then repeats on Jan 2024 (no toll) to strip out New Year's seasonality.
- **BOCPD:** Real-time Bayesian monitor that flags the exact hour a data stream shifts.
- **Tacit algorithmic collusion:** Independent trial-and-error pricing bots (Q-learning) learning to hold prices high and punish price cuts without communicating.

## Docs and quick start
- Executive memo: [docs/EXECUTIVE_RISK_MEMO.md](docs/EXECUTIVE_RISK_MEMO.md) | Deep dive: [docs/METHODOLOGY_DEEP_DIVE.md](docs/METHODOLOGY_DEEP_DIVE.md)
- Dashboard: [app/dashboard.py](app/dashboard.py) | SQL: `sql/tlc_01..03.sql`

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python scripts/download_tlc_data.py    # 40.07M real NYC TLC trips
python scripts/run_pipeline.py         # DuckDB + DiD + BOCPD + Q-learning
pytest -v
```

*Author: Adedayo Adediran ([github.com/dayoadediran](https://github.com/dayoadediran)) | MIT License*
