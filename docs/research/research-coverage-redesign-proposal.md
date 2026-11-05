# Research Coverage Redesign Proposal: Preserving Information from Active, Migrated, and Barrier-Containing Launches

**Document Type:** Strategic Research & Architecture Proposal  
**Status:** Architecture Proposal (Strictly Offline; Zero Provider Spending Authorized)  
**Author:** Research Coordinator, Specialist, & Independent Reviewer  
**Date:** 2026-11-05  
**Governing Context:** Gate 3 Completion of Batches 1, 2, and 3 (203 attempts total)  

---

## 1. Executive Summary & Problem Diagnosis

Across the first three collection cohorts of Gate 3 (`batch-100-01`, `batch-100-02`, and `batch-100-03`), the research suite attempted detailed transaction histories for **203 token launches**.

A fundamental structural defect in the research design has emerged from the empirical evidence:

### 1.1 The Selection Bias Paradox
Under the current single-epoch, fail-closed constant-product pipeline design:
- Any non-standard mutating instruction (external program reference, migration to Raydium/PumpSwap, curve account extension, fee instruction) immediately breaks the curve epoch and classifies the launch as `partial`.
- Fixed pagination limits (`page_cap = 8`, up to 800 transactions per scope) truncate high-frequency contracts.

Across the 203 attempted launches:
- **103 launches (50.7%)** achieved complete zero-barrier coverage.
- **100 launches (49.3%)** were censored into `partial` status (28 in Batch 1, 62 in Batch 2, 10 in Batch 3).

The primary standardized $[0, 30\text{s})$ missingness analysis across all three cohorts confirmed that **missingness is overwhelmingly concentrated in the most active contracts**:
- Complete launches had median opening transaction counts of **0 to 4 trades**.
- Partial launches had median opening transaction counts of **115 to 188 trades** (Cliff's $\delta = 0.8857, p < 0.01$).

> [!CAUTION]  
> **Core Architectural Defect:**  
> By treating any mutating instruction, migration event, or high transaction volume as a failure condition that excludes contracts from feature and outcome analysis, the current pipeline **systematically excludes the most active, liquid, and economically significant segment of the market**.
> 
> The "completed" cohort is an artificial survivor sample heavily enriched for quiet, low-velocity, or immediately abandoned tokens. Continuing to collect cohorts under the existing single-epoch fail-closed architecture will merely reproduce this selection bias.
> 
> To establish defensible scientific knowledge, the architecture must **preserve information from active, migrated, and barrier-containing launches instead of repeatedly discarding them**.

---

## 2. Three Decoupled Research Tracks

To address this defect without compromising mathematical rigor or mixing fundamentally different market regimes, we propose dividing future research into **three distinct, decoupled tracks**:

```
                               ┌─────────────────────────────────────────────────────────┐
                               │ 203 Attempted Launches Across Batches 1, 2, and 3       │
                               └────────────────────────────┬────────────────────────────┘
                                                            │
         ┌──────────────────────────────────────────────────┼──────────────────────────────────────────────────┐
         │                                                  │                                                  │
         ▼                                                  ▼                                                  ▼
┌─────────────────────────────────┐        ┌─────────────────────────────────┐        ┌─────────────────────────────────┐
│ Track 1: Standard Pump Curves   │        │ Track 2: Active / Migrated AMM  │        │ Track 3: Prospective Live Data  │
│ - 103 zero-barrier completions  │        │ - 100 partial / active launches │        │ - Real-time stream receipts     │
│ - Pure constant-product (k=x*y) │        │ - Multi-epoch reserve tracking  │        │ - Prospective decision arrivals │
│ - Baseline quiet-regime modeling│        │ - Raydium / PumpSwap decoders   │        │ - Network latency & fee auctions│
│ - Frozen benchmark cohort       │        │ - Continuous pagination engine  │        │ - Pre-requisite for live scoring│
└─────────────────────────────────┘        └─────────────────────────────────┘        └─────────────────────────────────┘
```

---

## 3. Track 1: Standard Pump Curve Launches with Complete Coverage

### 3.1 Objective & Scope
Track 1 preserves the existing, verified methodology as a clean benchmark. It isolates tokens that trade exclusively on the standard Pump bonding curve without external program mutations, creator modifications, or migration during their opening 246 seconds.

### 3.2 Methodology & Standards
- **Mathematical Invariant:** Pure constant-product virtual reserve invariant ($k = x \cdot y$).
- **Fail-Closed Guarantee:** Any unexpected state mutation immediately breaks epoch.
- **Population:** The existing **103 comparable complete launches** ($N_1 = 72, N_2 = 24, N_3 = 7$) serve as the frozen retrospective benchmark.
- **Role in Research:** Provides an unambiguous baseline measuring how tokens behave when uninfluenced by migration, external liquidity pools, or advanced routing.

---

## 4. Track 2: Active, Migrated, and Barrier Launches (Dedicated Decoders & Models)

### 4.1 Objective & Scope
Track 2 is the primary architectural innovation of this redesign. Its objective is to recover and model the **100 partial launches** (and future active launches) that were previously discarded due to barriers or page exhaustion.

### 4.2 Engineering Architecture

#### 4.2.1 Multi-Epoch Piecewise Trajectory Modeling
- Instead of treating an external mutating transaction as an unrecoverable failure, the state tracker transitions into a **new modeled epoch**:
  - **Epoch 0 (Initial Bonding Curve):** Tracked via standard Pump virtual reserves from creation until the first mutating event ($t_{\text{barrier}}$).
  - **Epoch Transition:** The mutating transaction is parsed for on-chain balance deltas (`preBalances`, `postBalances`, `preTokenBalances`, `postTokenBalances`). The exact reserve shift is calculated and recorded as an epoch boundary.
  - **Epoch 1 (Post-Barrier / Migrated State):** Constant-product or AMM invariants resume from the newly verified post-barrier balance anchors.

#### 4.2.2 Raydium & PumpSwap Migration Decoders
Active tokens frequently migrate liquidity to decentralized exchanges (Raydium CPMM or PumpSwap) within the first 60–240 seconds:
- **Migration Event Detection:** Detect migration signatures (`migrate`, `initialize2`, liquidity pool funding).
- **Pool State Tracking:** Reconstruct the newly created AMM pool account (pair vault balances, base/quote token reserves, LP mint supply).
- **Post-Migration Swap Decoding:** Parse Raydium swap instructions (`SwapBaseIn`, `SwapBaseOut`) to maintain continuous reserve and marginal-price tracking past the migration event.

#### 4.2.3 Continuous Chunked Pagination Engine
- Replace fixed 8-page caps with **bounded continuous pagination**:
  - Scopes that hit an 8-page boundary persist their continuation tokens (`next_cursor`).
  - Active launches are paginated in durable chunks until the target horizon ($t = 246\text{s}$) is reached, rather than truncating at 800 transactions.
  - Per-contract storage caps and explicit request allowances prevent individual runaway contracts from exhausting shared batch budgets.

#### 4.2.4 Execution & Priority Fee Modeling
- Real-world active launches cannot be evaluated using theoretical zero-fee marginal prices.
- Track 2 will incorporate observed on-chain execution costs:
  - Base signature fees (5,000 lamports).
  - Priority fees (Compute Budget `SetComputeUnitPrice`).
  - Jito validator tips and bribe transfers.

---

## 5. Track 3: Prospective Live Decision-Time Data for Future Scoring

### 5.1 Objective & Scope
Track 3 establishes the empirical bridge between retrospective blockchain histories and real-time algorithmic decision-making.

### 5.2 Mandatory Separation: Blockchain Time vs. Decision Time
Retrospective block timestamps ($t_{\text{block}}$) mask critical real-time execution constraints:
1. **Gossip & RPC Latency:** A transaction finalized at slot $S$ and block time $T$ is not visible to an off-chain decision engine until $T + \Delta t_{\text{network}}$.
2. **Validator Reordering & Jitter:** Transactions within a block are ordered by the leader/validator, not by external arrival time.
3. **Mempool Invisibility:** State changes cannot be acted upon until confirmed receipts arrive.

### 5.3 Protocol Requirements Before Any Live Scoring
> [!IMPORTANT]  
> **Strict Pre-Requisite for Live Scoring:**  
> In accordance with findings across all 203 launches, **no predictive buying rule, score, or execution trigger may be evaluated or deployed until Track 3 prospective infrastructure is verified**:
> 1. Ingest live tick streams (trade frames, WebSocket receipts, block arrival delays) with microsecond local receipt timestamps (`received_at`).
> 2. Enforce strict point-in-time feature evaluation: feature inputs for a decision at time $t$ must only use information with $\text{receipt\_timestamp} \le t$.
> 3. Measure real-world execution delay: time elapsed between signal trigger, transaction signing, block inclusion, and confirmation.

---

## 6. Implementation Roadmap & Milestones

| Milestone | Phase | Description | Spending Authorized? |
|---|---|---|:---:|
| **M1: Architecture Review** | Immediate | Review and align on Track 1, 2, and 3 specifications. | **No ($0.00)** |
| **M2: Track 2 Decoder Development** | Offline | Implement multi-epoch reserve transitions, balance-anchor resets, and migration event parsers in `suite/decode.py`. | **No ($0.00)** |
| **M3: Adversarial Replay Testing** | Offline | Replay the 100 archived partial launches from Batches 1, 2, and 3 through the multi-epoch engine. Verify recovered coverage. | **No ($0.00)** |
| **M4: Track 3 Prospective Harness** | Offline | Build the real-time latency and receipt-ordering measurement framework. | **No ($0.00)** |
| **M5: Calibrated Bounded Collection** | Future Live | Present formal authorization request for next live batch under the redesigned coverage model. | **Requires User Approval** |

---

## 7. Status & Commitments

- **Zero Provider Spending:** This redesign proposal is entirely offline and architectural. No provider credits or network requests are consumed.
- **Preservation of Existing State:** Batches 1, 2, and 3, the frozen pilot, and all 100 partial case databases remain immutable and frozen.
- **Predictive Scoring Prohibition:** No buying score or execution rule will be created until Track 2 and Track 3 are operational and independently audited.
