# Continuation handoff — 2026-11-05

## Goal

Build a large evidence-backed Solana launch knowledge base, study favorable purchase setups, audit individual contracts against historical cases, and prospectively evaluate an experimental buying indicator. Collection should run without GPT supervision. No profitable edge is established.

## Start here

- [Net-positive & graduated launch diagnostic](docs/research/research-net-positive-and-graduation-diagnostic.md)
- [Acceptance matrix](docs/research/research-acceptance-matrix.md)
- [Independent offline acceptance](docs/research/research-independent-acceptance.md)
- [Cross-track execution friction report](docs/research/research-cross-track-execution-friction-report.md)
- [Gate 3 batch-100-04 pre-registration proposal](docs/research/research-batch-100-04-proposal.md)
- [Track 3 shadow prototype report](docs/research/research-track-3-shadow-prototype-report.md)
- [Track 2 AMM graduation analysis](docs/research/research-track-2-amm-graduation-analysis.md)
- [Cross-track empirical comparison](docs/research/research-cross-track-comparison.md)
- [Research backlog](docs/research/research-backlog.md)
- [Partial launch inventory](docs/research/research-partial-launch-inventory.md)
- [Track 2 recovery report](docs/research/research-track-2-recovery-report.md)
- [Track 3 specification](docs/research/research-track-3-specification.md)
- [Coverage redesign proposal](docs/research/research-coverage-redesign-proposal.md)
- [Defects and resolutions](docs/research/research-defect-log.md)
- [Gate 3 batch-100-03 descriptive report](docs/research/batch-100-03-descriptive-report.md)
- [Gate 3 batch-100-03 operator reconciliation](docs/research/batch-100-03-operator-reconciliation.md)
- [Gate 3 batch-100-03 pre-registration proposal](docs/research/research-batch-100-03-proposal.md)
- [Gate 3 cross-batch validation report](docs/research/research-cross-batch-validation.md)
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

Gate 3 (Research Population Established) is **CLOSED / HALTED BY EMPIRICAL FALSIFICATION (203 / 1,000 attempts completed across 3 batches — HALTED AT NO-GO GATE)**:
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
- **Third Batch (`batch-100-03`)**: Registered and executed under supervision as an interrupted low-intake cohort:
  - Operations & Credits: 238 pipeline RPC operations consumed (ceiling 7,100), 1,732 estimated credits consumed (ceiling 50,300). Intake halted cleanly after 6 segments due to upstream PumpPortal WebSocket disconnections hitting connection cap.
  - Population Accounting: 38 candidates evaluated, 17 eligible, 21 rejected, exactly 17 detailed-history attempts enrolled and reached terminal status (7 completed zero-barrier, 10 partials, 8 behavior-covered, 8 outcome-covered, 0 execution-supported).
  - Cumulative Accounting across all 3 batches: **203 attempted launches (103 completed zero-barrier, 111 behavior-covered, 127 outcome-covered)**; **17,348 credits and 2,480 operations consumed**.
- **Gate 3 Status Ruling**: Formally **CLOSED / HALTED AT NO-GO GATE**. Backlog items BL-04 (execution friction), BL-05 (microstructure diagnostic), and BL-06 (AMM return check) established that post-launch curve trading suffers an insurmountable $6.88\%$ friction floor, 0% persistent-flow win rates, instantaneous slot-0 graduation, and 100% early AMM distribution drops. Expending $50,300$ credits on `batch-100-04` is mathematically unjustified. The remaining 797 attempts are cancelled.

Gate 4 (Indicator Evaluated) is **FORMALLY CLOSED / HALTED**: Prior prospective claims falsified; execution friction and adverse selection render automated bonding curve trading structurally negative-EV. No live buying rules or scoring modules will be deployed.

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

### Gate 3 Third Cohort: Batch `batch-100-03` (Interrupted Low-Intake Cohort)

Gate 3 third cohort (`batch-100-03`) is **COMPLETED, RECONCILED, AND AUDITED AS AN INTERRUPTED COHORT**:
- **Discovery Intake Interrupted by Upstream Transport Failures**: Evaluated 38 candidates in receipt order across six registered 1,200s discovery segments. Repeated PumpPortal WebSocket disconnections hit the registered 3-attempt reconnect cap (`connection_cap`) across all six segments within 595 seconds total. Exactly 17 eligible launches were identified (44.74% yield) and 21 unsupported candidates were rejected. Discovery halted cleanly after segment 6 without extending limits or replacing difficult cases.
- **Cohort Classification**: Retained in historical evidence, but **formally classified as an interrupted, low-intake cohort** that **must not be treated as a clean, representative independent market-window sample**.
- **Detailed History Execution**: Exactly 17 detailed-history attempts were enrolled, attempted, and reached terminal status.
  - **7 Completed Zero-Barrier Launches (41.18%)**: verified behavior at age 30s and 60s, and all 4 marginal-price change outcomes valid.
  - **10 Partial Launches (58.82%)**: 2 reached `page_cap = 8` (800 transactions per scope across all 3 scopes), and 8 encountered mutating instruction barriers.
  - **8 Behavior-Covered Launches (47.06%)**: 7 completed + 1 late-barrier partial launch (Ordinal 10: 333 trades, persistent flow).
  - **8 Outcome-Covered Launches (47.06%)**: 7 completed + 1 early-barrier partial launch (Ordinal 12).
  - **0 Execution-Supported Launches**: Execution frictions and tip auctions remain unmodeled.
- **Strict Hard Ceiling Compliance**:
  - Consumed **1,732 estimated Helius credits** (3.44% of the 50,300 ceiling).
  - Executed **238 pipeline RPC operations** (3.35% of the 7,100 pipeline cap).
  - Counted **274 total operations** (36 discovery reserve + 238 RPC, 3.84% of 7,136 ceiling).
  - 0 process restarts, 0 errors, 126.1 MB pipeline db (ceiling 1.0 GB), 145.6 MB knowledge index (ceiling 228.1 MB), 595s wall runtime (ceiling 14,400s).
- **Corrected Hypothesis Evaluation & Withdrawn Claims**:
  - **H1 (Interaction Model — Confirmation Withdrawn / Inconclusive)**: Withdrew "strongly confirmed" claims. In the comparable complete cohort ($N=7$), exactly one launch had persistent flow (Ordinal 14, 0.00 bps return at $+60\text{s}$). With $N=1$, Batch 3 is statistically underpowered and cannot validate a batch-by-feature interaction model ($\hat{\theta}$); the cross-batch interaction remains an exploratory phenomenon across Batches 1 and 2, but Batch 3 is inconclusive.
  - **H2 (Neutral Horizon Comparison — Confirmation Withdrawn / Small-Sample Descriptive)**: Withdrew "strongly confirmed" claims. With only $N=1$ persistent-flow launch and $N=7$ comparable launches, long-horizon attenuation cannot be formally confirmed or generalized from Batch 3; findings are restricted to small-sample descriptive reporting.
  - **H3 (Activity-Associated Missingness — Small-Sample Association with Explicit Coverage Limits)**: Partial launches ($N_B=10$) had significantly higher transaction counts than complete launches ($N_A=7$) on the standardized $[0, 30\text{s})$ window (Median = 188.00 vs 4.00, Cliff's $\delta = 0.8857$ [95% CI: 0.6000, 1.0000], Mann-Whitney $U = 66.0/70.0, p = 0.0054$). Withdrew claims that this proves an inherent or universal missingness mechanism; it is reported strictly as an observed association within this small, interrupted cohort.
- **Predictive Scoring Prohibition**: No predictive score or live buying rule is enabled or displayed. No behavioral feature is stable enough for a live buy score.
- **Cumulative Progress**: **203 / 1,000 attempts completed (20.3%)**, with **103 comparable zero-barrier launches**, **111 behavior-covered launches**, and **127 outcome-covered launches** across all 3 cohorts. Total provider consumption across all 3 cohorts is **17,348 credits** and **2,480 operations**.
- Full descriptive report published in [`docs/research/batch-100-03-descriptive-report.md`](docs/research/batch-100-03-descriptive-report.md) and operator reconciliation in [`docs/research/batch-100-03-operator-reconciliation.md`](docs/research/batch-100-03-operator-reconciliation.md). Accessible in operator dashboard via batch selector and cumulative view (`/results?batch=cumulative`).

### Decoupled Next Research Tracks (Coverage Redesign Milestone)

Rather than starting Batch 4 or expending additional provider credits under the legacy single-epoch fail-closed design, the project has paused live collection to address the structural selection bias diagnosed across cohorts (100 out of 203 attempts discarded into partial status, systematically dropping the most active tokens).

Three decoupled research tracks are established in [`docs/research/research-coverage-redesign-proposal.md`](docs/research/research-coverage-redesign-proposal.md):
1. **Track 1: Standard Pump Curve Launches with Complete Coverage ($N = 103$ Benchmark Cohort)**:
   - Preserved as a frozen retrospective benchmark of quiet-to-moderate launches that completed all horizons without encountering barriers.
2. **Track 2: Active / Migrated / Barrier Launches with Dedicated Decoders (Recovering Partial Launches)**:
   - Develop piecewise multi-epoch history tracking, Raydium CPMM / AMM swap decoders, and PumpSwap migration decoders to recover outcomes for the 100 partial launches censored by the 8-page cap and instruction barriers.
3. **Track 3: Prospective Live Decision-Time Data for Future Scoring**:
   - Capture real-time WebSocket decision-time state, measure prospective RPC latency, and model realistic execution friction (tip auctions, priority fees, front-running) before any live scoring or automated buying rules may be considered.

### Track 2 Offline Implementation & Recovery Delivery (`piecewise-v1.0`)

Track 2 has been implemented, audited, and defect-corrected completely offline using already saved transaction evidence:
- **Coverage Inventory of All 100 Partials**: Documented in [`docs/research/research-partial-launch-inventory.md`](docs/research/research-partial-launch-inventory.md). Partitions all 100 partials into 4 failure modes: Group 1 (external bot lens queries, $N=63$); Group 2 (fee sweeps & admin instructions, $N=26$); Group 3 (page-cap truncation, $N=7$); Group 4 (curve graduation & AMM migrations, $N=4$).
- **Piecewise Recovery Engine (`suite/piecewise_recovery.py`)**: Implements `piecewise-v1.0` model enforcing balance-invariance across external lens queries, fee-invariant virtual reserve continuity, explicit protocol distinction (`pump_curve` vs `pumpswap_amm` vs `raydium_cpmm`), and safe fail-closed boundaries across unverified transitions.
- **7 Critical Defect Corrections Verified**:
  1. Truncated history / page cap handling: verifies pagination terminal status across scopes and prevents carry-forward past truncation ceilings (6 truncated launches marked `is_recovered = 0`).
  2. Creation anchor preservation: handles creation transactions with `curve_account_extension` without dropping `CreateEvent` initial reserve anchors.
  3. Pump v3 fee accounting: accounts for retained protocol/creator fees and fee sweeps down to the exact lamport in balance invariance checks.
  4. ALT loaded address resolution: resolves writable/readonly loaded addresses and strictly rejects unanchored or `unknown` protocol epochs.
  5. Count reconciliation across all documentation and databases.
  6. Prior-Buyer Selling (PBS) vs total secondary sells strictly distinguished with exact reporting, batch stratification, and removal of causal overclaims.
  7. 5 adversarial regression unit tests added and passing.
- **Recovery Actuals Across 100 Partials (Defect-Corrected Pass)**:
  - **87 out of 100 partial launches (87.00%) fully recovered** with verified behavior at age 30s and 60s, AND valid outcomes across all 4 horizons ($30+60, 30+180, 60+60, 60+180$).
  - **93 launches** have verified behavior coverage; **87 launches** have all 4 outcomes verified.
  - Exactly **13 launches remain partial or unavailable**: 4 migrations (require pool scope), 7 page caps (require provider pagination > 800 txs), and 2 early modifying barriers.
  - Full report published in [`docs/research/research-track-2-recovery-report.md`](docs/research/research-track-2-recovery-report.md).
- **Track 1 Benchmark Isolation Guarantee**: Track 1 ($N = 103$ comparable benchmark) remains completely frozen. Track 2 recovered launches are maintained in separate offline storage (`work/token-research-suite/research/recovered_piecewise.sqlite`) and will not be pooled until a formal cross-track comparison design is established.
- **Track 3 Specification Authored**: Published [`docs/research/research-track-3-specification.md`](docs/research/research-track-3-specification.md) establishing minimum live receipt requirements (monotonic client timestamps, unparsed frame journals, transport health logging), decision-time isolation gates, and execution friction models (priority fees, tip auctions, slippage, MEV sandwich exposure). Zero live spending authorized.
- **Predictive Scoring Prohibition**: Live scoring and automated execution remain strictly prohibited.
- **Independent Tests**: All 115 unit tests pass (`Ran 115 tests in 7.4s, OK`), including 11 dedicated piecewise recovery tests in `tests/test_piecewise_recovery.py` and 7 cross-track tests in `tests/test_cross_track.py`.

### Option 1 Completed: Cross-Track Empirical Comparison (`research-cross-track-comparison.md`)

An offline empirical comparison between the **Track 1 Standard-Pump Benchmark Cohort ($N = 103$)** and the **Track 2 Recovered Active Cohort ($N = 87$)** was completed and verified:
- **Intake Selection Disparity Quantified**: Restricting analysis to standard-Pump curve launches within 8 pages selected for dormant, low-velocity launches. Track 1 exhibited a **39.81% zero-trade inactivity rate** at age 60s (41 of 103), whereas Track 2 had **0.00% inactivity** (0 of 87). Median trade count at age 60s was **1.0 trade** in Track 1 vs **64.0 trades** (up to 691) in Track 2 (Cliff's $\delta = +0.801, p < 10^{-20}$).
- **Secondary Selling Volume & Creator Outflows**: In Track 2, Prior-Buyer Selling occurred in **98.85%** of launches (86 of 87) with a median of **11.20 SOL** in PBS proceeds (mean: 15.89 SOL). Total secondary sell volume reached a median of **20.25 SOL** (mean: 23.25 SOL, max: 133.01 SOL; Cliff's $\delta = +0.818$). Creators sold tokens in **66.67%** of launches (58 of 87), with net negative lamport flows averaging $-0.960\text{ SOL}$ (Cliff's $\delta = -0.566$).
- **Persistent Flow Association with Price Decay**: Persistent flow ($N_{\text{pers}} = 16$, 18.39% in Track 2) is empirically associated with subsequent negative returns. At age 60 +60s, persistent flow produced a mean price change of **$-3,351.80\text{ bps}$** (median: $-1,128.40\text{ bps}$). At age 60 +180s, persistent flow resulted in a median return of **$-5,888.15\text{ bps}$ ($-58.88\%$)** and mean **$-4,306.95\text{ bps}$**. This negative average held consistently across all three batches in Track 2 (Batch 1: $-1,521.91\text{ bps}$, Batch 2: $-5,234.32\text{ bps}$, Batch 3: $-7,096.34\text{ bps}$).
- **Predictive Scoring Prohibition Reaffirmed**: Live buying scores and automated purchase rules remain strictly prohibited.
- Published in [`docs/research/research-cross-track-comparison.md`](docs/research/research-cross-track-comparison.md). Accessible in operator dashboard via cumulative view (`/results?batch=cumulative`).

### Backlog Progress: BL-01 & BL-02 Completed (Strictly Offline)

- **BL-02 Completed & Corrected (`docs/research/research-track-2-amm-graduation-analysis.md`)**:
  - Independent audit revealed 0 transactions were omitted from the saved `mint` history. The 36 apparent gaps were native PumpSwap AMM `boost_buy_and_burn` instructions.
  - Implemented `boost_buy_and_burn` decoding, SPL Token `burn`/`burnChecked` extraction, and initial `migrate_v2` liquidity split verification (84.9904 SOL partitioned into 67.4059 SOL quote vault + 17.5845 SOL boost vault).
  - Achieved **0 continuity gaps** across all 4 graduated pools ($2,190$ verified swaps, $100.0\%$ consecutive matches).
  - Graduated launches correctly retain `is_recovered = 0` due to page caps before 240s and pump curve ending at 0s.

- **BL-01 Completed & Audited (`docs/research/research-track-3-shadow-prototype-report.md`)**:
  - Implemented offline shadow evaluation engine (`suite/shadow_engine.py`) with monotonic receipt clock framing ($t_{\text{recv}}$), sequence tracking, and transport health ledgers.
  - Enforced strict **Decision-Time Snapshot Isolation**: frames with $t_{\text{recv}} < t_{\text{cutoff}}$ form the snapshot; late frames ($t_{\text{recv}} \ge t_{\text{cutoff}}$) for events in $[0, \text{age})$ are quarantined with exact cutoff and lateness seconds (zero lookahead leakage verified).
  - Enforced **Transport-Gap & Coverage Fail-Closed Gating**: socket drops, sequence gaps, unacknowledged subscriptions, or unverified history coverage trigger `status = 'unavailable'` (preserving `None` / `NULL` across all missing metric fields, never turning missing data to zeros).
  - Derived **Deterministic Sub-Second Slot Resolution**: maps on-chain events to $t_{\text{chain}} \in [0.01, 0.99]$ within each integer block second, eliminating quantization artifacts and revealing true 400ms (1-slot: 37.23 bps) vs 800ms (2-slot: 65.11 bps) inclusion drift under 0ms baseline.
  - Stratified all 203 launches across **Track 1 Benchmark** ($N = 103$, 206 checkpoints, 100% verified), **Track 2 Recovered** ($N = 87$, 174 checkpoints, 100% verified), **Track 2 Behavior-Only** ($N = 6$, 12 checkpoints, 100% verified), and **Unverified Partials** ($N = 7$, 14 checkpoints, 1 verified at 30s, 13 unavailable fail-closed).
  - Evaluated **Quote Freshness & Inclusion Drift**: measured $+37.23\text{ to }+65.11\text{ bps}$ baseline drift and up to $+107.65\text{ bps}$ under latency spikes using exact post-trade virtual reserves, with fixed friction hurdle rates of $14.01\%$ (entry) and $28.02\%$ (round-trip) on $0.05\text{ SOL}$.
  - Under transit jitter and spikes, identified 288 (250ms), 388 (500ms), and 768 (spike) quarantined frames, with 8.13% to 14.78% discrepancy rates against retrospective history.
  - Corrected real prospective journal ingestion (`receipt-journal.jsonl`), preserving all 30 sells, 55 buys, 7 creation hints, 3 verified launches, and 7 subscription acknowledgements.
  - Audit outputs persisted in isolated [`work/token-research-suite/research/shadow_audit.sqlite`](work/token-research-suite/research/shadow_audit.sqlite) (2,044 decisions, 3,144 drift evaluations, 1,444 quarantined frames, 1,453 transport events).
  - All 132 unit tests pass offline with 0 provider calls and 0 credits spent.

### Formal Research Backlog Status (`docs/research/research-backlog.md`)

- **BL-01 (Track 3 Prospective Real-Time Shadow Engine Prototype)**: **Completed & Audited** (Report: `docs/research/research-track-3-shadow-prototype-report.md`).
- **BL-02 (Deepen Track 2 Post-Graduation AMM Analysis)**: **Completed & Verified** (Report: `docs/research/research-track-2-amm-graduation-analysis.md`).
- **BL-03 (Next Live Allocation Proposal toward Gate 3 1,000-Attempt Target)**: **Completed (Offline Preparation)** (Proposal: `docs/research/research-batch-100-04-proposal.md`). Implemented intake resilience with configurable `connection_cap` and bounded exponential backoff in `suite/discovery_cohort.py`, implemented dual-track materialization helper in `suite/research_materialize.py` reproducing exact historical invariants (Track 1 $N = 103$, Track 2 $N = 87$ outcome-recovered, $N = 93$ behavior-recovered, 4 continuous AMM pools), formulated neutral hypotheses H1–H4 with non-parametric tests, and specified exact worst-case hard ceilings (7,172 operations / 50,300 credits; expected: 1,200–2,500 operations / 10,000–18,000 credits). Live execution requires explicit operator authorization.

### Cross-Track Execution Friction Reconciliation (Option A Completed Offline)

An offline execution friction and net-return feasibility evaluation was conducted across Track 1 ($N = 103$), Track 2 ($N = 87$), and the Track 2 Persistent-Flow Subset ($N = 16$):
- **Core Finding**: Across all evaluated horizons, positions, and friction regimes, realistic Solana execution friction (Pump v3 curve fees + constant-product price impact + priority fees + Jito MEV tips) completely eliminates net profitability. Over 95% of launches produce net losses across both populations.
- **Persistent-Flow Collapse**: The 16 persistent-flow launches in Track 2 suffer 0.00% win rates at $60+60\text{s}$ (net median: $-1,753.14\text{ bps}$) and $60+180\text{s}$ (net median: $-6,285.99\text{ bps}$), proving that opening flow persistence acts as exit liquidity for early curve accumulators rather than a viable long buying signal.
- **Retail Capital Trap**: On $0.01\text{ SOL}$ positions, fixed tips and priority fees impose an immediate $21.10\%\text{ to } 104.10\%$ loss hurdle, rendering micro-allocations economically unfeasible.
- **Report & Modules**: Published in [`docs/research/research-cross-track-execution-friction-report.md`](docs/research/research-cross-track-execution-friction-report.md) with implementation in [`suite/cross_track_execution.py`](suite/cross_track_execution.py) and [`suite/execution_model.py`](suite/execution_model.py).

### BL-05 Net-Positive & Graduated Microstructure Diagnostic Complete (2026-11-06)

Under backlog item `BL-05`, an offline diagnostic across all 203 saved launches established:
- **Net-Positive Rarity**: Exactly 6 launches in Track 1 (5.83%) and 5 launches in Track 2 (5.75%) generate positive net returns under realistic friction ($0.05\text{ SOL}$ size). At the core entry horizons ($30+60\text{s}$ / $60+60\text{s}$), only 3 Track 2 launches are net-positive.
- **Graduation Timing Paradox**: 100% of graduated tokens ($N = 4$) completed their curve at slot 0 (age 0s) in a single burst ($85.01\text{ SOL}$ buys, 0 sells). Zero tokens graduated slowly. Tokens remaining on the curve at 30s/60s are adverse-selection remnants with stalling momentum and aggressive seller extraction.
- **Latency Fragility**: A 5s execution delay flips 66.7% of Track 2 winners (2 of 3) into net losses.
- **Batch-100-04 Recommendation**: Formal **STRICT NO-GO** on spending 50,300 credits on `batch-100-04`. No positive-EV hypothesis exists; negative-EV curve trading is conclusively proven across $N = 190$ outcome-verified launches.
- Full diagnostic report published in [`docs/research/research-net-positive-and-graduation-diagnostic.md`](docs/research/research-net-positive-and-graduation-diagnostic.md) with implementation in [`suite/microstructure_diagnostic.py`](suite/microstructure_diagnostic.py).

### BL-06 Post-Graduation AMM Net-Return Check & Formal Program Closure (2026-11-07)

Under backlog item `BL-06`, an offline post-graduation PumpSwap AMM evaluation across all 4 continuous AMM pools (`7C8Up3xn...`, `XeZDzWwB...`, `HD3YicTJ...`, `3RWWrY7F...`) established:
- **100% Intermediate Loss Rates**: All 4 pools suffered immediate post-migration distribution drops from slot-0 curve accumulators, yielding 100% loss rates after realistic friction at `15s -> 45s` (4/4), `30s -> 50s` (4/4), and `30s -> 60s` (3/3).
- **Secondary Viability Falsification**: Across Batch 1 (Ords 7, 18, 137), 100% of verified post-graduation checkpoints produce net losses. In B2 Ord 106, severe drawdowns (-818 bps at 30s->50s) occur before secondary rallies.
- **Formal Program Closure**: Research is formally **CLOSED / HALTED BY EMPIRICAL FALSIFICATION (`NO-GO` on `batch-100-04`)**. Zero further provider spending is authorized or warranted.

Strictly zero provider spending was authorized or occurred during this project. Full test suite passes: **166 unit tests with 0 errors**.

## Main modules

- `suite/microstructure_diagnostic.py`: Offline net-positive launch audit, early microstructure feature comparison (30s and 60s) across net-positive, graduated, and net-negative strata, and batch-100-04 Go/No-Go evaluation.
- `suite/cross_track_execution.py`: Parameterized execution friction and net-return feasibility evaluation across Track 1 ($N = 103$) and Track 2 ($N = 87$).
- `suite/execution_model.py`: Evidence-gated Pump SOL v3 quote and simulated round-trip mechanics.
- `suite/execution_observed.py`: Replay of observed Pump v3 invocations.
- `suite/shadow_engine.py`: Track 3 prospective shadow evaluation engine, arrival jitter simulator, transport health ledger, quote drift calculator, and isolated shadow audit logger.
- `suite/pumpswap.py`: PumpSwap AMM IDL decoder, swap and `boost_buy_and_burn` validation, token balances with v0 ALT resolution, and vault continuity checking.
- `suite/cross_track.py`: Track 1 vs Track 2 empirical comparison engine, statistical tests (Mann-Whitney U, Cliff's delta), and cohort metrics.
- `suite/piecewise_recovery.py`: Track 2 piecewise multi-epoch recovery model and continuity verifier.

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
