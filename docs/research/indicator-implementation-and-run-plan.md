# Solana research indicator v1

The existing suite now has an experimental indicator at [the local dashboard](http://127.0.0.1:8767/indicator). The implementation adds a separate registry, collector ledger, versioned decisions, and outcome audit inside the suite. The original pilot, prior experiments, manual research, and frozen artifacts remain separate. This handoff covers offline implementation and verification. The proposed live run has not been started.

| Evidence or input | Source | Implementation, limits, and role |
|---|---|---|
| Opening flow and participation | [Frozen pilot report](pilot-exploratory-report.md) and [reconstructed outcomes](pilot-reconstructed-outcome-report.md) | Exploratory hypotheses. At the original age-120 decision, reconstructed coverage was 78 at +60 and 74 at +180. The 11 persistent-flow cases had four gains, four unchanged, and three declines at +60, with zero median after reconstruction. Original first-minute pattern definitions and cohort membership remain frozen. |
| Partial coverage | [Five partial cases](partial-pilot-cases.md) and [freeze manifest](pilot-exploratory-freeze.json) | All five remain visible. Missing history, unsupported transitions, and known migrations remain distinct from unchanged price. Later reconstructions cannot change original receipts. |
| Delivery, timestamps, and heartbeat | [Latency audit](pilot-latency-report.md), [earlier validation](provisional-validation-report.md), [integrated run](integrated-prospective-result.md) and its original journal | Operational inputs and gates. Earlier delivery remains inconclusive. The latest run enrolled three, had six unavailable on-time frames, and reserved 1,509 estimated credits while observed use suggested about 270. Billing remains unverified. |
| Address-level behavior | Existing Pump decoder and v1 decision records | Implemented for supported successful SOL swaps. Counts, flow, concentration, repeat buying, new buyers, selling by an earlier observed buyer, and verified creator flow describe the observed windows. Address count does not establish people, control, or full holder distribution. Within-slot ordering is receipt order until finalized audit. |
| Verified curve state and movement | [State reconstruction](pilot-reconstructed-outcome-report.md), exact reserve and transfer checks | Integrated into prospective outcome work. Curves can be carried through supported complete history. Configuration barriers, missing anchors and migration make comparisons unavailable where applicable. Only marginal curve-price outcomes are currently supported by the collected evidence. |
| Holder and wallet context | [Frozen pilot data](pilot-exploratory-metrics.json), corrected Axiom and six-token studies in the November 4 `ope/outputs` archive | Observed-address balances and manual holder counts are descriptive. Full holder distribution would require timed token-account coverage with transfer, mint, burn, vault and pool accounting. Funding relationships and cross-launch behavior require bounded provenance and historical address coverage. Common control and wallet labels remain unverified unless sourced. |
| Creator and social context | [PUMP10 fixture](http://127.0.0.1:8767/reference/pump10), archived PUMP10 report, corrected Axiom studies, and original source manifest | Case studies and candidate hypotheses. Exact-contract posting followed PUMP10's opening buys. Creator profit and coordination remain unresolved. Creator history requires verified cross-launch identity and fee attribution. Social signals require timestamped exact-contract evidence and verified sources. Earlier raw and corrected studies are kept with their provenance. |
| Post-migration behavior | [Saved PumpSwap audit](pumpswap-offline-audit.json) | Saved-transaction decoder prototype and transfer checks. A later model needs verified pool identity, complete pool and vault history, historical fee logic and permissions. v1 withholds unsupported post-migration execution. |

## Registered v1 rules and paper model

The scheduled launch-age checkpoints are 30 and 60 seconds using finalized creation block time. The age-30 input window is **[15,29)**. Age 60 uses **[31,45)** and **[45,59)**. These are new, equal-width measurement windows and preserve the earlier frozen first-minute definitions. The one-second margin gives events time to arrive before the assessment scheduled 0.5 seconds before the checkpoint. The record includes actual snapshot, evaluation, persistence, original receipt, decode, launch verification, and evidence times. Solana block time has one-second precision. The processed program event clock can differ near a boundary, which the separate finalized input audit can expose.

Data eligibility requires finalized identity by the deadline, a subscription acknowledgement plus five seconds before the required interval, fresh transport heartbeat, no overlapping outage or intake gap, and completed processing at the snapshot. The opening before the required v1 window stays startup-censored even when a later v1 window qualifies. Quiet covered windows can classify as watch. A quiet-looking window with incomplete evidence produces insufficient data. Later finalized data adds audit and outcome records alongside the immutable decision. On-time operational results and reference-verified subsets appear separately.

| Checkpoint | v1 result when eligible |
|---|---|
| Age 30 | **Watch**, with descriptive features. |
| Age 60 | **Paper-entry candidate** when each v1 bin has strictly positive pre-fee curve SOL flow and at least five distinct non-creator addresses bought across both bins. |
| Age 60 | **Avoid** when both bins have strictly negative pre-fee curve SOL flow. |
| Age 60 | **Watch** otherwise. |

`pump-shadow-v1.0.0` uses **0.05 SOL** including protocol and creator buy fees. It assumes a compatible existing token account, one 5,000-lamport network fee on each leg, and zero priority fee or tip. Hypothetical entry is checkpoint +5 seconds. Sell the acquired position on the same supported curve at each of checkpoint +60 and +180 seconds, with a five-second exit delay. Each leg requires verified historical real and virtual reserves, permissions, fee inputs and enough liquidity. Finite-size curve impact and integer fees are applied inside the quote model. The observed market path is held fixed, and the model cannot establish actual ordering, inclusion, competition or fills. The current retrieval scopes do not supply a verified historical fee and permissions adapter, so hypothetical net returns remain unavailable. No capital overlap or drawdown is reported because v1 has no chronological portfolio simulation. [Solana fee reference](https://solana.com/docs/core/fees)

Price comparisons use the fixed +60 and +180 checkpoints, independent of delayed execution. The report uses one launch per checkpoint/horizon in the all-enrolled, on-time, and reference-verified baselines. It splits candidate, watch, avoid and unavailable, reports alert counts and denominators, gains/equal/declines, quartiles, missingness reasons and leave-one-launch-out median ranges. Repeated verified creators are counted. Related-wallet clustering and inference about independent actors remain open. The first fresh run is an operational validation and descriptive prospective test. Any later tuning belongs in a chronological development cohort. Keep a later held-out cohort untouched and treat newly selected patterns as hypotheses.

## Heartbeat and recovery

The original journal shows a connection lifetime of 50.55 seconds, with 6.08 seconds between the last recorded pong and capture closure. The previous code waited four seconds for a pong, then set the stop flag. It used a one-frame WebSocket receive queue and synchronous journal writes on the ingest task. Provider delay, local backpressure, and scheduling are possible contributors. The evidence establishes the timeout and cutoff, rather than their root cause.

The new collector separates socket reading from durable batch journaling and decoding. It persists connection generations, subscribe attempts and acknowledgements, conservative outage boundaries, candidate order, original raw receipt segments, phase reservations and spent byte leases. A reconnect re-acknowledges still-relevant subscriptions. Deduplication keeps the first recorded event by mint, signature, slot and log ordinal. A restart keeps its original wall deadline, cached pages, attempt counts and unconsumed budget. Unused byte leases on an interrupted connection are not reclaimed. Raw segments rotate without overwriting prior files. A later window can qualify after reconnect only if the new acknowledgement and warm-up precede the whole required window. Finalized history can recover outcome evidence after an outage, while missed discovery intervals remain explicit. Offline fault tests cover heartbeat timeouts, disconnects, malformed frames, journal failures, provider quota failures, deduplication, and restart reuse. The older raw transport capture remains evidence for the offline demonstration, not a set of v1 signals.

## Local operation

Run from `/Users/charafeddine/Documents/Codex/2026-11-03/th/outputs/token-research-suite` with the suite virtual environment active.

```sh
source ../../work/token-research-suite/.venv/bin/activate
python -m unittest discover -s tests -q
python -m suite.indicator_service plan
python -m suite serve --port 8767 --seconds 7200
```

Only after separate approval, choose a run ID and use the following commands. Starting the same ID after a recoverable stop resumes the same ledger within its original deadline. The collector lock prevents parallel runs. Local status and stop require no provider credentials or requests. No GPT process is involved in normal operation.

```sh
python -m suite.indicator_service start --run-id v1-smoke-01 --credits 2466 --operations 507
python -m suite.indicator_service status --run-id v1-smoke-01
python -m suite.indicator_service stop --run-id v1-smoke-01
```

## Proposed first live run

One **20-minute** elapsed run for operational recovery and data eligibility on consecutive observed launches. Enroll up to **12** eligible Pump SOL launches from at most **36** candidates with at most **8** unresolved at once. The discovery feed is free, with up to three connection attempts. Trade capture uses one Helius standard processed socket at a time, at most three connections total with two- and four-second backoff, and one subscription per relevant curve per connection through age 65. Discovery gaps mark consecutive segments as uncertain. A creation that remains indeterminate after the two fixed attempts closes further admission. Quiet, incomplete, migrated and failed-observation launches keep their places.

| Phase | Bound | Estimated credits | Counted Helius operations |
|---|---|---:|---:|
| Streaming | Three connection attempts and up to 20 MB leased uncompressed input with in-flight headroom | 450 | 3 |
| Subscription controls | At most 36 subscribes and 36 unsubscribes per connection | 0 | 216 |
| Finalized creation | Up to two attempts each at discovery +12 and +22 seconds | 72 | 72 |
| Finalized outcome and input audit | Two scopes through age 246, up to eight pages each for 12 launches | 1,920 | 192 |
| Finality watermark | One slot/time pair per enrolled launch | 24 | 24 |
| **Ceiling** | Separate persistent ledger | **2,466** | **507** |

The stream uses a local limit, while provider in-flight bytes and metering are estimated. Full pages are capped at 100 returned transactions. Raw storage is capped at 96 MB with 8 MB rotation. The SQLite main file has a page limit of approximately 128 MB, with early stop and headroom checks for WAL and cache writes. Stop enrollment on the first cohort, candidate, pending, uncertainty, transport-attempt or stream-byte guard. Stop all work on the elapsed deadline, operator stop, provider halt, unrecoverable journal fault or storage guard. If outcomes do not settle before the hard session deadline, retain them as pending or unavailable. The estimates reserve attempts and do not imply billed credits. [Helius WebSocket metering](https://www.helius.dev/docs/rpc/websocket) · [Helius history metering](https://www.helius.dev/docs/rpc/gettransactionsforaddress) · [PumpPortal creation stream](https://pumpportal.fun/data-api/real-time/)

Predefined operational success for this smoke test requires 12 enrolled launches, at least eight with on-time age-60 decisions verified against finalized inputs, and terminal price evidence at both horizons for at least eight. Every cap, duplicate, outage and decision-time audit must reconcile. A live reconnect is validated only if it occurs and the records show a clean new acknowledgement and no signal across the gap. Shortfalls are reported as inconclusive for the corresponding operational claim. The old delivery experiment retains its original result and thresholds. This run cannot establish predictive validity merely by reaching these counts. If too few candidates and comparators qualify, or execution inputs remain unsupported, the associated result stays inconclusive or unavailable.

## Status and remaining work

- **Implemented and tested offline.** Durable collector workflow, the v1 rule set, separate finalized outcomes and audits, and the existing dashboard extension. The saved demonstration retains all six archived decision cutoffs as insufficient data and labels synthetic examples separately.
- **Operational validation pending.** Budget about 1–2 engineering hours after approval for the bounded run, reconciliation review and heartbeat analysis. A live recurrence is needed to attribute the original timeout.
- **Predictive validation pending.** Budget roughly 2–4 engineering hours to audit the first fresh cohort and register a held-out comparison after the reliability data is available. The time required to obtain an informative untouched sample depends on actual signal and outcome coverage.
- **Execution evidence pending.** Budget roughly 8–16 engineering hours for a historical configuration and permissions evidence adapter and transfer-level fee validation for one supported Pump variant. Availability and cost of historical configuration data still need to be verified. Optional holder, wallet and social sources do not block the current indicator.

[Offline demonstration data](indicator-offline-demonstration.json) · [Frozen archive](pilot-exploratory-freeze.json) · [Latest prospective experiment](integrated-prospective-result.md)
