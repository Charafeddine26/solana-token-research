# Pre-Registration Proposal & Operational Ceilings: Batch `batch-100-04` (Gate 3)

**Document Type:** Formal Batch Pre-Registration Proposal  
**Status:** PROPOSAL ONLY — Pending Explicit Operator Authorization (Zero Spending Authorized, No RPC Calls, No WS Sockets, Not Registered in `research_run.py`)  
**Target Cohort:** `batch-100-04` (Fourth Collection Cohort of Gate 3)  
**Author:** Research Coordinator, Specialist, & Independent Reviewer  
**Date:** 2026-11-06  
**Working Directory:** `solana-token-research`  
**Governing Descriptive Protocol:** [`docs/research/research-batch-100-descriptive-protocol.md`](research-batch-100-descriptive-protocol.md)  
**Cross-Track Comparison Foundation:** [`docs/research/research-cross-track-comparison.md`](research-cross-track-comparison.md)  
**Offline Shadow Engine Foundation:** [`docs/research/research-track-3-shadow-prototype-report.md`](research-track-3-shadow-prototype-report.md)  

---

## 1. Executive Summary & Governance Mandates

This document formulates the formal pre-registration proposal and offline operational preparation for `batch-100-04`, the fourth empirical observation cohort under Gate 3 (1,000-attempt research roadmap).

### 1.1 Strict Governance & Safety Mandates
> [!CAUTION]  
> **STRICT SAFETY & ZERO SPENDING MANDATE:**  
> 1. **Zero Provider Spending Authorized:** Exactly **0 Helius credits** may be consumed and **0 provider RPC calls / live WebSocket sockets** may be opened under this document. Execution requires explicit, separate operator command and authorization.  
> 2. **No Registration in `suite/research_run.py`:** `batch-100-04` is NOT registered or started in `suite/research_run.py` at this stage. It remains strictly an offline engineering specification and pre-registered protocol.  
> 3. **Scoring & Automated Trading Strictly Prohibited:** No predictive buying rule, alpha model, composite scoring function, rank ordering, or automated trade generation is registered, implemented, or permitted. All live scoring flags remain hardcoded to `False`, `None`, or `unavailable`.  
> 4. **Existing Data Immutability:** All prior batch databases (`batch-100-01`, `batch-100-02`, `batch-100-03`), `recovered_piecewise.sqlite`, and `shadow_audit.sqlite` remain immutable.  
> 5. **Dual-Track Disjointness:** Track 1 (single-epoch benchmark) and Track 2 (piecewise multi-epoch recovery) populations, denominators, and outcomes must remain strictly disjoint and never pooled.

---

## 2. Empirical Progress & Architectural Enhancements

### 2.1 Progress Across Prior Batches
Prior collection across Batches 1, 2, and 3 has accumulated **203 attempted launches** out of the Gate 3 target of 1,000 attempts (20.3% completion):

| Cohort | Collection Window (UTC) | Observed Candidates | Attempted Launches | Track 1 Benchmark Complete | Track 1 Partials | Track 2 Outcome-Recovered | Track 2 Behavior-Complete | Graduated AMM Pools | Status |
| :--- | :--- | ---:| ---:| ---:| ---:| ---:| ---:| ---:| :--- |
| **`batch-100-01`** | Morning UTC | 182 | 100 | 72 | 28 | 23 | 24 | 3 | Complete & Audited |
| **`batch-100-02`** | European Afternoon UTC | 200 | 86 | 24 | 62 | 56 | 59 | 1 | Complete & Audited |
| **`batch-100-03`** | Evening UTC | 38 | 17 | 7 | 10 | 8 | 10 | 0 | Interrupted / Low Intake |
| **Total Cumulative** | — | **420** | **203** | **103** | **100** | **87** | **93** | **4** | — |

*All 4 graduated AMM pools in Track 2 (B1 Ords 7, 18, 137; B2 Ord 106) have been verified with 0 vault continuity gaps (`vault_continuity_status = 'verified_continuous'`).*

### 2.2 Intake Resilience Architecture for Batch 4
In `batch-100-03`, upstream PumpPortal WebSocket dropouts rapidly exhausted the default 3-attempt limit within 595 seconds, cutting collection short at 17 attempts. 

To resolve this defect without extending budget ceilings or distorting sampling:
1. **Configurable Reconnection Cap:** Elevated default connection attempts from 3 to 6 (`connection_cap = 6`), allowing transient WebSocket disconnects to recover automatically.
2. **Bounded Exponential Backoff:** Reconnections follow a deterministic bounded exponential backoff schedule ($t_{\text{sleep}} = \min(\text{max\_backoff}, 2^{\text{attempt}+1})$) with a maximum sleep of 30.0s and support for callable/list overrides in automated tests.
3. **Explicit Gap Telemetry:** Every disconnection opens an auditable gap record in the `gaps` table recording `started`, `ended`, `reason`, and the exact `reconnect_backoff_seconds`.
4. **Strict Deadline Preservation:** Backoff sleep duration is strictly truncated by the remaining segment deadline (`state['deadline'] - time.time()`), guaranteeing that segment budgets are never extended past their registered duration.

### 2.3 Integrated Dual-Track Materialization
Rather than relegating barrier-encountering and migrating tokens to unanalyzed partials, Batch 4 will automatically evaluate launches through the dual-track pipeline via `materialize_dual_track_cohort`:
- **Track 1 Benchmark:** Evaluates clean, single-epoch bonding curve tokens with zero barriers and complete scopes through age 246s.
- **Track 2 Piecewise Multi-Epoch Recovery:** Employs the piecewise outcome model (`suite/piecewise_recovery.py` and `suite/pumpswap.py`) to reconstruct tokens with instruction barriers, migration handoffs, and AMM swaps without bridging unverified epochs.
- **Population Disjointness Invariant:** Track 1 and Track 2 mints are verified to be strictly disjoint ($M_{\text{T1}} \cap M_{\text{T2}} = \emptyset$), preserving independent denominators.

---

## 3. Derivation of Hard Operational Resource Ceilings

### 3.1 Hard Ceilings vs. Expected Use Estimates
Historical batches demonstrate that typical empirical consumption is substantially lower than theoretical worst-case limits:
- **Expected Use:** Under typical empirical distributions (average ~2.0–2.8 pages per scope, transient retry rates <1%), expected consumption for 100 attempted launches is approximately **10,000–18,000 credits** and **1,200–2,500 operations**.
- **Worst-Case Hard Ceilings:** To prevent premature halts on high-activity tokens (which exhaust the 8-page pagination limit across all 3 scopes) while providing an immutable barrier against runaway expenditure, hard ceilings are mathematically derived directly from worst-case code execution paths.

### 3.2 Exhaustive Code-Derived Ceilings Table

The ceilings are derived from the parameter bounds in `suite/research_pipeline.py`, `suite/research_run.py`, and `suite/discovery_cohort.py`:
- Candidate cap: $C = 250$ candidates evaluated
- Hints per candidate: $H = 3$ (`HINT_CAP = 3`)
- Attempted launch target: $T = 100$ launches
- Watermark checks: $W = 2$ checkpoints $\times$ 2 calls (`getSlot`, `getBlockTime`)
- Scope coverage: $S = 3$ scopes (`curve`, `curve_ata`, `mint`)
- Page limit per scope: $P = 8$ pages (`page_cap = 8`)
- RPC request retry limit: $R = 2$ attempts (`REQUEST_ATTEMPTS = 2`)
- Discovery segments: $D = 6$ segments $\times$ 6 connection cap $\times$ 2 attempts

| Pipeline Component | Scope / Target Dimension | Multipliers & Retries | Maximum Operations | Unit Cost (credits/op) | Hard Credit Ceiling |
| :--- | :--- | :--- | ---:| ---:| ---:|
| **Candidate Verification** (`getTransaction`) | 250 candidates | 250 candidates $\times$ 3 hints $\times$ 2 retries | **1,500** | 1 | **1,500** |
| **Finality Watermark** (`getSlot` + `getBlockTime`) | 100 assigned launches | 100 launches $\times$ 4 calls $\times$ 2 retries | **800** | 1 | **800** |
| **Detailed History** (`getTransactionsForAddress`) | 100 attempted launches | 100 launches $\times$ 3 scopes $\times$ 8 pages $\times$ 2 retries | **4,800** | 10 | **48,000** |
| **Subtotal Pipeline RPC** | — | — | **7,100** | — | **50,300** |
| **Discovery Operations** (PumpPortal WebSocket) | 6 segments of 1,200s | 6 segments $\times$ 6 connection_cap $\times$ 2 retries | **72** | 0 | **0** |
| **Total Registered Ceilings** | — | — | **7,172** | — | **50,300** |

- **Strict 1:1 Operation and Credit Mapping:** Every single counted RPC operation maps directly to an explicit credit allocation ($1,500 \times 1 + 800 \times 1 + 4,800 \times 10 = 50,300$).
- **Zero-Operation Buffer:** Exactly 0 credits are unallocated or buffered without an associated code path.
- **Fail-Closed Budget Guard:** If cumulative operations reach 7,172 or credit consumption reaches 50,300, the pipeline halts immediately with status `budget_exhausted`.

---

## 4. Intake Calibration & Shortfall Policy

### 4.1 Candidate Intake Calibration (250 Candidates)
Across prior cohorts, candidate yields varied with market activity:
- Batch 1: 182 candidates $\to$ 110 eligible (60.4% yield), reaching 100 attempts at candidate #157.
- Batch 2: 200 candidates $\to$ 86 eligible (43.0% yield), draining all eligible candidates.
- Batch 3: 38 candidates $\to$ 17 eligible (44.7% yield), interrupted by socket disconnects.

Calibrating candidate intake to **250 candidates** provides sufficient runway to enroll 100 detailed-history attempts down to a 40.0% yield threshold.

### 4.2 Explicit Shortfall Acceptance & Zero Replacement
- **Shortfall Accepted as Empirical Data:** If 250 candidates yield fewer than 100 eligible attempts, the intake halts cleanly and the realized count is recorded as a property of the market window.
- **Zero Replacement Policy:** Launches encountering instruction barriers, migrations, or page-cap truncations are strictly preserved in the cohort. Difficult or mutating launches are **NEVER dropped, replaced, or substituted**.
- **No Automatic Extensions:** No secondary batch or diagnostic continuation will be initiated automatically.

---

## 5. Pre-Registered Neutral Hypotheses & Statistical Protocol

All hypotheses are formulated using neutral, falsifiable statistical language. Speculative causal terms ("dumping", "exit liquidity", "developer rug") and binary pass/fail claims are strictly replaced with non-parametric effect sizes, median differences, and bootstrap confidence intervals.

### 5.1 Hypothesis 1 (H1): Activity-Associated Barrier Selection Bias
- **Objective:** Quantify the systematic trade activity differential between tokens that complete the standard single-epoch curve (Track 1) versus tokens that encounter barriers or migrations (Track 2).
- **Statistical Formulation:**
  - Null Hypothesis $H_{1,0}$: The distribution of opening 0–60s trade count and SOL volume is identical between Track 1 benchmark tokens and Track 2 barrier tokens ($P(X_{\text{T2}} > X_{\text{T1}}) = 0.5$, Cliff's $\delta = 0$).
  - Alternative Hypothesis $H_{1,A}$: Tokens encountering barriers exhibit systematically higher opening trade activity than clean single-epoch benchmark tokens ($P(X_{\text{T2}} > X_{\text{T1}}) > 0.5$, Cliff's $\delta > 0$).
- **Estimator & Effect Sizes:**
  - Mann-Whitney U test statistic and two-sided asymptotic / permutation $p$-value.
  - Cliff's $\delta$ effect size with 95% bootstrap confidence interval:
    $$\delta = \frac{2U}{n_1 n_2} - 1$$
  - Median difference in trade count ($\text{trades}_{[0, 60\text{s})}$) and SOL trade volume ($\text{volume\_sol}_{[0, 60\text{s})}$) with 10,000-iteration BCa bootstrap confidence intervals.

### 5.2 Hypothesis 2 (H2): Prior-Buyer Selling (PBS) vs. Generic Secondary Sells
- **Objective:** Disentangle wallets that previously acquired tokens on the bonding curve selling their positions (Prior-Buyer Selling) from general secondary selling pressure, and test their respective associations with post-checkpoint returns.
- **Statistical Formulation:**
  - Null Hypothesis $H_{2,0}$: The Spearman rank correlation between opening Prior-Buyer Selling ratio ($\text{PBS\_ratio} = \frac{\text{PBS\_volume}_{[0, 30\text{s})}}{\text{Buy\_volume}_{[0, 30\text{s})}}$) and subsequent price change ($\Delta P_{30 \to 90}$) is zero ($\rho_s = 0$).
  - Alternative Hypothesis $H_{2,A}$: Opening PBS ratio exhibits a non-zero rank correlation with subsequent price change ($\rho_s \ne 0$).
- **Protocol & Denominators:**
  - Evaluated separately within Track 1 ($N_{\text{T1}}$) and Track 2 ($N_{\text{T2}}$) cohorts; pooling is strictly prohibited.
  - Report Spearman rank correlation $\rho_s$, Cliff's $\delta$ comparing high-PBS ($\ge \text{median}$) versus low-PBS ($< \text{median}$) sub-cohorts, and median return differentials with 95% bootstrap CIs.

### 5.3 Hypothesis 3 (H3): Creator Net Outflows in Active vs. Benchmark Cohorts
- **Objective:** Measure net creator transaction flow (in SOL lamports) during opening intervals ($[0, 30\text{s})$ and $[0, 60\text{s})$) across Track 1 benchmark tokens and Track 2 piecewise recovered tokens.
- **Statistical Formulation:**
  - Null Hypothesis $H_{3,0}$: Creator net flow distribution does not differ between Track 1 benchmark tokens and Track 2 recovered tokens ($F_{\text{T1}}(\text{flow}) = F_{\text{T2}}(\text{flow})$, Cliff's $\delta = 0$).
  - Alternative Hypothesis $H_{3,A}$: Creator net outflow frequency and magnitude differ systematically between active/migrating cohorts and benchmark cohorts (Cliff's $\delta \ne 0$).
- **Reporting Metrics:**
  - Frequency of net negative creator flow ($\text{creator\_flow} < 0$).
  - Two-sample Wilcoxon rank-sum test and Cliff's $\delta$.
  - Median difference in creator net lamports with 95% bootstrap BCa confidence intervals.

### 5.4 Hypothesis 4 (H4): Return Trajectory of Persistent-Flow Tokens (+60s vs. +180s)
- **Objective:** Evaluate whether tokens exhibiting positive net SOL flow in both opening 30-second windows ($[0, 30\text{s})$ and $[30, 60\text{s})$; `positive_flow_in_both_30_second_windows = True`) sustain positive marginal-price trajectories across short (+60s) and long (+180s) post-checkpoint horizons.
- **Statistical Formulation:**
  - Null Hypothesis $H_{4,0}$: Subsequent return distribution from age 60s to 120s ($\Delta P_{60 \to 120}$) and 240s ($\Delta P_{60 \to 240}$) does not differ between persistent-flow tokens ($F_{\text{persist}} = 1$) and non-persistent tokens ($F_{\text{persist}} = 0$) (Cliff's $\delta = 0$, median difference = 0).
  - Alternative Hypothesis $H_{4,A}$: Persistent-flow tokens exhibit distinct subsequent return distributions from baseline (Cliff's $\delta \ne 0$).
- **Reporting Metrics:**
  - Empirical distribution statistics: mean, standard deviation, median, IQR, and proportion with positive return ($\Delta P > 0$).
  - Paired horizon return change: $\Delta P_{60 \to 240} - \Delta P_{60 \to 120}$ using Wilcoxon signed-rank test.
  - Two-sample Wilcoxon rank-sum test and Cliff's $\delta$ with 95% bootstrap CIs comparing $F_{\text{persist}} = 1$ vs. $F_{\text{persist}} = 0$.
  - All return dynamics reported purely descriptively without attributing speculative motives.

---

## 6. Execution Pre-Conditions & Operator Authorization Gate

Before any live execution of `batch-100-04` can take place, the following conditions must be fulfilled:

1. **Explicit Operator Authorization:** Operator must explicitly provide authorization with funding confirmation.
2. **Environment Variable Provisioning:** Verified `HELIUS_API_KEY` present in the execution shell with sufficient provider balance.
3. **Audit Verification:** All offline intake resilience updates, dual-track materialization functions, and unit tests have passed independent verification.
4. **Registration Gate:** Batch registration in `suite/research_run.py` occurs ONLY after operator authorization is granted.

---
*Document registered as the formal pre-registration proposal for `batch-100-04`.*
