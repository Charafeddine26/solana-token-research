# Continuation handoff — 2026-11-05

## Goal

Build a large evidence-backed Solana launch knowledge base, study favorable purchase setups, audit individual contracts against historical cases, and prospectively evaluate an experimental buying indicator. Collection should run without GPT supervision. No profitable edge is established.

## Start here

- [Acceptance matrix](docs/research/research-acceptance-matrix.md)
- [Independent offline acceptance](docs/research/research-independent-acceptance.md)
- [Defects and resolutions](docs/research/research-defect-log.md)
- [Gate 2 live checkout addendum & formal correction](docs/research/research-checkout-addendum.md)
- [Pagination diagnosis & selection bias analysis](docs/research/research-pagination-diagnosis-and-improvements.md)
- [Next live step & calibrated scale proposal](docs/research/research-next-live-and-scale-proposal.md)
- [Pending live checkout and scale budget (original registration)](docs/research/research-bounded-live-proposal.md)
- [Research history](docs/research/)

These reports are historical snapshots. Preserve them; write new evidence separately. Absolute paths in archived reports refer to the original Mac and are provenance, not portable dependencies.

## Current completion

Gate 1 is reported offline-verified for the bounded supported Pump SOL pipeline. Saved discovery can proceed through finalized eligibility, paginated history, behavior, marginal curve outcomes and indexed contract audit. Persistent jobs retain original budgets and progress. Contract acquisition is capped, reuses saved discovery hints and is explicitly queued. Pre-checkout offline fixes for provider cooldown propagation, inter-segment verification grace waiting, segment storage-cap cleanup, relocated workspace path/source handling, configurable pagination continuation (`PIPE-07`), and Sealevel read-only curve reference bypass (`BAR-01`) have been implemented and independently verified across 88 unit tests (`.venv/bin/python -m unittest discover -s tests -v`) plus the archived-byte replay and prospective/budget audit scripts.

Gate 2 live operational checkout (`finalized-checkout-01`) was registered and executed under supervision with the authorized bounds (1,632 credits / 342 operations ceiling), completing 6 actual detailed-history attempts with 84 operations and 516 estimated credits reserved (0 supervisor restarts, 0 errors). All 6 assigned launches completed: 3 completed with verified behavior and all 4 marginal curve outcomes (Ordinals 6, 9, 11), 2 reached the fixed 4-page cap (400 transactions) on active curves (Ordinals 2, 12), and 1 encountered supported-population transition barriers (Ordinal 10: `fee_instruction` and `unsupported_curve_account_reference`). 

**Acceptance Discrepancy Correction**: The registered checkout required at least 4 launches with verified behavior and at least 4 launches with verified outcomes. The actual result was exactly 3. Therefore, while live end-to-end execution, budget compliance, and storage limits were demonstrated, **Gate 2 registered coverage acceptance is UNMET (3/4)**. Live restart/reconnect recovery was unobserved (0 interruptions). Predictive usefulness and executable returns remain unverified. Gate 2 remains open until a subsequent registered live run satisfies the coverage threshold. See [checkout addendum](docs/research/research-checkout-addendum.md).

Gates 3 and 4 remain open: establishing the 1,000-launch detailed research population and prospective indicator evaluation. Full holder distributions, wallet relationship analysis and social enrichment remain incomplete. Historical execution fees, permissions and both legs' usable reserves are insufficient for executable net returns.

The knowledge archive now contains 101 known contracts in `finalized-checkout-01` (16 enrolled, 6 history attempted), alongside the 100 frozen pilot launches (95 complete scoped windows, five partial) and the earlier three-enrolled-launch integrated experiment. Additional discovery records are not studied launches. Reconstructed pilot price outcomes cover 78 at +60 seconds and 74 at +180 seconds after age120. The earlier delivery study remains inconclusive. Positive buying persistence had four gains, four unchanged and three declines after reconstruction; do not describe the original four-for-four subset as an established edge.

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

Gate 2 live operational checkout (`finalized-checkout-01`) is reconciled, with its acceptance discrepancy formally corrected:
- 1,200s PumpPortal creation segment captured 101 observed mints, 80 candidates, 21 exclusions, 1 control frame, and 2 gaps.
- 24 queued prefix candidates evaluated: 16 eligible, 7 unsupported (SPL quote/mayhem/token program), 1 partial (create_v2 mismatch).
- First 6 eligible distinct mints assigned detailed history: all 6 attempted; 3 completed with verified behavior and outcomes (Ordinals 6, 9, 11); 3 partial due to 4-page cap on active curves (Ordinals 2, 12) and fee instruction barriers (Ordinal 10).
- 516 estimated Helius credits and 84 counted operations consumed (within the 1,632-credit / 342-operation authorization ceiling). 0 supervisor restarts needed.
- `discovery-01.sqlite`: 120 KB (ceiling 32 MB); `pipeline.sqlite`: 39.5 MB (ceiling 160 MB); `knowledge.sqlite`: grew by 4.35 MB to 8.7 MB (ceiling 64 MB growth).
- **Gate 2 registered coverage acceptance is UNMET (3/4 complete)**. Gate 2 remains open until a subsequent registered live run achieves the required coverage threshold.

The next action is to obtain authorization for and execute the **bounded next live step** ([detailed proposal](docs/research/research-next-live-and-scale-proposal.md)):
- **Option B (Operational Checkout 02)**: Fresh 20-minute creation segment, first 24 candidates, first 6 eligible launches with configurable `page_cap = 8` (providing **increased capacity** of up to 800 txs per scope / 2,400 per launch rather than a guaranteed resolution for extreme volume) and affirmative Sealevel read-only curve reference bypass active. Ceilings: **3,072 estimated Helius credits / 486 operations** (derived from strict 1:1 request/operation matching under `REQUEST_ATTEMPTS = 2` retry bounds, removing all zero-operation credit buffers), 200 MB storage, 90-minute deadline. Predefined acceptance: 6 attempts, $\ge 4$ behavior-covered, $\ge 4$ outcome-covered.
- **Option A (Diagnostic Supplement 01)**: Targeted continuation of Ordinals 2 and 12 using persisted cursors to test live `continue_history` without mutating the original run. Ceilings: **308 estimated credits / 38 operations**, 30 MB storage, 15-minute deadline.
- **Scale Calibration & Population Reconciliation**:
  - The 6 distinct populations are tracked separately: 1. Discovered (101), 2. Eligible (16/24), 3. Attempted (6), 4. Behavior-covered (3), 5. Outcome-covered (3), 6. Execution-supported (0).
  - The observation window spans 0 to 246 seconds relative to creation (`END_AGE = 246s`), with checkpoints at age 30s and 60s. From age 60s, horizon +180s reaches age 240s ($60 + 180 = 240\text{s} \le 246\text{s}$). Never conflate with older pilot's age-300 horizon.
  - The 1,000-launch scale projections are preliminary **sensitivity estimates based on 6 attempts, rather than established ceilings or true cost distributions**. Active launches requiring 4–10 pages per scope push projected consumption across a sensitivity range from 83,500 credits (baseline 4-page cap) to 183,500 credits / 21,500 operations / 11.5 GB storage (conservative ceiling with 50% active curves at 10-page depth).
  - Recommended scale execution uses batched segments of 50–100 attempts (~11,000–14,500 credits per 100 attempts).
- **Instruction Barrier Policy**:
  - Read-only curve reference bypass requires complete, affirmative proof (explicit boolean `writable: false`, intact balances $\Delta = 0$, resolved non-writable ALTs); any missing or ambiguous evidence fails closed to `unsupported_curve_account_reference`.
  - `fee_instruction` (`sweep_creator_fee`) remains actively enforced in code as **both a marginal-price reconstruction barrier and an execution limitation** because fee distributions alter real curve SOL reserves and unmodeled distributions break the reserve timeline.
- **Authorization Boundary**: No provider spending is initiated in this prompt. Explicit user authorization is required before opening network connections.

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
