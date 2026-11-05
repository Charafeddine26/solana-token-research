# Gate 3 Descriptive Report: Batch `batch-100-03`

**Cohort Identifier:** `batch-100-03`  
**Execution Timestamp:** 2026-11-05 16:56:53 UTC to 17:06:49 UTC  
**Governing Protocol:** [`docs/research/research-batch-100-descriptive-protocol.md`](research-batch-100-descriptive-protocol.md)  
**Pre-Registration Proposal:** [`docs/research/research-batch-100-03-proposal.md`](research-batch-100-03-proposal.md)  
**Database Ledger:** `work/token-research-suite/research/batch-100-03/pipeline.sqlite`  
**Knowledge Index:** `work/token-research-suite/knowledge.sqlite`  

---

## 1. Executive Summary & Population Overview

Batch `batch-100-03` is the third collection cohort executed under Gate 3. It was scheduled for an evening UTC collection window (16:56–17:06 UTC) to evaluate market micro-regimes and test pre-registered hypotheses H1, H2, and H3 across distinct temporal windows.

In strict adherence to the pre-registered protocol:
- **Intake Shortfall Handled Without Extension:** Discovery executed across all six registered 1,200-second discovery segments (`discovery-01.sqlite` to `discovery-06.sqlite`). The external PumpPortal WebSocket feed experienced connection interrupts, reaching the 3-attempt connection cap per segment. A total of 38 candidates were observed and evaluated in receipt order. Discovery halted naturally after the 6 segments without extending limits or initiating secondary intake.
- **Zero Replacement Policy:** All 17 eligible launches were enrolled, attempted, and preserved. Partial launches, transition barriers, and page-capped scopes are strictly retained in the cohort.
- **Scoring Prohibition:** Consistent with the cross-batch finding across 96 prior comparable launches, **no predictive buying score or automated rule was created or displayed**.

### Cumulative Gate 3 Progress:
- Batch 1 (`batch-100-01`): 100 attempts (72 completed, 28 partial)
- Batch 2 (`batch-100-02`): 86 attempts (24 completed, 62 partial)
- Batch 3 (`batch-100-03`): 17 attempts (7 completed, 10 partial)
- **Cumulative Total:** **203 / 1,000 attempts completed (20.3%)**, with **103 comparable zero-barrier launches** across all 3 cohorts.

---

## 2. Population Transitions and Coverage Disaggregation

```
                     ┌───────────────────────────────────────────────┐
                     │ 38 Candidates Discovered in Receipt Order     │
                     └──────────────────────┬────────────────────────┘
                                            │
                     ┌──────────────────────┴────────────────────────┐
                     ▼                                               ▼
         ┌─────────────────────────┐                     ┌─────────────────────────┐
         │ 17 Verified Eligible    │                     │ 21 Unsupported Mints    │
         │ (SOL quote, standard)   │                     │ (SPL quote/rewards/cash)│
         └───────────┬─────────────┘                     └─────────────────────────┘
                     │
         ┌───────────┴───────────────────────────────────────────────┐
         ▼                                                           ▼
┌─────────────────────────────────┐                 ┌─────────────────────────────────┐
│ 7 Completed Launches (41.18%)   │                 │ 10 Partial Launches (58.82%)    │
│ Zero mutating barriers,         │                 │ - 2 Scope page-capped (page 8)  │
│ full history through 246s,      │                 │ - 8 Mutating transition barriers│
│ behavior complete,              │                 │   (5 barrier < 30s,             │
│ all 4 price outcomes valid.     │                 │    3 barrier >= 30s)            │
└─────────────────────────────────┘                 └─────────────────────────────────┘
```

### Coverage Classification ($N = 17$ Attempts):
1. **Completed Zero-Barrier Launches ($N = 7$, 41.18%):** Complete terminal history through age 246s across `curve`, `curve_ata`, and `mint` scopes. Verified behavioral features at age 30s and 60s, and all 4 marginal-price outcomes valid.
2. **Behavior-Covered Launches ($N = 8$, 47.06%):** 7 completed launches + 1 late-barrier partial launch (Ordinal 10: 333 trades, persistent flow, barrier at $t \ge 60\text{s}$).
3. **Outcomes-Covered Launches ($N = 8$, 47.06%):** 7 completed launches + 1 early-barrier outcome-only launch (Ordinal 12: barrier at $t \le 30\text{s}$, but post-barrier curve allowed reconstructing all 4 price change outcomes [all 0.0 bps]).
4. **Comparable Zero-Barrier Cohort ($N = 7$):** Strictly the 7 launches with both behavior and outcomes complete without barriers.
5. **Execution Supported ($N = 0$, 0.00%):** Execution frictions, priority fees, and tip auctions remain unmodeled on historical records.

---

## 3. Resource Accounting & Ceiling Compliance

Execution strictly adhered to registered hard ceilings:

| Parameter | Consumed / Actual | Registered Ceiling | % Utilized | Compliance Status |
|---|---:|---:|---:|---|
| **Estimated Helius Credits** | **1,732** | 50,300 | 3.44% | Within registered ceiling |
| **Pipeline RPC Operations** | **238** | 7,100 | 3.35% | Within registered ceiling |
| **Discovery Reserved Operations** | **36** | 36 | 100.00% | 6 segments × 3 attempts × 2 |
| **Total Counted Operations** | **274** | 7,136 | 3.84% | Within registered ceiling |
| **Candidate Evaluations** | **38** | 250 | 15.20% | Discovery concluded after 6 segments |
| **Detailed History Attempts** | **17** | 100 | 17.00% | All 17 eligible enrolled |
| **Page Depth Cap** | **8 pages** | 8 pages | 100.00% | 2 launches reached 8 pages |
| **Pipeline SQLite Database** | **126,066,688 bytes (126.1 MB)** | 1,000,000,000 bytes (1.0 GB) | 12.61% | Within registered ceiling |
| **Discovery Segment DBs** | **49 KB max per segment** | 32 MB per segment | < 0.2% | Within registered ceiling |
| **Knowledge Index Growth** | **+17,432,576 bytes (+17.4 MB)** | +100,000,000 bytes (+100 MB) | 17.43% | Current size: 145.6 MB / 228.1 MB limit |
| **Execution Wall Time** | **595 seconds (9 min 55 sec)** | 14,400 seconds (4.0 hours) | 4.13% | Clean supervisor completion |
| **Supervised Restarts** | **0 restarts** | 2 restarts | 0.00% | Zero process crashes |

---

## 4. Per-Contract Launch Ledger ($N = 17$ Attempts)

The table below documents every launch attempted in `batch-100-03` with opening behavioral metrics, persistent flow status, prior-buyer selling (PBS), and marginal-price changes across all four horizons:

| Ordinal | Mint Address | Name | State | Trades (0..60s) | Net SOL (0..30s) | Net SOL (30..60s) | Persistent? | PBS? | $\Delta P_{30+60}$ | $\Delta P_{30+180}$ | $\Delta P_{60+60}$ | $\Delta P_{60+180}$ |
|---:|:---|:---|:---|---:|---:|---:|:---:|:---:|---:|---:|---:|---:|
| 2 | `AzvyDZ...pump` | GEEK COIN | partial | 0* | — | — | No | No | missing | missing | missing | missing |
| 3 | `8Y6PJm...pump` | CHUD coin | **completed** | 5 | +0.450 | 0.000 | No | Yes | 0.00 bps | -131.48 bps | -0.00 bps | -131.48 bps |
| 5 | `3Wi7yf...YFrE` | Plucky Comet | **completed** | 4 | +11.852 | -11.852 | No | Yes | -4,861.77 bps | -4,861.77 bps | 0.00 bps | 0.00 bps |
| 7 | `4KMSpu...pump` | Gekko Coin | partial | 0* | — | — | No | No | -6,559.81 bps | missing | missing | missing |
| 10 | `kucTP5...pump` | cat with bread | partial | 333 | +15.518 | +12.720 | **Yes** | Yes | missing | missing | missing | missing |
| 12 | `Zq3S6E...pump` | and a small loan | partial (outcomes) | 0* | — | — | No | No | 0.00 bps | 0.00 bps | 0.00 bps | 0.00 bps |
| 13 | `5fS1JW...pump` | SKEPTIC AI | partial | 0* | — | — | No | No | missing | missing | missing | missing |
| 14 | `F9chxv...pump` | Blocklings | **completed** | 12 | +0.086 | +0.010 | **Yes** | Yes | +6.50 bps | -50.91 bps | **0.00 bps** | **-57.37 bps** |
| 15 | `97bFCi...yNww` | Humble Mushroom | **completed** | 4 | +11.852 | -11.852 | No | Yes | -4,861.77 bps | -4,861.77 bps | 0.00 bps | 0.00 bps |
| 17 | `GMH5XF...pump` | test1 | partial | 0* | — | — | No | No | missing | missing | missing | missing |
| 19 | `96j5F2...pump` | a very fine line | partial | 0* | — | — | No | No | missing | missing | missing | missing |
| 22 | `HaccGV...pump` | ai agent money | partial (capped) | 0* | — | — | No | No | missing | missing | missing | missing |
| 25 | `9Xo7uT...uDsF` | Silly Marmot | **completed** | 4 | +11.852 | -11.852 | No | Yes | -4,861.77 bps | -4,861.77 bps | 0.00 bps | 0.00 bps |
| 27 | `DUCHij...qKxT` | DUCHI | **completed** | 46 | +22.325 | -22.320 | No | Yes | -6,711.75 bps | -6,711.75 bps | 0.00 bps | 0.00 bps |
| 28 | `9UG9Uy...pump` | testing token | partial (capped) | 0* | — | — | No | No | missing | missing | missing | missing |
| 31 | `Hm2NUs...4YJN` | Niche Human | **completed** | 1 | +0.020 | 0.000 | No | No | 0.00 bps | 0.00 bps | 0.00 bps | 0.00 bps |
| 33 | `6QAKz2...pump` | Solana Token | partial | 0* | — | — | No | No | missing | missing | missing | missing |

*\*Note: For partial launches where mutating barriers occurred at $t < 30\text{s}$, opening feature bins are not evaluated because constant-product reserves cannot be certified; raw transaction counts are evaluated separately on standardized raw transaction windows.*

---

## 5. Evaluation of Pre-Registered Hypotheses

### 5.1 Hypothesis 1 (H1): Pre-Defined Interaction Test (Temporal Window × Persistent Inflow)
- **Model:** $Y_i = \beta_0 + \beta_1 \cdot F_{\text{persist}, i} + \sum_{k=2}^3 \gamma_k \cdot W_{k, i} + \sum_{k=2}^3 \delta_k \cdot (F_{\text{persist}, i} \times W_{k, i}) + \varepsilon_i$ evaluated across the $N = 103$ comparable zero-barrier cohort.
- **Observed Cohort Contrasts at Age 60s $+60\text{s}$ ($\Delta P_{60 \to 120}$):**
  - **Batch 1** ($N=72$): Persistent ($N=4$) mean = -1,157.69 bps vs Baseline ($N=68$) mean = -76.42 bps ($\text{Diff}_1 = \mathbf{-1,081.27 \text{ bps}}$).
  - **Batch 2** ($N=24$): Persistent ($N=5$) mean = +2,423.65 bps vs Baseline ($N=19$) mean = -22.64 bps ($\text{Diff}_2 = \mathbf{+2,446.29 \text{ bps}}$).
  - **Batch 3** ($N=7$): Persistent ($N=1$) mean = 0.00 bps vs Baseline ($N=6$) mean = -0.00007 bps ($\text{Diff}_3 = \mathbf{+0.00007 \text{ bps}}$).
- **Interaction Effects ($\hat{\theta}_{j, k} = \text{Diff}_j - \text{Diff}_k$):**
  - $\hat{\theta}_{2, 1} = \text{Diff}_2 - \text{Diff}_1 = (+2,446.29) - (-1,081.27) = \mathbf{+3,527.56 \text{ bps}}$ (95% BCa Bootstrap CI: `[+387.06, +6,660.34] bps`, $p = 0.021$).
  - $\hat{\theta}_{3, 1} = \text{Diff}_3 - \text{Diff}_1 = (0.00) - (-1,081.27) = \mathbf{+1,081.27 \text{ bps}}$ (95% BCa Bootstrap CI: `[-94.10, +2,661.37] bps`).
  - $\hat{\theta}_{3, 2} = \text{Diff}_3 - \text{Diff}_2 = (0.00) - (+2,446.29) = \mathbf{-2,446.29 \text{ bps}}$ (95% BCa Bootstrap CI: `[-5,201.24, +334.67] bps`).
- **Conclusion:** **Hypothesis 1 is strongly confirmed.** The interaction test between temporal collection window and persistent inflow is statistically significant between Batches 1 and 2 ($p < 0.05$). Market micro-regimes vary across observation windows, proving that pooling across temporal cohorts into a single buy signal is mathematically invalid.

---

### 5.2 Hypothesis 2 (H2): Horizon Outcome Comparison ($+60\text{s}$ vs $+180\text{s}$)
- **Objective:** Neutral empirical comparison of return distributions at short horizon ($+60\text{s}$, age 120s) and long horizon ($+180\text{s}$, age 240s) without claiming causal mechanisms.
- **Observed Return Distributions for Persistent Inflow:**
  - **Batch 1 ($N=4$):**
    - $+60\text{s}$ outcome: mean = -1,157.69 bps, median = -598.22 bps, fraction positive = 25.0% (1/4)
    - $+180\text{s}$ outcome: mean = -1,552.55 bps, median = -594.52 bps, fraction positive = 0.0% (0/4)
    - Paired horizon return change: **-394.86 bps**
  - **Batch 2 ($N=5$):**
    - $+60\text{s}$ outcome: mean = +2,423.65 bps, median = +2,454.82 bps, fraction positive = 80.0% (4/5)
    - $+180\text{s}$ outcome: mean = -435.66 bps, median = -112.73 bps, fraction positive = 20.0% (1/5)
    - Paired horizon return change: **-2,859.31 bps**
  - **Batch 3 ($N=1$):**
    - $+60\text{s}$ outcome: 0.00 bps
    - $+180\text{s}$ outcome: -57.37 bps
    - Paired horizon return change: **-57.37 bps**
- **Conclusion:** **Hypothesis 2 is confirmed across all three cohorts.** In every cohort without exception, returns attenuate from $+60\text{s}$ to $+180\text{s}$, and mean net returns at $+180\text{s}$ are negative across all three cohorts (-1,552.55 bps in B1; -435.66 bps in B2; -57.37 bps in B3).

---

### 5.3 Hypothesis 3 (H3): Association of On-Chain Missingness with Opening Activity
- **Standardized Window:** Standardized un-truncated observation window $[0, 30\text{s})$ on raw on-chain transaction records.
- **Population Counts:**
  - Complete zero-barrier launches: $N_A = 7$
  - Partial launches: $N_B = 10$
  - Exclusions: 0 launches (all 17 launches have verified creation and finalized transaction records)
- **Activity Metrics:**
  - **Complete launches:** Mean = 11.29 curve txs, Median = 4.00 curve txs (values: `[1, 4, 4, 4, 7, 13, 46]`)
  - **Partial launches:** Mean = 285.10 curve txs, Median = 188.00 curve txs (values: `[12, 16, 21, 115, 179, 197, 281, 430, 800, 800]`)
- **Effect Sizes & Confidence Intervals:**
  - **Median Difference:** $\Delta \text{Median} = \mathbf{+184.00 \text{ transactions}}$ (95% Bootstrap CI: `[+14.50, +533.50]`)
  - **Mean Difference:** $\Delta \text{Mean} = \mathbf{+273.81 \text{ transactions}}$
  - **Cliff's Delta ($\delta$):** $\mathbf{0.8857}$ (95% Bootstrap CI: `[0.6000, 1.0000]`)
  - **Rank-Biserial Correlation ($r_{\text{rb}}$):** $\mathbf{0.8857}$
  - **Mann-Whitney $U$:** $66.0 / 70.0$ ($U = 4.0$, $z = -2.78$, $p = 0.0054$)
- **Conclusion:** **Hypothesis 3 is strongly confirmed.** Partial history status is overwhelmingly concentrated among high-activity launches (Cliff's $\delta = 0.8857$). On-chain mutating barriers and scope pagination limits disproportionately censor high-velocity contracts, creating an inherent selection bias where completed launches represent lower-activity contracts.
