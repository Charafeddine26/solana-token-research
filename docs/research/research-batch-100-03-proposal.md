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

## 1. Context, Objectives, and Frozen Hypotheses

Following the completion and independent audit of `batch-100-01` ($N = 100$ attempts; 72 completed, 28 partial) and `batch-100-02` ($N = 86$ attempts; 24 completed, 62 partial), cumulative Gate 3 progress stands at **186 / 1,000 attempts completed (18.6%)**.

The offline cross-batch validation report demonstrated that behavioral features exhibit contradictory effect directions across temporal windows (e.g. persistent-flow launches experienced strong negative returns in Batch 1 [-1,157.69 bps] and positive returns in Batch 2 [+2,423.65 bps] at $+60\text{s}$, with both collapsing by $+180\text{s}$). Consequently, **no predictive buying rule, scoring model, or ranking heuristic is pre-registered for Batch 3**.

Instead, Batch 3 is structured as a **controlled population-establishment cohort** to test three structural empirical hypotheses across a third distinct temporal window:

### 1.1 Frozen Hypotheses for `batch-100-03`

1. **Hypothesis 1 (Regime Non-Stationarity):**
   The distribution of token creation activity on Pump is temporally non-stationary and bimodal, alternating between low-velocity, inactive regimes (Batch 1: 54.67% zero-trade inactivity) and high-velocity momentum regimes (Batch 2: 0.00% zero-trade inactivity). Batch 3 will measure inactivity, transaction density, and prior-buyer selling in an evening UTC collection window to test whether regime properties correlate with overall Solana network activity.
2. **Hypothesis 2 (Long-Horizon Transience):**
   Opening positive price momentum ($+60\text{s}$ past checkpoint) is transitory in high-activity launches: by $+180\text{s}$ past checkpoint, net returns are negative on average due to aggressive liquidity extraction by early buyers.
3. **Hypothesis 3 (Replication of Activity-Associated Missingness):**
   On-chain transition barriers and fixed page exhaustion will continue to concentrate significantly in high-activity contracts ($p < 0.05$ under a two-sided Mann-Whitney rank test in the standardized un-truncated window $[0, 30\text{s})$).

---

## 2. Intake Calibration, Shortfall Policy, and Zero Replacement

### 2.1 Candidate Cap Calibration (250 Candidates)
In `batch-100-01`, 182 candidates yielded 110 eligible tokens (60.44% yield), reaching the 100-attempt target within candidate #157. In `batch-100-02`, 200 candidates yielded 86 eligible tokens (43.00% yield), draining all 86 eligible tokens when the 200-candidate cap was hit.

To accommodate lower yield environments without compromising bounded execution, the candidate cap for `batch-100-03` is calibrated to **250 candidates**.

### 2.2 Explicit Shortfall Stipulation
> [!IMPORTANT]  
> **Intake Shortfall Explicitly Permitted:**  
> Evaluating 250 candidates may still yield fewer than 100 eligible attempts. For instance, an observed yield of 35% would produce approximately 87 eligible attempts.
> 
> In strict accordance with protocol rules:
> - Discovery halts immediately when candidate ordinal 250 is reached OR when 100 detailed-history attempts have been enrolled—whichever limit is satisfied first.
> - Any attempt shortfall below 100 is recorded as a natural empirical property of the intake window.
> - **Zero replacement policy:** Partial launches, on-chain transition barriers, and page-capped scopes are strictly preserved in the cohort. Difficult launches are **NEVER dropped, replaced, or substituted**.
> - No automatic secondary batches or limit extensions will be spawned.

---

## 3. Registered Ceilings & Resource Allocations

All proposed limits represent hard platform boundaries derived from observed empirical consumption in Batches 1 and 2:

| Parameter | Proposed Hard Ceiling | Derivation / Rationale |
|---|---:|---|
| **Estimated Provider Credits** | **22,000 credits** | Batch 1 used 7,482; Batch 2 used 8,134. 22,000 provides a 2.7× margin of safety for up to 100 attempts under high transaction density. |
| **Pipeline RPC Operations** | **2,964 operations** | Exactly 2,964 RPC operations allocated to `Pipeline` (30 ops/attempt baseline for 100 attempts). |
| **Discovery Reserved Operations** | **36 operations** | Dedicated reservation for discovery WebSocket connect/reconnect attempts (6 segments × 6 ops). |
| **Total Counted Operations** | **3,000 operations** | Strict 플랫폼 hard ceiling: $2,964 + 36 = 3,000$. |
| **Candidate Evaluation Cap** | **250 candidates** | Hard ceiling on prefix discovery evaluations. |
| **History Attempt Target** | **Up to 100 attempts** | Halts assignment once 100 detailed-history attempts are queued. |
| **Page Cap per Scope** | **8 pages** | Frozen pagination depth across all 3 scopes (`curve`, `curve_ata`, `mint`). |
| **Discovery Segments** | **Up to 6 segments** | Up to six 1,200-second discovery capture segments. |
| **Execution Wall Time** | **3.0 hours (10,800s)** | Bounded runtime deadline; halts work if deadline expires. |
| **Supervised Process Restarts** | **2 restarts** | Hard cap on supervisor process restarts. |
| **Pipeline SQLite Main File** | **700,000,000 bytes (700 MB)** | Sufficient for up to 100 full-history tokens under high transaction density (Batch 2 used 548 MB for 86 tokens). |
| **Discovery Segment Database** | **32,000,000 bytes per segment** | Up to 192,000,000 bytes combined across 6 segments. |
| **Knowledge Index Growth** | **100,000,000 bytes** | Growth ceiling above current size (128,135,168 bytes); total ceiling: **228,135,168 bytes**. |

---

## 4. Collection Timing & Temporal Diversification

To maximize the independence of observational samples:
- `batch-100-01` was captured between 13:39 and 13:57 UTC (quiet European mid-day).
- `batch-100-02` was captured between 14:30 and 14:50 UTC (active European afternoon).
- `batch-100-03` will be scheduled during **evening UTC / US afternoon trading hours** (e.g. 19:00–21:00 UTC).

Actual timestamps will be recorded from on-chain block times and local frame receipt headers.

---

## 5. Frozen Code Checksums & Pre-Registration Fingerprints

The exact pipeline code fingerprints registered for `batch-100-03` are:

```json
{
  "research_run.py": "74fedf5c1de92716255622e9f1d2226d72fa2e2c163e81575667e8b44b46608c",
  "research_pipeline.py": "577bfed5c0f0abc1f0eb6ec15e58687ccbc16ee71dfd59160727c49da0b6f4fc",
  "decode.py": "1a22e80a566abbaeb3d4f4f542b84c7d90c9aa3517029b26b2d25a71de9b3957",
  "rpc.py": "1d6ca9f8ab28351076edfdab7bb7c9d1d979d3c2a00fc5760f103199f8c49692",
  "discovery_cohort.py": "d111240a2ab1dfe79333097ef4012d68ee643a49a7a5708bd8338314ca425064",
  "curve_evidence.py": "e060bb155e88c687dbd8d45ebdff6e0345eef70d56949b9251eb523376b3a038",
  "research_materialize.py": "6c260d44ae4f26ec80a6e09ea1a6b6897aeeab5c8fe927e5cfb98754b0f9459f",
  "prospective.py": "a637a8366f856d80fae6a5d48c70f30b175e47b4a4e518b9cccf6c011c16d791"
}
```

Any modification to these files before execution invalidates the registration.

---

## 6. Authorization Boundary

> [!CAUTION]  
> **Strict Authorization Boundary:**  
> This proposal is purely preparatory. **No provider credits, network calls, or collection jobs are authorized or initiated by this document.**  
> Execution will commence ONLY upon explicit user instruction stating:  
> `I authorize batch-100-03 only under the registered limits.`  
> Strictly zero live trading, token minting, or funding will occur.
