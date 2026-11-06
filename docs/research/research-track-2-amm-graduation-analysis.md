# Track 2: Deepened Post-Graduation AMM Token Flow Analysis (Backlog BL-02)

**Document Reference**: `docs/research/research-track-2-amm-graduation-analysis.md`  
**Execution Context**: Strictly Offline Research (0 Provider Calls, 0 Helius Credits Consumed)  
**Model Version**: `piecewise-v1.0`  
**Target Backlog Item**: `BL-02` (Deepen Track 2 Post-Graduation AMM Token Flow Analysis)  
**Safety & Governance Status**: Predictive live scoring and automated trading remain strictly prohibited. Retrospective piecewise recovery models historical finalized on-chain state only.

---

## 1. Executive Summary & Research Scope

Under research backlog item **BL-02**, we have deepened the Track 2 piecewise multi-epoch recovery architecture ([`suite/piecewise_recovery.py`](file:///Users/charafeddine/.gemini/antigravity/scratch/solana-token-research/suite/piecewise_recovery.py) and [`suite/pumpswap.py`](file:///Users/charafeddine/.gemini/antigravity/scratch/solana-token-research/suite/pumpswap.py)) to decode, verify, and audit post-graduation token flow dynamics for launches that successfully complete the Pump bonding curve and graduate to secondary automated market maker (AMM) liquidity pools.

Following an independent audit of initial recovery findings, we verified that **0 transactions were omitted from the saved `mint` history** prior to pagination page caps. The 36 transactions previously flagged as continuity gaps were protocol-triggered `boost_buy_and_burn` transactions whose parent instruction was unhandled by earlier decoder logic. With full IDL decoding for `boost_buy_and_burn` and SPL Token burns in place, all 4 AMM pools achieve **100% gap-free vault continuity** ($0$ continuity gaps across $2,185$ vault-modifying transactions).

Using exclusively pre-existing, saved raw RPC transaction records from `batch-100-01` and `batch-100-02` archives:
1. **Identified & Mapped 4 Graduated Launches**: Replaced preliminary placeholder prefixes in the backlog with the exact 4 graduated mints from the 100-partial launch inventory.
2. **Curve Completion Trade Preservation**: Classified transactions carrying `CompleteEvent` (`curve_complete`) to preserve their final verified Pump curve `buy` reserve anchors and pass balance invariance before epoch closure.
3. **Transition Sequence & Handoff Verification**: Consolidated the graduation sequence into a single discontinuous transition (`pump_curve` $\to$ `pumpswap_amm`) with cryptographic handoff proofs. Verified that the $84.9904$ SOL migrated by `migrate_v2` is split exactly between `pool_quote_token_account` (~79.3%, $67.4059$ SOL) and protocol `boost_vault` (~20.7%, $17.5845$ SOL), matching the opening reserves of the initial AMM swap transaction with 100% precision.
4. **v0 ALT Address Resolution**: Enhanced `pumpswap.token_balances(tx)` to resolve `meta.loadedAddresses.writable` and `readonly` arrays, ensuring version 0 transactions with Address Lookup Tables (ALTs) decode token balances without index errors or account misattribution.
5. **Decoded `boost_buy_and_burn`**: Added native decoding and validation for PumpSwap AMM `boost_buy_and_burn` instructions, verifying quote transfers from `boost_vault` to `pool_quote_token_account`, SPL Token burns of `base_amount_out` on `pool_base_token_account`, and CPI `BuyEvent` verification.
6. **AMM Pool Swap Decoding & Gap-Free Vault Continuity**: Executed `decode_pool(tx, mint, pool)` across all saved transactions (800 per pool), decoding 2,190 verified swaps (1,363 standard buys, 36 boost buys, 791 sells) and auditing consecutive vault balance continuity ($post\_raw_i == pre\_raw_{i+1}$) with **0 gaps** and **0 unresolved swaps** across all 4 pools.
7. **Within-Epoch AMM Outcomes for Batch 2 Ordinal 106**: Evaluated continuous within-epoch AMM outcomes up to its 193s page cap, observing $+10.89\%$ ($+1,088.59$ bps) return at $30+60$ and $+9.39\%$ ($+938.69$ bps) at $60+60$.
8. **Strict Invariant Retention**: All 4 graduated tokens maintain `is_recovered = 0` (due to pagination page caps before 240s and pump curve terminating at 0s). Track 1 benchmark cohort ($N = 103$) and Track 2 fully recovered cohort ($N = 87$) remain strictly invariant.

---

## 2. Inventory of Graduated Launches & Graduation Proofs

Across the 100 partial launches in Batches 1, 2, and 3, exactly 4 tokens completed the bonding curve and migrated to PumpSwap AMM pools:

| Batch | Ordinal | Mint Address | Pool Address | Curve Completion Slot / Signature | Migration Handoff Signature | Handoff SOL / Tokens |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `batch-100-01` | 7 | `7C8Up3xn1S5AHngdBjY3CRF3tezbe9rR37UvtpRopump` | `DaC6odu43iP2Htc94eC5w8e9sbZHxT9Eo6Gh2KoVhdYN` | Slot 465708901, idx 109<br>`5rgesnBht138...` | Slot 465708901, idx 110<br>`659LZ3a5yxyL...` | 84.9904 SOL<br>206,900,000.0 tokens |
| `batch-100-01` | 18 | `XeZDzWwBB2boZCY68ggxKL1dp2nBCxXAiEENQYMpump` | `CfwaQ5ByFBy386p2XSVYZdZUrpKa2gS67RtxnkUwf9XA` | Slot 465709410, idx 318<br>`pR9CKDCWcpgx...` | Slot 465709410, idx 319<br>`3wUEiyRhtEpZ...` | 84.9904 SOL<br>206,900,000.0 tokens |
| `batch-100-01` | 137 | `HD3YicTJQ6feHEWx65Me9zZx4QADnufzgnaRxYrzpump` | `HuNZEPHgF1YNRuhnob9NVbmf4aKvpEaWHjCt7rxuWnxo` | Slot 465712540, idx 204<br>`5iXzH8ruSPgU...` | Slot 465712540, idx 205<br>`4ukuxJxhr3st...` | 84.9904 SOL<br>206,900,000.0 tokens |
| `batch-100-02` | 106 | `3RWWrY7FcyikEb9V2PFxR7PCBJU6ZW9kkE6pTSYqpump` | `4oGkmpQintwsBbhyUf6xS5jMzGKcuXn8Ju7qrQC9HzV3` | Slot 465742201, idx 247<br>`4xwmgHyGhyht...` | Slot 465742201, idx 248<br>`2DMokMfeNw1H...` | 84.9904 SOL<br>206,900,000.0 tokens |

### Cryptographic Graduation Handoff Details
Each migration transaction was verified via the Pump program's `CompletePumpAmmMigrationEvent`:
* **Bonding Curve Exhaustion**: In all 4 instances, the curve completion transaction pushed virtual SOL reserves to $115,005,359,057$ lamports and real token reserves to exactly $0$ raw tokens, triggering the `CompleteEvent`.
* **Migration Liquidity Split**: The migration transaction (`migrate_v2`) in the subsequent index extracted liquidity from the bonding curve PDA and partitioned the total migrated SOL ($84.9904$ SOL) into two accounts:
  1. `pool_quote_token_account`: $67,405,853,768$ lamports in Batch 1 / $67,405,853,777$ in Batch 2 (~79.31% of migrated SOL).
  2. `boost_vault`: $17,584,505,288$ lamports in Batch 1 / $17,584,505,291$ in Batch 2 (~20.69% of migrated SOL).
* **Pool Base Tokens**: $206,900,000,000,000$ raw base tokens ($206.9$ million tokens with 6 decimals) deposited into `pool_base_token_account`.
* **Opening Swap Parity**: The opening pre-balances of the first AMM swap transaction match the `migrate_v2` post-token balances down to the single lamport across all 4 pools.

---

## 3. Post-Graduation AMM Pool Decoding & Flow Analysis

We evaluated all saved transactions in `pipeline.sqlite` that touched the graduated tokens following migration. Swaps were decoded using `suite.pumpswap.decode_pool(tx, mint, pool)`.

```
               [Pump Bonding Curve]
                        │
                        ▼ (Slot N, CompleteEvent)
           100% Real Tokens Sold (0 left)
                        │
                        ▼ (Slot N, CompletePumpAmmMigrationEvent)
           84.9904 SOL Migration Handoff
           ├── 67.4059 SOL to Pool Quote Vault
           └── 17.5845 SOL to Protocol Boost Vault
                        │
                        ▼
             [PumpSwap AMM Pool Epoch]
           ┌────────────┴────────────┐
           ▼                         ▼
   423–786 Verified Swaps   Vault Continuity Check
   (+56 to +67 SOL Net Flow) 100.0% Gap-Free Continuity
                             (0 Continuity Gaps, 0 Unresolved)
```

### Empirical Flow & Volume Summary (All 4 Graduated Pools)

| Launch | Pool Pubkey | Total Txs Decoded | AMM Swap Txs | Verified Swaps | Std Buys | Boost Buys | Sells | Gross Buy Vol (SOL) | Gross Sell Vol (SOL) | Net SOL Flow | Initial AMM Price (SOL) | Final AMM Price (SOL) | AMM Price Change (bps) | Mint Page-Cap Age |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **B1 Ord 7** | `DaC6...hdYN` | 800 | 422 | 423 | 269 | 5 | 149 | 69.08 SOL | 8.49 SOL | **+60.59 SOL** | 0.0000003258 | 0.0000010470 | **+22,138.02 bps** (+221.38%) | 51s |
| **B1 Ord 18** | `Cfwa...f9XA` | 800 | 364 | 365 | 237 | 8 | 120 | 68.14 SOL | 1.43 SOL | **+66.71 SOL** | 0.0000003258 | 0.0000011458 | **+25,170.06 bps** (+251.70%) | 84s |
| **B1 Ord 137** | `HuNZ...Wnxo` | 800 | 785 | 786 | 447 | 6 | 333 | 69.55 SOL | 9.46 SOL | **+60.09 SOL** | 0.0000003258 | 0.0000010393 | **+21,900.26 bps** (+219.00%) | 67s |
| **B2 Ord 106** | `4oGk...HzV3` | 800 | 614 | 616 | 410 | 17 | 189 | 250.13 SOL | 194.07 SOL | **+56.06 SOL** | 0.0000003258 | 0.0000009525 | **+19,235.62 bps** (+192.36%) | 193s |

### Within-Epoch AMM Price Outcomes for Batch 2 Ordinal 106
Because Batch 2 Ordinal 106 sustained history coverage to age 193s before hitting the 800-transaction page cap, we evaluated continuous within-epoch AMM price progression at standardized horizons:

* **Age 30s**: $0.0000008685$ SOL/token
* **Age 60s**: $0.0000008970$ SOL/token
* **Age 90s**: $0.0000009631$ SOL/token
* **Age 120s**: $0.0000009812$ SOL/token
* **Age 180s**: $0.0000009753$ SOL/token
* **Outcome $30+60$ (Age 30s to 90s)**: **$+10.89\%$** ($+1,088.59$ bps)
* **Outcome $60+60$ (Age 60s to 120s)**: **$+9.39\%$** ($+938.69$ bps)
* **Long Horizons ($30+180, 60+180$)**: `unavailable` (truncated by page cap at 193s before 210s/240s evaluation points).

---

## 4. AMM Pool Vault Balance Continuity Audit

To evaluate whether the saved transaction stream represents a continuous closed system, we audited consecutive vault balances:
$$\text{Expected: } \text{post\_raw}(tx_i) = \text{pre\_raw}(tx_{i+1})$$

### Audit Results: 100% Gap-Free Continuity Verified

| Launch | Verified Swaps | Consecutive Matches | Continuity Gaps | Unresolved Swaps | Match Rate (%) | Continuity Status | Audit Ruling |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **B1 Ord 7** | 423 | 421 | **0** | **0** | **100.00%** | `verified_continuous` | Verified Continuous Flow |
| **B1 Ord 18** | 365 | 363 | **0** | **0** | **100.00%** | `verified_continuous` | Verified Continuous Flow |
| **B1 Ord 137** | 786 | 784 | **0** | **0** | **100.00%** | `verified_continuous` | Verified Continuous Flow |
| **B2 Ord 106** | 616 | 613 | **0** | **0** | **100.00%** | `verified_continuous` | Verified Continuous Flow |

> [!NOTE]
> For $N$ vault-modifying transactions, consecutive pair comparisons yield $N - 1$ matches when zero gaps occur. All 4 pools match their theoretical maximum: 422 txs $\to$ 421 matches; 364 txs $\to$ 363 matches; 785 txs $\to$ 784 matches; 614 txs $\to$ 613 matches.

### Resolution of Previous Continuity Gap Hypotheses
Earlier preliminary analysis hypothesized that 5–17 AMM vault continuity gaps were caused by DEX aggregator transactions omitted from the `mint` scope. Comprehensive verification proved that:
1. **Zero Omissions from `mint` Scope**: Prior to `page_cap`, **0 transactions were omitted**. Every transaction modifying the token's AMM reserves touches the token's base account and was indexed under the `mint` scope.
2. **`boost_buy_and_burn` Architecture**: The 36 previously unverified transactions are native PumpSwap AMM `boost_buy_and_burn` operations (discriminator `[105, 68, 6, 175, 0, 7, 35, 162]`). Protocol keepers execute these operations to deploy quote liquidity from `boost_vault` into the pool, simultaneously burning base tokens from `pool_base_token_account`.
3. **Exact Balance Reconciliations**: By incorporating SPL Token `burn`/`burnChecked` decoding and validating `boost_buy_and_burn` transfers, the vault delta equation holds exactly:
   $$\Delta_{\text{base}} = \text{transfers\_delta} - \text{burns\_delta}$$
   $$\Delta_{\text{quote}} = \text{transfers\_delta}$$
   Yielding 0 continuity gaps across all 4 graduated pools.

---

## 5. Formal Invariants & Model Governance

### Strict Retention of Invariants
1. **Graduated Tokens Retain `is_recovered = 0`**:
   - Although AMM vault continuity is 100% gap-free up to pagination ceilings, all 4 graduated launches hit `page_cap` on the `mint` scope (at 51s, 84s, 67s, and 193s) before the standard 240s evaluation window.
   - Furthermore, their Pump bonding curve epochs terminated at 0s, rendering behavioral features at 30s and 60s `unavailable`.
   - All 4 launches correctly report `epochs_count = 2`, `transitions_count = 1`, and `is_recovered = 0` in [`work/token-research-suite/research/recovered_piecewise.sqlite`](file:///Users/charafeddine/.gemini/antigravity/scratch/solana-token-research/work/token-research-suite/research/recovered_piecewise.sqlite).
2. **Benchmark Cohort Counts Invariant**:
   - **Track 1 Comparable Cohort**: Exactly **103** launches (Batch 1: 72, Batch 2: 24, Batch 3: 7).
   - **Track 2 Fully Recovered Cohort**: Exactly **87** launches (Batch 1: 23, Batch 2: 56, Batch 3: 8).
   - Partial inventory total remains strictly **100** launches (87 recovered + 13 unrecovered partials).
3. **No Cross-Protocol Price Bridging**:
   - Transitions between `pump_curve` and `pumpswap_amm` remain designated `epoch_break_discontinuous`.
   - The model does not bridge pre-migration bonding curve prices to post-migration AMM prices.
4. **Predictive Scoring Remains Prohibited**:
   - Live predictive buy scoring, weighting, and trade execution remain strictly disabled across all codebase modules.

---

## 6. Verification & Test Suite Evidence

The entire testing harness was executed offline with 0 provider calls and 0 credits:
```bash
$ .venv/bin/python -m unittest discover -s tests -v
Ran 120 tests in 7.711s
OK
```

Targeted regression tests in [`tests/test_piecewise_recovery.py`](file:///Users/charafeddine/.gemini/antigravity/scratch/solana-token-research/tests/test_piecewise_recovery.py) affirmatively certify:
* `test_curve_complete_tx_preserves_buy_anchors`: Verifies that `classify_piecewise_tx` extracts final Pump curve `buy` trade anchors from transactions bearing `CompleteEvent` before closing Epoch 0.
* `test_pumpswap_token_balances_resolves_alts`: Verifies that `token_balances` resolves `meta.loadedAddresses.writable` and `readonly` arrays for version 0 transactions.
* `test_pumpswap_vault_continuity_matches_and_fails_on_gaps`: Verifies that consecutive matching vault balances increment match counts and that injected balance deltas register as continuity gaps.
* `test_boost_buy_and_burn_decoding_and_zero_gaps`: Verifies that `boost_buy_and_burn` instructions decode with `verification = 'verified'` and achieve 0 gaps / 0 unresolved across all 4 graduated launches.
* `test_track1_and_track2_cohort_counts_unchanged`: Verifies that Track 1 ($N = 103$) and Track 2 ($N = 87$) cohorts, as well as the 4 graduated launches' non-recovered statuses, remain strictly invariant.
