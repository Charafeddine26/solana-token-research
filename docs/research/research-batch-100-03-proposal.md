# Pre-Registration Proposal & Operational Ceilings: Batch `batch-100-03` (Gate 3)

**Document Type:** Formal Batch Pre-Registration Proposal  
**Status:** Proposal Pending User Authorization (Zero Spending Authorized)  
**Target Cohort:** `batch-100-03` (Third Collection Cohort of Gate 3)  
**Author:** Research Coordinator, Specialist, & Independent Reviewer  
**Date:** 2026-11-05  
**Working Directory:** `solana-token-research`  
**Governing Descriptive Protocol:** [`docs/research/research-batch-100-descriptive-protocol.md`](research-batch-100-descriptive-protocol.md)  
**Cross-Batch Validation Foundation:** [`docs/research/research-cross-batch-validation.md`](research-cross-batch-validation.md)  

---

## 1. Context, Cross-Batch Findings, and Scoring Prohibition

Following the completion and independent audit of `batch-100-01` ($N = 100$ attempts; 72 complete, 28 partial) and `batch-100-02` ($N = 86$ attempts; 24 complete, 62 partial), cumulative Gate 3 progress stands at **186 / 1,000 attempts completed (18.6%)**.

### 1.1 Visible Finding: Predictive Scoring Remains Strictly Disabled
The offline cross-batch validation report across the 96 comparable zero-barrier launches ($N_1 = 72$ from Batch 1; $N_2 = 24$ from Batch 2) established:
- **No Stable Candidate Feature:** None of the five preregistered features (participation, persistent flow, concentration $\ge 80\%$, prior-buyer selling, creator activity) maintained a consistent directional effect across temporal windows. All five reversed sign between Batch 1 and Batch 2.
- **Directional Reversal on Persistent Flow:** At age 60s $+60\text{s}$, persistent flow yielded **-1,157.69 bps** in Batch 1 vs **+2,423.65 bps** in Batch 2. Pooling the cohorts into a single claimed signal is rejected because it creates a misleading synthetic artifact (+831.96 bps) that masks fundamental regime divergence.
- **Prohibition on Predictive Scoring:** **No predictive buying rule, scoring model, rank ordering, or automated execution trigger is registered, created, or displayed.** Batch 3 is strictly structured as an empirical observation and validation cohort, not an alpha-generation run.

---

## 2. Derivation of Hard Resource Ceilings from Worst-Case Code Path

### 2.1 Distinction Between Expected-Use Estimates and True Hard Caps
The previously discussed figures of **22,000 credits and 3,000 operations** represent **expected-use projections** under typical empirical conditions (where >90% of tokens terminate in $\le 2$ pages and retry rates are near zero). They are **not enforceable worst-case hard caps**.

In a high-activity cohort where all 100 attempted tokens exhaust the 8-page limit across all 3 scopes, history collection alone requires:
$$\text{History Requests} = 100 \text{ tokens} \times 3 \text{ scopes} \times 8 \text{ pages} = 2,400 \text{ requests}$$
At 10 credits per `getTransactionsForAddress` request, history pagination alone consumes **24,000 credits**—already exceeding a 22,000-credit cap before accounting for verification, watermarks, retries, or discovery. An artificially small ceiling would cause premature `budget_exhausted` halts on active tokens, inducing severe activity selection bias.

Therefore, this proposal registers the **true worst-case hard ceiling** derived directly from the pipeline implementation (`suite/research_pipeline.py`, `suite/research_run.py`, `suite/rpc.py`).

### 2.2 Exhaustive Worst-Case Derivation

The hard ceilings are derived from the actual code parameters: `candidates = 250`, `target = 100`, `page_cap = 8`, `REQUEST_ATTEMPTS = 2`, `WATERMARK_TRIES = 2`, and `segments = 6`:

| Pipeline Component | Scope / Target Dimension | Mathematical Multipliers & Retries | Maximum Operations | Unit Cost (credits/op) | Hard Credit Ceiling |
|---|---|---|---:|---:|---:|
| **Candidate Verification** (`getTransaction`) | 250 candidates evaluated | Up to 3 hints evaluated per candidate (`HINT_CAP = 3`), up to 2 attempts per request (`REQUEST_ATTEMPTS = 2`) | **1,500** | 1 | **1,500** |
| **Finality Watermark** (`getSlot` + `getBlockTime`) | 100 assigned launches | 2 calls (`getSlot` + `getBlockTime`) × 2 checkpoints (`WATERMARK_TRIES = 2`) × 2 attempts (`REQUEST_ATTEMPTS = 2`) | **800** | 1 | **800** |
| **Detailed History** (`getTransactionsForAddress`) | 100 attempted launches | 3 scopes (`curve`, `curve_ata`, `mint`) × 8 pages (`page_cap = 8`) × 2 attempts (`REQUEST_ATTEMPTS = 2`) | **4,800** | 10 | **48,000** |
| **Subtotal Pipeline RPC** | — | — | **7,100** | — | **50,300** |
| **Discovery Operations** (PumpPortal WebSocket) | 6 segments of 1,200s | `segments (6) × ATTEMPTS (3) × 2` | **36** | 0 | **0** |
| **Total Registered Ceilings** | — | — | **7,136** | — | **50,300** |

- **Strict 1:1 Operation and Credit Accounting:** Every single counted pipeline RPC operation (7,100) maps directly to an explicit credit allocation ($1,500 \times 1 + 800 \times 1 + 4,800 \times 10 = 50,300$). The zero-operation credit buffer is exactly 0.
- **Expected-Use Projection (for context):** Under observed empirical distributions (where tokens average ~2.5 pages/scope and transient retries occur on <1% of requests), expected consumption is approximately **10,000–18,000 credits** and **1,200–2,500 operations**. The hard ceiling of 50,300 credits / 7,136 operations is the mathematically provable platform barrier that guarantees the batch will not truncate active contracts due to budget exhaustion.

---

## 3. Intake Calibration, Shortfall Policy, and Zero Replacement

### 3.1 Candidate Cap Calibration (250 Candidates)
In `batch-100-01`, 182 candidates yielded 110 eligible tokens (60.44% yield), reaching 100 attempts at candidate #157. In `batch-100-02`, 200 candidates yielded 86 eligible tokens (43.00% yield), draining all 86 eligible tokens when candidate #200 was reached.

To accommodate lower yield environments without extending limits or introducing bias, the candidate cap is calibrated to **250 candidates**.

### 3.2 Explicit Shortfall Stipulation
> [!IMPORTANT]  
> **Intake Shortfall Explicitly Permitted:**  
> Evaluating 250 candidates may yield fewer than 100 eligible attempts (e.g. a 35% yield produces 87 eligible attempts).
> 
> In accordance with the protocol:
> - Discovery halts immediately upon reaching candidate ordinal 250 OR upon enrolling 100 detailed-history attempts—whichever limit is satisfied first.
> - Any attempt shortfall below 100 is accepted and reported as an empirical intake property.
> - **Zero replacement policy:** Partial launches, instruction barriers, and page-capped scopes are strictly preserved in the cohort. Difficult launches are **NEVER dropped, replaced, or substituted**.
> - No automatic secondary batches, diagnostic extensions, or supplemental continuations will be initiated.

---

## 4. Pre-Registered Empirical Hypotheses

### 4.1 Hypothesis 1 (H1): Pre-Defined Interaction Test (Temporal Window × Persistent Inflow)
- **Research Question:** Does the marginal-price outcome following opening persistent inflow at age 60s $+60\text{s}$ ($\Delta P_{60 \to 120}$) vary systematically across temporal collection windows?
- **Pre-defined Estimator:** Two-way interaction regression model estimated on the zero-barrier comparable cohort:
  $$Y_i = \beta_0 + \beta_1 \cdot F_{\text{persist}, i} + \sum_{k=2}^3 \gamma_k \cdot W_{k, i} + \sum_{k=2}^3 \delta_k \cdot (F_{\text{persist}, i} \times W_{k, i}) + \varepsilon_i$$
  where:
  - $Y_i$: Marginal-price percentage change in basis points from age 60s to age 120s ($\Delta P_{60 \to 120}$).
  - $F_{\text{persist}, i} \in \{0, 1\}$: Binary indicator for persistent inflow, defined strictly as $\text{net\_lamports}_{[0, 30\text{s})} > 0$ and $\text{net\_lamports}_{[30, 60\text{s})} > 0$.
  - $W_{k, i} \in \{0, 1\}$: Indicator for collection cohort $k$ (with Batch 1 as reference window; Batch 2 = European afternoon; Batch 3 = evening UTC).
  - $\delta_k$: Interaction coefficient capturing the differential effect of persistent flow in cohort $k$ relative to Batch 1.
  - Pairwise difference-in-differences estimator:
    $$\hat{\theta}_{j, k} = \left(\bar{Y}_{F=1, W=j} - \bar{Y}_{F=0, W=j}\right) - \left(\bar{Y}_{F=1, W=k} - \bar{Y}_{F=0, W=k}\right)$$
- **Eligible Denominator:** Strictly restricted to the zero-barrier, comparable-complete cohort with terminal history across all 3 scopes through age 246s, verified behavioral features at age 30s and 60s, and valid price outcomes. Early mutating barrier launches ($[0, 30\text{s})$) are strictly excluded from the estimator denominator.
- **Uncertainty Treatment:** Report heteroskedasticity-consistent standard errors (HC3) and 95% confidence intervals. Because persistent-flow counts are small in individual cohorts ($N_1 = 4, N_2 = 5$), report exact non-parametric permutation test $p$-values (permuting cohort labels across persistent launches) and 10,000-iteration BCa bootstrap confidence intervals.

### 4.2 Hypothesis 2 (H2): Horizon Outcome Comparison ($+60\text{s}$ vs $+180\text{s}$ Post-Checkpoint)
- **Objective:** Report and compare the marginal-price outcome distributions at the short horizon ($+60\text{s}$, age 120s) and long horizon ($+180\text{s}$, age 240s) following the age-60 checkpoint.
- **Reporting Protocol:** For both persistent inflow ($F_{\text{persist}} = 1$) and non-persistent baseline ($F_{\text{persist}} = 0$), report:
  - $\Delta P_{60 \to 120}$: mean, median, standard deviation, interquartile range (IQR), and percentage of contracts with $\Delta P > 0$.
  - $\Delta P_{60 \to 240}$: mean, median, standard deviation, interquartile range (IQR), and percentage of contracts with $\Delta P > 0$.
  - Paired horizon return change: $\Delta P_{60 \to 240} - \Delta P_{60 \to 120}$.
- **Neutral Language & Absence of Causal Claims:** Return profiles across horizons will be reported strictly as empirical distributions. The report will strictly abstain from asserting speculative causal explanations (such as "aggressive liquidity extraction", "developer dumping", or "buyer exhaustion") as explanatory mechanisms.

### 4.3 Hypothesis 3 (H3): Association of On-Chain Missingness with Opening Activity
- **Objective:** Evaluate whether contracts with missing terminal coverage (due to instruction barriers or page cap exhaustion) differ systematically in opening activity from contracts achieving complete terminal coverage.
- **Primary Evidence Window:** Standardized un-truncated observation window $[0, 30\text{s})$, where all participating contracts have identical, un-truncated observation duration regardless of later barrier or cap occurrence.
- **Effect Sizes and Confidence Intervals:** Replace binary $p < 0.05$ pass/fail thresholds with quantitative effect size reporting:
  - Median difference in transaction count: $\Delta \text{Median} = \text{Median}_{\text{partial}} - \text{Median}_{\text{complete}}$.
  - Cliff's delta ($\delta$) and rank-biserial correlation ($r = 1 - \frac{2U}{n_{\text{complete}} n_{\text{partial}}}$) measuring distribution separation.
  - Non-parametric 95% bootstrap confidence intervals (10,000 resamples) for median differences, Cliff's delta, and rank-biserial correlations.
- **Eligibility Counts and Exclusions Reporting:**
  - Full accounting of the enrolled population ($N_{\text{attempted}}$).
  - Count of complete zero-barrier launches ($N_{\text{complete}}$).
  - Count of partial launches ($N_{\text{partial}}$), disaggregated by reason:
    - Mutating instruction barriers in $[0, 30\text{s})$ ($N_{\text{barrier}, <30\text{s}}$).
    - Mutating instruction barriers in $[30, 246\text{s})$ ($N_{\text{barrier}, \ge 30\text{s}}$).
    - Fixed 8-page scope cap exhaustion ($N_{\text{page\_cap}}$).
  - Explicit itemization of exclusions from the standardized comparison (e.g. contracts with missing finalized timestamps).

---

## 5. Storage, Runtime, and Supervision Ceilings

| Parameter | Registered Limit | Enforcement Mechanism |
|---|---:|---|
| **Pipeline SQLite Database (`pipeline.sqlite`)** | **1,000,000,000 bytes (1.0 GB)** | Enforced via `PRAGMA max_page_count` on SQLite database |
| **Discovery Segment Database (`discovery-*.sqlite`)** | **32,000,000 bytes per segment** | Enforced via `PRAGMA max_page_count` (max 192 MB across 6 segments) |
| **Knowledge Index Growth (`knowledge.sqlite`)** | **+100,000,000 bytes (+100 MB)** | Growth ceiling above current size (128,135,168 bytes); total ceiling: **228,135,168 bytes** |
| **Execution Wall Time** | **14,400 seconds (4.0 hours)** | Supervisor process deadline (`deadline` marker) |
| **Supervised Process Restarts** | **2 restarts** | Hard cap on supervisor process crash restarts |
| **Discovery Segments** | **Up to 6 segments of 1,200s** | Max 2.0 hours total capture duration |

---

## 6. Collection Timing & Temporal Diversification

To maximize the independence of observational samples:
- `batch-100-01` was captured between 13:39 and 13:57 UTC (quiet European mid-day).
- `batch-100-02` was captured between 14:30 and 14:50 UTC (active European afternoon).
- `batch-100-03` will be scheduled during **evening UTC / US afternoon trading hours** (e.g. 19:00–22:00 UTC).

Actual timestamps will be recorded from on-chain block times and local frame receipt headers.

---

## 7. Frozen Code Checksums & Pre-Registration Fingerprints

The exact pipeline code fingerprints registered for `batch-100-03` are:

```json
{
  "research_run.py": "74fedf5c1de92716255622e9f1d2226d72fa2e2c163e81575667e8b44b46608c",
  "research_pipeline.py": "577bfed5c0f0abc1f0eb6ec15e58687ccbc16ee71dfd59160727c49da0b6f4fc",
  "research_materialize.py": "6c260d44ae4f26ec80a6e09ea1a6b6897aeeab5c8fe927e5cfb98754b0f9459f",
  "curve_evidence.py": "e060bb155e88c687dbd8d45ebdff6e0345eef70d56949b9251eb523376b3a038",
  "decode.py": "1a22e80a566abbaeb3d4f4f542b84c7d90c9aa3517029b26b2d25a71de9b3957",
  "discovery_cohort.py": "d111240a2ab1dfe79333097ef4012d68ee643a49a7a5708bd8338314ca425064",
  "prospective.py": "a637a8366f856d80fae6a5d48c70f30b175e47b4a4e518b9cccf6c011c16d791",
  "rpc.py": "1d6ca9f8ab28351076edfdab7bb7c9d1d979d3c2a00fc5760f103199f8c49692"
}
```

Any modification to these files before execution invalidates the registration.

---

## 8. Exact Authorization Request

> [!CAUTION]  
> **Strict Authorization Boundary:**  
> This proposal is purely preparatory. **No provider credits, network calls, or collection jobs are authorized or initiated by this document.**  
>
> When ready to authorize `batch-100-03`, send the exact command:  
> ```text
> I authorize batch-100-03 only:
> - 50,300 estimated Helius credits
> - 7,136 total operations, including 36 discovery reservations and 7,100 pipeline RPC operations
> - Up to 250 candidates and 100 detailed-history attempts
> - Up to six 20-minute discovery segments
> - Eight pages per scope
> - Four-hour overall deadline
> - 1.0 GB pipeline database, 32 MB per discovery segment, and 100 MB knowledge-index growth
> ```
> Strictly zero live trading, token minting, or funding will occur.
