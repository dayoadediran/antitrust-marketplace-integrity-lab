# Antitrust, Marketplace Pricing and Algorithmic Collusion Lab

## Background
In many digital marketplaces, just two platforms handle nearly all customer transactions. In New York City app-based ride-hail, Uber and Lyft account for almost every trip. When riders notice fares surging on both apps during the same hours, or when a city introduces a new congestion toll, competition regulators (**antitrust** teams that watch for unfair market dominance or price coordination) and marketplace pricing teams need hard evidence to separate normal rush-hour supply-and-demand from local pricing power or automated price coordination.

## Objective
This project studies marketplace concentration, policy price changes, and automated pricing bots to answer four questions:
1. How concentrated is New York City's ride-hail market, and how much of each fare goes to the platform versus the driver?
2. When Uber and Lyft raise prices during the same hours, is that driven by shared citywide demand or identical platform fee rules?
3. Who actually paid for New York City's January 5, 2025 Manhattan congestion toll, and how reliable is a single-month before-and-after estimate around New Year's week?
4. Can two independent pricing bots learn to hold prices above competitive levels without ever communicating with each other?

## Data used (real vs simulated)
- **Real marketplace data (Parts 1 to 3):** **40,069,596 real New York City Uber and Lyft trips** published by the NYC Taxi & Limousine Commission (**TLC**), covering **19,663,930 trips in January 2024** and **20,405,666 trips in January 2025** (the month Manhattan's congestion toll launched). Every query runs directly on raw Parquet files in DuckDB SQL.
- **Simulated pricing bot market (Part 4):** Public trip files never expose private pricing code. To show how regulators audit pricing software, Part 4 simulates two independent **Q-learning** pricing bots competing in a standard demand market across 5 random seeds and 120,000 rounds each.

## Steps taken
1. **Queried 40.07M real NYC trips in DuckDB SQL:** Measured Uber and Lyft market shares, total rider spending, driver pay, platform fees, and market concentration across January 2024 and January 2025.
2. **Compared hourly surge fares against platform take-rates across 744 hours (real):** Joined trip pickups to official NYC taxi zones and separated Manhattan from the outer boroughs to test whether fares and platform cuts move together.
3. **Ran a before-and-after policy test plus a prior-year placebo check on the Jan 5, 2025 congestion toll (real):** Compared Manhattan against the outer boroughs (which had no toll), then repeated the exact same Jan 5 test on January 2024 (no toll) to test whether the method itself holds up across New Year's week.
4. **Deployed a live changepoint monitor (real):** Streamed hourly Manhattan fees through **Bayesian Online Changepoint Detection** to test if it catches the policy launch without peeking at future hours.
5. **Trained and stress-tested two independent pricing bots (simulated):** Trained two trial-and-error pricing bots with zero communication between them, then forced one bot to cut price for a single round to test whether its rival automatically retaliated.

---

## Key findings

### 1. NYC ride-hail concentration and platform cuts (40.07M real trips)
Antitrust agencies measure market concentration with the **Herfindahl-Hirschman Index (HHI)**, found by squaring each company's market share percent and adding them up (0 = many tiny rivals, 10,000 = one monopoly). Under US federal merger guidelines, anything above **1,800** is highly concentrated.

| Month | Platform | Clean Trips | Market Share | Market HHI | Rider Spend | Avg Total Rider Cost | Driver Pay | Platform Take-Rate |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Jan 2024 | Uber | 14,412,503 | 73.41% | **6,097** | $422.9M | $29.34 | $18.47 | 23.43% |
| Jan 2024 | Lyft | 5,219,072 | 26.59% | **6,097** | $144.6M | $27.71 | $17.49 | 24.29% |
| Jan 2025 | Uber | 15,327,570 | **75.29%** | **6,279** | $460.6M | $30.05 | $18.88 | 22.17% |
| Jan 2025 | Lyft | 5,031,675 | 24.71% | **6,279** | $142.1M | $28.25 | $17.73 | 23.76% |

- Market HHI climbed from **6,097** to **6,279** (more than 3.4x the 1,800 high-concentration line) as Uber grew to 75.29% share across over **$1.17B** in rider spending.
- Citywide, Uber's **take-rate** (the percent of the base fare kept by the platform instead of paid to the driver: `(base fare - driver pay) / base fare`) looked slightly lower than Lyft's (22.17% vs 23.76%), hiding a major geographic difference inside Manhattan.

### 2. Shared rush-hour surge vs local Manhattan pricing power (real Jan 2025, 744 hours)
- **Hourly fares per mile moved together tightly:** Uber and Lyft had a **0.8878** correlation in Manhattan and **0.8875** in the outer boroughs, mostly because both apps react to the same rain, rush-hour, and airport demand spikes.
- **Platform take-rates barely moved together at all:** Over the same 744 hours, Uber vs Lyft take-rate correlation was only **0.0585** in Manhattan and **0.0188** outside Manhattan.
- **Geographic pricing power:** Uber kept **29.69%** of base fares inside Manhattan (charging **+$1.29/mile** more than Lyft) compared to only **17.73%** in the outer boroughs (**-$0.48/mile** cheaper than Lyft), while Lyft stayed fairly flat (24.26% vs 23.14%).

<p align="center"><img src="outputs/charts/01_nyc_duopoly_hhi_and_surge_sync.png" alt="NYC Uber and Lyft HHI concentration and hourly parallel pricing" width="740"></p>

### 3. Who paid the Jan 5, 2025 Manhattan congestion toll? (real 40.07M trips)
**Plain answer first:** Riders paid essentially **100% of the $1.50 toll** directly through the new fee line (**+$1.485** per trip), and raw 2025 total rider cost in Manhattan rose **+$1.923** relative to the outer boroughs after January 5 (compared with a small **-$0.790** dip in driver pay).

To test whether a simple before-and-after **Difference-in-Differences (DiD)** comparison across January 5 is trustworthy, I also ran a **2024 placebo check** (repeating the exact same Jan 1 to 4 vs Jan 6 to 31 comparison on **January 2024**, when zero congestion toll existed):

| Trip Metric (Real 40.07M Trips) | 2025 Real Toll DiD | 2024 Placebo DiD (No Toll) | Triple-Diff (2025 minus 2024) |
|---|---:|---:|---:|
| CBD Congestion Fee ($/trip) | **+$1.485** | $0.000 | **+$1.485** |
| Total Rider Cost ($/trip) | **+$1.923** | **-$2.266** | **+$4.188** |
| Base Passenger Fare ($/trip) | +$0.444 | -$1.899 | +$2.344 |
| Driver Pay ($/trip) | -$0.790 | -$1.715 | +$0.925 |
| Platform Take-Rate (% of base) | +3.540 pp | +1.224 pp | **+2.316 pp** |
| Trip Duration (minutes) | -0.47 min | -0.43 min | -0.04 min |

- **What the `-$2.27` 2024 placebo tells us (an honest warning about the method):** Getting a **-$2.27** result in a year with *no toll at all* proves that a naive single-month DiD across New Year's week is **shaky**, because Manhattan fares are unusually high during Jan 1 to 4 and drop sharply afterward.
- **Why Triple-Diff came out `+$4.19` against a `$1.49` toll:** That `+$4.19` does **not** mean platforms literally charged riders nearly 3x the toll. It happens because Manhattan fares fell `-$2.27` after New Year's in 2024 but rose `+$1.92` in 2025 (`1.92 - (-2.27) = +4.19`). While subtracting 2024 removes recurring New Year's seasonality, year-specific January weather, tourism, and demand still move single-month fares, so the `+$4.19` Triple-Diff should be read as directional evidence of full pass-through rather than an exact causal multiplier.
- **Live shift detection:** Running **Bayesian Online Changepoint Detection (BOCPD, a live monitor that alerts the moment an hourly stream jumps)** on Manhattan fees flagged **`2025-01-05 00:00:00`** (exact midnight launch) as its very first alert.

<p align="center"><img src="outputs/charts/02_congestion_did_and_bocpd_monitor.png" alt="Jan 5 2025 NYC congestion toll DiD and BOCPD changepoint monitor" width="740"></p>

### 4. Can independent pricing bots learn to keep prices high? (simulated Q-learning lab)
Two independent **Q-learning bots** (trial-and-error software agents that remember which prices made the most profit) traded for **120,000 rounds across 5 random seeds** with zero messaging:
- Under normal competition, rivals settle at the competitive **Nash price** (`1.4729`, profit `0.2229`). A single monopoly charges `1.9250` (profit `0.3375`).
- With zero communication, the two bots settled at an average price of **1.7408**, capturing **77.0%** of monopoly profit gains (range **73.8% to 82.8%** across all 5 seeds).
- **Retaliation check:** Forcing Bot A to cut its price to the competitive level for 1 round caused **Bot B to automatically slash its price** by **0.155 to 0.426** in every seed, sparking a brief price war before both climbed back up to ~1.74 to 1.80. That shows why auditing automated pricing requires controlled price-cut tests, not just checking human chat logs.

<p align="center"><img src="outputs/charts/03_marl_algorithmic_collusion.png" alt="Simulated Q-learning algorithmic collusion and retaliation audit" width="740"></p>

---

## Deeper docs and how to run

- Executive memo: [docs/EXECUTIVE_RISK_MEMO.md](docs/EXECUTIVE_RISK_MEMO.md) | Technical guide: [docs/METHODOLOGY_DEEP_DIVE.md](docs/METHODOLOGY_DEEP_DIVE.md)
- Interactive dashboard: [app/dashboard.py](app/dashboard.py) | SQL: `sql/tlc_01..03.sql`

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python scripts/download_tlc_data.py    # 40.07M real NYC TLC trips
python scripts/run_pipeline.py         # DuckDB + DiD + BOCPD + Q-learning
pytest -v
```

*Personal portfolio project by Adedayo Adediran ([github.com/dayoadediran](https://github.com/dayoadediran)) | MIT License*
