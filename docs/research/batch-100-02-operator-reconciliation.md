# Batch 100-02 Operator Reconciliation

The dashboard reads the completed batch records directly from the saved runtime evidence. The research report, frozen study definitions, registrations, and archived SQLite files remain the primary sources for the independent audit. This note records the timestamps, population transitions, and accounting figures used in the dashboard for `batch-100-02`.

---

## 1. Coverage, Intake Shortfall, and Population Transitions

In `batch-100-02`, discovery segment 1 captured 340 WebSocket frames from the Pump creation feed. The pipeline evaluated candidates sequentially in receipt order up to the pre-registered candidate ceiling of 200 candidates:

- **200 Candidates Evaluated:** Reached the hard candidate cap (`candidates = 200`) at candidate ordinal 200 ($t = 14:45:50\text{ UTC}$).
- **86 Eligible Launches:** 86 evaluated candidates passed on-chain eligibility verification (`Pump create_v2` with native SOL quote asset).
- **114 Discovery Rejections:**
  - 109 candidates rejected as `unsupported` (unsupported quote asset SPL, cashback, or holder-reward extensions).
  - 5 candidates rejected as non-enrolled `partial` (transaction mismatch or multiple/unmatched creation instructions for exact mint).
- **86 Detailed-History Attempts Enrolled & Terminal:** Exactly 86 attempts were enrolled and paginated across all 3 history scopes (`curve`, `curve_ata`, `mint`). In accordance with pre-registered protocol rules, discovery halted at the candidate cap without extending limits or substituting difficult cases.
- **Coverage Breakdown:**
  - **24 Completed Launches:** Zero transition barriers, full pagination through $t \ge 246\text{s}$, verifying both behavioral checkpoints and all four marginal-price outcome horizons.
  - **62 Partial Launches:** Encountered transition barriers or fixed page exhaustion (`page_cap = 8`).
  - **28 Behavior-Covered Launches:** 24 completed + 4 late-barrier partial launches (Launch Ranks 69, 70, 82, 86) with verified behavioral features at age 30s and 60s.
  - **41 Outcome-Covered Launches:** 24 completed + 17 early-barrier partial launches ($t \le 24\text{s}$) where post-barrier reserves permitted evaluation of all four marginal-price horizons.
  - **0 Execution-Supported Launches:** Execution friction, dynamic priority fees, and validator tips remain unmodeled.

Within the standardized age 0 to under 60 seconds curve observation window across the 28 behavior-covered launches:
- **0 launches** had zero trades (0.00% inactivity, vs 54.67% in `batch-100-01`).
- **7 launches** had only the initial creation buy and zero post-creation trades (25.00%).
- **21 launches** exhibited active post-creation secondary trading (75.00%).

---

## 2. Timing and Resource Accounting

All timestamps below are recorded in UTC on 5 November 2026.

| Interval | Start (UTC) | End (UTC) | Elapsed |
|---|---|---|---|
| Supervisor start marker to last saved feature materialization | 14:30:17.652 | 15:06:34.210 | 36 min 16.558 s |
| First to last discovery frame receipt | 14:30:18.750 | 14:50:16.174 | 19 min 57.424 s |
| First candidate received to 200th candidate received | 14:30:23.669 | 14:45:50.002 | 15 min 26.333 s |
| First RPC request to last saved RPC response | 14:50:20.249 | 15:06:33.450 | 16 min 13.201 s |
| Earliest to latest attempted launch by creation block time | 14:30:22 | 14:45:51 | 15 min 29 s |

### Resource Consumption vs Registered Ceilings

| Metric | Consumed / Actual | Registered Limit | % Utilized | Status |
|---|---:|---:|---:|---|
| **Estimated Provider Credits** | 8,134 | 18,000 | 45.19% | Within bound |
| **Pipeline RPC Operations** | 1,150 | 2,464 | 46.67% | Within bound |
| **Discovery Operation Reserve** | 0 | 36 | 0.00% | Unused |
| **Total Counted Operations** | 1,150 | 2,500 | 46.00% | Within bound |
| **Pipeline Database Main File** | 548,122,624 bytes | 600,000,000 bytes | 91.35% | Within bound |
| **Discovery Segment Database** | 352,256 bytes | 32,000,000 bytes | 1.10% | Within bound |
| **Knowledge Index Database** | 128,135,168 bytes | 156,397,824 bytes | 81.93% | Within bound (+71.74 MB growth) |
| **Execution Wall Time** | 2,176.56 s (~36.3 min) | 9,000 s (2.5 hours) | 24.18% | Within bound |
| **Supervised Process Restarts** | 0 | 2 | 0.00% | Zero restarts |

### RPC Operation Breakdown

The 1,150 RPC operations comprise:
- **776 calls** to `getTransactionsForAddress` (10 credits each = 7,760 credits), corresponding exactly to the 776 transaction history pages retrieved across all scopes (256 curve, 254 curve_ata, 266 mint).
- **202 calls** to `getTransaction` (1 credit each = 202 credits) for mint creation and transaction verification.
- **86 calls** to `getBlockTime` (1 credit each = 86 credits).
- **86 calls** to `getSlot` (1 credit each = 86 credits).
- **Zero RPC errors or retries:** All 1,150 requests returned HTTP 200 with code `None`.

---

## 3. Protocol Adherence: Candidate Cap Termination vs Fixed Attempt Targets

Under the registered protocol:
- Discovery does not continue indefinitely to satisfy attempt targets. Once the candidate cap (200 candidates) is reached, intake terminates immediately.
- The 43.0% yield in `batch-100-02` (86 eligible / 200 evaluated) reflects natural on-chain token creation dynamics during the collection window ($14:30\text{--}14:50\text{ UTC}$).
- In compliance with Gate 3 requirements, no difficult launches were replaced or dropped, and no automatic secondary batches were spawned.
