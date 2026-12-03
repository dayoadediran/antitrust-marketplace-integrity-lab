# Antitrust, Marketplace Pricing and Algorithmic Collusion Lab

When two dominant platforms control a city's ride-hail market and surge prices at the same time, how does an economist or pricing team tell normal rush-hour demand apart from true market power or algorithmic price coordination? And when a city introduces a new congestion toll, how do you measure who actually paid for it without getting fooled by holiday seasonality?

This project answers both questions by combining **40,069,596 real New York City Uber and Lyft trips** (January 2024 and January 2025 public Parquet records from the NYC Taxi & Limousine Commission, queried directly in DuckDB SQL) with a separate **simulated two-bot Q-learning market** that shows how automated pricing software can learn to keep prices high without any human coordination.

---

## 1. How concentrated is NYC ride-hail? (40.07M real trips)

In New York City's app-based ride-hail market, Uber and Lyft form a near-complete **duopoly** (a market dominated by just two competitors). Across January 2024 (19.66M rows) and January 2025 (20.41M rows), riders spent over **$1.17 billion** in those two months alone.

Antitrust agencies measure market concentration using the **Herfindahl-Hirschman Index (HHI)**, calculated by squaring each company's market share percentage and summing the results (ranging from 0 for many tiny rivals up to 10,000 for a single monopoly). Under the 2023 US Department of Justice and FTC merger guidelines, any market above **1,800** is flagged as highly concentrated.

| Month | Platform | Clean Trips | Market Share | Market HHI | Rider Spend | Avg Total Rider Cost | Driver Pay | Platform Take-Rate |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Jan 2024 | Uber | 14,412,503 | 73.41% | **6,097** | $422.9M | $29.34 | $18.47 | 23.43% |
| Jan 2024 | Lyft | 5,219,072 | 26.59% | **6,097** | $144.6M | $27.71 | $17.49 | 24.29% |
| Jan 2025 | Uber | 15,327,570 | **75.29%** | **6,279** | $460.6M | $30.05 | $18.88 | 22.17% |
| Jan 2025 | Lyft | 5,031,675 | 24.71% | **6,279** | $142.1M | $28.25 | $17.73 | 23.76% |

Market HHI rose from **6,097** to **6,279** (+182 points in one year, more than 3.4x the federal high-concentration threshold) as Uber expanded its lead to 75.29%. Notice that citywide, Uber's **platform take-rate** (the share of the base fare kept by the platform rather than paid to the driver: `(base fare - driver pay) / base fare`) actually looked slightly lower than Lyft's (22.17% vs 23.76%). Splitting the city by borough tells a completely different story.

---

## 2. Parallel surge pricing vs local pricing power (real Jan 2025, 744 hours)

When two platforms raise prices during the same hours, it is easy to jump to conclusions about collusion. A much cleaner check compares **how closely rider fares per mile move together** (which naturally rise and fall with rain, rush hour, and airport traffic) against **how closely each platform's take-rate moves together**:

- **Fares per mile moved almost in lockstep:** Across all 744 hours of January 2025, Uber and Lyft hourly fares per mile had a **0.8878** correlation in Manhattan and **0.8875** in the outer boroughs, reflecting shared citywide demand and traffic shocks.
- **Take-rates had almost zero correlation:** Over the exact same 744 hours, Uber vs Lyft take-rate correlation was only **0.0585** in Manhattan and **0.0188** outside Manhattan, showing they do not share identical fee formulas.
- **Strong local pricing power inside Manhattan:** Uber kept **29.69%** of base fares inside Manhattan (charging **+$1.29/mile** more than Lyft on average) while taking only **17.73%** in the outer boroughs (**-$0.48/mile** cheaper than Lyft). Lyft stayed relatively flat across both areas (24.26% vs 23.14%). For a pricing or competition team, that 12-percentage-point geographic split in take-rate is a far sharper indicator of local market power than raw surge correlation.

<p align="center"><img src="outputs/charts/01_nyc_duopoly_hhi_and_surge_sync.png" alt="NYC Uber and Lyft HHI concentration and hourly parallel pricing" width="740"></p>

---

## 3. Who paid for the Jan 5, 2025 Manhattan congestion toll? (real 40.07M trips)

On January 5, 2025, New York City began charging a **$1.50 congestion fee** on ride-hail trips inside Manhattan's Central Business District (below 60th Street). To measure **pass-through** (how much of a new tax or toll ends up paid by customers instead of absorbed by platforms or drivers), I used **Difference-in-Differences (DiD)**, comparing the before-and-after change in Manhattan against the before-and-after change in the outer boroughs (which had no toll).

Because January 1 to 4 is New Year's week (when Manhattan fares are normally inflated), a 2025-only comparison can easily confuse holiday cooldown with the toll. Repeating the exact same January 5 comparison on **January 2024** (a **placebo check**, when no congestion toll existed) and subtracting 2024 from 2025 (**Triple-Difference**) isolates the holiday pattern:

| Trip Metric (Real 40.07M Trips) | 2025 Real Toll DiD | 2024 Placebo DiD (No Toll) | Triple-Diff (2025 minus 2024) |
|---|---:|---:|---:|
| CBD Congestion Fee ($/trip) | **+$1.485** | $0.000 | **+$1.485** |
| Total Rider Cost ($/trip) | **+$1.923** | **-$2.266** | **+$4.188** |
| Base Passenger Fare ($/trip) | +$0.444 | -$1.899 | +$2.344 |
| Driver Pay ($/trip) | -$0.790 | -$1.715 | +$0.925 |
| Platform Take-Rate (% of base) | +3.540 pp | +1.224 pp | **+2.316 pp** |
| Trip Duration (minutes) | -0.47 min | -0.43 min | -0.04 min |

- **Why the 2024 placebo check matters:** In January 2024, Manhattan rider costs normally fell by **-$2.27** relative to outer boroughs once New Year's week ended. In January 2025, instead of cooling down, Manhattan total rider cost rose **+$1.92** against the **+$1.49** toll, putting the seasonally adjusted Triple-Difference at **+$4.19** in rider cost and **+2.32 percentage points** in take-rate, with virtually zero change in trip duration (**-0.04 min**). *(Honest limit: winter weather and transit disruptions can still differ between two single Januarys, so multi-month data would be needed for a permanent long-run estimate.)*
- **Real-time shift monitoring:** Running **Bayesian Online Changepoint Detection (BOCPD, a live statistical monitor that watches an hourly data stream and alerts the moment the underlying distribution shifts, without peeking at future hours)** on Manhattan's fee series flagged **`2025-01-05 00:00:00`** as its exact first alert at midnight of the toll launch.

<p align="center"><img src="outputs/charts/02_congestion_did_and_bocpd_monitor.png" alt="Jan 5 2025 NYC congestion toll DiD and BOCPD changepoint monitor" width="740"></p>

---

## 4. Can pricing bots learn to collude without communicating? (simulated Q-learning lab)

Public trip records cannot reveal private pricing code. To demonstrate how competition authorities audit automated pricing algorithms, I built a standard two-seller logit-demand market (following Calvano et al., 2020) where two independent **Q-learning bots** (trial-and-error reinforcement-learning agents that remember which prices earned higher profit in the past) competed for **120,000 steps across 5 random seeds** with zero messaging between them:

- **Benchmarks:** Under vigorous competition, rivals settle at the **Nash equilibrium price** (`1.4729`, profit `0.2229`). A coordinated cartel charges the **monopoly price** (`1.9250`, profit `0.3375`).
- **Tacit algorithmic collusion (simulated):** Across all 5 seeds, the two independent bots converged to an average price of **1.7408**, capturing **77.0%** of the extra profit of a full monopoly cartel (ranging from **73.8% to 82.8%**).
- **Retaliation audit (simulated):** After freezing the trained bots, forcing Bot A to cut its price down to the competitive Nash level for one round caused **Bot B to automatically retaliate** with a **0.155 to 0.426** price drop in every seed, sparking a brief price war before both climbed back up to ~1.74 to 1.80. Auditing pricing algorithms requires controlled price-cut shock tests, not just reading human emails.

<p align="center"><img src="outputs/charts/03_marl_algorithmic_collusion.png" alt="Simulated Q-learning algorithmic collusion and retaliation audit" width="740"></p>

---

## Deeper docs and how to run

- Executive memo: [docs/EXECUTIVE_RISK_MEMO.md](docs/EXECUTIVE_RISK_MEMO.md) | Math walkthrough: [docs/METHODOLOGY_DEEP_DIVE.md](docs/METHODOLOGY_DEEP_DIVE.md)
- Interactive dashboard: [app/dashboard.py](app/dashboard.py) | DuckDB SQL: `sql/tlc_01..03.sql`

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python scripts/download_tlc_data.py    # 40.07M real NYC TLC trips
python scripts/run_pipeline.py         # DuckDB + DiD + BOCPD + Q-learning
pytest -v
```

*Personal portfolio project by Adedayo Adediran ([github.com/dayoadediran](https://github.com/dayoadediran)) | MIT License*
