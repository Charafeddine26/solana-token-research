# Batch 100-03 Operator Reconciliation

The dashboard reads the completed batch records directly from the saved runtime evidence. The research report, frozen study definitions, registrations, and archived SQLite files remain the primary sources for the independent audit. This note records the timestamps, population transitions, and accounting figures used in the dashboard for `batch-100-03`.

---

## 1. Coverage, Intake Shortfall, and Population Transitions

In `batch-100-03`, discovery executed across six 1,200-second discovery segments (`discovery-01.sqlite` to `discovery-06.sqlite`). The external PumpPortal WebSocket feed encountered repeated connection interruptions, reaching the 3-attempt connection cap per segment (with segments 3, 5, and 6 capturing zero bytes due to immediate drops). The pipeline evaluated all 38 observed candidates sequentially in receipt order:

- **Interrupted Low-Intake Classification:** Retained as evidence for full provenance, but classified as an interrupted intake cohort rather than a clean, representative independent market-window sample.
- **38 Candidates Evaluated:** Evaluated in strict receipt order. Discovery concluded after the sixth segment drained without extending limits or initiating replacement.
- **17 Eligible Launches:** 17 evaluated candidates passed on-chain eligibility verification (`Pump create_v2` with native SOL quote asset).
- **21 Discovery Rejections:**
  - 21 candidates rejected as `unsupported` (unsupported quote asset SPL, cashback, or holder-reward extensions).
  - 0 candidates rejected as non-enrolled `partial`.
- **17 Detailed-History Attempts Enrolled & Terminal:** Exactly 17 attempts were enrolled and paginated across all 3 history scopes (`curve`, `curve_ata`, `mint`).
- **Coverage Breakdown:**
  - **7 Completed Launches:** Zero transition barriers, full pagination through $t \ge 246\text{s}$, verifying both behavioral checkpoints and all four marginal-price outcome horizons.
  - **10 Partial Launches:** Encountered transition barriers or fixed page exhaustion (`page_cap = 8`).
    - 2 launches (Ordinals 22, 28) reached `page_cap = 8` (800 transactions per scope across all 3 scopes).
    - 8 launches encountered mutating instruction barriers (`unsupported_curve_account_reference`, `curve_account_extension`, `curve_creator_config`, `fee_instruction`).
  - **8 Behavior-Covered Launches:** 7 completed + 1 late-barrier partial launch (Ordinal 10: 333 trades, persistent flow, barrier at $t \ge 60\text{s}$).
  - **8 Outcome-Covered Launches:** 7 completed + 1 early-barrier partial launch (Ordinal 12: barrier at $t \le 30\text{s}$, but post-barrier curve allowed reconstructing all 4 price change horizons [all 0.0 bps]).
  - **0 Execution-Supported Launches:** Execution friction, dynamic priority fees, and validator tips remain unmodeled.

---

## 2. Timing and Resource Accounting

All timestamps below are recorded in UTC on 5 November 2026.

| Interval | Start (UTC) | End (UTC) | Elapsed |
|---|---|---|---|
| Supervisor start marker to last saved feature materialization | 16:56:53.571 | 17:06:49.000 | 9 min 55.429 s |
| First to last discovery frame receipt | 16:57:00.441 | 17:03:04.168 | 6 min 03.727 s |
| First candidate received to 38th candidate received | 16:57:00.441 | 17:03:04.168 | 6 min 03.727 s |
| First RPC request to last saved RPC response | 16:59:33.224 | 17:05:39.001 | 6 min 05.777 s |
| Earliest to latest attempted launch by creation block time | 16:57:03 | 17:00:12 | 3 min 09 s |

### Resource Consumption vs Registered Ceilings

| Metric | Consumed / Actual | Registered Limit | % Utilized | Status |
|---|---:|---:|---:|---|
| **Estimated Provider Credits** | 1,732 | 50,300 | 3.44% | Within bound |
| **Pipeline RPC Operations** | 238 | 7,100 | 3.35% | Within bound |
| **Discovery Operation Reserve** | 36 | 36 | 100.00% | 6 segments × 3 attempts × 2 |
| **Total Counted Operations** | 274 | 7,136 | 3.84% | Within bound |
| **Pipeline Database Size** | 126,066,688 bytes (126.1 MB) | 1,000,000,000 bytes (1.0 GB) | 12.61% | Within bound |
| **Knowledge Index Growth** | +17,432,576 bytes (+17.4 MB) | +100,000,000 bytes (+100 MB) | 17.43% | Current size: 145.6 MB / 228.1 MB limit |
| **Supervised Restarts** | 0 restarts | 2 restarts | 0.00% | Clean execution |
| **Wall-Clock Runtime** | 595 seconds (9 min 55 s) | 14,400 seconds (4.0 hours) | 4.13% | Clean supervisor completion |
