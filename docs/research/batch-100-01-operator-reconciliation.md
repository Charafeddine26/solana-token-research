# Batch 100-01 operator reconciliation

The dashboard reads the completed batch records from the original runtime. The corrected research report, frozen study definitions, registrations, and archived SQLite files remain the sources for the audit. This note records the timestamps and accounting labels used in the dashboard.

## Coverage and activity

The discovery journal contains 220 frames and 219 distinct valid mint addresses. Of 182 candidates checked, 110 were eligible and 100 had a detailed history attempted. Among the 100 attempted launches, 75 have verified behavior at both checkpoints, 78 have numerical marginal curve prices at all four comparisons, 72 meet both conditions, and none have supported execution estimates. Three have behavior coverage only, six have all four outcomes only, and 19 meet neither coverage condition. All attempted jobs are terminal.

Within the verified age 0 to under 60 seconds curve window, 41 launches have zero decoded buys and sells and 34 have at least one. The count includes trades in the creation transaction. The other 25 lack sufficient behavior evidence and their activity is unknown. This window is the basis for the dashboard’s **verified inactive** label.

## Timing and accounting

All times below are UTC on 5 November 2026.

| Interval | Start | End | Elapsed |
| --- | --- | --- | --- |
| Supervisor start marker to last saved feature materialization | 12:39:40.552 | 13:11:34.230 | 31 min 53.678 s |
| First to last discovery receipt | 12:39:41.366 | 12:59:37.912 | 19 min 56.546 s |
| First RPC reservation to last saved RPC response | 12:59:43.091 | 13:11:34.217 | 11 min 51.126 s |
| Earliest to latest attempted launch by creation block time | 12:39:47 | 12:57:08 | 17 min 21 s |

The approximately 32-minute figure measures the start marker to the last saved result. The archived 24-minute estimate gives no endpoints and cannot be reproduced from these records. The 17-minute creation span is distinct from the discovery receipt span. The saved discovery journal records a gap just before the segment deadline. The entry leaves the gap’s cause and any recovery unknown. Worker health, the exact exit time, and the cause of exit are unknown.

The local ledger records 7,482 estimated credits against 50,000 and 1,092 RPC reservations against the pipeline cap of 6,800. The 6,836 total operation ceiling includes 36 reserved for discovery. One connection attempt gives a conservative discovery upper bound of two operations under the collector’s accounting rule. Provider billing is unknown in the local evidence.

## Pending batch 100-02 allocation interpretation

For a future approval request, use a conservative ceiling of **2,500 total counted operations including 36 reserved for discovery**. The pipeline receives **2,464 RPC operations** under the current registration code. The older proposal separately lists 2,500 RPC operations and 36 discovery reservations, which would require a 2,536 total ceiling. The narrower interpretation below is a proposal pending approval.

| Item | Proposed maximum |
| --- | --- |
| Estimated provider credits | 18,000 |
| Counted operations | 2,500 total, including 36 for discovery and 2,464 for pipeline RPC |
| Pipeline SQLite main file | 600,000,000 bytes |
| Discovery SQLite main files | 32,000,000 bytes per segment, up to six segments and 192,000,000 bytes combined |
| Knowledge index SQLite main file | 100,000,000 bytes of growth above its registration-time size. At the observed 56,397,824-byte baseline, the resulting ceiling would be 156,397,824 bytes. Record the exact baseline and total ceiling before approval. |
| Time and restarts | 9,000 seconds wall time, up to six 1,200-second discovery segments and two supervised restarts |
| Cohort limits | At most 200 candidate checks, up to 100 detailed history attempts and eight pages per scope |

SQLite enforces the main-file limits at page boundaries. Temporary journal and sidecar space sits outside those limits. The ceilings allow shortfalls. The allocation remains pending.
