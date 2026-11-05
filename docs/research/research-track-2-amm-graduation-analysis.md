# Track 2: Deepened Post-Graduation AMM Token Flow Analysis (Backlog BL-02)

**Document Reference**: `docs/research/research-track-2-amm-graduation-analysis.md`  
**Execution Context**: Strictly Offline Research (0 Provider Calls, 0 Helius Credits Consumed)  
**Model Version**: `piecewise-v1.0`  
**Target Backlog Item**: `BL-02` (Deepen Track 2 Post-Graduation AMM Token Flow Analysis)  
**Safety & Governance Status**: Predictive live scoring and automated trading remain strictly prohibited. Retrospective piecewise recovery models historical finalized on-chain state only.

---

## 1. Executive Summary & Research Scope

Under research backlog item **BL-02**, we have deepened the Track 2 piecewise multi-epoch recovery architecture (`suite/piecewise_recovery.py` and `suite/pumpswap.py`) to decode, verify, and audit post-graduation token flow dynamics for launches that successfully complete the Pump bonding curve and graduate to secondary automated market maker (AMM) liquidity pools.

Using exclusively pre-existing, saved raw RPC transaction records from `batches/batch-100-01` and `batches/batch-100-02` archives:
1. **Identified & Mapped 4 Graduated Launches**: Replaced preliminary placeholder prefixes in the backlog with the exact 4 graduated mints from the 100-partial launch inventory.
2. **Curve Completion Trade Preservation**: Resolved the early-return defect in transaction classification so that transactions carrying `CompleteEvent` (`curve_complete`) preserve their final verified Pump curve `buy` reserve anchors and pass balance invariance before epoch closure.
3. **Transition Sequence Consolidation**: Consolidated the multi-transaction graduation sequence (`CompleteEvent` $\to$ `CompletePumpAmmMigrationEvent` / `migrate_v2` $\to$ AMM pool setup) into a single discontinuous transition (`pump_curve` $\to$ `pumpswap_amm`) with cryptographic handoff proofs (pool pubkey, SOL amount, mint token amount, pool migration fee, timestamp, and signature).
4. **v0 ALT Address Resolution**: Enhanced `pumpswap.token_balances(tx)` to resolve `meta.loadedAddresses.writable` and `readonly` arrays, ensuring version 0 transactions with Address Lookup Tables (ALTs) decode token balances without index errors or account misattribution.
5. **AMM Pool Swap Decoding & Vault Continuity Audit**: Executed `decode_pool(tx, mint, pool)` across 2,748 saved transactions across the 4 graduated pools, decoding 2,154 verified swaps and auditing vault balance continuity (`post_raw[i] == pre_raw[i+1]`).
6. **Strict Invariant Retention**: All 4 graduated tokens maintain `is_recovered = 0` (due to pagination page caps at 51s, 84s, 67s, and 193s, alongside 5–17 AMM vault continuity gaps). Track 1 benchmark cohort ($N = 103$) and Track 2 fully recovered cohort ($N = 87$) remain strictly unchanged.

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
* **Migration Handoff Event**: The subsequent transaction in the same slot extracted liquidity from the bonding curve PDA and deposited it into the target PumpSwap AMM pool:
  * Deposited SOL: $84,990,359,056$ lamports ($\approx 84.9904$ SOL)
  * Deposited Mint Tokens: $206,900,000,000,000$ raw tokens ($206.9$ million tokens with 6 decimals)
  * Pool Migration Fee: $15,000,001$ lamports ($\approx 0.015$ SOL)
  * Target Quote Mint: `So11111111111111111111111111111111111111112` (Wrapped SOL)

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
           84.9904 SOL + 206.9M Tokens Handoff
                        │
                        ▼
             [PumpSwap AMM Pool Epoch]
           ┌────────────┴────────────┐
           ▼                         ▼
   418–780 Verified Swaps   Vault Continuity Check
   (+45 to +62 SOL Net Flow) (97.1% – 99.2% Consecutive Matches)
                             (5–17 Gaps from Missing Pool Scope)
```

### Empirical Flow & Volume Summary

| Launch | Pool Pubkey | Total Txs Decoded | AMM Swap Txs | Verified Swaps | Buys Count | Sells Count | Gross Buy Vol (SOL) | Gross Sell Vol (SOL) | Net SOL Flow | Initial AMM Price (SOL) | Final AMM Price (SOL) | Price Change (bps) | Mint Page-Cap Age |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **B1 Ord 7** | `DaC6...hdYN` | 800 | 417 | 418 | 269 | 149 | 66.68 SOL | 8.49 SOL | **+58.18 SOL** | 0.0000003258 | 0.0000010470 | **+22,138.02 bps** (+221.38%) | 51s |
| **B1 Ord 18** | `Cfwa...f9XA` | 741 | 356 | 357 | 237 | 120 | 63.43 SOL | 1.43 SOL | **+62.00 SOL** | 0.0000003258 | 0.0000011458 | **+25,170.06 bps** (+251.70%) | 84s |
| **B1 Ord 137** | `HuNZ...Wnxo` | 800 | 779 | 780 | 447 | 333 | 65.49 SOL | 9.46 SOL | **+56.03 SOL** | 0.0000003258 | 0.0000010393 | **+21,900.26 bps** (+219.00%) | 67s |
| **B2 Ord 106** | `4oGk...HzV3` | 770 | 597 | 599 | 410 | 189 | 239.75 SOL | 194.07 SOL | **+45.68 SOL** | 0.0000003258 | 0.0000009525 | **+19,235.62 bps** (+192.36%) | 193s |

### Key Empirical Findings
1. **Intense Buy Pressure Post-Graduation**: Immediately following migration, all 4 tokens experienced aggressive net buying on the AMM pool. Net SOL inflows ranged from $+45.68$ SOL to $+62.00$ SOL within the first 50–190 seconds post-launch.
2. **Substantial AMM Price Expansion**: Across all 4 tokens, AMM spot prices appreciated by $+192.36\%$ to $+251.70\%$ from pool initialization to the pagination ceiling.
3. **Heavy Trading Velocity**: For Ord 137, 780 verified swaps occurred within 67 seconds ($> 11.6$ swaps per second), illustrating why high-activity tokens hit pagination ceilings under an 8-page limit.

---

## 4. AMM Pool Vault Balance Continuity Audit

To evaluate whether the saved transaction stream can be verified as a closed continuous system, we audited vault balance continuity across consecutive transactions:
$$\text{Expected: } \text{post\_raw}(tx_i) = \text{pre\_raw}(tx_{i+1})$$

### Audit Results

| Launch | Verified Swaps | Consecutive Matches | Continuity Gaps | Match Rate (%) | Continuity Status | Audit Ruling |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **B1 Ord 7** | 418 | 411 | 5 | 98.80% | `vault_gaps_detected(5)` | Incomplete Coverage |
| **B1 Ord 18** | 357 | 347 | 8 | 97.75% | `vault_gaps_detected(8)` | Incomplete Coverage |
| **B1 Ord 137** | 780 | 772 | 6 | 99.23% | `vault_gaps_detected(6)` | Incomplete Coverage |
| **B2 Ord 106** | 599 | 579 | 17 | 97.15% | `vault_gaps_detected(17)` | Incomplete Coverage |

### Root-Cause Analysis of Vault Continuity Gaps
The 5 to 17 vault continuity gaps per pool do **not** represent ledger corruption or invalid transactions. Rather, they are caused by the pipeline's original scope design:
* The collection pipeline scraped 3 scopes: `curve`, `curve_ata`, and `mint`.
* When an external swap occurs through a DEX aggregator (e.g., Jupiter, Raydium route), the outer transaction instruction targets the aggregator program and AMM pool accounts. If the token `mint` address is only referenced in inner CPI instructions or lookup tables without being listed in the outer transaction account list, RPC address indexing on `mint` does not return the transaction.
* Because the pipeline did not register a dedicated `pool:<pool_pubkey>` scope, these aggregator transactions were omitted from the saved history. The subsequent saved transaction reveals a sudden delta in pool vault lamports/tokens matching the unobserved swap.
* **Conclusion**: Complete, gap-free continuous AMM flow recovery requires registering an explicit `pool:<pool_pubkey>` scope upon graduation handoff.

---

## 5. Formal Invariants & Model Governance

### Strict Retention of Invariants
1. **Graduated Tokens Retain `is_recovered = 0`**:
   - Because all 4 graduated launches hit `page_cap` on the `mint` scope (at 51s, 84s, 67s, and 193s) before the standard 240s evaluation window, and because their AMM epochs exhibit vault continuity gaps, none can be certified as fully recovered.
   - All 4 launches correctly report `epochs_count = 2`, `transitions_count = 1`, and `is_recovered = 0` in `work/token-research-suite/research/recovered_piecewise.sqlite`.
2. **Benchmark Cohort Counts Invariant**:
   - **Track 1 Comparable Cohort**: Exactly **103** launches (Batch 1: 72, Batch 2: 24, Batch 3: 7).
   - **Track 2 Fully Recovered Cohort**: Exactly **87** launches (Batch 1: 23, Batch 2: 56, Batch 3: 8).
   - Partial inventory total remains strictly **100** launches (87 recovered + 13 unrecovered partials).
3. **No Cross-Protocol Price Bridging**:
   - Transitions between `pump_curve` and `pumpswap_amm` are designated `epoch_break_discontinuous`.
   - The model does not bridge pre-migration bonding curve prices to post-migration AMM prices without affirmative continuous evidence.
4. **Predictive Scoring Remains Prohibited**:
   - Live predictive buy scoring, weighting, and trade execution remain strictly disabled across all codebase modules.

---

## 6. Verification & Test Suite Evidence

The entire testing harness was executed offline with 0 provider calls and 0 credits:
```bash
$ .venv/bin/python -m unittest discover -s tests -v
Ran 119 tests in 7.405s
OK
```

Four targeted regression tests in `tests/test_piecewise_recovery.py` affirmatively certify:
* `test_curve_complete_tx_preserves_buy_anchors`: Verifies that `classify_piecewise_tx` extracts final Pump curve `buy` trade anchors from transactions bearing `CompleteEvent` before closing Epoch 0.
* `test_pumpswap_token_balances_resolves_alts`: Verifies that `token_balances` resolves `meta.loadedAddresses.writable` and `readonly` arrays for version 0 transactions.
* `test_pumpswap_vault_continuity_matches_and_fails_on_gaps`: Verifies that consecutive matching vault balances increment match counts and that injected balance deltas register as continuity gaps.
* `test_track1_and_track2_cohort_counts_unchanged`: Verifies that Track 1 ($N = 103$) and Track 2 ($N = 87$) cohorts, as well as the 4 graduated launches' non-recovered statuses, remain strictly invariant.
