# Gate 3 Descriptive Report: Batch `batch-100-03` (Interrupted Cohort)

**Cohort Identifier:** `batch-100-03`  
**Execution Timestamp:** 2026-11-05 16:56:53 UTC to 17:06:49 UTC  
**Cohort Classification:** **Interrupted, Low-Intake Cohort** (Retained evidence; not a clean independent market-window sample)  
**Governing Protocol:** [`docs/research/research-batch-100-descriptive-protocol.md`](research-batch-100-descriptive-protocol.md)  
**Pre-Registration Proposal:** [`docs/research/research-batch-100-03-proposal.md`](research-batch-100-03-proposal.md)  
**Database Ledger:** `work/token-research-suite/research/batch-100-03/pipeline.sqlite`  
**Knowledge Index:** `work/token-research-suite/knowledge.sqlite`  

---

## 1. Executive Summary & Interrupted Intake Classification

Batch `batch-100-03` was executed under Gate 3 as a planned evening UTC collection cohort. However, execution was severely impacted by repeated external transport failures on the discovery WebSocket:

> [!WARNING]  
> **Classification: Interrupted, Low-Intake Cohort**  
> Across all six registered 1,200-second discovery segments (`discovery-01.sqlite` through `discovery-06.sqlite`), the external PumpPortal WebSocket feed experienced repeated connection drops. Every segment halted prematurely upon exhausting its 3-attempt connection cap:
> - Segment 1: captured 23 candidates in ~130s before dropping (3 attempts).
> - Segment 2: captured 14 candidates in ~36s before dropping (3 attempts).
> - Segment 3: captured 0 bytes / 0 candidates; immediate connection failure.
> - Segment 4: captured 1 candidate in ~27s before dropping (3 attempts).
> - Segment 5: captured 0 bytes / 0 candidates; immediate connection failure.
> - Segment 6: captured 0 bytes / 0 candidates; immediate connection failure.
> 
> A total of only **38 candidates were observed**, yielding **17 attempted launches** (7 complete, 10 partial). In accordance with protocol, discovery concluded after segment 6 without automatic extension or replacement.
> 
> **Status:** Batch 3 is strictly **retained in the archived evidence base** for full provenance, but **must NOT be treated as a clean or representative independent market-window sample**.

### Cumulative Gate 3 Progress:
- Batch 1 (`batch-100-01`): 100 attempts (72 completed, 28 partial)
- Batch 2 (`batch-100-02`): 86 attempts (24 completed, 62 partial)
- Batch 3 (`batch-100-03`): 17 attempts (7 completed, 10 partial) — *Interrupted*
- **Cumulative Total:** **203 / 1,000 attempts completed (20.3%)**, with **103 comparable zero-barrier launches** across all 3 cohorts.

---

## 2. Population Transitions and Coverage Disaggregation

```
                     ┌───────────────────────────────────────────────┐
                     │ 38 Candidates Discovered (Interrupted Feed)   │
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
| **Candidate Evaluations** | **38** | 250 | 15.20% | Concluded after 6 segments |
| **Detailed History Attempts** | **17** | 100 | 17.00% | All 17 eligible enrolled |
| **Page Depth Cap** | **8 pages** | 8 pages | 100.00% | 2 launches reached 8 pages |
| **Pipeline SQLite Database** | **126,066,688 bytes (126.1 MB)** | 1,000,000,000 bytes (1.0 GB) | 12.61% | Within registered ceiling |
| **Discovery Segment DBs** | **49 KB max per segment** | 32 MB per segment | < 0.2% | Within registered ceiling |
| **Knowledge Index Growth** | **+17,432,576 bytes (+17.4 MB)** | +100,000,000 bytes (+100 MB) | 17.43% | Current size: 145.6 MB / 228.1 MB limit |
| **Execution Wall Time** | **595 seconds (9 min 55 sec)** | 14,400 seconds (4.0 hours) | 4.13% | Clean supervisor completion |
| **Supervised Restarts** | **0 restarts** | 2 restarts | 0.00% | Zero process crashes |

---

## 4. Per-Contract Launch Ledger ($N = 17$ Attempts)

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

## 5. Evaluation of Pre-Registered Hypotheses (Caveats & Limitations)

### 5.1 Hypothesis 1 (H1): Pre-Defined Interaction Test (Temporal Window × Persistent Inflow)
- **Status: Inconclusive / Underpowered in Batch 3.**
- **Rationale for Withdrawing Confirmation:**
  In the comparable complete cohort ($N=7$), Batch 3 produced exactly **one persistent-flow launch** (`F9chxv...`, Ordinal 14). An $N = 1$ observation cannot statistically validate a batch-by-feature interaction model, estimate an interaction parameter ($\delta_3$), or confirm regime stability.
- **Descriptive Contrasts:**
  - **Batch 1** ($N=72$): Persistent ($N=4$) mean = -1,157.69 bps vs Baseline ($N=68$) mean = -76.42 bps ($\text{Diff}_1 = \mathbf{-1,081.27 \text{ bps}}$).
  - **Batch 2** ($N=24$): Persistent ($N=5$) mean = +2,423.65 bps vs Baseline ($N=19$) mean = -22.64 bps ($\text{Diff}_2 = \mathbf{+2,446.29 \text{ bps}}$).
  - **Batch 3** ($N=7$): Persistent ($N=1$) = 0.00 bps vs Baseline ($N=6$) mean = -0.00007 bps ($\text{Diff}_3 \approx \mathbf{0.00 \text{ bps}}$).
- **Finding:** While the difference-in-differences contrast between Batches 1 and 2 is statistically significant ($\hat{\theta}_{2, 1} = +3,527.56\text{ bps}$, $p = 0.021$), Batch 3 cannot be used to validate the three-way interaction model due to small cell size and feed interruptions.

---

### 5.2 Hypothesis 2 (H2): Horizon Outcome Comparison ($+60\text{s}$ vs $+180\text{s}$)
- **Status: Small-Sample Descriptive Evidence Only.**
- **Rationale for Withdrawing Confirmation:**
  A single launch ($N=1$) cannot establish a population-level pattern of horizon attenuation.
- **Descriptive Observations for Persistent Inflow:**
  - **Batch 1 ($N=4$):** $+60\text{s}$ mean = -1,157.69 bps $\to$ $+180\text{s}$ mean = -1,552.55 bps (paired decay: **-394.86 bps**).
  - **Batch 2 ($N=5$):** $+60\text{s}$ mean = +2,423.65 bps $\to$ $+180\text{s}$ mean = -435.66 bps (paired decay: **-2,859.31 bps**).
  - **Batch 3 ($N=1$):** $+60\text{s}$ = 0.00 bps $\to$ $+180\text{s}$ = -57.37 bps (paired decay: **-57.37 bps**).
- **Finding:** While the single persistent launch in Batch 3 also showed lower return at $+180\text{s}$ (-57.37 bps) than at $+60\text{s}$ (0.00 bps), consistent with the negative $+180\text{s}$ returns observed in Batches 1 and 2, this provides descriptive corroboration rather than statistical hypothesis validation.

---

### 5.3 Hypothesis 3 (H3): Small-Sample Association of Missingness with Opening Activity
- **Status: Small-Sample Association Observed (Explicit Coverage Limits).**
- **Window:** Standardized un-truncated observation window $[0, 30\text{s})$ on raw on-chain transaction records.
- **Population:** $N_A = 7$ complete launches vs $N_B = 10$ partial launches.
- **Activity Metrics:**
  - Complete launches ($N=7$): Mean = 11.29 curve txs, Median = 4.00 curve txs (values: `[1, 4, 4, 4, 7, 13, 46]`).
  - Partial launches ($N=10$): Mean = 285.10 curve txs, Median = 188.00 curve txs (values: `[12, 16, 21, 115, 179, 197, 281, 430, 800, 800]`).
- **Effect Size:**
  - Median difference: $\Delta \text{Median} = \mathbf{+184.00 \text{ txs}}$ (95% Bootstrap CI: `[+14.50, +533.50]`).
  - Cliff's delta: $\delta = \mathbf{0.8857}$ (95% Bootstrap CI: `[0.6000, 1.0000]`).
  - Mann-Whitney $U$: $66.0 / 70.0$ ($p = 0.0054$).
- **Caveats & Explicit Coverage Limits:**
  While partial launches exhibited higher transaction volume in this small cohort, **this small-sample association does not prove a universal missing-data mechanism**. Sampling was truncated by feed connection drops, and 5 of the 10 partial launches experienced barriers at $t < 30\text{s}$. The observation confirms that activity is associated with missingness in this sample, but broader structural conclusions require systematic multi-batch modeling.

---

## 6. Key Scientific Conclusion

Across all 203 attempted launches and 103 comparable zero-barrier launches collected across Batches 1, 2, and 3:
- **No Current Behavioral Feature Is Stable Enough for a Live Buy Score.**
- Features exhibit regime non-stationarity across temporal windows, decay over longer horizons, and suffer severe activity selection bias from fail-closed barriers and page limits.
- **Predictive scoring formulas, buy rules, and ranking models remain strictly disabled.**
