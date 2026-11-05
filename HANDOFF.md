# Continuation handoff — 2026-11-05

## Goal

Build a large evidence-backed Solana launch knowledge base, study favorable purchase setups, audit individual contracts against historical cases, and prospectively evaluate an experimental buying indicator. Collection should run without GPT supervision. No profitable edge is established.

## Start here

- [Acceptance matrix](docs/research/research-acceptance-matrix.md)
- [Independent offline acceptance](docs/research/research-independent-acceptance.md)
- [Defects and resolutions](docs/research/research-defect-log.md)
- [Pending live checkout and scale budget](docs/research/research-bounded-live-proposal.md)
- [Research history](docs/research/)

These reports are historical snapshots. Preserve them; write new evidence separately. Absolute paths in archived reports refer to the original Mac and are provenance, not portable dependencies.

## Current completion

Gate 1 is reported offline-verified for the bounded supported Pump SOL pipeline. Saved discovery can proceed through finalized eligibility, paginated history, behavior, marginal curve outcomes and indexed contract audit. Persistent jobs retain original budgets and progress. Contract acquisition is capped, reuses saved discovery hints and is explicitly queued. Pre-checkout offline fixes for provider cooldown propagation, inter-segment verification grace waiting, segment storage-cap cleanup and relocated workspace path/source handling have been implemented and independently verified across 74 unit tests (`docs/github-verification.txt`) plus the archived-byte replay and prospective/budget audit scripts.

Gates 2–4 remain open: live operational validation, a 1,000-launch detailed research population, and prospective indicator evaluation. Full holder distributions, wallet relationship analysis and social enrichment remain incomplete. Historical execution fees, permissions and both legs' usable reserves are insufficient for executable net returns.

The knowledge archive contains the 100 frozen pilot launches (95 complete scoped windows, five partial) and the earlier three-enrolled-launch integrated experiment. Additional discovery records are not studied launches. Reconstructed pilot price outcomes cover 78 at +60 seconds and 74 at +180 seconds after age120. The earlier delivery study remains inconclusive. Positive buying persistence had four gains, four unchanged and three declines after reconstruction; do not describe the original four-for-four subset as an established edge.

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

Review and authorize the pending six-launch finalized-pipeline checkout (`finalized-checkout-01`). It is a 20-minute discovery segment (`1200` seconds) and up to 90 minutes (`5400` seconds) overall, capped at **1,632 estimated credits** and **342 counted operations** (`160,000,000` bytes batch DB cap, `64,000,000` bytes index growth cap). It has NOT been authorized by this GitHub upload. Read [the live proposal](docs/research/research-bounded-live-proposal.md) for exact scope and acceptance criteria. This checkout does not validate fast live signals or profitability.

After consolidated authorization, run from the repository root with `SOLANA_RESEARCH_WORK="$PWD/work"`:

```sh
export SOLANA_RESEARCH_WORK="$PWD/work"
source .venv/bin/activate
python -m suite.research_run register finalized-checkout-01 \
  --candidates 24 \
  --target 6 \
  --segments 1 \
  --seconds 1200 \
  --wall-seconds 5400 \
  --credits 1632 \
  --operations 342 \
  --storage-bytes 160000000 \
  --index-growth-bytes 64000000
python -m suite.research_run supervise finalized-checkout-01 --authorize-provider
```

Register/run/supervise are distinct operations; never infer a fresh allocation from an old ledger. Use `python -m suite.research_run status finalized-checkout-01` and `python -m suite.research_run stop finalized-checkout-01` for a registered batch. The indicator has its own status/stop commands and ledger; consult README.

If checkout passes, calibrate costs and propose scale batches toward 1,000 detailed history attempts, not merely 1,000 mint identities. Current planning ceilings are 255,200 estimated credits / 39,344 operations for 1,000 detailed attempts, versus 32,000 / 10,544 for 100 detailed attempts. These are estimates, not verified billing or guarantees of complete outcomes.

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
