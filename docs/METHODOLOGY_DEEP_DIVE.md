# Methodology Guide: Plain English First, Exact Math Second

This guide explains every term and method used in `src/antitrust_lab/` and `sql/`, starting with plain English and then giving the formal math.

---

## Plain-English Glossary of Terms

- **Duopoly:** A market dominated by two firms (in New York City ride-hailing, Uber and Lyft handle almost 100% of app-dispatched trips).
- **HHI (Herfindahl-Hirschman Index):** The standard antitrust measure of market concentration. You take each firm's market share as a whole number (for example 75 and 25), square each one, and add them up (`75^2 + 25^2 = 6,250`). Under the 2023 US DOJ and FTC Merger Guidelines, any market above **1,800** is considered highly concentrated.
- **Platform Take-Rate:** The percentage of the base passenger fare kept by the platform rather than paid to the driver: `(base_passenger_fare - driver_pay) / base_passenger_fare`.
- **Parallel Pricing (Surge Synchronization):** How closely two competing platforms raise and lower prices during the exact same hours. High correlation alone does not prove illegal collusion (both apps react to rain, rush hour, and driver shortages), so regulators look for additional evidence like pass-through and retaliation tests.
- **Pass-Through Rate:** When a government adds a $1.50 fee or tax, how much of that $1.50 actually ends up on the customer's bill. 100% pass-through means the rider pays the full $1.50; over-shifting (>100%) means the bill rose by more than $1.50; partial pass-through (<100%) means the platform or driver absorbed part of it.
- **Difference-in-Differences (DiD):** A causal method that compares how a treated group (trips inside the new Manhattan toll zone) changed before vs after January 5, 2025 against how an untreated control group (outer-borough trips with no toll) changed over the exact same days.
- **Placebo DiD and Triple-Difference:** Running the exact same Jan 1 to 4 vs Jan 6 to 31 comparison on **January 2024**, when there was no congestion toll. Subtracting the 2024 seasonal gap from the 2025 DiD removes normal post-New-Year calendar effects.
- **Bayesian Online Changepoint Detection (BOCPD):** A real-time monitoring method that watches one hour of pricing data at a time and updates the probability that a sudden structural break just happened, without waiting for a full month of hindsight.
- **Nash Equilibrium (Competitive Price):** The price where neither competing firm can earn more profit by unilaterally cutting or raising its own price.
- **Monopoly Cartel Price:** The higher price two firms would charge if they acted together as a single monopolist.
- **Tacit Algorithmic Collusion:** When two independent pricing bots (using reinforcement learning like Q-learning) learn to keep prices near the monopoly level without ever sending messages to each other or being programmed to collude.

---

## 1. Causal Pass-Through via Difference-in-Differences and Triple-Difference

Let $Y_{i,t}$ be the trip outcome (total rider cost, base fare, driver pay, or take-rate) for trip $i$ in period $t \in \{\text{Pre (Jan 1 to 4)}, \text{Post (Jan 6 to 31)}\}$ and zone $g \in \{\text{CBD Treated}, \text{Outer Control}\}$.

The 2025 Difference-in-Differences estimate is:

$$\widehat{\text{DiD}}_{2025} = \big(\bar{Y}_{\text{CBD,Post}}^{2025} - \bar{Y}_{\text{CBD,Pre}}^{2025}\big) - \big(\bar{Y}_{\text{Ctrl,Post}}^{2025} - \bar{Y}_{\text{Ctrl,Pre}}^{2025}\big)$$

Because January 1 to 4 includes New Year's holiday demand patterns that differ between Manhattan and outer boroughs, we compute the identical placebo difference in January 2024 ($\widehat{\text{DiD}}_{2024}$, zero toll) and take the Triple-Difference:

$$\widehat{\text{DDD}} = \widehat{\text{DiD}}_{2025} - \widehat{\text{DiD}}_{2024}$$

---

## 2. Bayesian Online Changepoint Detection (`changepoint_bocpd.py`)

Following Adams and MacKay (2007), we maintain the posterior distribution over the current run length $r_t$ (hours since the last structural break) using a conjugate Normal-Inverse-Gamma prior (giving an exact Student-t predictive density at each hour):

$$P(r_t = r_{t-1} + 1 \mid x_{1:t}) \propto P(r_{t-1} \mid x_{1:t-1}) \cdot p(x_t \mid r_{t-1}, x^{(r)}) \cdot (1 - h)$$

$$P(r_t = 0 \mid x_{1:t}) \propto \sum_{r_{t-1}} P(r_{t-1} \mid x_{1:t-1}) \cdot p(x_t \mid r_{t-1}, x^{(r)}) \cdot h$$

where $h$ is the constant prior hazard rate (`1/168` per hour, roughly one expected shift per week). An alert fires when the short-run break probability $P(r_t \le 3 \mid x_{1:t})$ crosses `0.50`.

---

## 3. Multi-Agent Q-Learning Algorithmic Collusion (`marl_collusion.py`)

Following Calvano et al. (*American Economic Review*, 2020), two firms compete in a symmetric logit demand market:

$$q_i(p_1, p_2) = \frac{\exp((a - p_i)/\mu)}{\exp((a - p_1)/\mu) + \exp((a - p_2)/\mu) + \exp(a_0/\mu)}, \qquad \pi_i = (p_i - c)\, q_i$$

Each bot observes only the previous period's pair of prices $s_t = (p_{1,t-1}, p_{2,t-1})$ and updates its own tabular Q-function independently with zero communication:

$$Q_i(s_t, a_{i,t}) \leftarrow (1 - \alpha) Q_i(s_t, a_{i,t}) + \alpha \Big(\pi_{i,t} + \gamma \max_{a'} Q_i(s_{t+1}, a')\Big)$$

Collusion intensity is measured by Relative Profit Gain $\Delta = (\bar{\pi} - \pi^N) / (\pi^M - \pi^N)$, where $0\%$ is competitive Nash pricing and $100\%$ is full joint monopoly. Finally, an **Antitrust Impulse-Response Audit** forces Bot A to cut its price to $p^N$ for one period and checks whether Bot B automatically retaliates with a price drop and then returns to high pricing.
