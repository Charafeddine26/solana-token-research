# Processed WebSocket experiment

**Inconclusive.** The probe followed three consecutive launches that passed the pilot's eligibility checks. Each had terminal finalized first-minute curve history. Together they contained **24 eligible reference transactions**, below the required 30. It used one Helius connection and the existing free PumpPortal discovery socket. To avoid delaying receipt for verification, the Helius connection subscribed speculatively to 12 curve hints. Seven received finalized creation checks in feed order, yielding the three eligible launches. The remaining hints did not enter the comparison.

| Measurement | Result |
|---|---:|
| Whole opening event recall | 14/24 (58.3%) |
| Recall after the acknowledgement second and within the recorded capture interval | 10/10 (100%) |
| Definite startup misses before acknowledgement | 2 |
| Misses in the acknowledgement second, where ordering is ambiguous | 8 |
| Median / p95 first receipt delay over 14 matches | 0.587 / 0.794 s |
| Median feed receipt to acknowledgement for the three eligible curves | 0.061 s |
| Truncated successful notifications on eligible curves | 0 |
| Reconciliation outcomes | 14 promoted, 10 finalized only, 0 slot or event corrections, 0 unresolved provisional events |

Delivery delay measures original local receipt minus the finalized transaction's integer-second block time. The precision of block time limits interpretation of the sub-second figures. The after-ack denominator excludes the acknowledgement second and uses the last recorded receipt as a conservative capture cutoff. The startup miss counts and whole-opening recall preserve the effect of late subscription.

A TypeError in the live provisional journal writer interrupted event materialization. The raw socket notifications had already been saved with their original receipt timestamps. I fixed the writer, decoded the existing capture, and reconciled it with finalized history without reopening the socket. The report measures live notification receipt and offline materialization. Live decoding and exact socket-close timing were lost for this run. The saved provisional events and the appended reconciliation records remain separate.

## Metering

The preflight allowed 415 credits within the 425 remaining, made up of 100 for streaming, 15 for creation checks and 300 for up to 30 finalized pages. The live acknowledgements verified `logsSubscribe` access with the existing credentials. The capture read **1,930,670 uncompressed bytes**, below the 2 MB cutoff, and the run stopped within the 180-second stream limit. Helius publishes one credit to connect and two credits per 0.1 MB uncompressed for standard WebSockets on Free. The observed byte count corresponds to about 40 credits at the published rate before provider-side metering differences. The ledger retained the full 100-credit reservation. Seven creation checks and six finalized history pages brought the experiment to **167 reserved credits**, and the shared ledger to **9,742 of 10,000**, leaving **258**. [Helius WebSocket support and metering](https://www.helius.dev/docs/rpc/websocket) · [Helius credit costs](https://www.helius.dev/docs/billing/credits)

No pilot continuation requests were used for the separate five-case inspection. The five partial windows remain in the 100-launch population and are exposed individually in summaries. [Partial case evidence and retrieval estimates](partial-pilot-cases.md) · [Probe evidence and per-mint reconciliation](provisional-probe.json)
