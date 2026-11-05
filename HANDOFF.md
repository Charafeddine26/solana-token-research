# Continuation handoff — 2026-11-05

## Goal

Build a large evidence-backed Solana launch knowledge base, study favorable purchase setups, audit individual contracts against historical cases, and prospectively evaluate an experimental buying indicator. Collection should run without GPT supervision. No profitable edge is established.

## Start here

- [Acceptance matrix](docs/research/research-acceptance-matrix.md)
- [Independent offline acceptance](docs/research/research-independent-acceptance.md)
- [Defects and resolutions](docs/research/research-defect-log.md)
- [Gate 3 batch-100-01 pre-registration protocol](docs/research/research-batch-100-descriptive-protocol.md)
- [Gate 2 live checkout addendum & formal correction](docs/research/research-checkout-addendum.md)
- [Pagination diagnosis & selection bias analysis](docs/research/research-pagination-diagnosis-and-improvements.md)
- [Next live step & calibrated scale proposal](docs/research/research-next-live-and-scale-proposal.md)
- [Pending live checkout and scale budget (original registration)](docs/research/research-bounded-live-proposal.md)
- [Research history](docs/research/)

These reports are historical snapshots. Preserve them; write new evidence separately. Absolute paths in archived reports refer to the original Mac and are provenance, not portable dependencies.

## Current completion

Gate 1 is reported offline-verified for the bounded supported Pump SOL pipeline. Saved discovery can proceed through finalized eligibility, paginated history, behavior, marginal curve outcomes and indexed contract audit. Persistent jobs retain original budgets and progress. Contract acquisition is capped, reuses saved discovery hints and is explicitly queued. Pre-checkout offline fixes for provider cooldown propagation, inter-segment verification grace waiting, segment storage-cap cleanup, relocated workspace path/source handling, configurable pagination continuation (`PIPE-07`), and Sealevel read-only curve reference bypass (`BAR-01`) have been implemented and independently verified across 92 unit tests (`.venv/bin/python -m unittest discover -s tests -v`) plus the archived-byte replay and prospective/budget audit scripts.

Gate 2 live operational checkout was formally **PASSED** following the execution of `operational-checkout-02`:
- **Baseline Run (`finalized-checkout-01`)**: Completed 6 history attempts within budget (516 of 1,632 credits, 84 of 342 ops, 0 restarts), but achieved verified behavior/outcomes on only 3 launches (threshold $\ge 4$). The discrepancy was formally documented in [checkout addendum](docs/research/research-checkout-addendum.md) and preserved intact as an immutable baseline.
- **Operational Checkout 02 (`operational-checkout-02`)**: Registered and executed under supervision with `page_cap = 8` and affirmative Sealevel read-only curve reference bypass. Completed within hard ceilings: exactly 79 operations consumed (ceiling 486), 457 estimated credits reserved (ceiling 3,072), 0 supervisor restarts, 0 errors. All 6 enrolled launches were attempted: **6 of 6 achieved verified behavior coverage** (exceeding $\ge 4$ threshold), and **4 of 6 achieved verified outcome coverage across all 4 horizons** (Ordinals 6, 8, 9, 16; meeting $\ge 4$ threshold). Two launches remained partial due to on-chain barriers: Ordinal 1 (`fee_instruction` at age 88s) and Ordinal 2 (`unsupported_curve_account_reference` with mutating external reference at age 66s). No scopes were page-capped.
- Live restart/reconnect recovery was unobserved (0 interruptions). Predictive usefulness and executable returns remain unverified.

Gates 3 and 4 remain open: establishing the 1,000-launch detailed research population and prospective indicator evaluation. Full holder distributions, wallet relationship analysis and social enrichment remain incomplete. Historical execution fees, permissions and both legs' usable reserves are insufficient for executable net returns.

The knowledge archive now contains 3,325 rows in `knowledge.sqlite` across 4 cohorts (size 10.66 MB): 101 known contracts in `finalized-checkout-01` (16 enrolled, 6 history attempted), 24 candidates in `operational-checkout-02` (16 enrolled, 6 history attempted), alongside the 100 frozen pilot launches (95 complete scoped windows, five partial) and the earlier three-enrolled-launch integrated experiment. Additional discovery records are not studied launches. Reconstructed pilot price outcomes cover 78 at +60 seconds and 74 at +180 seconds after age120. The earlier delivery study remains inconclusive. Positive buying persistence had four gains, four unchanged and three declines after reconstruction; do not describe the original four-for-four subset as an established edge.

## Portable setup and relocated runtime state (macOS/Linux)

Python 3.14 was used on the original Mac. The suite uses POSIX file locking. Windows is not validated.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export SOLANA_RESEARCH_WORK="$PWD/work"
mkdir -p "$SOLANA_RESEARCH_WORK"
python -m unittest discover -s tests -v
python -m suite.knowledge sync --archive docs/research
python -m suite.knowledge population
python -m suite serve --port 8767 --seconds 7200
```

Open `/contract-audit`, `/research-batches` or `/indicator` on http://127.0.0.1:8767. A fresh clone can rebuild the archived derived evidence index; raw-transaction views and original live receipts require the separate local archive. Rebuilding may report missing original receipt journals; it must not pretend those bytes were restored. When the local runtime archive (`work/token-research-suite/`, `work/prospective-20261105-01/` and `work/helius.env` with mode `0600`) is present in `<cloned-repo>/work`, `suite/store.py` defaults `WORK` to `<cloned-repo>/work` and `suite/knowledge.py` deduplicates identical records across relocated provenance paths while preserving all frozen hashes and original ledger counts.

Set `SOLANA_RESEARCH_WORK` in each new shell **before importing/running the suite**. It holds `token-research-suite/` state and `helius.env`. For a future authorized provider run, copy `.env.example` to `$SOLANA_RESEARCH_WORK/helius.env`, set its API key locally and restrict its permissions with `chmod 600`. Never commit credentials. No key is needed for offline tests or archived report imports.

## Continue on the original Mac or relocated clone

The original source checkout is:
`/Users/charafeddine/Documents/Codex/2026-11-03/th/outputs/token-research-suite`

Existing runtime state on the original Mac was copied (without `.venv`, preserving sidecars, permissions and budget ledgers) from:
- `/Users/charafeddine/Documents/Codex/2026-11-03/th/work/token-research-suite` -> `<cloned-repo>/work/token-research-suite`
- `/Users/charafeddine/Documents/Codex/2026-11-03/th/work/helius.env` -> `<cloned-repo>/work/helius.env` (`0600`)
- `/Users/charafeddine/Documents/Codex/2026-11-04/research-background-and-intended-use-the-2/work/prospective-20261105-01` -> `<cloned-repo>/work/prospective-20261105-01`

Do not point two collectors at the same state simultaneously.

The raw state is about 840 MB (including `prospective-20261105-01`) and is intentionally not in Git. It includes SQLite databases, caches, journals and original ledgers (`pilot.sqlite`: 1,221 ops / 9,742 credits; `provisional-validation.sqlite`: 144 ops / 761 credits; `prospective-20261105-01/experiment.sqlite`: 37 ops / 1,509 credits). GitHub holds source, fixtures, tests and derived reports, not a complete raw-data backup. To migrate full progress, stop collectors cleanly and securely transfer the whole runtime-state directory, preserving ledgers and any SQLite sidecars together; transfer credentials separately. Keep original absolute provenance references, and document any relocation. Do not reset budgets during migration. Additional old manual evidence lives under `/Users/charafeddine/Documents/Codex/2026-11-04/ope/outputs`.

## Next action

Gate 2 live operational checkout is formally **PASSED**:
- **Baseline Run (`finalized-checkout-01`)**: Completed 6 history attempts within budget (516 credits / 84 ops), but achieved verified behavior/outcomes on only 3 launches. The discrepancy was documented in [checkout addendum](docs/research/research-checkout-addendum.md) and preserved as an immutable baseline.
- **Operational Checkout 02 (`operational-checkout-02`)**: Authorized by user and executed with `page_cap = 8` and affirmative Sealevel read-only curve reference bypass. Completed within hard ceilings:
  - 79 operations consumed (ceiling 486).
  - 457 estimated credits reserved (ceiling 3,072).
  - 0 supervisor restarts, 0 errors, all jobs terminal.
  - 6 of 6 launches behavior-covered (exceeding $\ge 4$ requirement).
  - 4 of 6 launches outcome-covered across all four horizons (Ordinals 6, 8, 9, 16; meeting $\ge 4$ requirement).
  - 2 launches remained partial due to on-chain barriers: Ordinal 1 (`fee_instruction` at age 88s) and Ordinal 2 (`unsupported_curve_account_reference` with mutating external reference at age 66s). No scopes were page-capped.
  - Storage: `discovery-01.sqlite` 172 KB (ceiling 32 MB); `pipeline.sqlite` 14.39 MB (ceiling 200 MB); `knowledge.sqlite` expanded by 1.93 MB to 10.66 MB (ceiling 64 MB growth).
  - Gate 2 acceptance criteria are fully met and independently verified.

The next action is to obtain authorization for and execute **`batch-100-01` (Gate 3 First 100-Attempt Batch)**:
- **Scope & Objective**: Collect up to the first 100 detailed-history attempts of the 1,000-attempt Gate 3 population with verified coverage (intake bounded by 200 candidates).
- **Pre-Registered Descriptive Protocol**: Complete descriptive analysis protocol and transition barrier framework pre-registered in [`docs/research/research-batch-100-descriptive-protocol.md`](docs/research/research-batch-100-descriptive-protocol.md). All corrections independently verified:
  - Fixed candidate cap of 200 is an intake bound, not a yield guarantee; any shortfall in eligible launches is reported without replacement or extension.
  - Non-enrolled candidates possess only creation metadata ($t=0$); unverified discovery frames are never called eligible. All behavioral patterns and outcomes are evaluated strictly within-cohort at identical checkpoints.
  - Missingness analyses are defined exclusively over comparable verified observation windows and normalized intensity rates ($\text{tx}/s$, $\text{lamports}/s$); truncated totals are prohibited from being treated as complete activity measures.
  - Universal fee assumptions are excluded; execution costs remain evidence-dependent, empirical, and separate from retrospective curve reconstruction.
- **Reconciled Configuration Parameters**:
  - `target = 100`: Target of up to 100 detailed-history attempts.
  - `candidates = 200`: Immutable prefix queue limit. Any shortfall in eligible yield is reported honestly without substitution.
  - `segments = 6` (or `8`), `seconds = 1200`: Discovery capture up to 2.0 hours (or 2.67 hours), automatically stopping once 100 eligible mints are assigned.
  - `page_cap = 8`: Configurable history capacity (800 txs/scope, 2,400 txs/launch).
  - `wall_seconds = 14400`: 4.0-hour hard supervisor deadline.
  - Storage limits: `pipeline.sqlite` ceiling of 1,000,000,000 bytes (1.0 GB); `discovery-*.sqlite` ceiling of 32 MB/segment; `knowledge.sqlite` growth ceiling of 100,000,000 bytes (100 MB).
- **Exact Hard Ceilings (Derived from Actual Configuration with REQUEST_ATTEMPTS = 2)**:
  - Candidate Verification: 200 candidates × 3 hints × 2 attempts = 1,200 operations, 1,200 credits.
  - Finality Watermark: 100 launches × 2 observations × 2 checkpoints × 2 attempts = 800 operations, 800 credits.
  - Detailed History: 100 launches × 3 scopes × 8 pages × 2 attempts = 4,800 operations, 48,000 credits.
  - Discovery Operations: 36 operations (6 segments) or 48 operations (8 segments), 0 credits.
  - **Total Operations Hard Ceiling**: **6,836 operations** (6 segments) or **6,848 operations** (8 segments).
  - **Total Credits Hard Ceiling**: **50,000 estimated Helius credits**.
  - Strict 1:1 request/operation matching, zero unbudgeted buffers.
- **Population Separation & Case Preservation**:
  - All 6 populations tracked separately: Discovered, Eligible, Attempted ($N \le 100$), Behavior-covered, Outcome-covered, Execution-supported (0).
  - Quiet, active, unsupported, and partial cases are strictly preserved without substitution. Failed launches are never replaced.
- **Execution-Model Team Coordination**:
  - Maintained on an isolated integration branch (`research/execution-model`, worktree `solana-token-research-execution`).
  - Collection, verification, and outcome definitions for `batch-100-01` remain strictly frozen during execution.
- **Authorization Boundary**: Existing allocation request remains pending. No provider spending or network calls are initiated until explicit user authorization is received. No live trading, token creation, or wallet funding.

## Main modules

- `suite/store.py`: state paths and legacy storage.
- `suite/discovery_cohort.py`: bounded creation discovery and gaps.
- `suite/research_run.py`: batch registration, supervision and controls.
- `suite/research_pipeline.py`: durable verification/history jobs.
- `suite/research_materialize.py`, `suite/curve_evidence.py`: derived evidence and coverage.
- `suite/knowledge.py`: evidence index and comparison logic.
- `suite/audit_jobs.py`: capped new-contract acquisition.
- `suite/knowledge_dashboard.py`: contract audit display.
- `suite/indicator*.py`: experimental rules, decisions and live controls.
- `tests/test_research_independent_*.py`: independent offline acceptance scenarios.

## Rules for the next agent

Preserve frozen cohorts and definitions. Separate historical chain behavior from decision-time availability. Do not turn missing data into zeros, addresses into independent people, partial balances into full holders, or marginal prices into achievable returns. Keep hard budgets, raw provenance and unsupported cases. Use independent review for changes and realistic failure tests. No trades, funding, token launches or social posts. Report software completion, live validation and predictive evidence separately.
