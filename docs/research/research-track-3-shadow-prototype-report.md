# Track 3: Prospective Real-Time Shadow Engine Prototype Report (Backlog BL-01)

**Document Reference**: `docs/research/research-track-3-shadow-prototype-report.md`  
**Execution Context**: Strictly Offline Research (0 Provider Calls, 0 Helius Credits Consumed)  
**Model Version**: `shadow-v1.0`  
**Target Backlog Item**: `BL-01` (Track 3 Prospective Real-Time Shadow Engine Prototype)  
**Safety & Governance Status**: Predictive live scoring and automated trading remain strictly prohibited. Prospective shadow evaluation models stream arrival mechanics, transport health, and execution friction offline without live capital or trading.

---

## 1. Executive Summary & Non-Scoring Guarantee

Under research backlog item **BL-01**, we have implemented and offline-validated the **Track 3 Prospective Real-Time Shadow Evaluation Engine** ([`suite/shadow_engine.py`](file:///Users/charafeddine/.gemini/antigravity/scratch/solana-token-research/suite/shadow_engine.py)). The engine bridges the fundamental reality gap between retrospective finalized blockchain histories (Tracks 1 and 2) and live execution realities (Track 3) by modeling:
1. **Monotonic Receipt Clocks & Stream Framing**: Frames carry monotonic client receipt timestamps ($t_{\text{recv}}$), sequence identifiers, and transport health markers rather than relying on retrospective block timestamps ($t_{\text{block}}$).
2. **Strict Decision-Time Snapshot Isolation**: At target checkpoints $t_{\text{cutoff}} = t_{\text{launch\_recv}} + \text{age}$ ($\text{age} \in \{30\text{s}, 60\text{s}\}$), only frames received prior to cutoff ($t_{\text{recv}} \le t_{\text{cutoff}}$) are included. Frames arriving after cutoff are strictly quarantined as late—even if their on-chain block timestamp precedes cutoff—guaranteeing zero lookahead leakage.
3. **Transport Gap & Disconnect Fail-Closed Gating**: Disconnections, sequence gaps, unacknowledged subscriptions, or dropped-frame alerts trigger an immediate `status = 'unavailable'` (`reason = 'transport_gap_or_disconnect_in_window'`). Missing stream data during socket dropouts is never falsely reported as zero trading volume.
4. **Arrival Latency & Transit Jitter Accounting**: Evaluated stream replays across configurable network transit profiles (`0ms` ideal baseline, `250ms`, `500ms`, and `1000–2500ms` transit spikes), measuring empirical feature discrepancy rates and quarantining late-arriving frames.
5. **Quote Freshness & Inclusion Drift Modeling**: Measured marginal bonding curve drift across simulated 1–2 slot inclusion delays ($\Delta t_{\text{slot}} \in \{400\text{ms}, 800\text{ms}\}$), alongside curve price impact and fixed friction hurdle rates.
6. **Isolated Shadow Audit Persistence**: Output records are logged to a dedicated SQLite audit database ([`work/token-research-suite/research/shadow_audit.sqlite`](file:///Users/charafeddine/.gemini/antigravity/scratch/solana-token-research/work/token-research-suite/research/shadow_audit.sqlite)), leaving frozen batch databases (`batch-100-01`, `batch-100-02`, `batch-100-03`, `recovered_piecewise.sqlite`) strictly unmodified.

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
| **Observation Lag** | Evaluated hours post-launch across complete blocks | Evaluated at decision cutoff $t_{\text{cutoff}} = t_{\text{launch\_recv}} + \text{age}$ |
| **Missing Stream Handling** | Pagination fetches all confirmed transactions | Socket drops fail closed (`unavailable`), preventing false zero-activity classification |
| **Execution Latency** | Assumes instantaneous zero-slippage inclusion | Models 1–2 slot inclusion delays ($\Delta t_{\text{slot}} \in \{400\text{ms}, 800\text{ms}\}$) |
| **Pricing Basis** | Infinitesimal marginal curve price ($P = S_{\text{virt}} / T_{\text{virt}}$) | Slippage, liquidity depth, price impact, priority fees, and Jito tips |

---

## 3. Offline Shadow Replay Experiment & Empirical Actuals

The offline shadow replay experiment was executed via [`work/run_shadow_replay.py`](file:///Users/charafeddine/.gemini/antigravity/scratch/solana-token-research/work/run_shadow_replay.py) using exclusively saved local data:
1. **Real Prospective Journal**: `work/prospective-20261105-01/receipt-journal.jsonl` (4 enrolled mints, 25 transport events, including an unprompted heartbeat timeout at $t = 20.08\text{s}$).
2. **Historical Token Replays**: All **203 completed launches** across `batch-100-01` ($100$), `batch-100-02` ($86$), and `batch-100-03` ($17$), encompassing $67$ dormant launches ($0\text{–}2$ trades), $67$ moderate launches ($3\text{–}30$ trades), and $69$ high-velocity launches ($>30$ trades).

### Empirical Results by Profile Across 203 Launches (406 Decision Checkpoints Each)

| Latency / Transport Profile | Total Checkpoints Evaluated | Verified Checkpoints | Unavailable Checkpoints | Feature Discrepancy Rate | Quarantined Late Frames | Mean 400ms Quote Drift | Mean 800ms Quote Drift | Mean Simulated Price Impact |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Profile 1: `0ms` (Ideal Baseline)** | 406 | 406 (100.0%) | 0 (0.0%) | **0 / 406 (0.00%)** | **0** | 0.00 bps | 0.00 bps | 15.11 bps |
| **Profile 2: `250ms` Transit Jitter** | 406 | 406 (100.0%) | 0 (0.0%) | **0 / 406 (0.00%)** | **0** | 72.74 bps | 72.74 bps | 15.05 bps |
| **Profile 3: `500ms` High Jitter** | 406 | 406 (100.0%) | 0 (0.0%) | **0 / 406 (0.00%)** | **0** | 40.47 bps | 72.68 bps | 15.18 bps |
| **Profile 4: `Spike` (1.0–2.5s Latency)** | 406 | 406 (100.0%) | 0 (0.0%) | **56 / 406 (13.79%)** | **629** | 42.83 bps | 58.68 bps | 15.15 bps |
| **Profile 5: `Disconnect` Drop** | 406 | 0 (0.0%) | **406 (100.0%)** | N/A (Gated) | 0 | N/A (Gated) | N/A (Gated) | N/A (Gated) |

### Key Experimental Insights:
1. **Zero Lookahead Isolation Verified**: Under Profile 4 (1.0s–2.5s transit spikes), **629 frames** whose on-chain block timestamps fell within the 30s or 60s window arrived at the client after $t_{\text{cutoff}}$. The engine quarantined every single one, preventing lookahead leakage into prospective decision features and producing a measured $13.79\%$ feature discrepancy rate against retrospective finalized history.
2. **100% Fail-Closed Transport Gating**: When a simulated socket dropout occurred during $[10\text{s}, 20\text{s}]$, **100% of decision checkpoints (406 / 406)** failed closed (`status = 'unavailable'`, `reason = 'transport_gap_or_disconnect_in_window'`). Missing stream data was never misclassified as zero-trade activity.
3. **Real-World Prospective Journal Replay**: Evaluating `work/prospective-20261105-01/receipt-journal.jsonl` confirmed the same fail-closed behavior on live recorded streams. An external heartbeat timeout at $t = 20.08\text{s}$ post-launch correctly gated decision checkpoints at age 30s as `unavailable`, proving resilience against unannounced provider disconnects.
4. **Significant Inclusion Quote Drift**: In active tokens, trades executing during simulated inclusion delays ($\Delta t_{\text{slot}} \in \{400\text{ms}, 800\text{ms}\}$) shifted the fill quote by an average of $+40.47\text{ bps to }+72.74\text{ bps}$ ($+0.40\%\text{ to }+0.73\%$), with individual high-velocity launches experiencing over $+600\text{ bps}$ ($+6.0\%$) quote drift prior to simulated fill.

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
   - Unrecovered partial launches: Exactly **13 launches** (4 migrations, 7 page caps, 2 barriers).
2. **Database Isolation**:
   - All Track 3 shadow outputs are logged to [`work/token-research-suite/research/shadow_audit.sqlite`](file:///Users/charafeddine/.gemini/antigravity/scratch/solana-token-research/work/token-research-suite/research/shadow_audit.sqlite) (containing 2,038 shadow decisions, 3,248 quote drift evaluations, 629 quarantined late frames, and 1,446 transport event logs).
   - Original batch databases (`pipeline.sqlite` in Batches 1, 2, and 3) and `recovered_piecewise.sqlite` remain **strictly immutable**.
3. **Credit & Provider Spending Ceilings**:
   - Exactly **0 provider RPC calls made**, **0 Helius credits consumed**.

---

## 6. Verification & Test Suite Evidence

The entire testing harness was executed offline with 0 provider calls and 0 credits:
```bash
$ .venv/bin/python -m unittest discover -s tests -v
Ran 126 tests in 7.663s
OK
```

Six dedicated regression tests in [`tests/test_shadow_engine.py`](file:///Users/charafeddine/.gemini/antigravity/scratch/solana-token-research/tests/test_shadow_engine.py) affirmatively certify:
1. `test_zero_lookahead_guarantee`: Verifies that a transaction with $t_{\text{block}} = 29\text{s}$ arriving late at $t_{\text{recv}} = 30.2\text{s}$ is quarantined and excluded from the 30s decision snapshot.
2. `test_out_of_order_frame_handling_and_deduplication`: Verifies that out-of-order frames before cutoff are deduplicated and ordered deterministically by `(slot, tx_index, signature)`.
3. `test_disconnect_and_sequence_gap_fail_closed`: Verifies that quiet tokens on healthy sockets yield verified 0-trade features, whereas socket disconnects or sequence gaps produce `status = 'unavailable'`.
4. `test_inclusion_lag_quote_drift`: Verifies that curve trades occurring during 400ms–800ms inclusion lags shift the fill price relative to the decision-time quote.
5. `test_executable_return_and_score_prohibition`: Verifies that `live_scoring` is strictly `False`, no buy score is emitted, and `executable_return_status` remains `unavailable`.
6. `test_cohort_invariants_and_database_isolation`: Verifies that Track 1 ($N = 103$) and Track 2 ($N = 87$) cohorts remain strictly invariant and that the shadow audit database is isolated.
