# Solana pilot coverage, cost and collection latency

The pilot stopped at **18:39:41 CET on 4 November 2026** after processing all 100 admitted launches. Of 511 unique mints discovered, 100 were admitted, 194 candidates were left unverified when the cohort filled, and 217 were excluded by the feed or finalized creation checks. The finished cohort has **95 complete indexed Pump SOL curve windows and five partial windows**. Two partial windows hit both the curve and mint page caps. Three hit the mint cap and also had a recorded transition or unresolved instruction. The final audit retains the affected mints and their reasons. Curve completeness is scoped to the indexed Pump SOL curve and the recorded checks.

The shared ledger reserved **9,575 of 10,000 estimated Helius credits** across **1,187 of 1,500 requests**, including 663 credits and 78 requests for smoke and setup. The pilot added 8,912 credits across 1,109 requests. The ledger contains 1,186 successful responses and one retried history attempt. The minimum observed request spacing was 0.501 seconds. The credit total is the conservative ledger reservation. Actual provider billing was outside this audit. All latency analysis used saved data.

| Pilot request category | Requests | Reserved credits |
|---|---:|---:|
| Finalized creation checks, including candidates later excluded | 242 | 242 |
| First-minute successful curve checkpoint | 100 | 1,000 |
| Final successful curve history | 243 | 2,430 |
| Final successful mint history | 277 | 2,770 |
| Failed curve signature history | 210 | 2,100 |
| Migration pool history | 36 | 360 |
| Retried history attempt without a linked response | 1 | 10 |

## What arrived during the first minute

The finished pilot contains 2,846 decoded opening trade events in 2,727 unique mint/signature pairs. The table weights each pair once, including when a single transaction emitted multiple events. Delay runs from the transaction's Solana block time to first durable source receipt. Block times have second-level resolution. Event materialization can occur later.

| First receipt path or subset | Transactions | Median delay | P95 delay |
|---|---:|---:|---:|
| All observed trades with chain age in [0, 60s) | 2,727 | 249.70 s | 845.28 s |
| Same population excluding the creation transaction | 2,641 | 252.21 s | 845.30 s |
| Complete curve windows only | 2,271 | 123.45 s | 808.45 s |
| Creation transaction first | 86 | 65.81 s | 836.53 s |
| First-minute curve checkpoint first | 1,984 | 104.42 s | 808.45 s |
| Final curve backfill first | 657 | 670.04 s | 918.75 s |

Only **43 of 2,727 (1.6%)** had been received by token age 60 seconds, all through the creation fetch. By age 120 seconds the count was 1,139 (41.8%). The final curve backfill supplied the first receipt for 657 (24.1%). These fractions use observed and decoded trades, so gaps and caps limit the denominator. The complete-window subset still has a p95 above 13 minutes.

## Delay by stage

| Stage | N | Median | P95 | Basis |
|---|---:|---:|---:|---|
| Discovery | 100 launches | 0.99 s | 2.10 s | Creation block time to recorded PumpPortal receipt for admitted mints |
| Scheduled creation hold | 100 launches | 32 s | 32 s | Minimum age of the feed message before finalized verification is eligible |
| Creation admission queue | 100 launches | 3.50 s | 788.45 s | Feed receipt + 32 s to dispatch of the successful finalized creation RPC |
| Finalized creation receipt | 100 launches | 37.00 s | 821.83 s | Creation block time to successful RPC receipt, including overlapping causes |
| Nominal checkpoint poll wait | 1,984 transactions | 97.00 s | 105.00 s | Trade block time to launch +105 s for trades first received by the checkpoint |
| Checkpoint ready to dispatch | 100 pages | 2.49 s | 24.49 s | Later of launch +105 s or creation RPC receipt to first checkpoint request |
| Final curve ready to dispatch | 100 pages | 14.95 s | 69.52 s | Later of launch +645 s or creation RPC receipt to first final curve request |
| Creation RPC response | 242 responses | 0.17 s | 0.72 s | Reservation timestamp to parsed response receipt |
| Checkpoint RPC response | 100 responses | 0.27 s | 1.38 s | Same measure for the successful first-minute request |
| Final curve RPC response | 243 responses | 0.41 s | 5.01 s | Same measure, per page |
| Final mint RPC response | 277 responses | 0.48 s | 6.60 s | Same measure, per page |
| Failed-signature RPC response | 210 responses | 0.22 s | 1.50 s | Same measure, per page |
| Successful transaction decode | 2,727 transactions | 0.12 ms | 0.19 ms | Offline replay of the current decoder over saved trade transactions |
| Failed transaction decode | 2,500 transactions | 0.00042 ms | 0.00054 ms | Offline replay of the early exit on saved failed transaction records |
| Last RPC response to final coverage stamp | 100 launches | 0.005 s | 0.210 s | Recorded tail including post-response writes, validation, decode and final update |

Actual network finalization wait has no independent timestamp in the pilot. The 32-second hold and the 45-second grace after each window are policy delays used to allow finalization and indexing. They cannot establish when a transaction first became finalized or queryable. The checkpoint is scheduled for launch +105 seconds (60 + 45) and the final scan for launch +645 seconds (600 + 45). Late admission can overlap either schedule, so these percentile rows are not additive.

Ready-to-dispatch includes scheduling, the serialized RPC lock, and limiter time. The ledger records dispatch, so it cannot fully split those three stages. Response timing includes local reservation overhead and network/TLS, response read, and JSON parse. The pilot did not record per-transaction live decode or commit timestamps. Offline decode figures exclude SQLite, payload JSON parsing, and event-loop contention. Offline successful payload JSON parse was 0.029 ms median and 0.055 ms p95. The final coverage stamp arrived 222.49 s median and 411.88 s p95 after the ten-minute window closed.

## What blocked what

- **Discovery feed receipt** runs in its own async task and does not acquire the RPC lock. Discovery stayed near one second for admitted mints. One reconnect gap lasted about 19 seconds. The logs do not identify its cause or quantify event-loop stalls in synchronous SQLite and decoding work.
- **Admission and successful-trade retrieval** share the same serialized RPC lock with all backfills. Admission also verifies one FIFO candidate at a time. The ready-to-dispatch admission wait grew from **0.26 s median in the earlier half to 721.09 s in the later half**. The later-half p95 was 817.12 s. This is a queue on admission, even when the feed already has the mint. During the ready-to-send interval for a checkpoint, other recorded RPC transport occupied 1.14 s median and 24.36 s p95. The curve and mint backfill components had p95s of 7.22 s and 10.21 s respectively. These are interval intersections, rather than independent causal estimates or additive percentiles.
- **Failed transactions** are fetched after that mint's successful histories using a separate signatures-only query. Failed rows cannot fill the successful pages. Their RPCs still occupy the global lock and delay other mints. Failed-signature transport within checkpoint waits was 0.00 s median and 1.24 s p95. It was 0.46 s median and 14.96 s p95 within final curve waits. The 210 failed-signature pages cost 2,100 credits. The archived decoder microbenchmark does not include the synchronous work of inserting and validating up to 1,000 rows on one page.

## Provisional receipt and finalized reconciliation

Use the free creation message's curve hint to subscribe immediately, on a separate socket and bounded local queue. The mint and curve start as unverified. For a notification with `err == null`, track program invocation context and decode the Pump `TradeEvent` fields into provisional events. Persist the raw notification, slot, signature, local receipt time, and within-transaction log ordinal. Reject ambiguous or truncated payloads as complete signals and mark gaps. The socket path can deliver observations before the 32-second admission hold and the 105-second poll. Delaying subscription until finalized creation would preserve most of the existing latency. Even immediate subscription can miss creation-slot transactions. The archive contains 251 opening trade transactions in their token's creation slot.

Keep finalized curve and mint backfills as the source of record. Match provisional and finalized events within a signature using side, trader, mint, raw amounts and sequence, then attach the finalized CPI instruction identity. Treat the same signature on a different slot as a reconciliation case. Preserve the original receipt and append a promotion, correction, or retraction with its own timestamp. Add finalized-only events for missed logs, subscription startup, reconnects and truncation. If no canonical transaction appears, keep the event unresolved until the rooted window has been reconciled with adequate coverage or status evidence confirms it dropped or failed. Missing data in a partial window is insufficient to retract an event. Recompute affected provisional aggregates while keeping the original as-of history. [Solana commitment levels](https://solana.com/docs/rpc#configuring-state-commitment) · [Signature status method](https://solana.com/docs/rpc/http/getsignaturestatuses)

Offline log parsing matched **2,803 of 2,846 events (98.49%)** exactly by side, trader, token amount and curve lamports, with zero extra events. Ten transactions accounted for the 43 missing events, and all ten carried explicit log truncation markers. This tests decoder parity on archived finalized payloads. Live delivery, fork corrections and startup loss still require measurement.

## Current-plan cost and one bounded test

**Start with standard Helius `logsSubscribe` at `processed`, one curve address per subscription on a shared connection.** It is available on Free and returns signature, slot, error and logs. Helius lists one credit to open the connection and two credits per 0.1 MB of uncompressed data. The successful pilot payloads, wrapped as log notifications offline, had a median of 3,057 bytes and a p95 of 7,363 bytes, roughly 0.061 and 0.147 credits respectively before other traffic. The standard filter is address-based, so failed and unrelated matching transactions can still incur credits before client-side filtering. [Helius WebSockets and pricing](https://www.helius.dev/docs/rpc/websocket) · [Solana logsSubscribe](https://solana.com/docs/rpc/websocket/logssubscribe)

Helius Parsed Streams is also available on Free. It can filter Pump instructions with `includeFailed: false`, costs one credit per delivered match and currently supports `confirmed` only. It offers more predictable cost in a failure flood. In the finished pilot we observed 49,059 first-minute failed curve signatures, including 7,199 on one mint. As a cost sensitivity check, applying the smoke mean of 802 uncompressed bytes from 2,263 saved failed transactions gives about **974 credits** for logs across the observed opening trades and failures, versus **2,727 credits** at one parsed delivery per successful trade transaction. The comparison crosses over at about **2.59 KB per failed notification** under those assumptions. These are modelled figures. Pilot failure records are signatures-only, the smoke mix may differ, and the estimates exclude other matched traffic and count neither startup loss nor filtered delivery differences. Metering all bytes in the bounded test is necessary to confirm the cheaper route for live traffic. Enhanced `transactionSubscribe` requires a paid plan. PumpPortal charges for its trade feed. [Helius billing](https://www.helius.dev/docs/billing/credits) · [Parsed Streams filters and commitment](https://www.helius.dev/docs/parsed-streams/quickstart) · [PumpPortal fees](https://pumpportal.fun/fees/)

**Recommended fix and test.** Shadow the finalized collector with one per-curve processed log sidecar during a future authorized collection window. Use three consecutive curve hints within that collection, one socket, at most 180 seconds overall, and close at 2 MB observed uncompressed traffic. Reserve 100 estimated credits from the existing allocation for that future test, with no reconnects. Two MB plus the connection is about 41 credits at the published rate. The difference is headroom for in-flight data and billing uncertainty because a local byte threshold cannot guarantee provider-side cutoff. Use the already planned finalized pulls as the comparison. The present pilot is complete and incurred zero additional credits for this diagnosis.

Record feed receipt, subscription acknowledgement, notification receipt, decode completion, and durable commit. On the finalized path, also record enqueue, lock acquired, limiter release, HTTP send, body read, and parse completion. Use a bounded root/slot observation to estimate when the reference slot finalized at this provider, separately from when history became queryable. Require at least 30 finalized in-scope trade transactions in slots after acknowledgement. Target **p95 ≤5 seconds** from finalized block time to provisional receipt and **≥95% event recall after acknowledgement**, with **zero finalized false positives after reconciliation**. Report whole-opening recall, startup misses, truncated events, failed message bytes, and credits per matched success separately. Treat a smaller sample as inconclusive.

The accompanying metrics file uses a read-only SQLite snapshot and inclusive, linearly interpolated p95s. Coverage and reserved costs come from the persisted pilot audit.

[Five partial pilot cases and retrieval estimates](partial-pilot-cases.md) · [Provisional WebSocket experiment](provisional-probe-report.md)
