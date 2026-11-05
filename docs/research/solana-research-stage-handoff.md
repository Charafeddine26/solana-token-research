# Solana research foundation and collection plan

The current implementation is the existing suite in `/Users/charafeddine/Documents/Codex/2026-11-03/th/outputs/token-research-suite`. The pilot database, provider receipts, reconstructed outcomes, manual PUMP10 investigation, and versioned indicator definitions remain source evidence. The knowledge base indexes existing evidence and gives the dashboard a contract address audit. In the latest reported three-launch experiment, live decisions were unavailable and finalized evidence supported 12 price comparisons. The separate v1 checkout had no registry or run when inspected. The prior allocation does not authorize a new run. [Frozen pilot](pilot-exploratory-freeze.json) · [Prior live evidence](integrated-prospective-result.md)

| Stage | Deliverable and evidence | What remains |
|---|---|---|
| A. Collection | Existing bounded v1 collector, durable reservations, reconnects, receipt journaling, and offline fault tests. An event-loop gap over five seconds or a material clock jump now stops the run and opens a coverage gap. A fresh pong on wake cannot bridge that gap. | Live unattended checkout and observation of a genuine reconnect. The original heartbeat failure remains unexplained. |
| B. Scale | Standalone lightweight discovery capture with persistent limits and a bulk import path. Tiered cost model below. | Live measurement of the broad feed, then a separately budgeted finalized-eligibility queue and deterministic history dispatch at scale. |
| C. Knowledge base | Separate SQLite index of cohort, contract identity, features, price outcomes, and references to archived evidence. Offline imports and reproducible queries. | More prospective evidence, complete holder and wallet relationships, historical fees and permissions. |
| D. Patterns | Fixed checkpoint and horizon definitions, existing exploratory pattern comparisons and explicit coverage. | Chronological prospective comparison, excursions and time to outcome on a registered sampling resolution. |
| E. Contract audit | Lookup by exact mint in the existing dashboard, historical comparison and sample coverage for supported records. | New or uncollected contracts require evidence. Historical comparison remains descriptive. |
| F. Indicator | Existing versioned baseline, immutable decisions, separate eligibility and outcome audit, and registered 0.05 SOL paper assumptions. | Operational and held-out predictive validation. Executable returns remain unsupported without historical fee and permission evidence. |

## Collector operations and live checkout

Launch Watch supports Start and Stop at [the local dashboard](http://127.0.0.1:8767/). The terminal equivalents are below. Use the **same run ID** to recover an interrupted run within its original deadline and allocation. The machine must remain awake during live collection. Brief network failures use the existing reconnect limits and fresh acknowledgements. After sleep or an event-loop stall, the process records a gap and stops. Restart within the original deadline if capacity remains. Previously reserved operations and byte leases stay charged against the local cap. Archived receipt times and past decisions remain immutable. If the time limit has passed, retain the incomplete record.

```sh
source ../../work/token-research-suite/.venv/bin/activate
python -m suite.indicator_service plan
python -m suite.indicator_service status --run-id v1-smoke-01
python -m suite.indicator_service stop --run-id v1-smoke-01
```

A separately approved v1 checkout would use `python -m suite.indicator_service start --run-id v1-smoke-01 --credits 2466 --operations 507`. Purpose is unattended operation and recovery. The existing plan caps the session at 20 minutes, 12 enrolled launches, 2,466 estimated credits and 507 provider operations. Its storage caps are 96 MB of raw journal and an approximately 128 MB database with WAL headroom checks. Deadline, storage, transport, budget and operator stops apply. Expected output is receipt evidence, gap and acknowledgement records, a reservation ledger, and cohort-wide counts of on-time decisions and finalized outcomes. A run with no reconnect leaves live recovery unverified. [Detailed live checkout and acceptance criteria](indicator-implementation-and-run-plan.md)

## Growing the population

Scope the initial registry to **observed PumpPortal creation candidates** and the finalized cohort to supported Pump SOL launches using the existing decoder. A feed reconnect creates a new observed segment. A broad capture can log quiet, busy and subsequently unsuccessful launches because the collection trigger is creation. Current capture accepts a well-formed Pump candidate with a non-Mayhem flag, while the existing finalized eligibility check rejects unsupported reward variants and verifies exact creation identity. Discovery hints alone remain unverified. Helius account allowance and remaining credits are private account state and have not been checked. [PumpPortal creation subscription](https://pumpportal.fun/data-api/real-time/) · [Helius plans and metering](https://www.helius.dev/docs/billing/credits)

| Depth | Per unit and coverage | 1,000 verified launches | 10,000 verified launches |
|---|---|---:|---:|
| Broad discovery | One keyless creation feed. Zero Helius credits. Preserve raw frames, mint, signature, time, deduplication, and gaps. No trade features or returns. | Up to 6,000 well-formed candidate hints in the planning envelope | Up to 60,000 candidate hints |
| Finalized eligibility | Allow up to six candidates and two standard lookups per target launch. Stop at the candidate/attempt cap even if the verified target is missed. Record exclusions and indeterminate cases. | 12,000 credits / 12,000 operations | 120,000 / 120,000 |
| Representative finalized history | Preselect 10% using a preregistered independent hash of seed and mint after eligibility. Reserve per selected launch two watermark calls and up to 16 full pages across curve and mint through age 246. No original availability evidence from historical requests. | 16,200 credits / 1,800 operations for up to 100 | 162,000 / 18,000 for up to 1,000 |
| Combined planning ceiling | Includes full attempts and page caps. Chunk in repeatable batches with separate allocations and stop before exceeding the cap. | **28,200 estimated credits / 13,800 operations** | **282,000 / 138,000** |

For a hard sample ceiling, close enrollment before assigning the lowest seeded hashes and retain up to 100 or 1,000 members. Record the frozen selection seed and algorithm, each member's rank, the eligible denominator, and inclusion probability `sample_size / eligible_count`. Keep exceptions and unselected rows. Selected incomplete histories remain in denominators. Run a separately registered live subset when testing information that was actually available at decision time. Use a separate quota for creator, wallet, holder or manually selected case studies. Post-migration pool history and historical execution configuration require additional scopes. The table excludes those and live event streaming.

Observed evidence supports the planning assumptions but does not establish sustained rates. The frozen pilot had 511 discovery records for 100 admitted launches. The joined pilot hint payload averaged roughly 605 bytes. The pilot database used 780 MB for 105 admitted pilot and smoke launches including raw RPC cache, repeated transaction JSON and indexes. The local ledger used 9,742 estimated credits across 1,221 operations for those runs and earlier probe work. The last integrated run reserved 1,509 estimated credits across 37 operations and observed 2.97 MB streamed. Estimated consumption was about 270 credits for three enrolled launches. These are local measurements and estimates, with no verified provider bill. Detailed history in that run used 20 pages for three launches. Actual page counts, costs and eligibility rates can vary materially. [Last integrated experiment](integrated-prospective-result.md)

Provision about 10 MB and 100 MB for broad discovery storage at the two scales as planning allowances, using about 3.6 MB and 36 MB of candidate payload before SQLite indexes, other frames and overhead. Budget roughly 0.75 GB and 7.5 GB for the representative detailed sample as an initial conservative disk allowance, using the prior intensive archive size as a proxy. Reserve additional disk for temporary files and backups. The implemented discovery capture caps its main SQLite file at 32 MB per segment, with up to 100,000 frames, one hour and three connection attempts. Rotate to a new segment only as part of an approved collection plan and retain the previous evidence. Keep one active capture per workspace.

At an assumed 50–200 verified launches/hour, collection time is roughly **5–20 hours** for 1,000 or **50–200 hours** for 10,000. The pilot observed 100 eligible launches over about 21 minutes of launch time. Its rate is one short sample. The existing RPC client spaces calls by about half a second. At two operations per second the full cap would take at least **1.9 or 19.2 hours** of RPC service, separate from feed gaps, watermark waits, cooldowns and outages. The published Free-plan limit is 10 standard RPC requests/second. Confirm actual endpoint limits before increasing the local rate. Each full history page of at most 100 transactions is budgeted at 10 credits. The existing live checkout reserves 450 credits for connections and metered bytes, with headroom. [Helius rate limits](https://www.helius.dev/docs/billing/rate-limits) · [History pricing](https://www.helius.dev/docs/rpc/gettransactionsforaddress) · [WebSocket pricing](https://www.helius.dev/docs/rpc/websocket)

The first scale step is an explicitly authorized **one-hour discovery-only segment**. It uses one keyless creation feed at a time, up to three attempts, zero Helius credits and operations, no more than 100,000 frames and a 32 MB main SQLite cap. Stop on deadline, capacity, or operator interrupt. Deliver actual candidate rate, raw bytes, eligibility hints and gap durations. It cannot measure verified eligibility rate without an additional finalized lookup allocation. This step and the 12-launch checkout are separate proposals. No new provider session was started during implementation.

## Reproduce the research locally

Run these commands from the existing suite directory with its virtual environment active. The knowledge index lives in `../../work/token-research-suite/knowledge.sqlite`. Its `records` table keys observations by cohort, mint, record type, checkpoint, horizon, mode, version, source and content digest. Reimports of unchanged evidence are idempotent. The source artifacts retain raw evidence and original timestamps. Completed indicator runs index their registry automatically, and an offline sync can repair a missed index update.

```sh
python -m suite.knowledge sync --archive /Users/charafeddine/Documents/Codex/2026-11-04/research-background-and-intended-use-the-2/outputs
python -m suite.knowledge population
python -m suite.knowledge compare
python -m suite.knowledge contract D4w945nTU316oWvpbJDYdmHWXbF4rjsy5jrgfDEj1JuT
```

Open [Audit a contract](http://127.0.0.1:8767/contract-audit) from Launch Watch and paste the exact mint. The example mint has 18 same-pattern earlier pilot comparisons with 14 available outcomes at +60 seconds and 14 comparisons with 12 outcomes at +180 seconds. It matches all three frozen patterns at age 120, excludes the target from its cohort baseline and filters later horizons out of the comparison. The pilot view is explicitly retrospective. Future observed v1 comparisons require the same age, rule version, observation windows and a decision recorded on time. The analogous outcome must have been recorded before the target cutoff. An absent contract or unavailable comparison yields an explicit coverage limitation. The JSON detail links comparison membership and source evidence.

For a separately authorized discovery segment, use `capture` with a unique database and cohort. Ctrl-C requests stop. Use `status` with the same path and cohort. Restarting that file retains its absolute deadline, attempts and raw evidence. The commands below show the complete workflow. The last two commands are offline and work with an existing capture.

```sh
python -m suite.discovery_cohort capture --db ../../work/token-research-suite/broad-001.sqlite --cohort broad-001
python -m suite.discovery_cohort status --db ../../work/token-research-suite/broad-001.sqlite --cohort broad-001
python -m suite.discovery_cohort export --db ../../work/token-research-suite/broad-001.sqlite --cohort broad-001 > ../../work/token-research-suite/broad-001.jsonl
python -m suite.knowledge sync --discovery ../../work/token-research-suite/broad-001.jsonl
```

Plan roughly 1–2 engineering hours for the bounded v1 checkout and review once approved. The broad segment itself is up to one hour. Allow roughly 1–2 engineering days after measuring candidate rates to build and test the broad finalized-verification queue and representative history dispatch, including batch budget enforcement and an initial coverage audit. The first 1,000-launch collection estimate above is conditional on that work and the observed rate. Later execution evidence and held-out evaluation are separate stages.
