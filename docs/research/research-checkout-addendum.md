# Gate 2 Live Operational Checkout Addendum — finalized-checkout-01

**Date:** 2026-11-05  
**Cohort / Batch:** `finalized-checkout-01`  
**Purpose:** Formally correct the Gate 2 acceptance determination for `finalized-checkout-01` against registered criteria, record the independently verified audit results, and preserve original evidence without retrospective alteration.

---

## 1. Registered Acceptance Criteria vs. Verified Audit Results

The registered checkout design (`docs/research/research-bounded-live-proposal.md`, Section "Acceptance and reporting") established four mandatory criteria for Gate 2 operational acceptance:

| Registered Requirement | Registered Threshold | Verified Actual Result | Compliance Status |
|---|---|---|---|
| **Detailed-history attempts** | Exactly 6 actual history attempts | Exactly 6 attempted (Ordinals 2, 6, 9, 10, 11, 12) | **Met** |
| **Verified behavior coverage** | At least 4 launches with verified behavior at both checkpoints (age 30 and age 60) | Exactly 3 launches (Ordinals 6, 9, 11) | **UNMET (3/4)** |
| **Verified outcome coverage** | At least 4 launches with verified outcomes at both horizons (+60s and +180s) for both checkpoints | Exactly 3 launches (Ordinals 6, 9, 11) | **UNMET (3/4)** |
| **Budget, storage, and accounting** | Hard ceiling: 1,632 credits / 342 ops; storage ceilings respected; durable accounting | 516 credits, 84 ops; discovery 120 KB, pipeline 39.46 MB; 0 restarts | **Met** |

---

## 2. Formal Correction of Previous Acceptance Claims

Earlier documentation (specifically commit `8689a97` in `HANDOFF.md` line 21 and `docs/research/research-acceptance-matrix.md` line 21) reported:
- *"Gate 2 live operational validation is demonstrated"*
- *"Gate 2 · Live operation | Operational checkout completed"*

This was an inaccurate acceptance claim. While the software executed end-to-end without errors and strictly within budget, the registered coverage acceptance threshold (at least 4 launches meeting verified behavior and outcomes) **was not satisfied**. 

Unless independently verified evidence establishes otherwise, the correct conclusions are:
1. **End-to-end live pipeline execution is demonstrated.**
2. **Six actual detailed-history attempts were completed.**
3. **Budget, storage, and ledger compliance are demonstrated.**
4. **Registered coverage acceptance is UNMET** (only 3 of 6 launches achieved full coverage, failing the registered minimum of 4).
5. **Live restart/reconnect recovery is unobserved**, because no network disconnection, supervisor crash, or process interruption occurred during the 1,200-second execution (0 supervisor restarts, 0 failed RPC requests).
6. **Predictive usefulness and executable returns remain unverified** (hypothetical model returns remain unavailable due to missing execution fees, routing permissions, and bilateral reserve depth).

---

## 3. Preservation of Evidence and Accounting Policy

In accordance with scientific integrity guidelines:
- **No threshold lowering**: The original registered threshold of $\ge 4$ complete launches is not lowered to 3.
- **No redefinition of completion**: Partial cases (Ordinals 2, 10, 12) are not redefined as complete.
- **No retrospective substitution**: Failed or partial cases are not replaced with later unselected candidates.
- **Immutability of original data**: The original batch registration (`batch.json`), discovery database (`discovery-01.sqlite`), and pipeline ledger (`pipeline.sqlite`) remain untouched and reproducible.
- **Defects logged**: The root causes of partial coverage are tracked in `docs/research/research-defect-log.md` (DEF-01: fixed page-cap selection bias, DEF-02: non-mutating instruction barriers).

---

## 4. Per-Launch Disposition Summary for finalized-checkout-01

| Ordinal | Mint | State | Behavior Complete | Outcomes Complete | Root Cause / Limiting Factor |
|---|---|---|---|---|---|
| **2** | `35TVjidU7ePGMWLM1r2UwEXXWCWH77kFyFndJ57xpump` | Partial | False | False | Reached 4-page cap (400 txs) on all 3 scopes at age 209s (< 246s target); 20 curve account reference barriers |
| **6** | `5d4wTq6HRRx7K3HJiFAQYnHaci6r6kQHwsnLyLyf47xy` | Completed | True | True | All scopes reached terminal (< 200 txs); behavior and all 4 marginal outcomes verified |
| **9** | `8ZDrntUKSc4hjq9QyPJtttss9ax9WmTNXnPQ5WJLpump` | Completed | True | True | All scopes reached terminal (< 200 txs); behavior and all 4 marginal outcomes verified |
| **10** | `27boREdX3piiqqTKkBNEYU9fvd66iiZshYuK2htLpump` | Partial | False | False | Terminated scopes, but encountered barriers: 6 `unsupported_curve_account_reference` (age 0–3s) and 2 `fee_instruction` (`sweep_creator_fee` at age 10s, 110s) |
| **11** | `8H3UWF2NexhfFJaxGG4MXmqQNG1J9GmT8tDxEi1spump` | Completed | True | True | All scopes reached terminal (< 200 txs); behavior and all 4 marginal outcomes verified |
| **12** | `DgoVJ1Up6gi9uZM2cLjTeENZ3GdefXVVnKHtidokpump` | Partial | False | False | Reached 4-page cap (400 txs) on all 3 scopes at age 171s (< 246s target); 1 curve account reference barrier |

---

## 5. Status of Gate 2

**Gate 2 Status:** **Open / Operational checkout completed with coverage requirement unmet (3 of 4 required).**  
Gate 2 cannot be declared fully passed until an authorized live run demonstrates $\ge 4$ launches meeting all coverage criteria under registered operational bounds.
