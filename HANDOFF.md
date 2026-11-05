# Continuation handoff — 2026-11-05

## Goal

Build a large evidence-backed Solana launch knowledge base, study favorable purchase setups, audit individual contracts against historical cases, and prospectively evaluate an experimental buying indicator. Collection should run without GPT supervision. No profitable edge is established.

## Start here

- [Acceptance matrix](docs/research/research-acceptance-matrix.md)
- [Independent offline acceptance](docs/research/research-independent-acceptance.md)
- [Defects and resolutions](docs/research/research-defect-log.md)
- [Gate 3 cross-batch validation report](docs/research/research-cross-batch-validation.md)
- [Gate 3 batch-100-03 pre-registration proposal](docs/research/research-batch-100-03-proposal.md)
- [Gate 3 batch-100-02 descriptive report](docs/research/batch-100-02-descriptive-report.md)
- [Gate 3 batch-100-02 operator reconciliation](docs/research/batch-100-02-operator-reconciliation.md)
- [Gate 3 batch-100-01 descriptive report](docs/research/batch-100-01-descriptive-report.md)
- [Gate 3 batch-100-01 operator reconciliation](docs/research/batch-100-01-operator-reconciliation.md)
- [Gate 3 batch-100 pre-registration protocol](docs/research/research-batch-100-descriptive-protocol.md)
- [Gate 2 live checkout addendum & formal correction](docs/research/research-checkout-addendum.md)
- [Pagination diagnosis & selection bias analysis](docs/research/research-pagination-diagnosis-and-improvements.md)
- [Next live step & calibrated scale proposal](docs/research/research-next-live-and-scale-proposal.md)
- [Research history](docs/research/)

These reports are historical snapshots. Preserve them; write new evidence separately. Absolute paths in archived reports refer to the original Mac and are provenance, not portable dependencies.

## Current completion

Gate 1 is reported offline-verified for the bounded supported Pump SOL pipeline. Saved discovery can proceed through finalized eligibility, paginated history, behavior, marginal curve outcomes and indexed contract audit. Persistent jobs retain original budgets and progress. Contract acquisition is capped, reuses saved discovery hints and is explicitly queued. Pre-checkout offline fixes for provider cooldown propagation, inter-segment verification grace waiting, segment storage-cap cleanup, relocated workspace path/source handling, configurable pagination continuation (`PIPE-07`), and Sealevel read-only curve reference bypass (`BAR-01`) have been implemented and independently verified across 92 unit tests (`.venv/bin/python -m unittest discover -s tests -v`) plus the archived-byte replay and prospective/budget audit scripts.

Gate 2 live operational checkout was formally **PASSED** following the execution of `operational-checkout-02`:
- **Baseline Run (`finalized-checkout-01`)**: Completed 6 history attempts within budget (516 of 1,632 credits, 84 of 342 ops, 0 restarts), but achieved verified behavior/outcomes on only 3 launches (threshold $\ge 4$). The discrepancy was formally documented in [checkout addendum](docs/research/research-checkout-addendum.md) and preserved intact as an immutable baseline.
- **Operational Checkout 02 (`operational-checkout-02`)**: Registered and executed under supervision with `page_cap = 8` and affirmative Sealevel read-only curve reference bypass. Completed within hard ceilings: exactly 79 operations consumed (ceiling 486), 457 estimated credits reserved (ceiling 3,072), 0 supervisor restarts, 0 errors. All 6 enrolled launches were attempted: **6 of 6 achieved verified behavior coverage** (exceeding $\ge 4$ threshold), and **4 of 6 achieved verified outcome coverage across all 4 horizons** (Ordinals 6, 8, 9, 16; meeting $\ge 4$ threshold). Two launches remained partial due to on-chain barriers: Ordinal 1 (`fee_instruction` at age 88s) and Ordinal 2 (`unsupported_curve_account_reference` with mutating external reference at age 66s). No scopes were page-capped.
- Live restart/reconnect recovery was unobserved (0 interruptions). Predictive usefulness and executable returns remain unverified.

Gate 3 (Research Population Established) is **IN PROGRESS (186 / 1,000 attempts completed across 2 batches)**:
- **First 100-Attempt Batch (`batch-100-01`)**: Authorized, registered under commit `4983654`, and executed under supervision within registered hard ceilings:
  - Operations & Credits: 1,092 RPC operations consumed (verified local HTTP 200 receipts against 6,800 pipeline ceiling; 0 of 36 discovery reserve used; 6,836 total operations reserved), 7,482 estimated credits consumed (ceiling 50,000; Helius API headers do not report billing meters). Single discovery segment capture (~17.35 min). 0 errors, 0 supervisor restarts.
  - Population Accounting: 220 raw discovery frames, 182 prefix candidates evaluated sequentially, 110 verified eligible (60.44% yield), 72 discovery rejections, exactly 100 attempted launches (Candidate Ordinals 2 to 157; Launch Ranks 1 to 100), 10 unselected eligible baseline candidates (Candidate Ordinals 159 to 181). Zero replacements or substitutions.
  - Verified Coverage & 72 vs 78 Reconciliation: **75 behavior-covered**, **78 code-evaluated outcomes**, **72 completed zero-barrier launches**, **28 partial launches**, **0 execution-supported**. Exactly 72 launches have both zero barriers and verified outcomes across all four horizons. 6 partial launches (Launch Ranks 16, 73, 74, 90, 91, 93) suffered opening barriers ($t \le 21\text{s}$) making opening behavior unavailable, but curve stabilization permitted numerical price change evaluation across all 4 outcomes ($72 + 6 = 78$). 3 partial launches (Launch Ranks 45, 53, 100) had behavior complete but lost outcomes due to late fee sweeps ($t=79\text{s}, 217\text{s}, 86\text{s}$). 19 launches had double missingness ($72 + 6 + 3 + 19 = 100$).
  - Transaction Deduplication: 15,475 scope appearances across `curve` (4,257), `curve_ata` (4,212), and `mint` (7,006) deduplicated into exactly **6,998 unique signatures** (4,212 appeared in all 3 scopes). Verified bitwise payload equivalence and sorted chronological replay.
  - Missingness Analysis: Primary comparison on standardized window $[0, 30\text{s})$ shows partial launches with data through 30s ($N_B=3$) had significantly higher transaction counts than completed launches ($N_A=72$, Mann-Whitney $U = 32.5, p = 0.0412$), with 25 partial launches excluded due to barriers at $t < 30\text{s}$. Secondary variable-duration rates show descriptive ratios of 245× for transaction rates ($p = 6.00 \times 10^{-14}$) and 1,856× for capital velocity ($p = 6.00 \times 10^{-14}$).
  - Complete descriptive analysis and comprehensive 100-contract coverage table published in [`docs/research/batch-100-01-descriptive-report.md`](docs/research/batch-100-01-descriptive-report.md).
- **Second Batch (`batch-100-02`)**: Authorized by user, registered with hard resource ceilings, and executed under supervision:
  - Operations & Credits: 1,150 RPC operations consumed (verified local HTTP 200 receipts against 2,464 pipeline ceiling; 0 of 36 discovery reserve used; 2,500 total operations ceiling), 8,134 estimated credits consumed (ceiling 18,000). Single discovery segment capture ($14:30:18\text{--}14:50:16\text{ UTC}$). 0 errors, 0 supervisor restarts. Execution wall time: 36 min 16.56 s (ceiling 2.5 hours / 9,000s).
  - Population Accounting: 340 raw discovery frames, 200 prefix candidates evaluated sequentially until candidate cap hit at Candidate Ordinal 200 ($t = 14:45:50\text{ UTC}$), 86 verified eligible (43.00% yield), 114 discovery rejections (109 unsupported + 5 non-enrolled partials), exactly 86 attempted launches (Candidate Ordinals 3 to 198; Launch Ranks 1 to 86). Intake halted cleanly at candidate ceiling without difficult-case replacement or limit extensions.
  - Verified Coverage & 24 vs 41 Reconciliation: **28 behavior-covered**, **41 code-evaluated outcomes**, **24 completed zero-barrier launches**, **62 partial launches**, **0 execution-supported**. Exactly 24 launches have both zero barriers and verified outcomes across all four horizons. 17 partial launches (Launch Ranks 9, 17, 21, 27, 28, 31, 40, 46, 61, 63, 66, 67, 68, 72, 73, 74, 80) suffered opening barriers ($t \le 24\text{s}$) making opening behavior unavailable, but post-barrier curve reserves stabilized without page exhaustion, enabling calculation of all 4 outcome horizons ($24 + 17 = 41$). 4 partial launches (Launch Ranks 69, 70, 82, 86) had behavior complete but lost outcomes due to late barriers ($t=186\text{s}, 109\text{s}, 64\text{s}, 65\text{s}$). 41 launches had double missingness ($24 + 17 + 4 + 41 = 86$).
  - Transaction Deduplication: 34,707 scope appearances across `curve` (11,111), `curve_ata` (11,027), and `mint` (12,569) deduplicated into exactly **12,596 unique signatures** (10,985 appeared in all 3 scopes).
  - Empirical Findings & Contrast: Radical regime shift across collection windows (50 min later). Inactivity collapsed to 0.00% (all 28 behavior launches had trading; 75% had secondary trading vs 45.3% in Batch 1). Flow persistence rose to 25.00% (7 of 28). Prior buyer selling doubled to 64.29% (18 of 28), extracting **97.74 SOL in gross selling proceeds** (3.49 SOL/launch, 7.5× Batch 1). Persistent flow launches surged at +60s (+2,054.39 bps mean) then collapsed at +180s (-435.66 bps mean), demonstrating the pump-and-deplete pattern.
  - Missingness Analysis: Primary comparison on standardized window $[0, 30\text{s})$ shows partial launches with data through 30s ($N_B=4$) had significantly higher transaction counts than completed launches ($N_A=24$, Mann-Whitney $U = 7.5, z = -2.66, p = 0.0078$).
  - Complete descriptive analysis and comprehensive 86-contract coverage table published in [`docs/research/batch-100-02-descriptive-report.md`](docs/research/batch-100-02-descriptive-report.md).

Gate 4 remains open: prospective indicator evaluation on untouched decision-time evidence. Full holder distributions, wallet relationship analysis, social enrichment, and execution net returns remain separate and unmodeled.

The knowledge archive now contains **52,479 rows in `knowledge.sqlite` across 6 cohorts and 916 distinct mints** (size 128.1 MB, growth 71.7 MB well within 100 MB ceiling): 29,127 rows in `batch-100-02` (86 attempted, 114 rejections), 20,027 rows in `batch-100-01` (100 attempted, 10 unselected, 72 rejections), 1,914 rows in `finalized-checkout-01`, 881 rows in `operational-checkout-02`, 500 rows in frozen pilot, and 30 rows in earlier integrated experiment. Reconstructed pilot price outcomes cover 78 at +60s and 74 at +180s after age120. In both batches, positive flow persistence is followed by sharp subsequent price declines and heavy early liquidity extraction by prior buyers; no profitable edge is established.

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

## Next action

Gate 3 initial cohort (`batch-100-01`) is **COMPLETED, INDEPENDENTLY AUDITED, AND DESCRIPTIVELY REPORTED (CORRECTED OFFLINE EDITION)**:
- **Execution Actuals**: 1 discovery segment (~17.35 min capture), 182 prefix candidates evaluated sequentially, 110 eligible (60.44% yield), 72 discovery rejections, exactly 100 attempted launches (Candidate Ordinals 2 to 157; Launch Ranks 1 to 100), 10 unselected eligible baseline candidates (Candidate Ordinals 159 to 181). Zero replacements or substitutions.
- **Consumption vs Ceiling**: 7,482 estimated credits consumed (14.96% of 50,000 ceiling), 1,092 RPC operations consumed (16.06% of 6,800 pipeline ceiling; 0 of 36 discovery reserve used; 1,092 locally verified HTTP 200 receipts), 0 errors, 0 restarts, 275.5 MB pipeline database (ceiling 1.0 GB).
- **Verified Coverage & 72 vs 78 Reconciliation**: 75 behavior-covered, 78 code-evaluated outcomes (valid numerical price changes across all 4 horizons), 72 completed zero-barrier launches, 28 partial launches, 0 execution-supported. The 6 partial launches with code outcomes (Launch Ranks 16, 73, 74, 90, 91, 93) suffered opening barriers ($t \le 21\text{s}$) that made opening behavior unavailable, but post-barrier curve reserves stabilized without page exhaustion, enabling calculation of all 4 outcome horizons ($72 + 6 = 78$). 3 partial launches had behavior complete but suffered late fee sweeps ($t=79\text{s}, 217\text{s}, 86\text{s}$). 19 launches had double missingness ($72 + 6 + 3 + 19 = 100$).
- **Descriptive Report Findings**: Over half of launches (54.67%, 41 of 75 behavior-covered; or 41.0%, 41 of 100 attempted) have zero post-creation trades. Sustained buying persistence was rare (6.67%, 5 of 75 launches) and exhibited severe negative post-checkpoint price drops (-11.58% at +60s, -15.53% at +180s from age 60s) accompanied by prior buyer selling (up to 8.96 SOL gross selling proceeds extracted per launch; 34.759 SOL gross proceeds extracted across the cohort).
- **Missingness Analysis**: Primary comparison on standardized window $[0, 30\text{s})$ shows partial launches with un-truncated data through 30s ($N_B=3$) had significantly higher transaction counts than completed launches ($N_A=72$, Mann-Whitney $U = 32.5, p = 0.0412$), with 25 partial launches excluded due to barriers at $t < 30\text{s}$. Secondary variable-duration rates show descriptive ratios of 245× for transaction rates ($p = 6.00 \times 10^{-14}$) and 1,856× for capital velocity ($p = 6.00 \times 10^{-14}$). These tests describe observed missingness patterns rather than proving a structural missing-data mechanism.

Gate 3 second cohort (`batch-100-02`) is **COMPLETED, INDEPENDENTLY AUDITED, AND DESCRIPTIVELY REPORTED**:
- **Execution Actuals**: 1 discovery segment ($14:30:18\text{--}14:50:16\text{ UTC}$), 200 prefix candidates evaluated sequentially until candidate cap was hit ($14:45:50\text{ UTC}$), 86 eligible (43.00% yield), 114 discovery rejections (109 unsupported + 5 non-enrolled partials), exactly 86 attempted launches (Candidate Ordinals 3 to 198; Launch Ranks 1 to 86). Intake halted cleanly at the 200-candidate cap without difficult-case replacement or limit extensions.
- **Consumption vs Ceiling**: 8,134 estimated credits consumed (45.19% of 18,000 ceiling), 1,150 RPC operations consumed (46.67% of 2,464 pipeline ceiling; 0 of 36 discovery reserve used; 1,150 locally verified HTTP 200 receipts), 0 errors, 0 restarts, 548.1 MB pipeline database (ceiling 600 MB), execution duration 36 min 16.56 s (ceiling 2.5 hours / 9,000s).
- **Verified Coverage & 24 vs 41 Reconciliation**: 28 behavior-covered, 41 code-evaluated outcomes (valid numerical price changes across all 4 horizons), 24 completed zero-barrier launches, 62 partial launches, 0 execution-supported. The 17 partial launches with code outcomes (Launch Ranks 9, 17, 21, 27, 28, 31, 40, 46, 61, 63, 66, 67, 68, 72, 73, 74, 80) suffered opening barriers ($t \le 24\text{s}$) that made opening behavior unavailable, but post-barrier curve reserves stabilized without page exhaustion, enabling calculation of all 4 outcome horizons ($24 + 17 = 41$). 4 partial launches had behavior complete but suffered late barriers ($t=186\text{s}, 109\text{s}, 64\text{s}, 65\text{s}$). 41 launches had double missingness ($24 + 17 + 4 + 41 = 86$).
- **Descriptive Report Findings**: Inactivity dropped from 54.67% in Batch 1 to 0.00% in Batch 2 (all 28 behavior launches had trading; 75.00% had active secondary trading). Persistent flow rose to 25.00% (7 of 28). Prior buyer selling doubled to 64.29% (18 of 28), extracting **97.74 SOL in gross selling proceeds** (3.49 SOL/launch, 7.5× Batch 1). Persistent-flow launches exhibited a stark pump-and-deplete pattern: surging at +60s (+2,054.39 bps mean) before collapsing at +180s (-435.66 bps mean).
- **Missingness Analysis**: Primary comparison on standardized window $[0, 30\text{s})$ shows partial launches with un-truncated data through 30s ($N_B=4$) had significantly higher transaction counts than completed launches ($N_A=24$, Mann-Whitney $U = 7.5, z = -2.66, p = 0.0078$).
- Both batches are accessible side-by-side in the operator results dashboard via batch switching. Complete reconciliation note published in [`docs/research/batch-100-02-operator-reconciliation.md`](docs/research/batch-100-02-operator-reconciliation.md).

### Offline Cross-Batch Validation & Cumulative Results View

An offline cross-batch validation comparing Batch 1 ($N=72$ comparable) and Batch 2 ($N=24$ comparable) is complete:
- **Directional Conflict**: At age 60s +60s, persistent flow yielded **-1,157.69 bps** in Batch 1 vs **+2,423.65 bps** in Batch 2. Both decayed to negative returns by +180s (-1,552.55 bps in Batch 1; -435.66 bps in Batch 2).
- **No Stable Candidate Pattern**: Across all 5 preregistered features (participation, persistent flow, concentration, prior-buyer selling, creator activity), no feature demonstrated consistent directional stability. The formal finding is: **no stable candidate pattern is established**.
- **Pooling & Score Prohibition**: Pooling the cohorts into a single claimed signal is rejected due to directional conflict. Deriving or displaying a live buying score is prohibited.
- **Cumulative Dashboard View**: Accessible at `/results?batch=cumulative` (or `/results?view=cumulative`), displaying Batch 1, Batch 2, and comparable-complete launches ($N=96$) separately, with directional conflict callouts and interactive filtering.
- Full cross-batch report published in [`docs/research/research-cross-batch-validation.md`](docs/research/research-cross-batch-validation.md).

### Proposed Next Bounded Live Step: Batch `batch-100-03`

We have prepared the registration proposal for the third cohort, **`batch-100-03`** (Gate 3 progress: 186 / 1,000 attempts completed):
- **Pre-Registered Hypotheses (No Buying Scores)**:
  - **H1 (Pre-defined Interaction Test)**: Evaluates whether marginal-price returns at age 60s $+60\text{s}$ ($\Delta P_{60 \to 120}$) following opening persistent inflow interact with collection window ($W$) via a two-way interaction regression model and difference-in-differences estimator on the comparable complete cohort, with HC3 standard errors, bootstrap CIs, and permutation tests.
  - **H2 (Neutral Horizon Comparison)**: Reports empirical outcome distributions across short ($+60\text{s}$) and long ($+180\text{s}$) horizons ($\Delta P_{60 \to 120}$ vs $\Delta P_{60 \to 240}$) without asserting speculative causal mechanisms for return decay.
  - **H3 (Activity-Associated Missingness Replication)**: Evaluates opening activity differences on the standardized $[0, 30\text{s})$ window between complete and partial launches, replacing $p < 0.05$ pass/fail thresholds with Cliff's delta, rank-biserial correlations, median differences, 95% bootstrap CIs, eligibility counts, and explicit exclusions.
  - Full details in [`docs/research/research-batch-100-03-proposal.md`](docs/research/research-batch-100-03-proposal.md).
- **Candidate Cap Calibration**: In `batch-100-02`, 200 candidates yielded 86 eligible tokens (43.0% yield). The candidate cap is calibrated to **250 candidates**, with the attempt ceiling remaining at 100 detailed-history attempts.
- **Explicit Shortfall Stipulation**: Evaluating 250 candidates may still yield fewer than 100 eligible attempts. Discovery halts upon reaching candidate #250 or attempt #100. Any shortfall is accepted without automatic extension. Partial launches, barriers, and page-capped launches are strictly preserved without difficult-case replacement.
- **Temporal Diversification**: `batch-100-01` ran at 13:39 UTC, `batch-100-02` ran at 14:30 UTC. `batch-100-03` is scheduled for **evening UTC / US afternoon trading hours** (19:00–22:00 UTC).
- **True Worst-Case Hard Resource Ceilings**:
  - **Hard Credit Ceiling**: **50,300 estimated Helius credits** (Candidate verification: 250 × 3 × 2 = 1,500; Watermark: 100 × 2 × 2 × 2 = 800; Detailed history: 100 × 3 × 8 × 2 × 10 = 48,000). The earlier 22,000-credit figure is an expected-use estimate that would be exceeded by history alone (24,000 credits) in an active cohort.
  - **Total Counted Operations Ceiling**: **7,136 total operations**, including **36 discovery reservations** and **7,100 pipeline RPC operations**.
  - **Expected-Use Projection (for context)**: ~10,000–18,000 credits and ~1,200–2,500 operations under observed empirical distribution.
  - **Discovery Segments**: Up to 6 segments (1,200s each, max 2.0 hours total capture).
  - **Candidate Evaluation Cap**: Up to 250 candidates.
  - **Detailed-History Attempt Target**: Up to 100 attempts.
  - **Page Cap per Scope**: 8 pages (frozen).
  - **Pipeline Database Ceiling**: 1,000,000,000 bytes (1.0 GB).
  - **Discovery Database Ceiling**: 32,000,000 bytes per segment (max 192,000,000 bytes across six segments).
  - **Knowledge Index Ceiling**: Current size (128,135,168 bytes) plus 100,000,000 bytes growth = **228,135,168 bytes**.
  - **Execution Time Limit**: 14,400 seconds (4.0 hours).
  - **Process Restarts**: Up to 2 crash restarts.
- **Authorization Boundary**: Strictly NO live spending or collection is initiated by this preparation task. Zero trades, funding, or token creation. Exactly one internally consistent authorization command is presented to the user.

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
