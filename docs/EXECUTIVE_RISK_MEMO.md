# Executive Memo: Marketplace Pricing Integrity, Congestion Pass-Through and Algorithmic Collusion Risk

**Prepared by:** Adedayo Adediran  
**Audience:** Marketplace Pricing Leadership, Trust & Integrity, Antitrust Counsel, Strategy & Economics  
**Data scope:** 40,069,596 real NYC Uber and Lyft trips (January 2024 and January 2025 NYC TLC public records) plus a controlled 2-agent Q-learning pricing bot audit (5 seeds x 120,000 rounds).

---

## 1. Bottom line in 60 seconds

1. **NYC ride-hail is a highly concentrated duopoly and became more concentrated in 2025.** Market HHI rose from **6,097** in January 2024 to **6,279** in January 2025 (+182 points, more than 3.4x the 1,800 DOJ and FTC high-concentration mark) as Uber grew from **73.41%** to **75.29%** trip share.
2. **High hourly fare correlation is mostly shared demand, not proof of collusion, while take-rates show clear geographic pricing power.** Across 744 hours in January 2025, Uber and Lyft fares per mile moved together with **0.888** correlation, yet their take-rates had almost zero correlation (**0.059** in Manhattan, **0.019** outside Manhattan). Inside Manhattan, Uber kept **29.69%** of base fares (vs **17.73%** in outer boroughs) and averaged **$1.29/mile** above Lyft.
3. **Riders bore the full January 5, 2025 Manhattan congestion toll, and prior-year placebo testing is essential.** Raw 2025 Difference-in-Differences showed a **+$1.49** congestion fee and **+$1.92** higher total rider cost in Manhattan after January 5. Because January 2024 (with no toll) normally saw a **-$2.27** post-New-Year cooldown in Manhattan fares, the seasonally adjusted Triple-Difference shows **+$4.19** relative rider cost and **+2.32 percentage points** higher platform take-rate, with almost no change in trip duration (**-0.04 min**).
4. **Pricing bots can sustain high prices without any communication.** In our controlled simulation, two independent Q-learning bots converged to **77.0%** of monopoly profit gains (range 73.8% to 82.8% across 5 seeds) and automatically triggered temporary price wars whenever one bot tried to undercut.

---

## 2. Key metrics at a glance

| Pillar | Finding | Decision Implication |
|---|---|---|
| Market Concentration (40.07M real trips) | HHI **6,097** (Jan 2024) to **6,279** (Jan 2025); Uber share **75.29%** | High regulatory scrutiny on pricing, take-rates, and fee transparency |
| Surge vs Take-Rate Audit (744 hours) | Fare/mile corr **0.888**, take-rate corr **0.019 to 0.059**; Uber Manhattan take-rate **29.69%** vs Outer **17.73%** | Do not flag raw surge correlation as collusion; audit local take-rate spreads by zone instead |
| Jan 5, 2025 Congestion Toll (DiD + 2024 Placebo) | Fee **+$1.485**, 2025 Rider Cost DiD **+$1.923**, 2024 Placebo **-$2.266**, Triple-Diff **+$4.188** | Always pair policy event studies with prior-year placebo dates before quoting pass-through |
| Real-Time Monitoring (BOCPD) | Exact first alert on **`2025-01-05 00:00:00`** (zero look-ahead) | Online changepoint monitors catch sudden fee or spread shifts on day one |
| Pricing Bot Governance (MARL Simulation) | Mean price **1.7408** (Nash 1.4729, Monopoly 1.9250), **Delta = 77.0%**, 5/5 seeds retaliate | Audit automated pricing models using forced undercut stress tests, not just source code reviews |

---

## 3. Recommended actions for pricing, risk and legal teams

1. **Track borough-level take-rates alongside rider fares.** Citywide averages (Uber 22.17% vs Lyft 23.76% in January 2025) hide a 12-percentage-point geographic gap in Uber's take-rate between Manhattan (29.69%) and the outer boroughs (17.73%). Antitrust and pricing governance dashboards should break out take-rates, rider fares, and driver pay per active hour by local zone.
2. **Require prior-year placebo checks for every regulatory or tax pass-through study.** Holiday weeks distort naive before-and-after numbers. Any executive brief estimating how a tax, toll, or minimum-pay rule affects riders and drivers should report both the raw DiD and a same-calendar-window prior-year placebo.
3. **Run online changepoint detection on fee and spread streams.** Bayesian Online Changepoint Detection caught the midnight launch of the congestion toll cleanly without peeking at future data. Deploying lightweight hourly monitors on take-rate spreads and fee lines gives early warning of pricing bugs, competitor regime shifts, or unapproved rule changes.
4. **Add impulse-response retaliation tests to algorithmic pricing reviews.** Before shipping self-learning or reinforcement-learning pricing models, test how the model responds when a competitor cuts price for one period. If the model learns punishment rules that keep prices persistently above competitive benchmarks, cap or regularize the policy before production rollout.

---

## 4. Honest caveats and scope limits

- **Single-month window for the congestion toll:** Comparing January 2025 against January 2024 removes recurring New Year's seasonality, but year-specific weather or transit events can still shift fares in a single month. Extending this SQL pipeline to February through June 2024 and 2025 is the natural next step for long-run pass-through measurement.
- **Public records do not reveal private pricing algorithms:** The TLC dataset proves market structure, borough take-rates, and fee pass-through, while Module 4 is a controlled simulation showing the mechanism of algorithmic tacit collusion. Neither is claimed as proof of unlawful conduct by any company.
