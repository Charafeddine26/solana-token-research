# Cross-Track Empirical Comparison Report: Track 1 Benchmark vs. Track 2 Recovered Cohort

* **Date**: November 5, 2026
* **Status**: Complete Offline Empirical Comparison (Defect-Corrected Pass)
* **Protocol Version**: Cross-Track Protocol v1.1
* **Data Sources**:
  * **Track 1 Standard Benchmark Cohort**: $N = 103$ comparable zero-barrier launches (`batch-100-01` [72], `batch-100-02` [24], `batch-100-03` [7]) from `work/token-research-suite/research/batch-100-*/pipeline.sqlite`
  * **Track 2 Recovered Active Cohort**: $N = 87$ fully recovered piecewise launches (`batch-100-01` [23], `batch-100-02` [56], `batch-100-03` [8]) from `work/token-research-suite/research/recovered_piecewise.sqlite`
* **Operational Spend**: **0 provider requests, 0 Helius credits consumed** (100% offline analysis of local finalized evidence).
* **Automated Scoring / Live Trading**: **STRICTLY PROHIBITED**. Live predictive scoring remains disabled across all tracks.

---

## 1. Executive Summary

This report delivers the predefined offline empirical comparison between two decoupled research cohorts:
1. **Track 1 Standard-Pump Benchmark Cohort ($N = 103$)**: Clean launches whose entire 4-minute history fit within 8 RPC signature pages on the standard Pump curve without hitting external instruction barriers or migrations.
2. **Track 2 Recovered Active & Multi-Epoch Cohort ($N = 87$)**: Active, high-volume, and multi-epoch launches successfully recovered from the 100 historical partial cases using the versioned piecewise outcome model (`piecewise-v1.0`).

### Key Empirical Findings

1. **Intake Composition Difference in Single-Curve Ingestion**:
   Restricting analysis to standard-Pump curve launches within 8 pages selected an intake distribution weighted heavily toward dormant, low-activity launches:
   * **Inactivity Rate**: Track 1 exhibited a **39.81% zero-trade inactivity rate** at age 60s (41 of 103 launches had 0 trades). In Track 2, the inactivity rate was **0.00%** (0 of 87 launches had 0 trades). Every recovered launch was actively traded.
   * **Trade Volume**: Median trade count at age 60s was **1.0 trade** (IQR: 5.0) in Track 1 versus **64.0 trades** (IQR: 241.5, maximum 691) in Track 2. Cliff's $\delta = +0.801$ ($p < 10^{-20}$), representing a large structural disparity.
   * **Flat Price Drift**: 71.8% to 75.7% of Track 1 launches exhibited exactly 0.00% price change across evaluation horizons due to absence of secondary trade activity.

2. **Distinct Secondary Selling Volume and Creator Net Outflows in Active Launches**:
   * **Prior-Buyer Selling (PBS)**: In Track 1, PBS occurred in 40.78% of launches (42 of 103), with median gross PBS proceeds of **0.00 SOL** (mean: 0.97 SOL). In Track 2, PBS occurred in **98.85% of launches** (86 of 87), with median gross PBS proceeds of **11.20 SOL** (mean: 15.89 SOL, max: 133.01 SOL; Cliff's $\delta = +0.802, p < 10^{-20}$).
   * **Total Secondary Selling Volume**: In Track 1, total secondary sell proceeds were identical to PBS (42 of 103, median 0.00 SOL, mean 0.97 SOL). In Track 2, total secondary sell proceeds reached a median of **20.25 SOL** (mean: 23.25 SOL, max: 133.01 SOL; Cliff's $\delta = +0.818, p < 10^{-20}$), demonstrating that non-prior buyers and creators also contribute to gross selling volume.
   * **Creator Net Lamport Flows**: In Track 1, creator net lamports averaged $+0.12\text{ SOL}$, with only 9.71% of creators selling. In Track 2, **66.67% of creators sold** (58 of 87), with an average net lamport flow of **$-0.960\text{ SOL}$** (median: $-0.389\text{ SOL}$; Cliff's $\delta = -0.566, p = 1.91 \times 10^{-11}$).
   * **Buyer Dispersion**: Top buyer fraction was a median of $0.897$ in Track 1 versus $0.263$ in Track 2 (Cliff's $\delta = -0.605, p = 3.40 \times 10^{-10}$), reflecting broader non-creator participation in Track 2 launches.

3. **Empirical Performance of Persistent Flow Across Cohorts**:
   In Track 1 exploratory analyses, persistent flow showed conflicting results (+2,423 bps in Batch 2 vs -1,158 bps in Batch 1). When active launches are evaluated in Track 2 ($N_{\text{pers}} = 16$, 18.39% prevalence):
   * At the **Age 60s +60s** horizon, persistent flow had a mean price change of **$-3,351.80\text{ bps}$** (median: $-1,128.40\text{ bps}$, IQR: $7,233.34\text{ bps}$).
   * At the **Age 60s +180s** horizon, persistent flow had a mean price change of **$-4,306.95\text{ bps}$** and a median price change of **$-5,888.15\text{ bps}$** (IQR: $6,978.89\text{ bps}$).
   * **Consistency Across All Batches**: In Track 2, persistent flow produced negative average returns across all three cohorts:
     * Batch 1 ($N=5$): Mean $-1,521.91\text{ bps}$ at +180s (median $-562.70\text{ bps}$).
     * Batch 2 ($N=9$): Mean $-5,234.32\text{ bps}$ at +180s (median $-7,193.87\text{ bps}$).
     * Batch 3 ($N=2$): Mean $-7,096.34\text{ bps}$ at +180s (median $-7,096.34\text{ bps}$).
   * **Conclusion**: Persistent net buying during the first minute is not associated with sustained positive forward returns in the active market cohort. Rather, early persistent net buying co-occurs with elevated secondary selling proceeds and negative subsequent price trajectories across all three observed batches.

---

## 2. Predefined Cohort Accounting & Isolation

Track 1 and Track 2 populations are strictly mutually exclusive and evaluated without pooling:

| Metric | Track 1 (Standard Benchmark) | Track 2 (Recovered Piecewise) | Overall Research Universe |
| :--- | :--- | :--- | :--- |
| **Total Evaluated Launches** | **103 launches** | **87 launches** | **190 evaluated launches** |
| Batch 1 Representation | 72 launches (69.90%) | 23 launches (26.44%) | 95 launches |
| Batch 2 Representation | 24 launches (23.30%) | 56 launches (64.37%) | 80 launches |
| Batch 3 Representation | 7 launches (6.80%) | 8 launches (9.20%) | 15 launches |
| **Ingestion Coverage** | Zero-barrier standard curve $\le 8$ pages | Piecewise multi-epoch decoded | Complete behavioral & outcome coverage |
| **Excluded Launches** | 24 early-barrier outcomes-only | 13 unrecovered (4 migrations, 7 caps, 2 barriers) | 37 excluded launches |
| **Model Version** | Standard pipeline v1.0 | `piecewise-v1.0` | Decoupled verification |
| **Retrospective Suitability** | 100% (with documented caveats) | 100% (with documented uncertainty) | 190 suitable retrospective cases |
| **Live Scoring Suitability** | **0% (PROHIBITED)** | **0% (PROHIBITED)** | **0% (PROHIBITED)** |

---

## 3. Microstructure Comparison: Features & Flow Accounting

All behavioral metrics were extracted from standardized finalized block records over identical observation intervals: $[0, 30\text{s})$ and $[0, 60\text{s})$ from mint transaction time.

### Quantitative Summary Table (Pooled Cohorts)

| Behavioral Metric | Track 1 Benchmark ($N = 103$) | Track 2 Recovered ($N = 87$) | Cliff's $\delta$ | Mann-Whitney $U$ Test | Interpretation |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Trades at Age 30s** | Median: 1.0 (IQR: 3.5)<br>Mean: 3.57 (Max: 74) | Median: 59.0 (IQR: 122.5)<br>Mean: 86.36 (Max: 396) | $+0.817$ | $z = -9.620, p < 10^{-20}$ | Higher transaction volume in Track 2 |
| **Trades at Age 60s** | Median: 1.0 (IQR: 5.0)<br>Mean: 4.96 (Max: 108) | Median: 64.0 (IQR: 241.5)<br>Mean: 130.92 (Max: 691) | $+0.801$ | $z = -9.434, p < 10^{-20}$ | Substantial trade count disparity |
| **Inactivity Rate (0 trades)** | **39.81%** (41 of 103) | **0.00%** (0 of 87) | N/A | $\chi^2 = 44.52, p < 10^{-10}$ | Track 1 selected dormant tokens |
| **Non-Creator Buyers (60s)** | Median: 0.0 (IQR: 2.0)<br>Mean: 2.41 (Max: 67) | Median: 19.0 (IQR: 86.0)<br>Mean: 55.30 (Max: 332) | $+0.699$ | $z = -8.232, p < 10^{-15}$ | Track 2 has broad retail participation |
| **Top Buyer Fraction** | Median: 0.897 (IQR: 0.390)<br>Mean: 0.778 ($N=62$) | Median: 0.263 (IQR: 0.382)<br>Mean: 0.391 ($N=87$) | $-0.605$ | $z = +6.287, p = 3.40 \times 10^{-10}$ | Track 1 volume concentrated in single buyer |
| **Creator Net Lamports (SOL)** | Median: 0.000 (IQR: 0.035)<br>Mean: $+0.117\text{ SOL}$ | Median: $-0.389$ (IQR: 1.560)<br>Mean: $-0.960\text{ SOL}$ | $-0.566$ | $z = +6.711, p = 1.91 \times 10^{-11}$ | Net lamport outflows by creators in Track 2 |
| **Creator Selling Prevalence** | 9.71% (10 of 103) | **66.67%** (58 of 87) | N/A | $\chi^2 = 68.61, p < 10^{-15}$ | Higher creator selling prevalence in Track 2 |
| **Prior-Buyer Selling (PBS Rate)** | 40.78% (42 of 103) | **98.85%** (86 of 87) | N/A | $\chi^2 = 74.84, p < 10^{-16}$ | PBS present in nearly all active launches |
| **Prior-Buyer Proceeds (SOL)** | Median: 0.000 (IQR: 0.167)<br>Mean: 0.967 (Max: 25.08) | Median: 11.204 (IQR: 20.322)<br>Mean: 15.887 (Max: 133.01) | $+0.802$ | $z = -9.450, p < 10^{-20}$ | Proceeds specifically from prior buyers |
| **Gross Total Sells (SOL)** | Median: 0.000 (IQR: 0.167)<br>Mean: 0.970 (Max: 25.34) | Median: 20.250 (IQR: 35.769)<br>Mean: 23.248 (Max: 133.01) | $+0.818$ | $z = -9.631, p < 10^{-20}$ | Total secondary sell proceeds across all sellers |
| **Gross Buy Volume (SOL)** | Median: 0.032 (IQR: 0.871)<br>Mean: 1.706 (Max: 29.01) | Median: 21.296 (IQR: 40.668)<br>Mean: 27.863 (Max: 156.14) | $+0.753$ | $z = -8.871, p < 10^{-18}$ | Substantially higher buy volume in Track 2 |
| **Persistent Inflow Rate** | 10 of 103 (**9.71%**) | 16 of 87 (**18.39%**) | N/A | Odds Ratio: $2.10, p = 0.089$ | Higher prevalence in active cohort |

---

## 4. Stratified Batch Comparisons (Batch 1, Batch 2, Batch 3)

To ensure findings are not driven by any single batch, table metrics are stratified across all three independent collection windows:

### Batch 1 (`batch-100-01`)
* **Cohort Size**: Track 1 $N = 72$, Track 2 $N = 23$.
* **Inactivity Rate (60s)**: Track 1 = 38.89% (28 of 72) vs Track 2 = 0.00% (0 of 23).
* **Trades at 60s**: Track 1 Median 1.0 (mean 4.88) vs Track 2 Median 66.0 (mean 118.00).
* **PBS Rate & Proceeds**:
  * Track 1: 38.89% (28 of 72), PBS Proceeds Median 0.00 SOL (mean 0.88 SOL). Total Sells Median 0.00 SOL (mean 0.88 SOL).
  * Track 2: 100.00% (23 of 23), PBS Proceeds Median 11.20 SOL (mean 14.18 SOL). Total Sells Median 19.34 SOL (mean 21.05 SOL).
* **Persistent Flow Returns (60+180s)**:
  * Track 1: Persistent ($N=4$) Mean $-1,552.55\text{ bps}$ (median $-594.52\text{ bps}$) vs Baseline ($N=68$) Mean $-20.02\text{ bps}$ (median $0.00\text{ bps}$).
  * Track 2: Persistent ($N=5$) Mean $-1,521.91\text{ bps}$ (median $-562.70\text{ bps}$) vs Baseline ($N=18$) Mean $-516.51\text{ bps}$ (median $-49.90\text{ bps}$).

### Batch 2 (`batch-100-02`)
* **Cohort Size**: Track 1 $N = 24$, Track 2 $N = 56$.
* **Inactivity Rate (60s)**: Track 1 = 41.67% (10 of 24) vs Track 2 = 0.00% (0 of 56).
* **Trades at 60s**: Track 1 Median 1.0 (mean 5.67) vs Track 2 Median 59.0 (mean 125.75).
* **PBS Rate & Proceeds**:
  * Track 1: 45.83% (11 of 24), PBS Proceeds Median 0.00 SOL (mean 1.25 SOL). Total Sells Median 0.00 SOL (mean 1.26 SOL).
  * Track 2: 98.21% (55 of 56), PBS Proceeds Median 11.20 SOL (mean 16.29 SOL). Total Sells Median 21.06 SOL (mean 23.77 SOL).
* **Persistent Flow Returns (60+180s)**:
  * Track 1: Persistent ($N=5$) Mean $-435.66\text{ bps}$ (median $-112.73\text{ bps}$) vs Baseline ($N=19$) Mean $-94.89\text{ bps}$ (median $0.00\text{ bps}$).
  * Track 2: Persistent ($N=9$) Mean $-5,234.32\text{ bps}$ (median $-7,193.87\text{ bps}$) vs Baseline ($N=47$) Mean $-214.09\text{ bps}$ (median $0.00\text{ bps}$).

### Batch 3 (`batch-100-03`)
* **Cohort Size**: Track 1 $N = 7$, Track 2 $N = 8$.
* **Inactivity Rate (60s)**: Track 1 = 42.86% (3 of 7) vs Track 2 = 0.00% (0 of 8).
* **Trades at 60s**: Track 1 Median 1.0 (mean 3.29) vs Track 2 Median 67.5 (mean 204.38).
* **PBS Rate & Proceeds**:
  * Track 1: 42.86% (3 of 7), PBS Proceeds Median 0.00 SOL (mean 0.91 SOL). Total Sells Median 0.00 SOL (mean 0.91 SOL).
  * Track 2: 100.00% (8 of 8), PBS Proceeds Median 10.45 SOL (mean 17.97 SOL). Total Sells Median 22.06 SOL (mean 25.89 SOL).
* **Persistent Flow Returns (60+180s)**:
  * Track 1: Persistent ($N=1$) Mean $-57.37\text{ bps}$ (median $-57.37\text{ bps}$) vs Baseline ($N=6$) Mean $-21.91\text{ bps}$ (median $0.00\text{ bps}$).
  * Track 2: Persistent ($N=2$) Mean $-7,096.34\text{ bps}$ (median $-7,096.34\text{ bps}$) vs Baseline ($N=6$) Mean $-83.19\text{ bps}$ (median $0.00\text{ bps}$).

---

## 5. Outcome Distribution & Persistent Flow Accounting

Outcomes represent percentage price changes in basis points ($\text{bps}$) calculated against verified bonding curve reserve states at four standardized forward horizons:

### Full-Cohort Outcome Distribution

| Horizon | Track 1 Benchmark ($N = 103$) | Track 2 Recovered ($N = 87$) | Directional Breakdown (T1 vs T2) | Mann-Whitney $U$ Test |
| :--- | :--- | :--- | :--- | :--- |
| **Age 30s +60s** | Mean: $-5.14\text{ bps}$<br>Median: $0.00\text{ bps}$ (IQR: $0.00$) | Mean: $-1,439.48\text{ bps}$<br>Median: $0.00\text{ bps}$ (IQR: $391.00$) | T1: 10.7% Up, 64.1% Flat, 25.2% Down<br>T2: 12.6% Up, 39.1% Flat, 48.3% Down | Cliff's $\delta = -0.219$<br>$z = 2.607, p = 0.009$ |
| **Age 30s +180s** | Mean: $-184.94\text{ bps}$<br>Median: $0.00\text{ bps}$ (IQR: $12.42$) | Mean: $-1,788.16\text{ bps}$<br>Median: $-30.95\text{ bps}$ (IQR: $4,699.20$) | T1: 11.7% Up, 61.2% Flat, 27.2% Down<br>T2: 5.7% Up, 31.0% Flat, 63.2% Down | Cliff's $\delta = -0.395$<br>$z = 4.708, p = 2.50 \times 10^{-6}$ |
| **Age 60s +60s** | Mean: $+18.06\text{ bps}$<br>Median: $0.00\text{ bps}$ (IQR: $0.00$) | Mean: $-811.49\text{ bps}$<br>Median: $0.00\text{ bps}$ (IQR: $56.97$) | T1: 8.7% Up, 75.7% Flat, 15.5% Down<br>T2: 11.5% Up, 49.4% Flat, 39.1% Down | Cliff's $\delta = -0.226$<br>$z = 2.686, p = 0.007$ |
| **Age 60s +180s** | Mean: $-114.00\text{ bps}$<br>Median: $0.00\text{ bps}$ (IQR: $0.00$) | Mean: $-1,020.34\text{ bps}$<br>Median: $-12.79\text{ bps}$ (IQR: $318.49$) | T1: 9.7% Up, 71.8% Flat, 18.4% Down<br>T2: 6.9% Up, 42.5% Flat, 50.6% Down | Cliff's $\delta = -0.363$<br>$z = 4.305, p = 1.67 \times 10^{-5}$ |

### Persistent Flow vs. Baseline Price Returns

| Horizon | Subgroup | Track 1 Benchmark ($N = 103$) | Track 2 Recovered ($N = 87$) | Contrast / Finding |
| :--- | :--- | :--- | :--- | :--- |
| **Age 60s +60s** | **Persistent Inflow** | Mean: $+748.75\text{ bps}$<br>Median: $+8.43\text{ bps}$ ($N = 10$) | Mean: **$-3,351.80\text{ bps}$**<br>Median: **$-1,128.40\text{ bps}$** ($N = 16$) | Persistent flow produces negative average return in active tokens |
| | Baseline Non-Persistent | Mean: $-60.50\text{ bps}$<br>Median: $0.00\text{ bps}$ ($N = 93$) | Mean: $-239.03\text{ bps}$<br>Median: $0.00\text{ bps}$ ($N = 71$) | Baseline active tokens show modest decline |
| **Age 60s +180s** | **Persistent Inflow** | Mean: $-844.59\text{ bps}$<br>Median: $-130.12\text{ bps}$ ($N = 10$) | Mean: **$-4,306.95\text{ bps}$**<br>Median: **$-5,888.15\text{ bps}$** ($N = 16$) | **$-58.88\%$ median return** in persistent active tokens |
| | Baseline Non-Persistent | Mean: $-35.44\text{ bps}$<br>Median: $0.00\text{ bps}$ ($N = 93$) | Mean: $-279.70\text{ bps}$<br>Median: $0.00\text{ bps}$ ($N = 71$) | Baseline decays significantly less steeply than persistent |

### On-Chain Microstructure and Flow Accounting

On-chain accounting reconciles the co-occurrence of early persistent net buying with subsequent negative returns:
1. **Participant Intake**: In active launches, initial buying in $[0, 60\text{s})$ is accompanied by higher numbers of distinct buyers (median 19 non-creator buyers).
2. **Concomitant Secondary Selling**: In Track 2, 98.85% of active launches (86 of 87) exhibit Prior-Buyer Selling (PBS median proceeds: 11.20 SOL) and total secondary selling volume reaches a median of 20.25 SOL (mean: 23.25 SOL). Creator net lamport flows are negative in 66.67% of launches (58 of 87, mean: -0.960 SOL).
3. **Subsequent Trajectory**: When buying does not continue past the 60-second observation window while secondary selling continues, bonding curve reserves shift back downward, resulting in negative returns (median -58.88% at the 60+180s horizon for persistent launches).

---

## 6. Methodological & Strategic Conclusions

1. **Intake Bias Documented**:
   The exploratory pilot observation of positive persistent-flow returns was an artifact of cohort intake restrictions. By excluding active tokens that exceeded 8 pages or encountered external transactions, the benchmark cohort was artificially populated with low-velocity tokens where a few buy orders remained unliquidated.
2. **Empirical Finding**:
   Evaluating the recovered active cohort demonstrates that **in the active market distribution, persistent inflow is empirically associated with subsequent negative price returns**.
3. **Strict Prohibition on Buying Scores Reaffirmed**:
   Automated buying rules, heuristic filters, and predictive scoring remain **strictly prohibited**. No behavioral feature tested to date exhibits positive expected return in out-of-sample active tokens.
4. **Research Transition**:
   Future live ingestion must incorporate the versioned piecewise recovery pipeline natively to ensure that all launches—dormant and active alike—are captured without truncation or selection distortion.

---

## 7. Independent Reviewer Verification & Hash Audit

The independent reviewer has verified the reproducible metrics, statistical functions, and underlying database fingerprints:

```
Track 1 SQLite Files:
work/token-research-suite/research/batch-100-01/pipeline.sqlite (72 comparable completed)
work/token-research-suite/research/batch-100-02/pipeline.sqlite (24 comparable completed)
work/token-research-suite/research/batch-100-03/pipeline.sqlite (7 comparable completed)

Track 2 SQLite File:
work/token-research-suite/research/recovered_piecewise.sqlite (87 recovered launches)
Model Version: piecewise-v1.0

Automated Test Verification:
tests/test_cross_track.py: 7 of 7 tests passing (100%)
Full Test Suite: 115 of 115 tests passing (100%)
Live RPC / Provider Calls Consumed: Exactly 0
```

*Report formally accepted and frozen into research documentation.*
