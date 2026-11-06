# Track 3: Prospective Real-Time Shadow Engine Prototype Report (Backlog BL-01)

**Document Reference**: `docs/research/research-track-3-shadow-prototype-report.md`  
**Execution Context**: Strictly Offline Research (0 Provider Calls, 0 Helius Credits Consumed)  
**Model Version**: `shadow-v1.0`  
**Target Backlog Item**: `BL-01` (Track 3 Prospective Real-Time Shadow Engine Prototype — Corrected)  
**Safety & Governance Status**: Predictive live scoring and automated trading remain strictly prohibited. Prospective shadow evaluation models stream arrival mechanics, transport health, and execution friction offline without live capital or trading.

---

## 1. Executive Summary & Non-Scoring Guarantee

Under research backlog item **BL-01**, we have implemented, verified, and audited the **Track 3 Prospective Real-Time Shadow Evaluation Engine** ([`suite/shadow_engine.py`](file:///Users/charafeddine/.gemini/antigravity/scratch/solana-token-research/suite/shadow_engine.py)). The engine bridges the fundamental reality gap between retrospective finalized blockchain histories (Tracks 1 and 2) and live execution realities (Track 3) by modeling:
1. **Monotonic Receipt Clocks & Stream Framing**: Frames carry monotonic client receipt timestamps ($t_{\text{recv}}$), sequence identifiers, and transport health markers rather than relying on retrospective block timestamps ($t_{\text{block}}$).
2. **Strict Decision-Time Snapshot Isolation**: At target checkpoints $t_{\text{cutoff}} = t_{\text{launch\_recv}} + \text{age}$ ($\text{age} \in \{30\text{s}, 60\text{s}\}$), the decision snapshot covers strictly the half-open window $[t_{\text{launch\_recv}}, t_{\text{cutoff}})$ ($t_{\text{recv}} < t_{\text{cutoff}}$). Frames arriving at or after cutoff are strictly quarantined as late if their on-chain event occurred before cutoff ($[0, \text{age})$ on chain), guaranteeing zero lookahead leakage.
3. **Transport Gap, Disconnect, & Unverified Coverage Fail-Closed Gating**: Disconnections, sequence gaps, unacknowledged subscriptions, dropped-frame alerts, or unverified history coverage trigger an immediate `status = 'unavailable'`. Missing stream or coverage data is never converted to zeros; all missing metrics (`trade_count`, `net_lamports`, `discrepancy`, `quote_decision_sol`) remain strictly `None` in memory and `NULL` in SQLite.
4. **Sub-Second Slot Resolution & Arrival Jitter Accounting**: Uses slot progression and intra-slot canonical transaction/event ordering to derive deterministic sub-second on-chain event times ($t_{\text{chain}} \in [0.01, 0.99]$) within each integer `block_time`. Evaluated stream replays across 5 network transit profiles (`0ms` baseline, `250ms`, `500ms`, `spike`, and `disconnect`), measuring empirical feature discrepancy rates and quarantining late-arriving frames without integer quantization boundary artifacts.
5. **Quote Freshness & Inclusion Drift Modeling**: Measures marginal bonding curve price drift during block inclusion delays ($\Delta t_{\text{slot}} \in \{400\text{ms}, 800\text{ms}\}$) using exact verified post-trade virtual reserves, alongside constant-product price impact and fixed friction hurdle rates ($14.01\%$ entry, $28.02\%$ round-trip on $0.05\text{ SOL}$).
6. **Full Cohort Stratification & Isolated Audit Logging**: Strictly stratifies all 203 attempted launches into Track 1 ($N = 103$), Track 2 Recovered ($N = 87$), Track 2 Behavior-Only ($N = 6$), and Unverified Partials ($N = 7$). Output records carry full provenance (`batch`, `track`, `profile`) and are logged to a dedicated SQLite audit database ([`work/token-research-suite/research/shadow_audit.sqlite`](file:///Users/charafeddine/.gemini/antigravity/scratch/solana-token-research/work/token-research-suite/research/shadow_audit.sqlite)), leaving frozen batch databases strictly untouched.

> [!IMPORTANT]
> **Live Scoring and Automated Trading Remain Strictly Prohibited.**  
> Predictive buy scoring is disabled (`live_scoring = False`, `buy_score = None`). Certified executable net returns fail closed (`status = 'unavailable'`, `reason = 'execution_boundary_evidence_missing'`). No automated trade generation, live RPC socket, or capital expenditure has occurred or is authorized.

---

## 2. The Retrospective vs. Prospective Reality Gap

The empirical findings of Tracks 1 and 2 established that retrospective block-order analysis cannot validate real-time execution viability:

```
[ Retrospective Block Pipeline (Tracks 1 & 2) ]
  Block Timestamps (t_block) -> Post-Hoc Pagination -> Zero Jitter -> Theoretical Curve Price (P = S / T)

                                  VS.

[ Prospective Live Execution Pipeline (Track 3) ]
  Monotonic Client Clock (t_recv) -> Transport Health Gating -> Network Transit Jitter (100–500ms)
                                       │
                                       ▼ (t_decision at Cutoff)
                         Quote Freshness & Inclusion Drift
                         (Δt_slot = 400ms–800ms inclusion lag)
                                       │
                                       ▼
                         Execution Friction & MEV Hurdle
                         (Base Fee + Priority Fee + Jito Tip: 14%–28% hurdle)
```

| Dimension | Retrospective Finalized History (Tracks 1 & 2) | Prospective Live Reality (Track 3 Shadow Engine) |
| :--- | :--- | :--- |
| **Timestamp Basis** | Block timestamps ($t_{\text{block}}$) with 1-second quantization | Monotonic client receipt timestamp ($t_{\text{recv}}$) with nanosecond precision |
| **Sub-Second Progression** | Collapsed to identical integer second | Resolved via slot progression ($~400\text{ms}$) and canonical intra-slot ordering |
| **Observation Lag** | Evaluated hours post-launch across complete blocks | Evaluated at decision cutoff $t_{\text{cutoff}} = t_{\text{launch\_recv}} + \text{age}$ |
| **Missing Stream Handling** | Pagination fetches all confirmed transactions | Socket drops fail closed (`unavailable`), preserving missing data as `NULL` / `None` |
| **Execution Latency** | Assumes instantaneous zero-slippage inclusion | Models 1–2 slot inclusion delays ($\Delta t_{\text{slot}} \in \{400\text{ms}, 800\text{ms}\}$) |
| **Pricing Basis** | Infinitesimal marginal curve price ($P = S_{\text{virt}} / T_{\text{virt}}$) | Slippage, liquidity depth, price impact, priority fees, and Jito tips |

---

## 3. Population Stratification & Replay Actuals

### Cohort Stratification Summary (0ms Baseline)

All 203 attempted launches across `batch-100-01` ($100$), `batch-100-02` ($86$), and `batch-100-03` ($17$) were partitioned into explicit cohort populations:

| Cohort Classification | Launches ($N$) | Total Checkpoints (30s & 60s) | Verified Checkpoints | Unavailable Checkpoints | Rationale & Evidence Source |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Track 1 Benchmark Cohort** | **103** | **206** | **206 (100.0%)** | **0 (0.0%)** | Zero-barrier completed benchmark launches from `pipeline.sqlite`. |
| **Track 2 Recovered Active Cohort** | **87** | **174** | **174 (100.0%)** | **0 (0.0%)** | Fully outcome-recovered piecewise launches from `recovered_piecewise.sqlite`. |
| **Track 2 (Behavior-Only Partials)** | **6** | **12** | **12 (100.0%)** | **0 (0.0%)** | Partials with complete 60s behavior coverage (page caps at 95s–215s; B1 Ord 153; B2 Ords 3, 122, 195; B3 Ords 22, 28). |
| **Unverified / Truncated Partials** | **7** | **14** | **1 (7.1%)** | **13 (92.9%)** | Partials lacking 60s behavior coverage (B1 Ords 7, 18, 44, 137; B2 Ords 56, 106, 117). Ord 117 verified at 30s (limit 38s), unavailable at 60s; remaining 6 fail closed at both checkpoints. |
| **Total Population** | **203** | **406** | **393 (96.8%)** | **13 (3.2%)** | Replayed across all 5 transit profiles. |

---

### Empirical Replay Results by Profile (N = 203 Launches, 406 Checkpoints/Profile)

Replayed under 5 distinct transit and transport conditions using sub-second slot progression:

| Profile | Total Checkpoints | Verified Checkpoints | Unavailable Checkpoints | Feature Discrepancy Rate | Quarantined Late Frames | Mean 400ms Quote Drift | Mean 800ms Quote Drift | Mean Simulated Price Impact |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Profile 1: `0ms` (Ideal Baseline)** | 406 | 393 (96.8%) | 13 (3.2%) | **0 / 406 (0.00%)** | **0** | **37.23 bps** | **65.11 bps** | 15.35 bps |
| **Profile 2: `250ms` Transit Jitter** | 406 | 393 (96.8%) | 13 (3.2%) | **33 / 406 (8.13%)** | **288** | **45.62 bps** | **76.56 bps** | 15.34 bps |
| **Profile 3: `500ms` High Jitter** | 406 | 393 (96.8%) | 13 (3.2%) | **45 / 406 (11.08%)** | **388** | **48.71 bps** | **88.53 bps** | 15.32 bps |
| **Profile 4: `Spike` (1.0–2.5s Latency)** | 406 | 393 (96.8%) | 13 (3.2%) | **60 / 406 (14.78%)** | **768** | **60.99 bps** | **107.65 bps** | 15.31 bps |
| **Profile 5: `Disconnect` Drop** | 406 | 0 (0.0%) | **406 (100.0%)** | 0 / 406 (0.00%) | 0 | N/A (Gated) | N/A (Gated) | N/A (Gated) |

### Key Experimental Findings:
1. **Elimination of Boundary Quantization Artifacts**:
   - In earlier iterations lacking sub-second slot progression, integer `block_time` truncation caused `0ms` baseline to show fake $0.00\text{ bps}$ drift and caused `250ms` and `500ms` profiles to show $0$ quarantined frames.
   - Modeling sub-second slot progression ($t_{\text{chain}} \in [0.01, 0.99]$) accurately resolves on-chain activity: under `0ms` baseline, mean quote drift is **37.23 bps** at 400ms (1 slot) and **65.11 bps** at 800ms (2 slots).
   - Under realistic network transit jitter (`250ms`), **288 late frames** are quarantined, generating an **8.13% feature discrepancy rate** ($33 / 406$ checkpoints) where prospective decision-time features diverge from retrospective finalized history.
   - Under severe latency spikes (`1.0–2.5s`), **768 late frames** are quarantined, increasing feature discrepancies to **14.78%** ($60 / 406$ checkpoints).
2. **Missing Data Never Turned Into Zeros**:
   - Under transport disconnection (`Profile 5`) and unverified history coverage (13 checkpoints across the 7 partials), all metrics fail closed (`status = 'unavailable'`).
   - Fields `trade_count`, `net_lamports`, `has_discrepancy`, and `quote_decision_sol` are recorded as `None` (`NULL` in SQLite). Inactive tokens on healthy sockets record verified zero-trade counts (`status = 'verified'`, `trade_count = 0`), strictly preserving the distinction between genuine market dormancy and missing evidence.
3. **Real-World Prospective Journal (`receipt-journal.jsonl`) Ingestion**:
   - Corrected trade kind extraction (`trade_kind`), preserving all **55 buys and 30 sells** across 85 provisional events.
   - Ingested all 7 candidate creation hints and 3 verified launches, matching all 7 JSON-RPC subscription requests to their server-acknowledged subscription IDs.
   - Evaluated 14 decision checkpoints: an external heartbeat timeout at $t = 20.08\text{s}$ post-launch cleanly failed closed at age 30s as `unavailable` (`transport_gap_or_disconnect_in_window`), proving real-time fail-closed resilience.
4. **Quarantined Frame Persistence & Exact Lateness**:
   - `shadow_quarantined_frames` stores exact checkpoint cutoff time ($t_{\text{cutoff}} = t_{\text{launch\_recv}} + \text{age}$), positive lateness past cutoff ($t_{\text{recv}} - t_{\text{cutoff}}$), and network transit delay ($t_{\text{recv}} - t_{\text{chain}}$).
   - `StreamFrame` instances are never mutated in-place across 30s and 60s evaluation checkpoints.

---

## 4. Execution Friction & Market Microstructure Modeling

Prospective evaluation cannot evaluate raw price differences; it must evaluate **achievable net returns** after accounting for fixed execution friction and adverse selection:

### Fixed Friction Hurdle Rates on Small Position Sizes
On Solana bonding curves during launch congestion, inclusion requires:
- Base signature fee: $5,000$ lamports ($0.000005$ SOL)
- Compute budget priority fee: $2,000,000$ lamports ($0.002$ SOL)
- Jito tip auction bribe: $5,000,000$ lamports ($0.005$ SOL)
- **Total Single-Leg Friction**: $7,005,000$ lamports ($0.007005$ SOL)
- **Total Round-Trip Friction (Entry + Exit)**: $14,010,000$ lamports ($0.01401$ SOL)

For a standard small test position of $0.05$ SOL ($50,000,000$ lamports):
$$\text{Entry Hurdle Rate} = \frac{7,005,000}{50,000,000} = 14.01\% \quad (1,401 \text{ bps})$$
$$\text{Round-Trip Hurdle Rate} = \frac{14,010,000}{50,000,000} = 28.02\% \quad (2,802 \text{ bps})$$

### Execution Return Gating
Because prospective shadow evaluation currently lacks verified live execution receipts, compute budget receipts, tip auction fill receipts, and private-key transaction signing, **all certified executable net returns remain strictly gated**:
- `executable_return_status = 'unavailable'` across 100% of decision checkpoints.
- `executable_return_reason = 'execution_boundary_evidence_missing'`.
- `live_scoring = False` and `buy_score = None`.

---

## 5. Formal Invariants & Database Isolation

1. **Cohort Counts Remain Invariant**:
   - **Track 1 Comparable Benchmark**: Exactly **103 launches** ($72$ in B1, $24$ in B2, $7$ in B3).
   - **Track 2 Fully Recovered Cohort**: Exactly **87 launches** ($23$ in B1, $56$ in B2, $8$ in B3).
   - **Track 2 Behavior-Only Partials**: Exactly **6 launches** (Ords 153 in B1; 3, 122, 195 in B2; 22, 28 in B3).
   - **Unverified Partials**: Exactly **7 launches** (Ords 7, 18, 44, 137 in B1; 56, 106, 117 in B2).
2. **Database Isolation**:
   - All Track 3 shadow outputs are logged to [`work/token-research-suite/research/shadow_audit.sqlite`](file:///Users/charafeddine/.gemini/antigravity/scratch/solana-token-research/work/token-research-suite/research/shadow_audit.sqlite) (containing 2,044 shadow decisions, 3,144 quote drift evaluations, 1,444 quarantined late frame records, and 1,453 transport event logs).
   - Original batch databases (`pipeline.sqlite` in Batches 1, 2, and 3) and `recovered_piecewise.sqlite` remain **strictly immutable**.
3. **Credit & Provider Spending Ceilings**:
   - Exactly **0 provider RPC calls made**, **0 Helius credits consumed**.

---

## 6. Verification & Test Suite Evidence

The entire testing harness was executed offline with 0 provider calls and 0 credits:
```bash
$ .venv/bin/python -m unittest discover -s tests -v
Ran 132 tests in 7.774s
OK
```

Twelve dedicated regression tests in [`tests/test_shadow_engine.py`](file:///Users/charafeddine/.gemini/antigravity/scratch/solana-token-research/tests/test_shadow_engine.py) affirmatively certify:
1. `test_zero_lookahead_guarantee`: Verifies that a transaction with $t_{\text{block}} = 29\text{s}$ arriving late at $t_{\text{recv}} = 30.2\text{s}$ is quarantined and excluded from the 30s decision snapshot.
2. `test_out_of_order_frame_handling_and_deduplication`: Verifies that out-of-order frames before cutoff are deduplicated and ordered deterministically by `(slot, tx_index, event_ordinal, signature)`.
3. `test_disconnect_and_sequence_gap_fail_closed`: Verifies that quiet tokens on healthy sockets yield verified 0-trade features, whereas socket disconnects or sequence gaps produce `status = 'unavailable'`.
4. `test_inclusion_lag_quote_drift`: Verifies that curve trades occurring during 400ms–800ms inclusion lags shift the fill price relative to the decision-time quote.
5. `test_executable_return_and_score_prohibition`: Verifies that `live_scoring` is strictly `False`, no buy score is emitted, and `executable_return_status` remains `unavailable`.
6. `test_cohort_invariants_and_database_isolation`: Verifies that Track 1 ($N = 103$) and Track 2 ($N = 87$) cohorts remain strictly invariant and that the shadow audit database is isolated.
7. `test_subsecond_slot_resolution_and_distinct_drifts`: Verifies sub-second event timing derivation and distinct 400ms vs 800ms inclusion lag drift under 0ms baseline.
8. `test_real_prospective_journal_ingestion_and_sells_preservation`: Verifies that `trade_kind` preserves all 30 sells (not coerced to buys), captures hints and verified launches, and matches subscription acknowledgements.
9. `test_missing_data_never_zero_in_engine_and_db`: Verifies that unavailable decisions preserve `None` / `NULL` across all missing metric fields in memory and SQLite.
10. `test_population_stratification_and_fail_closed_partials`: Verifies that unverified partial launches fail closed with `status = 'unavailable'` and proper provenance when coverage is exceeded.
11. `test_quarantined_frame_persistence_and_provenance`: Verifies that `shadow_quarantined_frames` stores exact cutoff times, positive lateness seconds, transit delay seconds, and cohort tags.
12. `test_canonical_reserves_and_exact_virtual_reserves_drift`: Verifies that out-of-order frames do not corrupt decision-time reserves and that inclusion drift applies exact post-trade virtual reserves.
