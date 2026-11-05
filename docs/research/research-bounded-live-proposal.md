# Proposed first live checkout of the finalized research pipeline

**Pending a separate allocation.** The earlier prospective experiment and the indicator smoke plan have separate budgets. No provider connection was opened for this implementation or its verification.

## Registered design

- Use one creation-only PumpPortal connection at a time, one 20-minute journal segment and at most three connection attempts. Keep the first 24 distinct qualifying discovery candidates in receipt order. Provider index lag or omissions that affect all three scopes can still limit verification. Retain the raw journal, duplicate hints, exclusions, gaps and candidates beyond that cap.
- Assign detailed history to the first six eligible distinct mints within that prefix. Check exact finalized creation. Preserve quiet, unsupported, partial and unsuccessful cases with their dispositions. The target is six history assignments, with actual attempts and coverage reported separately.
- Run within 90 minutes from first start, including post-capture processing. The optional supervisor may restart the same worker at most twice, using the original deadline, connection counter, cache and ledger. Allow successful in-flight responses to finish persisting. Stop before any additional reservation once the cap, stop command or deadline applies.
- Attempt history for ages 0 through 246 seconds. At ages 30 and 60, materialize retrospective behavior and marginal curve-price movement over the next 60 and 180 seconds. Check finalized chain time before scanning. Bound each of the curve, curve token-account and mint scopes to four full pages of up to 100 transactions, with at most two attempts per request. Preserve missing intervals, migrations, configuration barriers and execution unavailability.
- No Helius trade stream, current-wallet enrichment, social calls, transactions or funding. This checkout tests the finalized pipeline. The prior prospective delivery result stays inconclusive. Its registered 24-enrollment, 120-trade, 12-active-launch, 95% recall and 5-second p95 criteria remain in place for a separately authorized repeat.

## Allocation requested

| Component | Maximum reservation | Counted operations |
|---|---:|---:|
| Creation-only discovery, connection and subscription per attempt | 0 estimated Helius credits | 6 |
| Finalized identity, 24 candidates × three distinct hints × two attempts | 144 | 144 |
| Finality watermark, six launches × two slot/time observations × two attempts per call | 48 | 48 |
| Detailed history, six launches × three scopes × four pages × two attempts | 1,440 | 144 |
| **Hard ceiling** | **1,632 estimated Helius credits** | **342** |

Count reservations conservatively, including failed or interrupted requests, and reuse cached successes. Current Helius method documentation lists 10 credits per response of up to 100 full transactions and 1 credit for each standard historical lookup used here. Account-specific access and the billed total still require live confirmation. PumpPortal lists the creation feed as free. [Helius address history](https://www.helius.dev/docs/rpc/gettransactionsforaddress) · [Helius credits](https://www.helius.dev/docs/billing/credits) · [PumpPortal fees](https://pumpportal.fun/fees/)

Main SQLite file ceilings are 32 MB for discovery, 160 MB for the batch ledger and raw history, and 64 MB of allowed growth over the shared index size at registration. With the current approximately 4.3 MB index, provision 560 MB of local space for main files and transient rollback journals. The per-database page ceilings are enforced in code. The 560 MB figure is disk provisioning for SQLite sidecars and overhead.

## Acceptance and reporting

Record every cohort disposition, page and retry. Require six actual detailed-history attempts, at least four launches with verified behavior at both checkpoints, and at least four launches with both price horizons at both checkpoints. Reconcile all counted operations, record storage and compare reservation totals against provider usage if available. A shortfall stays visible and ends the checkout at its original limits. A live reconnect or crash-recovery claim requires actually observing the relevant interruption and reconstructing the gap. Quiet, migrated or unsupported cases observed in this batch remain in the audit.

Report counts for observed addresses, queued addresses, checked eligibility, eligible, history assigned, history attempted, behavior covered, outcomes covered and execution supported. Report retrospective price directions and missingness separately from the existing 0.05 SOL model. Historical global fees, execution permissions and both legs' usable real reserves remain unverified. The checkout does not test predictive usefulness.

## Scale trade-off

The projections below assume 1,200 distinct verification candidates, at least 1,000 eligible launches, and up to 24 one-hour discovery segments. The eligibility rate and required number of segments are unmeasured. All history rows use the same bounded attempt policy as the checkout.

| Design | Detailed-history attempts budgeted | Estimated credits ceiling | Counted operation ceiling |
|---|---:|---:|---:|
| Full research target | 1,000 | 255,200 | 39,344 |
| Representative smaller research population | 100 | 32,000 | 10,544 |

The full target budgets six creation requests per candidate and, per detailed case, 24 history calls plus eight watermark calls. At the worker's roughly two RPC starts per second, 39,200 RPC attempts alone would require roughly 5.5 hours at the cap, plus discovery and backoff. Use observed response bytes and index growth from the checkout to size subsequent batches. The older pilot database occupies approximately 745 MiB on disk for a different 600-second design, so its size is context for provisioning. Do not assume equivalent per-launch storage.

For the smaller design, freeze the discovery frame and eligibility policy first, then select a simple random sample of up to 100 eligible mints by the lowest seeded mint hashes, with the seed registered before inspection. Attempt each selected history even when quiet or difficult. This would establish a 100-attempt research population, plus a larger eligibility registry. The worker supports a fixed hash inclusion rule and a history target. Exact lowest-hash selection after the eligibility frame is sealed is a proposed separate dispatch procedure.

The earlier integrated run reserved 1,509 estimated credits and 37 counted operations. Its saved byte and request accounting estimated roughly 270 credits of observed work, with the provider bill unverified. It stopped after three enrolled launches. The new fixture reproductions use real saved transactions and simulated responses, so their ledger counts are useful for checking accounting logic and are excluded from measured live costs. [Archived integrated result](integrated-prospective-result.md)
