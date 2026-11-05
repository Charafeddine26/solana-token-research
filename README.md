# GitHub continuation

Start with [HANDOFF.md](HANDOFF.md) for portable setup, current progress, local data recovery and the next pending experiment. Historical workspace commands below retain their original context.

# Solana token research suite

Bounded local collection and replay for a narrow set of Pump SOL launches. The suite preserves raw provider evidence, measures how much of the opening ten minutes it can account for, and shows what had actually arrived at any replay cutoff. It does not submit transactions, generate trading recommendations, or calculate simulated net returns.

## Run it

Run from the existing workspace. Python 3.11+ on macOS/Linux is required; the only third-party dependency is pinned in `requirements.txt`. SQLite and the HTTP server come with Python.

```sh
cd /Users/charafeddine/Documents/Codex/2026-11-03/th/outputs/token-research-suite
python3 -m venv ../../work/token-research-suite/.venv
../../work/token-research-suite/.venv/bin/python -m pip install -r requirements.txt
source ../../work/token-research-suite/.venv/bin/activate
python -m unittest discover -s tests -v
python -m suite status
python -m suite serve --port 8767 --seconds 7200
```

Open [the local dashboard](http://127.0.0.1:8767/). The dashboard reads the database and never loads the API key. Run the collector in a separate terminal:

```sh
python -m suite collect smoke --seconds 1800
python -m suite status
python -m suite stop
python -m suite resume smoke --seconds 1800
python -m suite collect pilot --seconds 2700
python -m suite resume pilot --seconds 2700
```

Run the pilot after reviewing the smoke results. The collector requires five finished smoke windows and at least four with complete curve scope before starting the pilot. `collect` and `resume` use the same persistent cohort and ledger. Stop either foreground process with **Ctrl-C**, or stop the active collector from another terminal with `python -m suite stop`. Optional `--report /absolute/path.json` writes an audit snapshot when the collector stops. The collector also handles SIGTERM and always has a session deadline. A workspace lock prevents concurrent collectors. A completed cohort has no more admissions; a paused cohort can resume its pending work. Confirmed history results are reused. An interrupted in-flight reservation is kept. Auth, quota, and budget halts persist; inspect the cause before any operator intervention. Do not delete or switch the pilot database to obtain more budget.

The backend reads only `HELIUS_API_KEY` from the pre-existing `/Users/charafeddine/Documents/Codex/2026-11-03/th/work/helius.env`. Never copy it into source or output files. No PumpPortal key, account, wallet, paid stream, or subscription is used. The current database is `/Users/charafeddine/Documents/Codex/2026-11-03/th/work/token-research-suite/pilot.sqlite` (SQLite WAL). Use SQLite's `.backup` or backup API for a consistent copy. Migration `migrations/001.sql` applies transactionally to this separate database only. The legacy knowledge base stays untouched.

## Population and coverage

- Process free PumpPortal creation arrivals in order. Deduplicate by mint across cohorts. Cheap prefilter: provider marks Pump creation and non-Mayhem, with valid mint, creation signature and curve. Verify the exact finalized Pump `create_v2`, curve, six-decimal Token-2022 mint, native SOL quote, and absence of Mayhem, cashback and holder rewards. Exclusions have explicit reasons and do not use later trading performance. The discovery feed is a partial arrival stream. Offline and reconnect gaps can omit launches.
- Workers collect concurrently, sharing one RPC start limiter of 2/s. A provisional finalized checkpoint fetches one page for `[0,60s)` to preserve some early availability evidence without repeating a full scan; final curve and mint reference scans look at `[0,600s)` after a 45-second index grace. Both use a creation-slot lower bound, ascending slot/order and explicit pagination. Successful transactions use full parsed data. A separate curve query preserves failed signatures and error details. Detected migration pool addresses are queried within the same bounds; post-curve execution is unresolved in this version.
- “Complete curve” means terminal final queries, creation anchors in both curve and mint history, no detected cross-query omission of a decoded curve trade, and no detected curve transition or unresolved decoding problem. It is scoped to the indexed SOL curve and recorded checks. It does not certify full-market data, completeness of third-party indexing, or all token-account activity. An empty response alone cannot prove zero trading. A final cap, invalid page, absent anchor, or unresolved transition is retained with the reason and marks the result partial.
- Transaction signature deduplicates the transaction; a signature, outer/inner instruction path and decoder version identify an event. The decoder matches each Pump TradeEvent CPI to its exact trade invocation. It retains failed attempts and raw evidence for unresolved cases. Token amounts are raw integer strings plus decimals; SOL fields are integer lamports. Use curve-side lamports for flow, and a separate fee-inclusive quote where decoded. A wallet's native balance change is not used as a swap amount.
- Token holder balances are observations from captured account snapshots, with the curve excluded. They can be stale and may include unlabeled escrow or pool accounts. They are not a full holder distribution. Transfers, burns and minting are classified where supported; unseen token-account transfers can change any account between snapshots. Address counts are not people. Creator activity is keyed to the verified launch creator; fee recipients/configuration may change later.
- Budget: 10,000 reserved estimated credits and 1,500 requests across smoke, pilot, retries and restarts. Reserve 1 for `getTransaction` and 10 for full history pages limited to 100 or signature pages limited to 1,000. Conservatively count every attempt; cache hits use zero requests. Network/5xx/429 retries have a persistent cap, exponential delays and respect Retry-After. These totals are not the Helius billing dashboard.

## Replay and future outcomes

On each token, change the replay clock, age and equal window width (15/30/60 seconds). Historical event replay can show later backfilled chain events. Availability replay defaults its receipt cutoff to the decision age; supply a UTC Unix timestamp to inspect what had arrived at a different instant. Historical features are recomputed now, with the calculation time shown. Initial finalized creation verification and the first history checkpoint deliberately lag; this is a coverage pilot, not a sub-minute signal service. The last incomplete window is marked separately.

Run `python -m suite.audit smoke` or `python -m suite.audit pilot` for a reproducible JSON report with coverage checks, receipt lag, raw transaction links (via signatures), and independently matched SPL transfer amounts.

The dashboard exposes raw transactions and page evidence, plus JSON routes for status, token replay, context and paper decisions. The [PUMP10 reference](http://127.0.0.1:8767/reference/pump10) is a separate fixture view. The three reference transactions validate event decoding and ordering but do not enter the new sample.

Use `python -m suite context --help` for manually sourced X posts, exact-contract mentions, site claims, narrative notes and discovery observations. Use `python -m suite label --help` for confidence-tagged wallet labels. Publication precision and local recording time are separate. Axiom visibility requires its own cited observation. Neither external context nor labels enter the on-chain feature calculation.

Use `python -m suite paper --help` to store an availability replay snapshot with position in raw lamports, entry/exit delays, explicit fee assumptions, price source, exit rule and strategy version. Net outcome remains unavailable. The archive’s 0.0134 SOL Axiom round-trip preset is a historical observation, so it is not a default or a current cost estimate. A validated score needs live data with measured lag, verified executable quotes and fill assumptions, adequate time-separated samples, and a comparison of simple momentum, behavior, holder, labeled-wallet and combined approaches on the same untouched tokens. A move through $15K–$20K is research context, not an execution label.

## Sources and audit trail

- [Helius address-history parameters and billing](https://www.helius.dev/docs/rpc/gettransactionsforaddress), [credit costs](https://www.helius.dev/docs/billing/credits), and [rate limits](https://www.helius.dev/docs/billing/rate-limits), checked 2026-11-04. The standard Free RPC limit is 10 requests/s; this suite caps itself at 2.
- [PumpPortal free discovery documentation](https://pumpportal.fun/data-api/real-time/), checked 2026-11-04. The keyless creation subscription was verified by live smoke.
- [Pinned Pump IDL](https://github.com/pump-fun/pump-public-docs/blob/639b87fb45c3adeffa6f7c4a1bf0cb85e392bf22/idl/pump.json). The local subset includes account layouts, discriminators and event fields. See `fixtures/PROVENANCE.md`.
- The prior archive, its raw captures and the buyer-signal manifest were inspected. The legacy first page is not a complete history; a cursor is not a count of records remaining. Corrected source variants designated in the manifest take precedence. Identical snapshots were not counted as additional samples. The original nine flagged malformed rows, uncertain field mappings and missing checkpoints remain archived rather than used as training inputs.

## Bounded provisional probe

`python -m suite probe --plan` shows the combined stream, admission and finalized comparison reservation. `python -m suite probe --report /absolute/path.json` runs a single probe under the shared ledger. The probe reserves 100 credits for one Helius stream, allows up to 15 creation checks and 10 finalized comparison pages per each of three eligible launches, and has no automatic retry. Helius receipt and decoding use separate tasks. Finalized history starts after capture. Raw receipts and reconciliation updates are saved separately from the pilot cohort. For an interrupted probe with a saved error report, `--reconcile --report /absolute/path.json` recovers the saved capture without opening a new socket. The ledger prevents starting another probe after an initial reservation.

Pilot summaries list partial coverage cases alongside the full admitted denominator. Include these cases as incomplete or indeterminate for outcomes that require the missing interval.

## Offline validation

Run `python -m suite.offline_probe /absolute/path/to/raw-probe.jsonl /absolute/path/to/provisional-probe.json --output /absolute/path/to/offline-metrics.json` in the suite environment to replay the archived notification intake without connecting to a provider. The persisted journal contains original receipt and separate decode times. Availability frames use a configurable acknowledgement warm-up (default five seconds), then five-second receipt windows. The transport telemetry age is configurable (default ten seconds). Both are experimental settings. The report retains all enrolled launches and planned frames and compares qualifying creation hints with finalized creation receipts. Transport, subscription, activity and finalized reference coverage appear separately. The dashboard's `/provisional` page shows live probe status when available, followed by archived replay and its startup comparison.

Run `python -m suite.pumpswap --output /absolute/path/to/pumpswap-offline-audit.json` to cross-check saved swaps and vault deltas against the archived SQLite data in read-only mode. The PumpSwap schema subset is derived from the [pinned public IDL](https://github.com/pump-fun/pump-public-docs/blob/639b87fb45c3adeffa6f7c4a1bf0cb85e392bf22/idl/pump_amm.json). The two archived test fixtures carry the original transaction signature, transaction data and exact instruction identity. The prototype does not promote any partial coverage labels.

For the 24-launch profile, `python -m suite validate-provisional --plan` is a read-only preflight. A live start requires a separately authorized allocation of 2,442 estimated credits and 409 operations and a report path. It uses a one-run validation ledger and shares the collector lock with the pilot. Without the allocation it stops before reading provider credentials or creating a validation ledger.

## Experimental indicator v1

Open `/indicator` in the existing local dashboard. The v1 collector uses an isolated run registry and budget. The old collection, probe, validation, and replay commands remain available. Use `python -m suite.indicator_service plan` to print the registered settings without a provider connection. Use `python -m suite.indicator_demo --help` for the offline receipt demonstration.

After a separately approved allocation, start with `python -m suite.indicator_service start --run-id v1-smoke-01 --credits 2466 --operations 507`. Inspect or stop the same run with `python -m suite.indicator_service status --run-id v1-smoke-01` or `python -m suite.indicator_service stop --run-id v1-smoke-01`. Restarting the same ID keeps its reservations, deadline, cached evidence, and connection-attempt counters. The run registry and rotating receipt files live under the suite's existing work directory. A start command opens provider connections. Plan, status, stop, dashboard and demo are local operations.

### Run from the dashboard

With the local dashboard running, open `http://127.0.0.1:8767/`. The run controls guide you through reviewing and starting the indicator’s bounded live research run, viewing its status, and requesting a stop. Starting is the step that opens provider connections. The dashboard server itself and the saved research views are local. The command-line workflow above remains available.

The contract audit lives at `/contract-audit`. Use `python -m suite.knowledge population` to inspect indexed cohorts and `python -m suite.knowledge compare` to reproduce the frozen pilot comparisons. `python -m suite.knowledge sync --help` shows how to refresh the local index from archived reports, saved discovery exports and indicator registries. The discovery-only capture uses a separate bounded SQLite journal and exposes `capture`, `status`, and `export` through `python -m suite.discovery_cohort --help`. Only capture connects to the feed.

### Local evidence index and contract audit

Open `/contract-audit` from Launch Watch and enter a Solana mint address. The page
reports saved checkpoint measurements and the latest indexed evidence. A missing
mint or missing comparable outcomes remain explicit. The JSON link provides
the source paths, record hashes, and comparator membership. Opening an audit makes no provider request. The separately authorized
acquisition worker is described below.

Run these commands from the suite with its existing virtual environment active.

```sh
python -m suite.knowledge sync --archive /Users/charafeddine/Documents/Codex/2026-11-04/research-background-and-intended-use-the-2/outputs
python -m suite.knowledge population
python -m suite.knowledge compare
python -m suite.knowledge contract MINT
python -m suite.knowledge events MINT
```

Use `sync --discovery PATH` for lightweight capture files and `--registries DIR`
for a directory containing indicator run directories. The SQLite index stores
append-only, content-deduplicated evidence records keyed by cohort, mint, kind,
age, horizon, clock mode, version, source and payload hash. Unverified
discoveries do not count as enrolled. The original SQLite and journal files
remain the source of truth for raw evidence. The index can be rebuilt by rerunning
the local imports. A different index can be selected with `--db PATH` before
the subcommand.

The pilot comparison preserves the three frozen retrospective patterns and
reports missing outcomes separately from observed zero. The audit compares
prior age-120 pattern peers, or, when present, earlier on-time indicator
decisions with identical windows, age and version. For the latter, outcomes
count only if their recorded completion precedes the target decision. Price
changes describe marginal curve state. The comparison does not infer an
executable fill, wallet independence, or predictive performance.

## Finalized research batches and contract acquisition

`/research-batches` shows the separate discovery, eligibility, history, coverage and
cost counts. `/api/research-batches` includes the underlying status. Register a
batch locally, then use the same name to run and resume. The following example is
the proposed checkout and requires a separate allocation before the provider command.

```sh
python -m suite.research_run register finalized-checkout-01 --candidates 24 --target 6 --segments 1 --seconds 1200 --wall-seconds 5400 --credits 1632 --operations 342 --storage-bytes 160000000 --index-growth-bytes 64000000
python -m suite.research_run status finalized-checkout-01
python -m suite.research_run supervise finalized-checkout-01 --authorize-provider
python -m suite.research_run stop finalized-checkout-01
```

Use `run` for one foreground worker. Add `--drain-only` to process saved discovery
without opening a new discovery connection. Finalized queue work can still call
the provider in this mode. The supervisor restarts abnormal worker exits at most
twice under the original allocation. Re-enter with the same name after a manual
stop or machine restart, within the original deadline. Capture uses bounded
connection attempts and records intervals with unknown coverage. A permanently
stopped or expired batch remains available for local inspection. Check discovery
and index main-file caps separately from transient SQLite rollback space. The
global collector lock serializes provider work with other collectors.

For contract audit, search or paste the address at `/contract-audit`. Complete
cached evidence can be reused immediately. For missing evidence, the local form
queues a per-mint job after explicit consent to the listed limits. A worker can
start it after that authorization.

```sh
python -m suite.audit_jobs status MINT
python -m suite.audit_jobs run MINT --authorize-provider
python -m suite.audit_jobs stop MINT
```

The batch and audit databases store immutable allocation settings, durable
per-mint jobs, ordered creation hints, bounded history scopes and pages, cached
responses and attempt reservations. The index stores versioned evidence and
references the ledger for raw payloads. History is retrospective and does not
stand in for receipt evidence. Materialized price outcomes are marginal curve
state changes. A separately labelled 0.05 SOL model remains unavailable when
historical fee, permission and liquidity inputs cannot be verified.
