# Antitrust, Two-Sided Marketplace Pricing and Algorithmic Collusion Lab

_Python | DuckDB SQL | Difference-in-Differences | Changepoint Detection (BOCPD) | Multi-Agent Q-Learning | Streamlit | MIT license_

Four analyses built around the core questions an antitrust economist, marketplace pricing team, or trust and integrity team asks about digital platforms: how concentrated is the New York City ride-hail market, do Uber and Lyft move fares together because of shared demand or shared fee formulas, who actually paid for New York City's January 5, 2025 congestion toll, and can independent pricing bots learn to keep prices high without ever talking to each other?

**How to read this:** every technical word is explained in plain English below, and each section gives a short plain-language summary, the real numbers and business meaning, and a quick look at how the code works.

**Honesty note:** this is a personal portfolio project, not employer work. I keep real public marketplace data and simulated pricing bots completely separate:
- **Real marketplace data (Modules 1 to 3):** **40,069,596 real New York City Uber and Lyft trips** published by the NYC Taxi & Limousine Commission (TLC), covering **19,663,930 trips in January 2024** and **20,405,666 trips in January 2025** (the exact month New York City launched the Manhattan Central Business District congestion toll on January 5, 2025). All aggregations run directly over raw Parquet files in DuckDB SQL.
- **Simulated pricing bot lab (Module 4):** You cannot look inside Uber's or Lyft's private pricing code from public trip records. To show how regulators test whether automated pricing software learns to hold prices above competitive levels, Module 4 builds a transparent two-bot Q-learning market simulation (adapted from Calvano et al., 2020) across 5 random seeds and 120,000 trading steps per seed, plus a forced price-cut audit.

## Plain-English guide to terms used here

- **Antitrust:** Rules and economic checks used to stop companies from abusing market dominance or coordinating prices against customers and workers.
- **Two-sided marketplace:** A platform that connects two groups (here, riders who want trips and drivers who supply cars) and takes a cut in the middle.
- **Duopoly:** A market controlled almost completely by just two companies (in NYC app-based ride-hail, Uber and Lyft make up nearly 100% of trips).
- **HHI (Herfindahl-Hirschman Index):** A standard score from 0 to 10,000 that measures how concentrated a market is. You take each company's market share percent, square it, and add them up. Under the 2023 US DOJ and FTC merger guidelines, anything above **1,800** is considered highly concentrated.
- **Platform take-rate:** The share of the rider's base fare kept by the platform rather than paid to the driver: `(base fare - driver pay) / base fare`.
- **Pass-through:** When a new tax or toll hits a market, pass-through measures how much of that cost ends up paid by customers through higher prices instead of absorbed by the platform or workers.
- **Difference-in-Differences (DiD):** A way to estimate cause and effect when a rule changes in one place (Manhattan) but not in a comparison place (the outer boroughs). You compare the before-and-after change in Manhattan against the before-and-after change outside Manhattan.
- **Placebo check and Triple-Difference:** Repeating the exact same January 5 comparison on **January 2024**, when no congestion toll existed. If 2024 already shows a jump or drop after New Year's week, subtracting the 2024 placebo change from the 2025 change (called a Triple-Difference) helps separate normal holiday seasonality from the real toll impact.
- **Online changepoint detection (BOCPD):** A real-time monitoring method (Bayesian Online Changepoint Detection) that watches a stream of hourly numbers and flags the exact hour when the underlying pattern suddenly shifts, without peeking at future data.
- **Nash equilibrium vs Monopoly price:** The Nash price is the fair competitive price two rivals settle at when each cuts price to win business. The monopoly (cartel) price is the higher price a single owner or cooperating group would charge to maximize joint profit.
- **Q-learning and tacit algorithmic collusion:** Q-learning is a trial-and-error learning method where a pricing bot remembers which prices earned higher profit in the past. Tacit collusion happens when two separate bots learn to charge high prices and punish price cuts on their own, with zero messages or shared code between them.

## Modules at a glance

| # | Module | Question | Method | Data |
|---|---|---|---|---|
| 1 | `duopoly_hhi` | How concentrated is NYC ride-hail, and how much of each fare goes to platforms vs drivers? | DuckDB SQL market share, HHI, rider spend, and take-rate audit | 40,069,596 real NYC TLC trips (Jan 2024 and Jan 2025) |
| 2 | `parallel_pricing` | Do Uber and Lyft surge together because of shared city demand or identical fee formulas? | 744-hour paired correlation audit of fare per mile vs take-rate by borough | 20,405,666 real Jan 2025 trips across 744 hours |
| 3 | `congestion_did_bocpd` | Who paid for the Jan 5, 2025 Manhattan congestion toll, and can a live monitor catch the shift? | Difference-in-Differences + 2024 Placebo Triple-Diff + causal BOCPD monitor | 40,069,596 real trips (Jan 2024 vs Jan 2025) |
| 4 | `marl_collusion` | Can two independent pricing bots learn to keep prices near monopoly levels without communicating? | 2-agent tabular Q-learning (5 seeds x 120,000 steps) + forced undercut audit | Controlled logit-demand market simulation |

## Headline charts

<p align="center"><img src="outputs/charts/01_nyc_duopoly_hhi_and_surge_sync.png" alt="NYC Uber and Lyft Market Concentration HHI and Hourly Parallel Pricing" width="760"></p>
<p align="center"><img src="outputs/charts/02_congestion_did_and_bocpd_monitor.png" alt="Jan 5 2025 NYC Congestion Toll Difference-in-Differences and BOCPD Changepoint Monitor" width="760"></p>
<p align="center"><img src="outputs/charts/03_marl_algorithmic_collusion.png" alt="Multi-Agent Q-Learning Algorithmic Collusion and Retaliation Audit" width="760"></p>

---

## 1. NYC ride-hail concentration and platform take-rates (40.07M real trips)

**Plain-English summary.** Across January 2024 and January 2025, New York City riders took over 40 million Uber and Lyft trips and spent more than $1.17 billion across those two months alone. Uber already held almost three-quarters of the market in 2024 and grew its lead further in 2025.

**What the real data shows.**

| Month | Platform | Clean Trips | Market Share | Market HHI | Rider Spend | Avg Base Fare | Total Rider Cost | Driver Pay | Platform Take-Rate | Driver Pay / Active Hr |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Jan 2024 | Uber | 14,412,503 | 73.41% | **6,097** | $422.9M | $24.25 | $29.34 | $18.47 | 23.43% | $59.63 |
| Jan 2024 | Lyft | 5,219,072 | 26.59% | **6,097** | $144.6M | $22.87 | $27.71 | $17.49 | 24.29% | $57.75 |
| Jan 2025 | Uber | 15,327,570 | **75.29%** | **6,279** | $460.6M | $24.62 | $30.05 | $18.88 | 22.17% | $61.86 |
| Jan 2025 | Lyft | 5,031,675 | 24.71% | **6,279** | $142.1M | $22.95 | $28.25 | $17.73 | 23.76% | $59.55 |

- **More than 3.4x the federal high-concentration line.** Market HHI climbed from **6,097** in January 2024 to **6,279** in January 2025 (+182 points year over year) as Uber expanded from 73.41% to 75.29% share. Under the 2023 DOJ and FTC guidelines, markets above **1,800** are flagged as highly concentrated.
- **Citywide averages hide sharp local differences.** Citywide, Uber's average take-rate was slightly lower than Lyft's (22.17% vs 23.76% in January 2025). Breaking the data down by borough in Module 2 reveals a much larger split inside Manhattan.

**How it works.** `sql/tlc_01_duopoly_hhi_and_takerate.sql` queries both raw Parquet files directly in DuckDB, filters to valid positive-fare Uber (`HV0003`) and Lyft (`HV0005`) trips, and computes market share, HHI, total rider spend (base fare plus fees, tolls, taxes, and tips), take-rate, and driver pay per active trip hour.

---

## 2. Parallel surge pricing vs geographic pricing power (744 hourly slices)

**Plain-English summary.** When two rivals raise prices during the same hours, it is tempting to cry collusion. A better antitrust check separates **what riders pay per mile** (which moves with rain, rush hour, and airport traffic) from **what cut each platform keeps** (the take-rate).

**What the real data shows (January 2025, 744 hours).**

| Area | Hours Observed | Uber vs Lyft Fare/Mile Correlation | Uber vs Lyft Take-Rate Correlation | Uber Minus Lyft Fare/Mile | Uber Avg Take-Rate | Lyft Avg Take-Rate |
|---|---:|---:|---:|---:|---:|---:|
| Manhattan | 744 | **0.8878** | **0.0585** | **+$1.29 / mile** | **29.69%** | 24.26% |
| Outer Boroughs | 744 | **0.8875** | **0.0188** | **-$0.48 / mile** | **17.73%** | 23.14% |

- **High fare correlation alone does not prove collusion.** Uber and Lyft hourly fares per mile moved almost in lockstep in both Manhattan (**0.8878**) and the outer boroughs (**0.8875**). That happens primarily because both platforms respond to the same rush-hour, weather, and event demand spikes.
- **Near-zero take-rate correlation points to separate fee strategies, not identical collusion rules.** Across the exact same 744 hours, the correlation between Uber's take-rate and Lyft's take-rate was almost zero (**0.0585** in Manhattan, **0.0188** in outer boroughs).
- **Strong local pricing power in Manhattan.** Uber kept **29.69%** of the base fare inside Manhattan (charging **$1.29/mile more** than Lyft on average) while taking only **17.73%** in the outer boroughs (charging **$0.48/mile less** than Lyft). Lyft's take-rate stayed relatively flat across both areas (24.26% vs 23.14%). For a pricing or competition team, that 12-percentage-point geographic split is a much stronger signal of local market power than raw surge correlation.

**How it works.** `sql/tlc_02_hourly_price_synchronization.sql` joins every trip pickup location to the official TLC taxi zone table (`data/raw/taxi_zone_lookup.csv`), groups trips by pickup hour and area (Manhattan vs Outer Boroughs), and computes Pearson correlations in `src/antitrust_lab/tlc_pipeline.py`.

---

## 3. January 5, 2025 NYC congestion toll: causal DiD, 2024 placebo check and live changepoint monitor

**Plain-English summary.** On January 5, 2025, New York City began charging a **$1.50 congestion fee** on app-based ride-hail trips entering or traveling inside Manhattan's Central Business District (below 60th Street). I measured how total rider cost, base fare, driver pay, platform take-rate, and trip duration changed after January 5 in Manhattan compared with the outer boroughs, then ran the exact same test on **January 2024** (when there was no toll) to check for New Year's holiday distortion.

**What the real data shows (before Jan 5 vs after Jan 5, Manhattan minus Outer Boroughs).**

| Trip Metric | 2025 Real Toll DiD | 2024 Placebo DiD (No Toll) | Triple-Diff (2025 minus 2024) | Plain-English Reading |
|---|---:|---:|---:|---|
| CBD Congestion Fee ($/trip) | **+$1.485** | $0.000 | **+$1.485** | Matches the statutory $1.50 fee almost to the penny |
| Total Rider Cost ($/trip) | **+$1.923** | **-$2.266** | **+$4.188** | Full toll passed to riders; 2024 cooled down after New Year's |
| Base Passenger Fare ($/trip) | +$0.444 | -$1.899 | +$2.344 | Base fares stayed elevated in Jan 2025 vs normal Jan 2024 drop |
| Driver Pay ($/trip) | -$0.790 | -$1.715 | +$0.925 | Driver pay dipped less than in 2024, but lagged total rider cost |
| Platform Take-Rate (% of base) | +3.540 pp | +1.224 pp | **+2.316 pp** | Platforms kept a higher share of base fares in Manhattan post-toll |
| Average Trip Duration (min) | -0.47 min | -0.43 min | -0.04 min | Average ride time barely changed once 2024 seasonality is removed |

- **Why the 2024 placebo check matters so much.** In January 2024 (with zero congestion toll), Manhattan total rider costs fell by **-$2.27** relative to outer boroughs after January 5, because New Year's week (January 1 to 4) is normally much pricier in Manhattan than mid-January. Without checking 2024, a naive 2025-only study would miss that normal post-holiday drop.
- **Full pass-through to riders, plus higher relative take-rates.** Even in raw 2025 terms, riders saw **+$1.92** higher total trip cost against a **+$1.49** congestion fee. Adjusting for the 2024 post-holiday baseline puts the relative shift at **+$4.19** in total rider cost and **+2.32 percentage points** in platform take-rate.
- **Honest limit.** Because January 2024 and January 2025 can also differ in winter weather, tourism, and subway disruptions, a single-month Triple-Difference should be read as strong short-term evidence rather than a permanent multi-year causal estimate.
- **Real-time changepoint monitoring works.** Running our causal Bayesian Online Changepoint Detection (`src/antitrust_lab/changepoint_bocpd.py`) hour by hour over the Manhattan congestion fee stream flagged **`2025-01-05 00:00:00`** as its very first alert (midnight of the toll launch), with only two minor late-night mix shifts later in the month (`2025-01-14 23:00` and `2025-01-24 23:00`).

**How it works.** `sql/tlc_03_congestion_pricing_did.sql` computes daily Manhattan vs Outer Borough averages across all 40M trips (excluding transition day Jan 5 itself from the pre/post DiD comparison). `src/antitrust_lab/changepoint_bocpd.py` runs Adams and MacKay's online Normal-Inverse-Gamma BOCPD update with zero future look-ahead.

---

## 4. Algorithmic collusion lab: independent Q-learning pricing bots (simulated)

**Plain-English summary.** Can two pricing algorithms learn to charge near-monopoly prices even if nobody programs them to collude and they never exchange messages? To demonstrate how antitrust teams audit pricing algorithms, I built a standard two-seller logit-demand market where Bot A and Bot B each run independent tabular Q-learning over 15 price choices for 120,000 rounds across 5 random seeds.

**What the simulation shows (5 seeds x 120,000 steps).**

| Benchmark / Outcome | Price | Profit per Bot | Relative Profit Gain (Delta) |
|---|---:|---:|---:|
| Competitive Nash Benchmark | 1.4729 | 0.22293 | 0.0% |
| Monopoly Cartel Benchmark | 1.9250 | 0.33749 | 100.0% |
| **Independent Q-Learning Bots (5-seed average)** | **1.7408** | **0.31114** | **77.0%** (range 73.8% to 82.8%) |

- **77% of the way to a cartel with zero communication.** Across every single seed (100 through 104), the two independent bots converged to prices between **1.7183 and 1.7571**, capturing **73.76% to 82.84%** of the extra profit of a full monopoly cartel.
- **How they enforce high prices (forced price-cut audit).** After training finished, I froze both bots' learned policies and forced Bot A to cut its price down to the competitive Nash level (`1.4729`) for one round. In all 5 seeds, **Bot B automatically retaliated** with a sharp price drop (between **0.155 and 0.426** lower), triggering a brief price war before both bots climbed back up to **1.74 to 1.80**.
- **Why this matters for pricing governance.** A compliance review that only checks chat logs or email trails will miss algorithmic tacit collusion. Testing pricing software with controlled price-cut shocks (impulse-response audits) reveals whether an algorithm has learned reward-and-punishment rules that hold prices above competitive levels.

**How it works.** `src/antitrust_lab/marl_collusion.py` computes the exact analytical Nash and monopoly prices using logit demand (`a = 2.0`, `c = 1.0`, `mu = 0.25`, `a0 = 0.0`), trains two independent Q-tables (`alpha = 0.15`, `gamma = 0.95`, exponential epsilon decay), and runs a 20-step deterministic impulse-response audit after convergence.

---

## Main takeaways

1. **Separate shared demand shocks from pricing power.** In 40 million real NYC trips, Uber and Lyft hourly fares moved with 0.888 correlation simply because both respond to citywide demand. Looking at take-rates instead revealed near-zero correlation (0.02 to 0.06) and a 12-point geographic split in Uber's take-rate between Manhattan (29.7%) and the outer boroughs (17.7%).
2. **Always run a placebo check on policy dates.** Without the January 2024 no-toll comparison, a January 5 congestion toll study would confuse post-New-Year seasonality (-$2.27 in 2024) with the toll itself. Pairing Difference-in-Differences with a prior-year placebo and an online BOCPD monitor gives a much cleaner read.
3. **Audit pricing algorithms by how they react, not just by their code.** Independent Q-learning bots reached 77% of monopoly profit gains with zero messaging and enforced those prices through automatic price-war retaliation when undercut.

---

## Project layout and how to run

- **Short executive memo:** [docs/EXECUTIVE_RISK_MEMO.md](docs/EXECUTIVE_RISK_MEMO.md)
- **Full math and technical walkthrough:** [docs/METHODOLOGY_DEEP_DIVE.md](docs/METHODOLOGY_DEEP_DIVE.md)
- **Interactive Streamlit dashboard:** [app/dashboard.py](app/dashboard.py)
- **DuckDB SQL queries:** `sql/tlc_01_duopoly_hhi_and_takerate.sql`, `sql/tlc_02_hourly_price_synchronization.sql`, `sql/tlc_03_congestion_pricing_did.sql`

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 1. Download ~40M real NYC TLC Uber/Lyft Parquet trips (Jan 2024 & Jan 2025) + taxi zones
python scripts/download_tlc_data.py

# 2. Run the full DuckDB + DiD + BOCPD + Q-learning pipeline and regenerate tables & charts
python scripts/run_pipeline.py

# 3. Run unit tests
pytest -v

# 4. Launch the interactive dashboard
streamlit run app/dashboard.py
```

---

## Author

**Adedayo Adediran**
Senior Data Scientist / Risk & Decision Science
[GitHub: @dayoadediran](https://github.com/dayoadediran)
