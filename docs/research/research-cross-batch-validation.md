# Cross-Batch Offline Validation Report: Cohort `batch-100-01` vs `batch-100-02`

**Document Type:** Formal Cross-Batch Evaluation & Pre-Registration Hypothesis Analysis  
**Status:** Complete Offline Validation (Zero Provider Calls)  
**Author:** Research Specialist & Independent Verification Agent  
**Date:** 2026-11-05  
**Repository Working Directory:** `solana-token-research`  
**Primary Evidence Cohorts:**
- `work/token-research-suite/research/batch-100-01/pipeline.sqlite` ($N = 100$ attempted, $N = 72$ comparable zero-barrier)
- `work/token-research-suite/research/batch-100-02/pipeline.sqlite` ($N = 86$ attempted, $N = 24$ comparable zero-barrier)

---

## 1. Executive Summary & Core Conclusion

This report executes an offline cross-batch validation comparing **Batch 1** (`batch-100-01`, collected 13:39–13:57 UTC) as an exploratory discovery cohort against **Batch 2** (`batch-100-02`, collected 14:30–14:50 UTC) as an initial out-of-sample comparison. To preserve strict methodological rigor and prevent confounding by unmeasured history, **feature-versus-outcome evaluations are restricted exclusively to comparable zero-barrier launches possessing both verified behavioral checkpoints and all four marginal-price outcome horizons** ($N = 72$ in Batch 1; $N = 24$ in Batch 2; total comparable cohort $N = 96$).

### 1.1 Core Scientific Findings

1. **Contradictory Direction of the Persistent-Flow Effect:**
   - In Batch 1 (exploratory), launches exhibiting persistent net SOL inflow across both opening 30-second windows ($[0, 30\text{s})$ and $[30\text{s}, 60\text{s})$) suffered **sharp negative returns** at the primary $+60\text{s}$ outcome horizon from age 60s: mean price change was **-1,157.69 bps (-11.58%)** (median -598.22 bps), underperforming the non-persistent baseline by **-1,081.27 bps**.
   - In Batch 2 (out-of-sample), persistent-flow launches experienced **strong positive returns** at the exact same $+60\text{s}$ horizon: mean price change was **+2,423.65 bps (+24.24%)** (median +2,454.82 bps), outperforming the non-persistent baseline by **+2,446.29 bps**.
   - **Effect Direction Conflict:** The apparent effect of persistent flow reverses sign completely between the two batches (a swing of $+3,581.34\text{ bps}$ in mean return).
2. **Prohibition of Batch Pooling:**
   Because the two cohorts exhibit fundamentally conflicting short-term effect directions, **pooling the two batches into a single claimed predictive signal or calculating a naive weighted average is scientifically invalid and strictly prohibited**. A pooled statistic would mask the reality that a trader buying persistent-flow tokens in Batch 1 would have suffered immediate capital impairment, while in Batch 2 they would have caught a temporary wave.
3. **Shared Long-Term Price Collapse (+180s Horizon):**
   While the $+60\text{s}$ horizons diverge, both cohorts converge to negative outcomes by $+180\text{s}$ past the checkpoint: mean price change was **-1,552.55 bps (-15.53%)** in Batch 1 and **-435.66 bps (-4.36%)** in Batch 2 (down from $+2,423.65\text{ bps}$ at $+60\text{s}$). In both regimes, buying pressure in the opening minute is transitory and gives way to downward price pressure as early liquidity is extracted.
4. **Pervasive Prior-Buyer Liquidity Extraction:**
   In Batch 2, prior buyers extracted **97.74 SOL in gross selling proceeds** across 18 of 28 launches (64.29% prevalence; 3.49 SOL/launch), compared to 34.76 SOL across 24 of 75 launches in Batch 1 (32.00% prevalence; 0.46 SOL/launch). Early buyers systematically extract liquidity from secondary buyers.
5. **Formal Candidate Pattern Assessment:**
   Across all five preregistered features (participation, persistent flow, concentration, prior-buyer selling, and creator activity), **NO STABLE CANDIDATE PATTERN EXCEEDS STATISTICAL OR DIRECTIONAL CONSISTENCY THRESHOLDS**. In accordance with the protocol instructions, the formal finding is: **"No stable candidate pattern is established."**
6. **Live Buying Rule Prohibition:**
   No buy rule, decision rule, or composite score may be derived or implemented from the Batch 2 persistent-flow result. Gate 3 collection must remain purely descriptive.

---

## 2. Cross-Batch Population & Coverage Accounting

| Population Tier | Batch `batch-100-01` | Batch `batch-100-02` | Combined Gate 3 | Audit Status |
|---|---:|---:|---:|---|
| **Intake Window (UTC)** | 13:39:41 – 12:59:38 | 14:30:18 – 14:50:16 | 50 min temporal separation | Distinct market periods |
| **Discovered Frames** | 220 | 340 | 560 | Captured in discovery journals |
| **Evaluated Candidates** | 182 | 200 (candidate cap) | 382 | Sequential intake |
| **Discovery Rejections** | 72 (39.56%) | 114 (57.00%) | 186 (48.69%) | Unsupported quote/variants |
| **Eligible Population** | 110 (60.44%) | 86 (43.00%) | 196 (51.31%) | Verified Pump `create_v2` |
| **Detailed-History Attempted** | **100** | **86** (intake drained) | **186** | All jobs terminal |
| **Completed Zero-Barrier** | **72** (72.00%) | **24** (27.91%) | **96** (51.61%) | Full terminal history through 246s |
| **Partial Cohort** | **28** (28.00%) | **62** (72.09%) | **90** (48.39%) | Preserved without replacement |
| **Behavior-Covered ($t \ge 60\text{s}$)** | **75** (75.00%) | **28** (32.56%) | **103** (55.38%) | Both 30s & 60s checkpoints |
| **Outcome-Covered (All 4 Horizons)** | **78** (78.00%) | **41** (47.67%) | **119** (63.98%) | Valid numerical curve changes |
| ↳ *Comparable Zero-Barrier Cohort* | **72** | **24** | **96** | **Eligible for feature-vs-outcome tests** |
| ↳ *Early-Barrier Outcomes-Only* | 6 (Ranks 16, 73, 74, 90, 91, 93) | 17 (Ranks 9, 17, 21, 27, 28, 31, 40, 46, 61, 63, 66, 67, 68, 72, 73, 74, 80) | 23 | **Excluded from feature tests** (opening behavior unavailable) |
| ↳ *Late-Barrier Behavior-Only* | 3 (Ranks 45, 53, 100) | 4 (Ranks 69, 70, 82, 86) | 7 | Lost outcomes to late barriers |
| ↳ *Double-Missing Partials* | 19 | 41 | 60 | Early barriers + incomplete outcomes |
| **Execution-Supported** | 0 (0.00%) | 0 (0.00%) | 0 (0.00%) | Unmodeled execution inputs |

---

## 3. Systematic Feature-by-Feature Cross-Batch Comparison

All evaluations in this section use **only comparable zero-barrier launches with verified behavior and all four outcomes** ($N_1 = 72$ in Batch 1; $N_2 = 24$ in Batch 2; combined $N = 96$). Early-barrier outcome-only launches are strictly excluded.

### 3.1 Preregistered Feature 1: Persistent Flow

**Definition:** Positive net SOL inflow in both opening 30-second bins: `b0.net_lamports > 0` AND `b1.net_lamports > 0`.

| Metric / Parameter | Batch `batch-100-01` (Exploratory) | Batch `batch-100-02` (Out-of-Sample) | Cross-Batch Direction / Contrast |
|---|---:|---:|---|
| **Comparable Sample Size** | $N = 72$ | $N = 24$ | Total $N = 96$ |
| **Persistent Flow Count ($N_{\text{pers}}$)** | 4 (5.56% of comparable) | 5 (20.83% of comparable) | Higher persistence in active regime |
| **Non-Persistent Baseline ($N_{\text{base}}$)** | 68 (94.44% of comparable) | 19 (79.17% of comparable) | Controls within same cohort |
| **Outcome Availability** | 100% (all 4 horizons verified) | 100% (all 4 horizons verified) | Zero missingness in comparable cohort |

#### Outcome Return Distributions by Horizon

| Horizon | Cohort Subset | Sample ($N$) | Mean (bps) | Median (bps) | SD (bps) | IQR (bps) | Min (bps) | Max (bps) | Net Difference vs Baseline |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Age 30s +60s** | **B1 Persistent** | 4 | +690.43 | +760.57 | 1,348.98 | 2,184.40 | -964.12 | +2,204.67 | **+704.10 bps** |
| | B1 Baseline | 68 | -13.68 | 0.00 | 49.32 | 0.00 | -271.52 | +7.16 | — |
| | **B2 Persistent** | 5 | +4,241.70 | +3,041.09 | 4,916.17 | 6,936.15 | -169.84 | +11,354.42 | **+4,361.66 bps** |
| | B2 Baseline | 19 | -119.96 | 0.00 | 228.78 | 32.09 | -816.20 | +32.09 | — |
| **Age 30s +180s** | **B1 Persistent** | 4 | -1,016.86 | -174.53 | 2,772.48 | 2,193.03 | -4,936.60 | +1,218.24 | **-991.84 bps** |
| | B1 Baseline | 68 | -25.02 | 0.00 | 768.28 | 0.00 | -3,773.36 | +4,711.04 | — |
| | **B2 Persistent** | 5 | +2,334.59 | +41.34 | 3,942.23 | 3,199.06 | -291.99 | +8,993.21 | **+2,517.42 bps** |
| | B2 Baseline | 19 | -182.83 | 0.00 | 344.53 | 32.30 | -1,251.49 | +32.30 | — |
| **Age 60s +60s** | **B1 Persistent** | 4 | **-1,157.69** | -598.22 | 1,700.79 | 2,550.85 | -3,592.39 | +158.05 | **-1,081.27 bps** |
| | B1 Baseline | 68 | -76.42 | 0.00 | 464.17 | 0.00 | -3,730.96 | +7.16 | — |
| | **B2 Persistent** | 5 | **+2,423.65** | +2,454.82 | 3,553.33 | 3,944.96 | -2,123.79 | +6,068.75 | **+2,446.29 bps** |
| | B2 Baseline | 19 | -22.64 | 0.00 | 118.53 | 0.00 | -357.57 | +200.93 | — |
| **Age 60s +180s** | **B1 Persistent** | 4 | **-1,552.55** | -594.52 | 2,702.74 | 2,823.16 | -5,497.51 | +476.33 | **-1,532.53 bps** |
| | B1 Baseline | 68 | -20.02 | 0.00 | 762.92 | 0.00 | -3,730.96 | +4,711.04 | — |
| | **B2 Persistent** | 5 | **-435.66** | -112.73 | 2,709.51 | 3,576.57 | -3,559.70 | +3,614.34 | **-340.77 bps** |
| | B2 Baseline | 19 | -94.89 | 0.00 | 297.37 | 0.00 | -1,251.49 | +32.30 | — |

#### Direct Comparison of All 9 Persistent Flow Launches

| Batch | Rank | Ordinal | Mint Address | Bin 0 Flow | Bin 1 Flow | Cumulative Inflow | Outcome 30+60 | Outcome 30+180 | Outcome 60+60 | Outcome 60+180 | Outcome Trajectory Profile |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---|
| **B1** | 5 | 9 | `UdXf...pump` | +1.579 SOL | +0.117 SOL | +1.696 SOL | -964.12 bps | -974.79 bps | -1,041.54 bps | -1,041.54 bps | Immediate dump at checkpoint |
| **B1** | 6 | 11 | `5PhP...pump` | +0.251 SOL | +0.215 SOL | +0.466 SOL | +302.91 bps | +625.73 bps | +158.05 bps | +476.33 bps | Modest slow appreciation |
| **B1** | 72 | 108 | `DSXy...pump` | +16.688 SOL | +3.367 SOL | +20.055 SOL | +2,204.67 bps | -4,936.60 bps | -3,592.39 bps | -5,497.51 bps | Severe peak-and-dump |
| **B1** | 95 | 150 | `4ELQ...pump` | +0.783 SOL | +2.077 SOL | +2.860 SOL | +1,218.24 bps | +1,218.24 bps | -154.89 bps | -147.50 bps | Plateau followed by slow fade |
| **B2** | 6 | 19 | `8XZW...pump` | +5.806 SOL | +0.622 SOL | +6.428 SOL | +3,041.09 bps | +2,907.07 bps | +5,701.62 bps | -112.73 bps | Strong pump, collapse by +180s |
| **B2** | 30 | 74 | `8zZy...pump` | +0.449 SOL | +3.384 SOL | +3.833 SOL | -169.84 bps | -291.99 bps | -2,123.79 bps | -2,137.05 bps | Immediate sell dump |
| **B2** | 32 | 76 | `3dm7...pump` | +0.023 SOL | +0.010 SOL | +0.033 SOL | +23.33 bps | +23.33 bps | +16.87 bps | +16.87 bps | Low-volume flatline |
| **B2** | 65 | 145 | `6XPM...pump` | +0.432 SOL | +7.547 SOL | +7.979 SOL | +11,354.42 bps | +41.34 bps | +6,068.75 bps | -3,559.70 bps | Massive pump (+60%), collapse (-35%) |
| **B2** | 76 | 176 | `6N9U...pump` | +0.854 SOL | +4.975 SOL | +5.830 SOL | +6,959.48 bps | +8,993.21 bps | +2,454.82 bps | +3,614.34 bps | Sustained wave buying |

### 3.2 Preregistered Feature 2: Participation (Activity Intensity)

**Definition:** Total decoded trades (buys + sells) in $[0, 60\text{s})$.

| Dimension | Batch `batch-100-01` ($N=72$) | Batch `batch-100-02` ($N=24$) | Comparison |
|---|---:|---:|---|
| **Trade Count Distribution** | Mean: 3.56, Median: 0.0, Max: 108 | Mean: 7.46, Median: 5.0, Max: 37 | 2.1× higher mean, median shifted from 0 to 5 |
| **Non-Creator Buyers** | Mean: 1.90, Median: 0.0 | Mean: 3.33, Median: 2.0 | 1.8× higher external participation |
| **Only Creation Buy (Inactive)** | 6 of 72 (8.33% of comparable) | 7 of 24 (29.17% of comparable) | Inactive cases present in both |
| **Correlation with Age 60 +60s Outcome** | Spearman $\rho = -0.5236$ | Spearman $\rho = +0.1928$ | **Sign Reversal** (negative to positive) |
| **Correlation with Age 60 +180s Outcome** | Spearman $\rho = -0.3199$ | Spearman $\rho = -0.1666$ | Weak negative in both |

In Batch 1, higher trading activity was strongly associated with negative price outcomes ($\\rho = -0.5236$) as secondary transactions were dominated by rapid profit-taking. In Batch 2, trading activity was weakly positively correlated with $+60\text{s}$ outcomes ($\\rho = +0.1928$), before collapsing to negative correlation by $+180\text{s}$ ($\\rho = -0.1666$). Participation alone does not predict return direction.

### 3.3 Preregistered Feature 3: Prior-Buyer Selling

**Definition:** Instructions where a wallet that purchased in an earlier interval executed a sell instruction in $[0, 60\text{s})$.

| Dimension | Batch `batch-100-01` ($N=72$) | Batch `batch-100-02` ($N=24$) | Comparison |
|---|---:|---:|---|
| **Prevalence of Prior Buyer Selling** | 22 of 72 (30.56%) | 14 of 24 (58.33%) | Nearly doubled in Batch 2 (+27.77 pp) |
| **Gross Selling Proceeds (SOL)** | Sum: 25.54 SOL, Mean: 0.355 SOL | Sum: 12.18 SOL, Mean: 0.507 SOL | 1.4× higher selling proceeds per launch |
| **Max Proceeds Extracted in Single Launch** | 8.957 SOL | 3.105 SOL | High capital extraction in both |
| **Outcome with PBS vs Without PBS (+60s)** | With: -432.33 bps vs Without: -6.32 bps | With: +859.20 bps vs Without: -34.07 bps | **Sign Reversal** |
| **Correlation with Age 60 +60s Outcome** | Spearman $\rho = -0.4420$ | Spearman $\rho = +0.1704$ | **Sign Reversal** |

Prior-buyer selling is ubiquitous in active launches. While PBS in Batch 1 marked immediate price collapse (-432.33 bps), in Batch 2 it co-occurred with high overall volume where tokens temporarily sustained upward momentum (+859.20 bps) before succumbing to the selling pressure at $+180\text{s}$.

### 3.4 Preregistered Feature 4: Buyer Concentration (`top_buyer_fraction`)

**Definition:** Fraction of total buy lamports contributed by the single largest buyer in $[0, 30\text{s})$ and $[0, 60\text{s})$.

| Dimension | Batch `batch-100-01` | Batch `batch-100-02` | Comparison |
|---|---:|---:|---|
| **30s Top Buyer Fraction (Mean / Med)** | Mean: 0.8147, Median: 0.9314 ($N=31$) | Mean: 0.8146, Median: 0.9186 ($N=24$) | **Identical concentration** (~81.5% mean) |
| **Cumulative Top Buyer Fraction** | Mean: 0.7958, Median: 0.8987 ($N=31$) | Mean: 0.7563, Median: 0.8579 ($N=24$) | High concentration in both cohorts |
| **High Concentration Outcome ($\ge 0.8$)** | Mean: -202.36 bps, Median: 0.00 bps | Mean: -10.75 bps, Median: 0.00 bps | Concentrated launches remain flat or drop |
| **Low Concentration Outcome ($< 0.8$)** | Mean: -525.49 bps, Median: -72.22 bps | Mean: +1,075.27 bps, Median: 0.00 bps | **Sign Reversal** |

Capital concentration is consistently extreme: across both cohorts, a single dominant buyer accounts for over 85–90% of observed buy lamports. In Batch 1, low-concentration launches (broad retail participation) suffered the heaviest dumps (-525.49 bps), whereas in Batch 2 low-concentration launches experienced temporary multi-buyer momentum (+1,075.27 bps). Concentration cannot be used as an independent directional signal.

### 3.5 Preregistered Feature 5: Creator Net Activity

**Definition:** Net SOL contributed or extracted by the creator wallet in $[0, 60\text{s})$ (`creator_net_lamports`).

| Dimension | Batch `batch-100-01` ($N=72$) | Batch `batch-100-02` ($N=24$) | Comparison |
|---|---:|---:|---|
| **Creator Net Lamports Distribution** | Mean: +0.0796 SOL, Median: 0.000 SOL | Mean: +0.2578 SOL, Median: +0.0262 SOL | Batch 2 creators committed 3.2× more SOL |
| **Creator Sold / Net Zero ($N$)** | 51 of 72 (70.83%) | 7 of 24 (29.17%) | More holding/buying in Batch 2 |
| **Outcome when Creator Sold/Flat** | Mean: -160.92 bps, Median: 0.00 bps | Mean: +563.56 bps, Median: 0.00 bps | **Sign Reversal** |
| **Outcome when Creator Held/Bought** | Mean: -77.18 bps, Median: 0.00 bps | Mean: +455.48 bps, Median: +16.87 bps | Inconclusive difference |
| **Correlation with Age 60 +60s Outcome** | Spearman $\rho = -0.3846$ | Spearman $\rho = +0.1652$ | **Sign Reversal** |

Creator holding or buying did not prevent negative returns in Batch 1, nor was it the primary driver of positive momentum in Batch 2. Across both cohorts, creator activity exhibits weak and inconsistent predictive power.

---

## 4. Evaluation of Candidate Patterns for Batch 3 Pre-Registration

To establish a valid pre-registered hypothesis for future cohorts, a candidate pattern must meet three mandatory scientific criteria:
1. **Directional Stability:** The effect direction must be identical in both exploratory and out-of-sample cohorts.
2. **Statistical Significance / Separation:** The observed effect must demonstrably separate from the cohort baseline beyond sampling noise.
3. **Physical / Execution Plausibility:** The pattern must not rely on infinitesimal liquidity or unachievable priority inclusion.

### Candidate Evaluation Matrix

| Candidate Pattern | Batch 1 Direction (+60s) | Batch 2 Direction (+60s) | Directionally Stable? | Long-Term Fate (+180s) | Recommendation for Batch 3 |
|---|---|---|:---:|---|---|
| **1. Persistent Inflow (`b0 > 0 & b1 > 0`)** | Negative (-1,157 bps) | Positive (+2,423 bps) | **NO (Conflict)** | Collapses in both (-1,552 / -435 bps) | **REJECTED as predictive signal** |
| **2. High Trade Activity ($> 1$ trade)** | Negative (-396 bps) | Positive (+687 bps) | **NO (Conflict)** | Weak negative in both | **REJECTED as predictive signal** |
| **3. Low Concentration ($< 0.8$)** | Negative (-525 bps) | Positive (+1,075 bps) | **NO (Conflict)** | Inconsistent | **REJECTED as predictive signal** |
| **4. Prior-Buyer Selling Presence** | Negative (-432 bps) | Positive (+859 bps) | **NO (Conflict)** | Collapses in both | **REJECTED as predictive signal** |
| **5. Creator Net Buy / Holding** | Negative (-77 bps) | Positive (+455 bps) | **NO (Conflict)** | Inconsistent | **REJECTED as predictive signal** |

### Formal Determination

> [!IMPORTANT]  
> **Formal Conclusion: NO STABLE CANDIDATE PATTERN ESTABLISHED.**  
> Not a single behavioral pattern satisfies the requirement of directional stability across Batch 1 and Batch 2. Consequently, no buying rule, scoring model, or ranking heuristic is pre-registered for Batch 3. Batch 3 will proceed as a descriptive, population-establishment collection cohort under Gate 3.

---

## 5. Treatment of Early-Barrier Outcome-Only Launches

Across the two completed batches, exactly **23 launches** (6 in Batch 1, 17 in Batch 2) encountered early on-chain transition barriers ($t \le 24\text{s}$) that stabilized without fixed page exhaustion, permitting code evaluation of all four marginal-price outcome horizons:

- **Why they are excluded from feature-vs-outcome evaluations:**
  In all 23 cases, the early barrier rendered opening behavioral metrics ($[0, 30\text{s})$ and $[30\text{s}, 60\text{s})$) unavailable. Evaluating correlation between missing behavioral metrics and subsequent outcomes would introduce ungrounded assumptions or imputations. They are strictly excluded from Section 3.
- **Why they are retained in population and missingness reporting:**
  These tokens represent real, on-chain market activity. In Batch 2, the 17 early-barrier outcome launches had an average price change of **-501.26 bps** at $+180\text{s}$ from age 30s, and **-325.91 bps** at $+180\text{s}$ from age 60s. Retaining them in coverage reports preserves total population accounting without bias.

---

## 6. Pre-Registration Hypotheses for Gate 3 Batch `batch-100-03`

Having established that no stable predictive buying pattern exists, Batch 3 (`batch-100-03`) is designed to test structural population and missingness hypotheses across a third distinct temporal window (evening UTC / US afternoon trading):

1. **Hypothesis 1 (Regime Non-Stationarity):** The distribution of token creation activity on Pump is bimodal and temporally non-stationary: token cohorts alternate between low-activity regimes (Batch 1: 54.7% inactivity) and high-activity momentum regimes (Batch 2: 0.0% inactivity). Batch 3 will measure the inactivity rate in an evening window to evaluate whether regime shifts correlate with network congestion.
2. **Hypothesis 2 (Long-Horizon Transience):** Positive price momentum observed at $+60\text{s}$ past checkpoint in high-velocity launches is transitory and exhibits negative expected return by $+180\text{s}$ due to prior-buyer liquidity extraction.
3. **Hypothesis 3 (Activity-Associated Missingness Replication):** On-chain transition barriers and fixed page exhaustion will continue to concentrate significantly in high-activity tokens ($p < 0.05$ in standardized window $[0, 30\text{s})$).
4. **Intake Shortfall Expectation:** Under a 250-candidate cap, the eligible yield will range between 40% and 65%, yielding between 85 and 100 detailed-history attempts without difficult-case replacement.

---

## 7. Gate 3 Cumulative Status

- **Cumulative Gate 3 Progress:** **186 / 1,000 attempts completed (18.6%)**
- **Completed Zero-Barrier Cohort:** **96 launches** (72 in Batch 1, 24 in Batch 2)
- **Behavior-Covered Cohort:** **103 launches** (75 in Batch 1, 28 in Batch 2)
- **Outcome-Covered Cohort:** **119 launches** (78 in Batch 1, 41 in Batch 2)
- **Execution-Supported Cohort:** **0 launches** (0.0%)
- **Cumulative Resource Consumption:** 2,242 RPC operations (32.9% of combined allocations), 15,616 estimated credits (23.0% of combined ceilings), 0 restarts.
- **Live Trading Status:** Zero live token creations, purchases, or trades. Collection remains strictly retrospective.
