# Offline provisional pipeline and PumpSwap verification

The shared pilot ledger remains at **9,742 reserved estimated credits**, with **258 remaining**. The pipeline was tested entirely against the existing capture and archived transaction evidence.

Malformed notifications and recoverable decoder exceptions now emit diagnostics and let later frames proceed. A failed journal write, short write, or flush failure stops capture with an explicit persistence error. An event enters the feature stream only after its journal write and flush succeed. Regression tests cover the prior trade-kind field collision, malformed JSON and notifications, a parser exception followed by a valid trade, all three persistence failure modes, and cutoff/coverage behavior.

The offline pass replayed **1,717 captured frames** and persisted **31 provisional events** across all subscribed hints. The archive contained **1,658 on-chain failed notifications**, tracked separately from parser failures. The corrected replay recorded **0 pipeline errors** on the archive. Receipt timestamps remained those saved by the original socket reader. Decode and feature timestamps are from the offline replay.

| Offline stage | Samples | Median | P95 |
|---|---:|---:|---:|
| Raw journal write and flush | 1,717 | 0.0034 ms | 0.0108 ms |
| Ingestion and routing | 1,717 | 0.0089 ms | 0.0117 ms |
| Decode, including thread handoff | 39 | 0.0865 ms | 0.1434 ms |
| Provisional event journal write and flush | 31 | 0.0052 ms | 0.0140 ms |
| Feature frame | 28 | 0.0012 ms | 0.0050 ms |

The replay batch ended with an explicit journal fsync. Per-record write figures include a flush. They do not include the batch fsync or measure live processing latency.

## Availability by eligibility policy

The replay denominator is **all three enrolled launches and 30 planned five-second frames**. There were 24 frames with no observed trades despite recent shared-socket traffic, three with observed trades, and three with unknown activity. The archive contains no recorded pongs. The counts below use recent shared-socket traffic as observational evidence. **Zero frames under either policy have heartbeat-confirmed availability**. The revised collector records ping/pong independently of token trades, and a disconnect invalidates the subscription until a fresh acknowledgement.

| Mint | Provisional available frames | First provisional feature age | Finalized eligible available frames | First finalized eligible feature age |
|---|---:|---:|---:|---:|
| `AfmwH9SFbKH8dDBYPyC9bu3PFJy1bS9VyczzpTH3pump` | 10/10 | 10.508 s | 5/10 | 35.508 s |
| `BiRFFGCFVszg5RKF5JVE4bxjYec2uqzTrbSZQsuSpump` | 10/10 | 10.514 s | 5/10 | 35.514 s |
| `8WRxgPJGms1AuKE1AHoVLMGNNnvxtvn7EyCZd8mtpump` | 7/10 | 11.197 s | 2/10 | 36.197 s |
| **All enrolled** | **27/30** | | **12/30** | |

The provisional policy uses the qualifying creation hint and the finalized policy waits for the original finalized creation receipt. Terminal reference coverage is tracked separately and was unavailable at the opening cutoffs. The five-second acknowledgement warm-up and ten-second transport telemetry age are experimental baseline settings. Token inactivity is reported separately. Scores remain unavailable. The four finalized post-warm-up comparison events all matched, an inconclusive sample. The ten missed opening trades stay in the finalized comparison and do not enter the availability features.

## PumpSwap prototype

The decoder reads the saved, deduplicated union of mint and pool references for each migrated launch. It binds a PumpSwap event to its exact invocation and vaults, checks base and quote transfers with the corresponding legacy or V2 fee treatment, and reconciles both vaults' pre/post token balance deltas against parsed transfers in the transaction. Raw amounts remain integer strings. The results apply to saved transaction evidence and leave retrieval gaps explicit.

| Partial pilot case | Saved transactions inspected | Verified swaps | Unresolved swap events | Verified / unresolved in first minute |
|---|---:|---:|---:|---:|
| pumponomics | 1,217 | 1,040 | 29 | 74 / 6 |
| Pikachu Strategy | 2,214 | 1,184 | 13 | 404 / 6 |
| Elon Musk | 1,796 | 1,185 | 12 | 477 / 6 |

All **54 unresolved** swap events have `boost_buy_and_burn` as their parent. They are outside the supported ordinary swap paths. The prototype also flags missing events, mismatched transfers or fee math, and missing or inconsistent vault balances. Tests use a saved V2 buy and legacy sell and show that a one-unit vault-balance discrepancy is flagged. The five partial pilot launches remain in the admitted population. The prototype leaves the existing coverage labels in place. [Pinned PumpSwap IDL](https://github.com/pump-fun/pump-public-docs/blob/639b87fb45c3adeffa6f7c4a1bf0cb85e392bf22/idl/pump_amm.json)

[Provisional replay metrics](provisional-offline-metrics.json) · [PumpSwap event audit](pumpswap-offline-audit.json) · [Future live validation plan](provisional-validation-plan.md)
