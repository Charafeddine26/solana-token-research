# Coverage, Selection Bias, and Bounded Pagination Improvements

**Date:** 2026-11-05  
**Author:** Agent A (Coverage and Collection Specialist)  
**Workspace:** `solana-token-research`  
**Primary Artifacts:**  
- `suite/research_pipeline.py` (implementation)
- `tests/test_research_pagination.py` (unit tests)
- `work/token-research-suite/research/finalized-checkout-01/pipeline.sqlite` (read-only audit source)

---

## 1. Executive Summary

During Gate 2 live operational checkout (`finalized-checkout-01`), 6 token launches were assigned to detailed history collection within a 246-second post-creation observation window (`END_AGE = 246s`). Exactly 3 launches completed with verified behavior and outcomes (Ordinals 6, 9, 11), 1 launch encountered transition barriers (Ordinal 10), and 2 launches were cut short by the fixed 4-page history cap (Ordinals 2 and 12).

An exhaustive investigation was conducted into the two capped launches, the structural selection bias imposed by a fixed 4-page limit, and the architecture required to support durable, bounded continuation across runs and batches.

Key deliverables completed:
1. **Per-Launch Comprehensive Diagnosis**: Full chain position, scope, barrier, and bounded continuation cost analysis for Ordinal 2 (`35TVjidU...`) and Ordinal 12 (`DgoVJ1Up...`).
2. **Selection Bias Analysis**: Quantitative contrast between quiet launches (<20 txs total) and active launches (>400 txs in <209s), documenting the risk of evaluating predictive indicators on an unrepresentative sample of inactive launches.
3. **Bounded Pagination Improvements in `suite/research_pipeline.py`**:
   - Preserved complete immutability of the original `finalized-checkout-01` database and run.
   - Introduced configurable `page_cap` parameter (default 4, preserving backwards compatibility).
   - Ensured durable persistence of `next_cursor` on `research_scopes` upon reaching `page_cap`.
   - Implemented `continue_history` API supporting resumption of capped scopes from persisted cursors without duplicate RPC calls.
   - Maintained strict preflight budget enforcement (checking credits and operations before every request).
   - Handled edge cases: exhausted caps, repeated cursors, cursor cycles, empty terminal pages, and regressed order.
4. **Verification**: 6 new unit tests in `tests/test_research_pagination.py`; 100% pass rate across the full 80-test suite (`.venv/bin/python -m unittest discover -s tests -v`).

---

## 2. Comprehensive Diagnosis for Ordinal 2 and Ordinal 12

Both launches were audited directly from `work/token-research-suite/research/finalized-checkout-01/pipeline.sqlite` opened in read-only mode (`?mode=ro`).

### Ordinal 2: `35TVjidU7ePGMWLM1r2UwEXXWCWH77kFyFndJ57xpump`

- **Creation Metadata & Observation Window**:
  - Creation Slot: `465641120`
  - Creation Timestamp (`chain_time`): `1793867998`
  - Creation Signature: `3vQeTsdxhYDYddgazUVtzGxMMpKoEwQzm5GQeWZAedrXPjpAKGizckCQc28EScQWRhM22eDMp9vCcUa5xD18FPu1`
  - Bonding Curve: `B8VFPswVxGrBofaXCPr1k1dJFq6tyw3a3MrwziPTdvUp`
  - Curve ATA: `DfixnXko7KywhJsa8xpS5C3FmGDVs9Yh8tWYJ1H7caz4`
  - Assigned Observation Window: `[1793867998, 1793868244)` (relative age: 0 to 246 seconds).
  - Watermark: finalized slot `465646493`, block time `1793869138` (received `1793869139.26`).

- **Scopes & Pages Retrieved**:
  - All 3 scopes (`curve`, `curve_ata`, `mint`) retrieved exactly 4 pages (100 transactions per page = 400 transactions per scope, 1,200 total raw rows, 406 unique transaction signatures).
  - Scope `curve`:
    - Page 1: `cursor=None` $\to$ `next_cursor=465641234:10` (age 0s to 24s)
    - Page 2: `cursor=465641234:10` $\to$ `next_cursor=465641674:15` (age 24s to 117s)
    - Page 3: `cursor=465641674:15` $\to$ `next_cursor=465641877:197` (age 118s to 160s)
    - Page 4: `cursor=465641877:197` $\to$ `next_cursor=465642102:52` (age 161s to 209s)
    - Scope ended in `state='page_cap'`, `reason='history scope exhausted its fixed page cap'`, `last_slot=465642102`, `last_index=52`, `last_time=1793868207` (age 209s).
  - Scope `curve_ata`:
    - Page 1: `cursor=None` $\to$ `next_cursor=465641234:95` (age 0s to 24s)
    - Page 2: `cursor=465641234:95` $\to$ `next_cursor=465641679:290` (age 25s to 118s)
    - Page 3: `cursor=465641679:290` $\to$ `next_cursor=465641878:42` (age 119s to 161s)
    - Page 4: `cursor=465641878:42` $\to$ `next_cursor=465642102:105` (age 161s to 209s)
    - Scope ended in `state='page_cap'`, `last_slot=465642102`, `last_index=105`, `last_time=1793868207` (age 209s).
  - Scope `mint`:
    - Page 1: `cursor=None` $\to$ `next_cursor=465641229:114` (age 0s to 23s)
    - Page 2: `cursor=465641229:114` $\to$ `next_cursor=465641634:14` (age 24s to 108s)
    - Page 3: `cursor=465641634:14` $\to$ `next_cursor=465641856:76` (age 110s to 156s)
    - Page 4: `cursor=465641856:76` $\to$ `next_cursor=465642097:431` (age 157s to 208s)
    - Scope ended in `state='page_cap'`, `last_slot=465642097`, `last_index=431`, `last_time=1793868206` (age 208s).

- **Chain Position Coverage**:
  - Earliest covered: slot `465641120`, timestamp `1793867998`, age 0s.
  - Latest covered: slot `465642102`, timestamp `1793868207`, age 209s.
  - Uncovered remainder of window: `[1793868207, 1793868244)` (37 seconds remaining to reach 246s).

- **Exact Reason Coverage Stopped**:
  - In `suite/research_pipeline.py` line 491, history scopes enforce `scope['pages'] + 1 >= PAGE_CAP`. When page 4 arrived with a non-null `paginationToken`, `state` transitioned to `'page_cap'`.
  - In `suite/research_materialize.py`, `scopes_complete` requires `all(row['state'] == 'terminal')`. Because scopes were in `page_cap` rather than `terminal`, `scopes_complete` evaluated to `False`, forcing `history_end = 0`.
  - Consequently, both age 30 and age 60 features were classified as `status='unavailable', reason='finalized_history_incomplete'`, and all 4 marginal-curve outcomes were classified as `status='insufficient_history', reason='verified_prefix_short'`.

- **Valid vs. Missing Features and Barriers**:
  - Decoded transaction receipts: 383 trade events (buys and sells) and 771 decoded instructions were successfully parsed up to age 209s.
  - Barriers: 20 transition barriers were detected starting at age 0s (`unsupported_curve_account_reference`). These barriers indicate instructions referencing the bonding curve account outside recognized parent instructions. Even if history pagination had reached 246s, features would have required resolution of `unsupported_or_unresolved_opening_history`.

- **Additional Evidence Needed & Bounded Cost Estimate**:
  - Uncovered window: 37 seconds.
  - Mean advance per page across the 4 saved pages: $209\text{s} / 4 = 52.25\text{s}$ per page.
  - Constant-rate continuation estimate: $\lceil 37\text{s} / 52.25\text{s} \rceil = 1$ data page $+ 1$ terminal probe $= 2$ pages per scope.
  - Total across 3 scopes: $2 \times 3 = 6$ additional RPC pages.
  - Single-attempt expected cost: **60 credits and 6 operations** (absolute minimum: 30 credits / 3 ops).
  - Retry-bounded authorization ceiling (`REQUEST_ATTEMPTS = 2`): 3 scopes × 2 pages × 2 attempts = **12 operations, 120 credits**. Every operation has a credit, and every credit has an operation.

---

### Ordinal 12: `DgoVJ1Up6gi9uZM2cLjTeENZ3GdefXVVnKHtidokpump`

- **Creation Metadata & Observation Window**:
  - Creation Slot: `465641787`
  - Creation Timestamp (`chain_time`): `1793868140`
  - Creation Signature: `3P9L2qMaH5FD1FAT4oHnc9J1K5eoXwcGD9wu2xbnF8dWjZtRgPJWgHdcQVhWSgfi3CnmjwQ4xtDb1tNptZurPiyF`
  - Bonding Curve: `FzfgboCF8bDBNGmh268bgaauX4dmMm89FeGEsdxKaty5`
  - Curve ATA: `pKyvALVLxB7V3h81k149gXVrjDvYYLRM7Brm19Pg9d9`
  - Assigned Observation Window: `[1793868140, 1793868386)` (relative age: 0 to 246 seconds).
  - Watermark: finalized slot `465646875`, block time `1793869260` (received `1793869261.27`).

- **Scopes & Pages Retrieved**:
  - All 3 scopes (`curve`, `curve_ata`, `mint`) retrieved exactly 4 pages (100 transactions per page = 400 transactions per scope, 1,200 total raw rows, 404 unique transaction signatures).
  - Scope `curve`:
    - Page 1: `cursor=None` $\to$ `next_cursor=465641858:110` (age 0s to 15s)
    - Page 2: `cursor=465641858:110` $\to$ `next_cursor=465642023:167` (age 15s to 50s)
    - Page 3: `cursor=465642023:167` $\to$ `next_cursor=465642276:106` (age 51s to 104s)
    - Page 4: `cursor=465642276:106` $\to$ `next_cursor=465642594:13` (age 104s to 171s)
    - Scope ended in `state='page_cap'`, `last_slot=465642594`, `last_index=13`, `last_time=1793868311` (age 171s).
  - Scope `curve_ata`:
    - Page 1: `cursor=None` $\to$ `next_cursor=465641858:110` (age 0s to 15s)
    - Page 2: `cursor=465641858:110` $\to$ `next_cursor=465642023:167` (age 15s to 50s)
    - Page 3: `cursor=465642023:167` $\to$ `next_cursor=465642276:106` (age 51s to 104s)
    - Page 4: `cursor=465642276:106` $\to$ `next_cursor=465642594:13` (age 104s to 171s)
    - Scope ended in `state='page_cap'`, `last_slot=465642594`, `last_index=13`, `last_time=1793868311` (age 171s).
  - Scope `mint`:
    - Page 1: `cursor=None` $\to$ `next_cursor=465641851:89` (age 0s to 13s)
    - Page 2: `cursor=465641851:89` $\to$ `next_cursor=465642015:67` (age 13s to 49s)
    - Page 3: `cursor=465642015:67` $\to$ `next_cursor=465642263:152` (age 49s to 101s)
    - Page 4: `cursor=465642263:152` $\to$ `next_cursor=465642566:161` (age 103s to 165s)
    - Scope ended in `state='page_cap'`, `last_slot=465642566`, `last_index=161`, `last_time=1793868305` (age 165s).

- **Chain Position Coverage**:
  - Earliest covered: slot `465641787`, timestamp `1793868140`, age 0s.
  - Latest covered: slot `465642594`, timestamp `1793868311`, age 171s.
  - Uncovered remainder of window: `[1793868311, 1793868386)` (75 seconds remaining to reach 246s).

- **Exact Reason Coverage Stopped**:
  - Identical to Ordinal 2: reached `PAGE_CAP = 4` on all three scopes with remaining unretrieved transactions indicated by valid next cursors.
  - `scopes_complete` evaluated to `False`, forcing `history_end = 0`.
  - Features at age 30 and 60 were marked `status='unavailable', reason='finalized_history_incomplete'`, and all 4 marginal-curve outcomes were marked `status='insufficient_history', reason='verified_prefix_short'`.

- **Valid vs. Missing Features and Barriers**:
  - Decoded transaction receipts: 401 trade events (buys and sells) and 813 decoded instructions were successfully parsed up to age 171s.
  - Barriers: exactly 1 barrier at age 10s (`signature=4hAho4...`, `unsupported_curve_account_reference`).
  - Missing: the final 75 seconds of trading activity needed to verify whether the curve remained on bonding curve vs. migrated, and to calculate the +180s terminal price for the age 60 checkpoint.

- **Additional Evidence Needed & Bounded Cost Estimate**:
  - Uncovered window: 75 seconds.
  - Mean advance per page across the 4 saved pages: $171\text{s} / 4 = 42.75\text{s}$ per page.
  - Constant-rate continuation estimate: $\lceil 75\text{s} / 42.75\text{s} \rceil = 2$ data pages $+ 1$ terminal probe $= 3$ pages per scope.
  - Total across 3 scopes: $3 \times 3 = 9$ additional RPC pages.
  - Single-attempt expected cost: **90 credits and 9 operations** (absolute minimum: 30 credits / 3 ops).
  - Retry-bounded authorization ceiling (`REQUEST_ATTEMPTS = 2`): 3 scopes × 3 pages × 2 attempts = **18 operations, 180 credits**. Every operation has a credit, and every credit has an operation.
- **Combined Diagnostic Supplement 01 Authorization Ceiling (Ordinals 2 & 12)**:
  - History requests: 12 ops / 120 credits (Ord 2) + 18 ops / 180 credits (Ord 12) = 30 ops, 300 credits.
  - Finality watermark confirmation: 2 launches × 2 observations (slot + time) × 2 attempts = 8 ops, 8 credits.
  - **Total Diagnostic Hard Ceiling:** **38 operations, 308 estimated Helius credits**. Zero zero-operation buffers. Strict 1:1 request/operation matching.

---

## 3. Selection Bias Analysis

### Transaction Volume Comparison

The table below contrasts transaction velocity and total volume between the 3 completed launches and the 2 capped launches in `finalized-checkout-01`:

| Ordinal | Mint | State | Unique Txs | Decoded Trades | Pages / Scope | Max Covered Age | Trade Velocity |
|---|---|---|---|---|---|---|---|
| **6** | `5d4wTq...` | **Completed** | 9 | 8 | 2 (terminal) | 45s (window 246s) | ~0.03 tx/s |
| **9** | `8ZDrnt...` | **Completed** | 14 | 13 | 2 (terminal) | 241s (window 246s) | ~0.05 tx/s |
| **11** | `8H3UWF...` | **Completed** | 9 | 9 | 2 (terminal) | 35s (window 246s) | ~0.04 tx/s |
| **2** | `35TVji...` | **Partial (Capped)** | 406 | 383 | 4 (capped) | 209s (window 246s) | ~1.91 tx/s |
| **12** | `DgoVJ1...` | **Partial (Capped)** | 404 | 401 | 4 (capped) | 171s (window 246s) | ~2.34 tx/s |
| **10** | `27boRE...` | Partial (Barriers) | 33 | 23 | 2 (terminal) | 110s (window 246s) | ~0.13 tx/s |

### Core Findings on Selection Bias

1. **Activity Censorship**:
   - The three "completed" launches are extremely quiet tokens: each had fewer than 15 total transactions across the entire 246-second window. All three fit within a single 100-row page plus one empty terminal page (2 pages per scope).
   - In stark contrast, Ordinals 2 and 12 experienced intense early trading velocity: 400 transactions per scope in 209s and 171s respectively (40 to 60 times higher transaction volume than the completed tokens).
   - Under a fixed 4-page cap (`PAGE_CAP = 4`), **any token with more than 300–400 transactions in its opening 4 minutes is guaranteed to be dropped from complete coverage**.

2. **Damage to Research Validity**:
   - **Survivorship / Survivorship-of-the-Inactive Bias**: The research population labeled "complete" systematically excludes the very launches that market participants, algorithmic traders, and liquidity providers care about. Only abandoned or low-interest tokens ever achieve `coverage='complete'`.
   - **Indicator Distortion**: Evaluating an experimental buying indicator (e.g. positive net creator flow in consecutive 30-second bins) on a population composed entirely of dead tokens distorts predictive validity. Active tokens with massive retail or bot flow are omitted from the evaluation denominator.
   - **Distorted Return Distributions**: High-volume tokens undergo rapid price discovery and high volatility. Truncating them as "incomplete" removes both large winners and rapid dumps, leaving an artificially compressed price variance in the studied sample.
   - **Confounded Causal Inference**: Any statistical relationship between launch features (e.g., wallet activity, trade counts) and outcomes becomes severely confounded because volume itself directly predicts whether a launch is censored by the cap.

---

## 4. Bounded Pagination Improvements Implemented

To address DEF-01 without modifying original run records or violating budget safety, the following bounded improvements were implemented in `suite/research_pipeline.py`:

### Architectural Principles
1. **Strict Immutability of Original Artifacts**: The original run files in `work/token-research-suite/research/finalized-checkout-01/` were opened exclusively in read-only mode and remain bit-for-bit unchanged.
2. **Configurable Page Cap**:
   - Added `page_cap=None` to `Pipeline.__init__` and `supplied` configuration.
   - When unspecified, it falls back to `PAGE_CAP = 4` (preserving legacy behavior and all existing assertions).
   - Validated via `Pipeline.validate(config)` (`isinstance(page_cap, int) and page_cap >= 1`).
   - Stored in `research_config` as an explicit parameter.
   - Reopening an existing database allows specifying an updated `page_cap` for continuation.
3. **Durable Continuation Cursor Persistence**:
   - In `Pipeline.history()`, when a scope reaches `page_cap`, the update statement now preserves the valid pagination token:
     ```python
     cursor if state in ('pending', 'page_cap') else None
     ```
   - Previous code set `cursor = None` on `page_cap`, discarding the resumption cursor from `research_scopes`.
   - In addition, `research_pages.next_cursor` permanently stores the provider's pagination token for every page fetched, allowing cursor recovery even on legacy databases.
4. **First-Class Continuation API (`Pipeline.continue_history`)**:
   - Method signature: `continue_history(self, mint=None, *, page_cap=None, additional_credits=0, additional_operations=0)`
   - Dynamically re-opens capped scopes (`state='page_cap'`) whose page count is below the effective cap.
   - Retrieves the resume cursor from `research_scopes.cursor` or falls back to `research_pages.next_cursor`.
   - If a capped scope has no next cursor, it transitions directly to `state='terminal'`.
   - Reopens affected jobs (`stage='history', state='running'`) so that the next `pipeline.step()` fetches only the missing continuation pages.
   - Re-materializes outcomes when all scopes become terminal.
   - Idempotent and restart-safe: no duplicate RPC calls are made for previously retrieved pages.
5. **Strict Budget Compliance**:
   - Every request is guarded by atomic reservations checking `operations >= config['operations']` and `credits + cost > config['credits']`.
   - If limits are reached, `setting(db, 'halt', 'budget_exhausted')` is recorded and no subsequent requests are issued.
   - Preflight budget replenishment is supported via `additional_credits` and `additional_operations` in `continue_history`.
6. **Robust Edge-Case Defenses**:
   - **Repeated cursor**: `cursor == scope['cursor']` transitions to `state='invalid_cursor'`.
   - **Cursor cycle**: `SELECT 1 FROM research_pages WHERE mint=? AND scope=? AND next_cursor=?` detects cyclic tokens and transitions to `state='invalid_cursor'`.
   - **Empty terminal page**: `cursor is None` and `data: []` cleanly transitions to `state='terminal'`.
   - **Page inconsistency & order regression**: Conflicting signatures across pages or regressed `(slot, tx_index, blockTime)` transition to `state='invalid_page'`.

### Policy Clarifications: Capacity, Horizons, and Budget Reconciliation

#### 1. Capacity vs. Guarantee Clarification
Configuring `page_cap = 8` represents **INCREASED CAPACITY** (up to 800 transactions per scope, up to 2,400 transactions per launch across all 3 scopes) rather than a guaranteed resolution. High-frequency curves with extreme volume exceeding that threshold can still hit the cap and remain partial. The software handles cap exhaustion gracefully, preserving progress for subsequent continuation.

#### 2. Observation Window & Horizon Corrections
The observation window scans to age 246 seconds relative to creation (`END_AGE = 246s`). Checkpoints are evaluated at age 30s and 60s. From the age 60s checkpoint, the +180s horizon reaches age 240s, which is fully contained within the 246-second window ($60\text{s} + 180\text{s} = 240\text{s} \le 246\text{s}$). The extra 6 seconds (up to 246s) provide buffer for clock jitter and finality confirmation. Statements referencing an "age-300" horizon are erroneous and corrected.

#### 3. Reconciled Request Budget Accounting
The previous 864-credit / zero-operation buffer has been completely removed. Every request has both an operation allowance and a credit allowance, matching the 2-attempt retry policy (`REQUEST_ATTEMPTS = 2`):
- **RPC `getTransactionsForAddress`**: 10 credits / request (1 operation).
- **RPC `getTransaction`**: 1 credit / request (1 operation).
- **RPC `getSlot` and `getBlockTime`**: 1 credit / request (1 operation).

**Operational Checkout 02 Ceiling (6 launches, 3 scopes, `page_cap = 8`):**
| Component | Maximum Operations | Estimated Credits | Derivation |
|---|---:|---:|---|
| Discovery connection & subscription | 6 | 0 | 1 capture segment + reconnect margin |
| Finalized identity (verification) | 144 | 144 | 24 candidates × 3 hints × 2 attempts (1 op / 1 credit) |
| Finality watermark (anchoring) | 48 | 48 | 6 launches × 2 observations × 2 checkpoints/tries × 2 attempts |
| Detailed history (3 scopes) | 288 | 2,880 | 6 launches × 3 scopes = 18 scopes × 8 pages × 2 attempts (10 credits/op) |
| **Total Hard Ceiling** | **486 operations** | **3,072 credits** | **Strict 1:1 request/operation matching** |

**Diagnostic Supplement 01 Ceiling (Continuation of Ordinals 2 and 12):**
- Ordinal 2: 3 scopes × 2 pages × 2 attempts = 12 operations, 120 credits.
- Ordinal 12: 3 scopes × 3 pages × 2 attempts = 18 operations, 180 credits.
- Watermark confirmation: 2 launches × 2 observations × 2 attempts = 8 operations, 8 credits.
- **Total Diagnostic Hard Ceiling:** **38 operations, 308 estimated Helius credits**. Zero zero-operation buffers.

---

## 5. Verification Evidence and Test Results

A dedicated test suite was implemented in `tests/test_research_pagination.py` covering all pagination requirements:

1. `test_pagination_beyond_former_4_page_cap_when_configured`:
   - Configured `page_cap=6`.
   - Verified 6 pages fetched for `curve` scope, all recorded in `research_pages`.
   - Verified `research_scopes.cursor` preserved continuation cursor `cur_7`.
2. `test_restart_during_continuation_and_no_duplicate_rpc_calls`:
   - Phase 1: Run with `page_cap=4` until capped.
   - Phase 2: Call `continue_history(MINT, page_cap=6)` and step.
   - Verified request used `cur_5` without re-requesting pages 1–4.
   - Phase 3: Simulated process restart midway through continuation; verified resumption at `cur_6`.
3. `test_cursor_cycle_and_repeated_cursor_detection`:
   - Verified repeated cursor detection halts with `invalid_cursor`.
   - Verified cursor cycle (returning `cur_cycle_A` on page 3) halts with `invalid_cursor`.
4. `test_duplicate_or_inconsistent_page_rejection`:
   - Verified regressed slot/index order transitions scope to `invalid_page`.
5. `test_budget_exhaustion_before_another_request`:
   - Configured budget of 15 credits (verify + watermark + 1 page = 13 credits).
   - Verified pipeline halts before issuing 2nd history page (needs 10 credits, 23 > 15).
   - Verified `halt='budget_exhausted'`, scopes sealed as `halted`, 0 unbudgeted requests.
6. `test_empty_terminal_page_handling`:
   - Verified empty terminal page (`data: []`, `paginationToken: None`) transitions scope to `terminal`.

### Test Execution Output

```
.venv/bin/python -m unittest tests/test_research_pagination.py -v
test_budget_exhaustion_before_another_request ... ok
test_cursor_cycle_and_repeated_cursor_detection ... ok
test_duplicate_or_inconsistent_page_rejection ... ok
test_empty_terminal_page_handling ... ok
test_pagination_beyond_former_4_page_cap_when_configured ... ok
test_restart_during_continuation_and_no_duplicate_rpc_calls ... ok

Ran 6 tests in 0.232s
OK
```

Full repository test suite run:
```
export SOLANA_RESEARCH_WORK="$PWD/work"
.venv/bin/python -m unittest discover -s tests -v

Ran 80 tests in 5.817s
OK
```

All 80 tests (74 baseline + 6 new pagination tests) pass cleanly with zero failures and zero regressions.
