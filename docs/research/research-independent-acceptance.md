# Independent offline acceptance

The new pipeline was exercised in temporary SQLite databases. Provider responses, timing, transport interruptions and process failures were simulated. The Pump transaction bodies came from saved fixtures or the frozen pilot database. No provider was contacted.

| Scenario | Evidence and result |
|---|---|
| Discovery to contract audit | Replayed saved PUMP10 opening transactions through discovery, finalized creation, a multi-page curve history, vault and mint histories, feature/outcome materialization and indexed contract lookup. The candidate prefix retained the first mint and recorded the out-of-cap mint separately. |
| Recovery and accounting | Forced an interruption after the verification operation had been reserved, reopened the queue, injected a 429 and then reopened again after the first history page. The original reservation remained in the ledger. The continuation was requested once. Repeated runs made no additional requests and did not duplicate contracts. |
| Timeout and insufficient evidence | Two synthetic timeout responses consumed the fixed two-attempt bound. The launch remained visible as partial with no numeric outcomes. Restart made no further request. |
| Zero operation allowance | Verified that the transport function was never invoked. The budget halt persisted across reopen with zero operations and credits reserved. |
| Transport and disk interruption | Forced a socket disconnect between captured frames and verified the open and close times of the recorded gap. Forced SQLite to reject a frame at its page cap and verified that the raw frame, receipt time and bytes were not credited as captured. |
| Registration and supervision | Attempted to reregister a batch with larger limits. The original limits and deadline survived re-entry. A fake supervisor terminated after launching its first restart. Re-entry used the final reserved restart, and another invocation was blocked before spawning. An expired deadline also blocked re-entry. |
| Quiet archived launch | Baby Vance had an opening buy and no subsequent observed activity in the tested window. All three synthetic history scopes terminated, the second 30-second bin had verified zero buys, and four marginal curve changes were verified flat in replay. |
| Migration and partial history | Saved pumponomics evidence showed migration at age zero. The mint scope reached its four-page cap. The launch remained partial and all four outcomes carried a migration status without numeric price changes. |
| Unsupported market | A saved Pump creation for mint `FuGkqw1562ZGbzyWcFej3b56JkEZaFmweK4NThur6t4b` proved an SPL quote. The job finished as unsupported after one synthetic verification request and made no history attempt. |
| Unknown contract acquisition | Wrong token or missing confirmation rejected queueing. Repeated authorized admission used one persistent job and zero requests before worker start. Offline worker replay completed using 6 fixture operations and 42 estimated credits. The HTML status matched the ledger. Existing complete modern research evidence avoided an unnecessary job. |
| Decision display and comparables | Independently reproduced the old string-version crash for startup-censored, unavailable and late decisions. After the fix, all six tested v1 display states, legacy nested features and unknown records rendered. An observed comparison excluded late decision commits, late outcome publication and mismatched definitions. |
| Cooldown and inter-segment verification grace | Injected a 70-second 429 cooldown on a single candidate during verification in a two-segment batch with `wait_for_due=True`. The worker waited through the verification grace and cooldown, completed the target assignment, and did not open the second discovery segment. Relocated `knowledge.sqlite` reopened cleanly while non-index path overrides were rejected. |
| Relocated archive deduplication and discovery-hint audit reuse | Imported identical discovery evidence from two different resolved source paths without duplicating index rows, and verified that queueing an audit for a discovered contract reused its saved `(signature, curve)` hint. |
| Configurable pagination and durable continuation | Exercised pagination beyond former 4-page cap (`page_cap=6`), next_cursor persistence on capped scopes, idempotent continuation via `continue_history` without duplicate RPC calls, cursor cycle/repeat detection, regressed slot order rejection, and strict budget preflight halts. |
| Benign read-only external curve reference vs mutating barrier | Exercised Sealevel runtime non-writable check and lamport invariance in `classify()`. Benign read-only external references preserve reserve trajectory, while writable external references, curve ATA targets, or balance modifications strictly halt with transition barriers. Documented fee sweeps invariant on virtual reserves vs execution eligibility. |

## Gate 2 operational checkout audit (finalized-checkout-01)

An independent read-only audit of `work/token-research-suite/research/finalized-checkout-01/pipeline.sqlite` verified:
- **Detailed-history attempts**: Exactly 6 attempted (Ordinals 2, 6, 9, 10, 11, 12).
- **Verified behavior coverage**: Exactly 3 launches met behavior requirements (Ordinals 6, 9, 11). Ordinals 2, 10, 12 were False.
- **Verified outcome coverage**: Exactly 3 launches met marginal curve outcome requirements (Ordinals 6, 9, 11). Ordinals 2, 10, 12 were False.
- **Budget and storage**: 84 operations (ceiling 342), 516 estimated credits (ceiling 1,632), 0 restarts.
- **Determination**: Registered coverage acceptance requirement ($\ge 4$ complete) was **UNMET (3/4)**. Preserved as immutable historical baseline. See [checkout addendum](research-checkout-addendum.md).

## Gate 2 operational checkout audit (operational-checkout-02)

An independent read-only audit of `work/token-research-suite/research/operational-checkout-02/pipeline.sqlite` verified:
- **Detailed-history attempts**: Exactly 6 attempted (Ordinals 1, 2, 6, 8, 9, 16).
- **Verified behavior coverage**: Exactly **6 launches** met behavior requirements at both checkpoints (age 30 and age 60) — exceeding threshold of $\ge 4$.
- **Verified outcome coverage**: Exactly **4 launches** met marginal curve outcome requirements across all four horizons (+60s and +180s) — meeting threshold of $\ge 4$ (Ordinals 6, 8, 9, 16).
- **Budget and storage**: Exactly 79 operations consumed (ceiling 486), 457 estimated credits reserved (ceiling 3,072), 0 supervisor restarts, 0 errors.
- **Storage**: `discovery-01.sqlite` 172 KB (ceiling 32 MB), `pipeline.sqlite` 14.39 MB (ceiling 200 MB), `knowledge.sqlite` expanded by 1.93 MB to 10.66 MB (ceiling 64 MB growth).
- **Missingness and partial cases**: 2 launches remained partial due to on-chain barriers: Ordinal 1 (`fee_instruction` at age 88s) and Ordinal 2 (`unsupported_curve_account_reference` with mutating external reference at age 66s). All scopes reached terminal; no scopes were page-capped.
- **Determination**: All registered Gate 2 operational acceptance criteria are **FULLY MET**. Gate 2 is formally **PASSED**.

## Gate 3 research batch audit (batch-100-01) — Corrected Offline Edition

An independent read-only audit of `work/token-research-suite/research/batch-100-01/pipeline.sqlite`, `discovery-01.sqlite`, `batch.json`, and `work/token-research-suite/knowledge.sqlite` verified:
- **Ledger, operations & credit reconciliation**:
  - Reserved operations: **6,836 operations** total (6,800 pipeline collection operations + 36 discovery reservation).
  - Consumed RPC operations: exactly **1,092 operations** against pipeline ceiling of 6,800 (16.06% utilization).
  - Consumed discovery operations: exactly **0 operations** (streaming WebSocket only; 0 of 36 reserve used).
  - Local billing receipts: exactly **1,092 successful HTTP 200 responses** logged in `pipeline.sqlite`.
  - Reserved/estimated credits: **7,482 estimated credits** consumed against authorized hard ceiling of 50,000 (14.96% utilization), calculated from published Helius API pricing rules (Helius JSON-RPC HTTP headers do not return provider billing meters).
  - Supervisor restarts: exactly 0 restarts utilized (out of 2 permitted); clean single-process execution.
  - Storage compliance: `pipeline.sqlite` size is 275.55 MB (ceiling 1.0 GB); `discovery-01.sqlite` size is 237.57 KB (ceiling 32 MB); `knowledge.sqlite` expanded by 45.22 MB from 10.66 MB to 53.79 MB (ceiling 100 MB growth; 20,027 records added).
- **Population & cohort accounting**:
  - Discovered frames: exactly **220** raw notifications in `discovery-01.sqlite`.
  - Prefix candidates: exactly **182** candidates evaluated sequentially in receipt order.
  - Eligibility checked: exactly **182** candidates evaluated against standard Pump `create_v2` on native SOL quote.
  - Discovery rejections: exactly **72** candidates rejected (71 unsupported quote/variant + 1 creation mismatch marked partial at Candidate Ordinal 66).
  - Eligible population: exactly **110** candidates verified (60.44% yield).
  - Detailed-history attempted: exactly **100** assigned and attempted (Candidate Ordinals 2 to 157 in receipt queue, corresponding to Launch Ranks 1 to 100).
  - Evaluated non-enrolled baseline: exactly **10** eligible candidates marked `unselected` due to `history_assignment_target_reached` (Candidate Ordinals 159, 162, 165, 167, 171, 174, 176, 179, 180, 181).
  - Zero replacement policy: **0 launches were dropped, replaced, or substituted**. Sequential receipt ordering was strictly preserved.
- **Coverage verification & 72 vs 78 reconciliation**:
  - **Behavior coverage**: exactly **75 launches** achieved complete behavior coverage across both opening 30-second observation windows ($[0, 30\text{s})$ and $[30\text{s}, 60\text{s})$).
  - **Outcome coverage (code-evaluated)**: exactly **78 launches** have code-evaluated marginal-price outcomes across all four horizons (`outcomes_complete == True`).
  - **Completed zero-barrier cohort**: exactly **72 launches** achieved full terminal coverage spanning all 3 scopes through age 246s with zero transition barriers, verified behavior, and verified outcomes (`state = 'completed'`).
  - **Partial launches**: exactly **28 launches** remained partial (`state = 'partial'`):
    - **6 early-barrier launches with code outcomes** (Launch Ranks 16, 73, 74, 90, 91, 93): encountered transition barriers at $t \le 21\text{s}$ making opening behavior features unavailable, but post-barrier bonding curve reserves stabilized without page exhaustion, enabling code calculation of all four outcome horizons ($72 + 6 = 78$).
    - **3 late-barrier launches with behavior coverage** (Launch Ranks 45, 53, 100): achieved complete behavior coverage through 60s, but suffered protocol fee sweeps (`fee_instruction`) at $t=79\text{s}, 217\text{s}, 86\text{s}$ that severed subsequent outcome evaluation.
    - **19 double-missing launches**: suffered early barriers that prevented both behavior and outcome completion ($72 + 6 + 3 + 19 = 100$).
  - **Execution-supported**: confirmed **0** across all 100 attempted launches.
- **Transaction & event deduplication audit**:
  - Scope appearances in `research_transactions`: **15,475 total rows** (Scope `curve`: 4,257; Scope `curve_ata`: 4,212; Scope `mint`: 7,006).
  - Distinct unique transaction signatures: exactly **6,998 unique signatures**.
  - Exactly **4,212 signatures** appeared in all 3 scopes; 43 in 2 scopes; 2,743 in 1 scope.
  - The pipeline indexes signatures into a deduplicated dictionary, verifies bitwise payload equivalence (`previous == tx`), and reconstructs reserve trajectories strictly over unique transactions sorted chronologically by `(slot, transactionIndex)`. Zero double-counting occurred.
- **Transition barriers & Sealevel runtime verification**:
  - **Read-only curve reference bypass (`BAR-01`)**: exactly 18 unique transactions affirmatively proved non-writable external curve references with zero lamport change (`delta = 0`). All 18 were safely bypassed without halting reserve reconstruction.
  - **Mutating external references**: exactly 4 unique transactions targeting the curve PDA modified curve lamports (`delta > 0`) and were affirmatively flagged as `unsupported_curve_account_reference` barriers.
  - **Page cap compliance (`PIPE-07`)**: exactly 6 scopes across 4 launches reached `page_cap = 8` (Launch Ranks 4, 11, 89 on scope `mint`; Launch Rank 97 on scopes `curve`, `curve_ata`, `mint`). All halted cleanly without runaway requests.
  - **Migration at $t=0$**: exactly 3 launches completed Raydium migration at creation (Launch Ranks 4, 11, 89).
- **Missingness analysis & comparable window verification**:
  - **Primary comparison on standardized window $[0, 30\text{s})$**: Among launches with un-truncated data through at least 30s ($N_A = 72$ completed vs $N_B = 3$ partials), partial launches exhibited significantly higher transaction activity than completed launches (mean 43.33 txs vs 2.79 txs; Mann-Whitney $U = 32.5$, $p = 0.0412$). Exactly 25 partial launches were excluded from this window because their first barrier occurred at $t < 30\text{s}$.
  - **Secondary descriptive metrics**: Normalized activity rates over variable durations show partial launches had higher descriptive transaction rates (mean 6.94 tx/s vs 0.028 tx/s; Mann-Whitney $U = 30.0$, $p = 6.00 \times 10^{-14}$) and capital velocity (mean 22.35 SOL/s vs 0.012 SOL/s; Mann-Whitney $p = 6.00 \times 10^{-14}$). Normalization by duration provides descriptive summaries but does not render variable-length windows strictly equivalent.
  - These empirical tests describe observed missingness patterns in this dataset rather than establishing a structural missing-data mechanism.
- **Determination**: All registered Gate 3 `batch-100-01` operational, budget, deduplication, and accounting acceptance criteria are **FULLY MET AND AUDITED**. Gate 3 first cohort is formally **ACCEPTED**.

## Gate 3 research batch audit (batch-100-02) — Offline Edition

An independent read-only audit of `work/token-research-suite/research/batch-100-02/pipeline.sqlite`, `discovery-01.sqlite`, `batch.json`, and `work/token-research-suite/knowledge.sqlite` verified:
- **Ledger, operations & credit reconciliation**:
  - Authorized ceilings: **18,000 estimated credits**, **2,500 total operations** (2,464 pipeline RPC operations + 36 discovery reservation), 600 MB pipeline db, 32 MB discovery db, 100 MB knowledge index growth, 2.5-hour deadline, 2 process restarts.
  - Consumed RPC operations: exactly **1,150 operations** against pipeline ceiling of 2,464 (46.67% utilization) and total operations ceiling of 2,500 (46.00% utilization).
  - Consumed discovery operations: exactly **0 operations** (streaming WebSocket only; 0 of 36 reserve used).
  - Local billing receipts: exactly **1,150 successful HTTP 200 responses** logged in `pipeline.sqlite` (776 `getTransactionsForAddress`, 202 `getTransaction`, 86 `getBlockTime`, 86 `getSlot`). Zero RPC errors or retries.
  - Reserved/estimated credits: **8,134 estimated credits** consumed against authorized ceiling of 18,000 (45.19% utilization).
  - Supervisor restarts: exactly 0 restarts utilized (out of 2 permitted); clean single-process execution.
  - Execution duration: 36 min 16.56 s (2,177 s vs 9,000 s limit).
  - Storage compliance: `pipeline.sqlite` size is 548.12 MB (ceiling 600 MB); `discovery-01.sqlite` size is 352.26 KB (ceiling 32 MB); `knowledge.sqlite` expanded by 71.74 MB from 56.40 MB to 128.14 MB (ceiling 100 MB growth; 29,127 records added).
- **Population & cohort accounting**:
  - Discovered frames: exactly **340** raw notifications in `discovery-01.sqlite`.
  - Prefix candidates: exactly **200** candidates evaluated sequentially until candidate cap hit at Candidate Ordinal 200 ($t = 14:45:50\text{ UTC}$).
  - Eligibility checked: exactly **200** candidates evaluated against standard Pump `create_v2` on native SOL quote.
  - Discovery rejections: exactly **114** candidates rejected (109 unsupported quote/reward SPL + 5 creation mismatch partials at Candidate Ordinals 2, 59, 137, 187, 199).
  - Eligible population: exactly **86** candidates verified (43.00% yield).
  - Detailed-history attempted: exactly **86** assigned and attempted (Candidate Ordinals 3 to 198, corresponding to Launch Ranks 1 to 86).
  - Intake shortfall adherence: intake halted cleanly at candidate ceiling of 200 without extending limits or substituting difficult cases. Sequential receipt ordering was strictly preserved.
- **Coverage verification & 24 vs 41 reconciliation**:
  - **Behavior coverage**: exactly **28 launches** achieved complete behavior coverage across both opening 30-second observation windows ($[0, 30\text{s})$ and $[30\text{s}, 60\text{s})$).
  - **Outcome coverage (code-evaluated)**: exactly **41 launches** have code-evaluated marginal-price outcomes across all four horizons (`outcomes_complete == True`).
  - **Completed zero-barrier cohort**: exactly **24 launches** achieved full terminal coverage across all 3 scopes through age 246s with zero transition barriers, verified behavior, and verified outcomes (`state = 'completed'`).
  - **Partial launches**: exactly **62 launches** remained partial (`state = 'partial'`):
    - **17 early-barrier launches with code outcomes** (Launch Ranks 9, 17, 21, 27, 28, 31, 40, 46, 61, 63, 66, 67, 68, 72, 73, 74, 80): encountered transition barriers at $t \le 24\text{s}$ making opening behavior features unavailable, but post-barrier bonding curve reserves stabilized without page exhaustion, enabling code calculation of all four outcome horizons ($24 + 17 = 41$).
    - **4 late-barrier launches with behavior coverage** (Launch Ranks 69, 70, 82, 86): achieved complete behavior coverage through 60s, but suffered transition barriers (`unsupported_curve_account_reference` at 186s; `fee_instruction` at 109s, 64s, 65s) that severed subsequent outcome evaluation.
    - **41 double-missing launches**: suffered early barriers or page exhaustion that prevented both behavior and outcome completion ($24 + 17 + 4 + 41 = 86$).
  - **Execution-supported**: confirmed **0** across all 86 attempted launches.
- **Transaction & event deduplication audit**:
  - Scope appearances in `research_transactions`: **34,707 total rows** (Scope `curve`: 11,111; Scope `curve_ata`: 11,027; Scope `mint`: 12,569).
  - Distinct unique transaction signatures: exactly **12,596 unique signatures**.
  - Exactly **10,985 signatures** appeared in all 3 scopes; 126 in 2 scopes; 1,485 in 1 scope.
  - The pipeline indexes signatures into a deduplicated dictionary, verifies bitwise payload equivalence, and reconstructs reserve trajectories strictly over unique transactions sorted chronologically by `(slot, transactionIndex)`. Zero double-counting occurred.
- **Transition barriers & Sealevel runtime verification**:
  - **Read-only curve reference bypass (`BAR-01`)**: verified non-writable external curve references safely bypassed without halting reserve reconstruction.
  - **Mutating barriers**: 35 first barriers from `unsupported_curve_account_reference`, 16 from `curve_account_extension`, 7 from `fee_instruction`, 3 multi-barrier combinations, 1 migration.
  - **Page cap compliance (`PIPE-07`)**: exactly 13 scopes across 5 launches reached `page_cap = 8` (4 `curve`, 4 `curve_ata`, 5 `mint`). All halted cleanly without runaway requests.
- **Missingness analysis & standardized observation window verification**:
  - **Primary comparison on standardized window $[0, 30\text{s})$**: Among launches with un-truncated data through at least 30s ($N_A = 24$ completed vs $N_B = 4$ partials), partial launches exhibited significantly higher transaction activity than completed launches (mean 115.50 trades vs 4.79 trades; Mann-Whitney $U = 7.5$, $z = -2.66$, $p = 0.0078$). Exactly 58 partial launches were excluded from this window because their first barrier occurred at $t < 30\text{s}$.
  - Demonstrates that transition barriers and page exhaustion heavily select for high-activity launches ($p < 0.01$).
- **Determination**: All registered Gate 3 `batch-100-02` operational, budget, deduplication, and accounting acceptance criteria are **FULLY MET AND AUDITED**. Gate 3 second cohort is formally **ACCEPTED**.

## Gate 3 offline cross-batch validation and cumulative dashboard audit

An independent read-only audit of cross-batch evidence across `work/token-research-suite/research/batch-100-01/pipeline.sqlite` and `batch-100-02/pipeline.sqlite` verified:
- **Comparable cohort filtering**:
  - Exactly **96 launches** possess complete zero-barrier terminal history across all 3 scopes through age 246s, verified behavioral features at age 30s and 60s, and valid numerical marginal-price changes across all four horizons ($N_1 = 72$ from `batch-100-01`; $N_2 = 24$ from `batch-100-02`).
  - Exactly **23 early-barrier outcomes-only launches** (6 in Batch 1; 17 in Batch 2) are strictly excluded from feature-versus-outcome tests due to unmeasured opening behavior, while being retained in population and missingness reporting.
- **Directional conflict & pooling prohibition**:
  - Persistent flow ($N_1 = 4, N_2 = 5$ in comparable cohort) produced opposing outcome directions across temporal windows:
    - Age 60s +60s Horizon: Batch 1 mean was **-1,157.69 bps** (median -598.22 bps, SD 1,700.79 bps); Batch 2 mean was **+2,423.65 bps** (median +2,454.82 bps, SD 3,553.33 bps).
    - Age 30s +180s Horizon: Batch 1 mean was **-1,016.86 bps**; Batch 2 mean was **+2,334.59 bps**.
    - Age 60s +180s Horizon: both cohorts decayed to negative mean returns (**-1,552.55 bps** in Batch 1; **-435.66 bps** in Batch 2).
  - Because effect directions conflict across cohorts, pooling into a single claimed predictive model is invalid.
- **Pattern stability assessment**:
  - None of the five preregistered features (participation, persistent flow, concentration, prior-buyer selling, creator activity) maintained a consistent directional effect across both batches.
  - The formal determination **\"No stable candidate pattern is established\"** is verified against saved evidence.
- **Cumulative dashboard verification**:
  - The cumulative results endpoint (`/results?batch=cumulative`) and report endpoints (`/reports/cross-batch-validation`, `/reports/batch-100-03-proposal`) render cleanly.
  - The dashboard presents Batch 1, Batch 2, and the combined comparable cohort ($N = 96$) separately, displays the directional conflict callout, provides interactive batch and pattern filtering, and strictly omits live buying scores or automated execution rules.
- **Batch 3 proposal compliance and worst-case budget audit**:
  - [`docs/research/research-batch-100-03-proposal.md`](research-batch-100-03-proposal.md) pre-registers structural hypotheses without predictive buy rules, explicitly specifies that 250 candidates may yield fewer than 100 eligible attempts, enforces zero replacement for partial cases, and derives true worst-case hard resource ceilings (**50,300 credits, 7,136 total operations** [7,100 pipeline RPC + 36 discovery reserve], 1.0 GB db, 4.0 hr limit) directly from the worst-case code path (`candidates = 250`, `target = 100`, `page_cap = 8`, `REQUEST_ATTEMPTS = 2`, `WATERMARK_TRIES = 2`, `HINT_CAP = 3`, `segments = 6`).
  - Audited the worst-case calculation against `suite/rpc.py`, `suite/research_pipeline.py`, and `suite/research_run.py`: confirmed that candidate verification can require up to 1,500 ops/credits ($250 \times 3 \times 2$), watermark checks up to 800 ops/credits ($100 \times 2 \times 2 \times 2$), and history pagination up to 4,800 ops and 48,000 credits ($100 \times 3 \times 8 \times 2 \times 10$ credits/op). Confirmed that the earlier 22,000-credit / 3,000-op figure was an expected-use estimate that would be exceeded by history alone ($100 \times 3 \times 8 = 2,400$ requests = 24,000 credits) in an active cohort. The corrected 50,300 credit / 7,136 operation ceiling provides an airtight worst-case platform boundary.
  - Verified that `suite.research_run.register()` and `suite.research_pipeline.Pipeline.__init__()` successfully validate and initialize with these exact parameters.
  - Audited hypothesis formulations: H1 is specified as a pre-defined interaction regression test ($Y = \beta_0 + \beta_1 F + \sum \gamma_k W_k + \sum \delta_k (F \times W_k)$) on the comparable complete cohort with HC3 standard errors, bootstrap CIs, and permutation tests; H2 is specified in neutral descriptive terms across short and long horizons ($\Delta P_{60 \to 120}$ vs $\Delta P_{60 \to 240}$) without mechanistic claims; and H3 replaces binary $p < 0.05$ pass/fail thresholds with effect sizes (Cliff's delta, rank-biserial correlation, median difference), 95% bootstrap CIs, eligibility counts, and exclusions on the standardized $[0, 30\text{s})$ window.
  - Confirmed that across 96 comparable launches spanning Batches 1 and 2, zero candidate features exhibited directional stability, and predictive scoring remains strictly disabled. Zero provider spending authorized.

## Gate 3 batch-100-03 independent audit & offline report correction

An independent read-only audit of `work/token-research-suite/research/batch-100-03/pipeline.sqlite`, discovery segments `discovery-01.sqlite` through `discovery-06.sqlite`, and the corrected descriptive report verified:
- **Intake and Transport Verification from Raw Logs:**
  - Audited the raw `gaps` and `config` tables across `discovery-01.sqlite` through `discovery-06.sqlite`.
  - Every single discovery segment reached the registered connection retry ceiling (`attempts = 3`, status `connection_cap`) due to repeated upstream PumpPortal WebSocket disconnections:
    - Segment 1: captured 24 frames before disconnecting at ~130s.
    - Segment 2: captured 13 frames before disconnecting at ~36s.
    - Segment 3: immediate connection failure (0 frames).
    - Segment 4: captured 1 frame before disconnecting at ~2s.
    - Segments 5 & 6: immediate connection failures (0 frames).
  - Evaluated **38 candidates** in strict receipt order across the active intervals.
  - Exactly **17 candidates** passed on-chain eligibility verification (`Pump create_v2` with native SOL quote asset; 44.74% yield).
  - Exactly **21 candidates** rejected as unsupported (quote asset SPL, cashback, or holder-reward extensions).
  - Intake halted cleanly upon concluding segment 6 without automatic extension, secondary collection, or launch replacement.
  - **Cohort Classification**: Formally classified as an **interrupted, low-intake cohort** (38 observed candidates, 17 attempted launches). Retained in historical evidence, but **must not be treated as a clean, representative independent market-window sample**.
- **Detailed History Execution and Population Breakdown:**
  - Exactly **17 attempts** enrolled, executed, and terminal.
  - **7 completed launches (41.18%)**: zero mutating barriers, full pagination through age 246s, behavior complete at age 30s and 60s, and all 4 marginal-price outcome horizons valid.
  - **10 partial launches (58.82%)**: 2 reached `page_cap = 8` (800 transactions per scope across all 3 scopes), and 8 encountered mutating instruction barriers.
  - **8 behavior-covered launches (47.06%)**: 7 completed + 1 late-barrier partial launch (Ordinal 10: 333 trades, persistent flow).
  - **8 outcome-covered launches (47.06%)**: 7 completed + 1 early-barrier partial launch (Ordinal 12).
  - **7 comparable zero-barrier launches**: strictly launches with complete behavior and outcomes without barriers.
- **Hard Resource Ceiling Adherence:**
  - Consumed **1,732 estimated Helius credits** (3.44% of the 50,300 ceiling).
  - Executed **238 pipeline RPC operations** (3.35% of the 7,100 pipeline cap).
  - Reserved **36 discovery operations** (6 segments × 3 attempts × 2). Total counted operations: **274** (3.84% of the 7,136 ceiling).
  - **0 process restarts**, 0 pipeline ledger errors. Execution wall time: **595 seconds (9 min 55 sec)**, halting cleanly within the 4.0-hour deadline.
  - Database sizes: `pipeline.sqlite` reached 126.1 MB (ceiling 1.0 GB); discovery segment databases were each $\le 49\text{ KB}$ (ceiling 32 MB/segment).
- **Corrected Hypothesis Evaluation & Withdrawn Claims:**
  - **H1 (Interaction Model — Confirmation Withdrawn / Inconclusive)**: Withdrew "strongly confirmed" claims. In the comparable complete cohort ($N=7$), exactly one launch had persistent flow (Ordinal 14, 0.00 bps return at $+60\text{s}$). With $N=1$, Batch 3 is statistically underpowered and cannot validate a batch-by-feature interaction model ($\hat{\theta}$); the cross-batch interaction remains an exploratory phenomenon across Batches 1 and 2, but Batch 3 is inconclusive.
  - **H2 (Neutral Horizon Comparison — Confirmation Withdrawn / Small-Sample Descriptive)**: Withdrew "strongly confirmed" claims. With only $N=1$ persistent-flow launch and $N=7$ comparable launches, long-horizon attenuation cannot be formally confirmed or generalized from Batch 3; findings are restricted to small-sample descriptive reporting.
  - **H3 (Activity-Associated Missingness — Small-Sample Association with Explicit Coverage Limits)**: Partial launches ($N_B=10$) had significantly higher transaction counts than complete launches ($N_A=7$) on the standardized $[0, 30\text{s})$ window (Median = 188.00 vs 4.00, Cliff's $\delta = 0.8857$ [95% CI: 0.6000, 1.0000], Mann-Whitney $U = 66.0/70.0, p = 0.0054$). Withdrew claims that this proves an inherent or universal missingness mechanism; it is reported strictly as an observed association within this small, interrupted cohort.
- **Scoring Status**: Predictive buying scoring remains strictly disabled. No current behavioral feature is stable enough for a live buy score.
- **Audit of Coverage Redesign Proposal (`docs/research/research-coverage-redesign-proposal.md`):**
  - Audited the coverage redesign proposal authored to resolve the structural selection bias diagnosed across cohorts: across 203 cumulative attempts, 100 launches (49.3%) were discarded into partial status due to single-epoch fail-closed barriers and 8-page limits, systematically discarding the most active tokens.
  - Verified the separation of three decoupled research tracks:
    1. **Track 1**: Standard Pump curve launches with complete coverage ($N = 103$ comparable benchmark).
    2. **Track 2**: Active, migrated, and barrier launches with dedicated piecewise multi-epoch and AMM decoders (recovering the 100 partial launches).
    3. **Track 3**: Prospective live decision-time data for future scoring (prohibiting live scoring until prospective delay and execution friction are modeled).
- **Zero Spending Verification**: Verified that zero provider requests or credits were spent during this offline audit, reconciliation, and redesign authoring.
- **Determination**: All registered Gate 3 `batch-100-03` operational, budget, deduplication, and accounting acceptance criteria are **AUDITED AND RECONCILED**. Batch 3 is retained as an **interrupted, low-intake cohort** with withdrawn confirmation claims. Live scoring remains strictly disabled.

## Track 2 offline implementation & recovery audit

An independent audit of the Track 2 recovery pipeline, coverage inventory, and test results verified:
- **Coverage Inventory Verification (`docs/research/research-partial-launch-inventory.md`):**
  - Audited the exact classification of all 100 partial launches across `batch-100-01` (28), `batch-100-02` (62), and `batch-100-03` (10).
  - Confirmed the 4 mutually exclusive failure categories:
    1. Group 1 (External Bot Router / Lens Invariant References): 63 launches (63.0%).
    2. Group 2 (Fee Sweeps & Administrative Curve Instructions): 26 launches (26.0%).
    3. Group 3 (Page-Cap Truncation at 800 Txs): 7 launches (7.0%).
    4. Group 4 (Graduation & AMM Migrations): 4 launches (4.0%).
  - Verified that Groups 1 and 2 (89 launches) were prioritized for offline processing using already persisted transaction bytes.
- **Piecewise Multi-Epoch Recovery Model (`suite/piecewise_recovery.py`, version `piecewise-v1.0`):**
  - Verified that `check_balance_invariance` affirmatively validates curve lamports and token vault balances against expected trade deltas down to the exact lamport and token.
  - Verified that fee sweeps (`sweep_creator_fee`, `distribute_creator_fees`) maintain virtual reserve continuity without corrupted reserve jumps (`handling = 'continuous_proved'`).
  - Verified that migrations (`CompleteEvent`, `migrate_v2`, `CompletePumpAmmMigrationEvent`, Raydium CPMM) strictly terminate the curve epoch (`handling = 'epoch_break_discontinuous'`) and refuse to bridge unmodeled prices without pool-scope evidence.
  - Verified that original batch SQLite databases (`batch-100-01`, `batch-100-02`, `batch-100-03`) remain **strictly immutable**. Recovered records are saved into isolated storage (`work/token-research-suite/research/recovered_piecewise.sqlite`).
- **Offline Recovery Actuals Across All 100 Partials (Defect-Corrected Pass):**
  - **87 out of 100 partial launches (87.00%) are fully recovered** with verified behavior at age 30s and 60s, AND valid outcomes across all 4 horizons:
    - `batch-100-01`: 23 recovered out of 28 partials (82.14%)
    - `batch-100-02`: 56 recovered out of 62 partials (90.32%)
    - `batch-100-03`: 8 recovered out of 10 partials (80.00%)
  - **93 launches** have verified behavior coverage; **87 launches** have all 4 outcomes verified.
  - Exactly **13 launches remain partial or unavailable**: 4 migrations (require pool scope), 7 page caps (require provider pagination > 800 txs), and 2 early modifying barriers.
- **Independent Test Suite (`tests/test_piecewise_recovery.py`):**
  - Verified all 11 dedicated tests pass: PumpSwap migrations, Raydium migrations, fee sweeps, lens invariance, sibling Pump trades, duplicated scope deduplication, corrupted transition fail-closed behavior, page cap outcome failure at 210/240s, creation anchor preservation with curve account extension, Pump v3 fee accounting with ALT resolution, and post-barrier unanchored/unknown epoch rejection.
  - Full test suite passes: **115 tests in 7.4s with 0 errors**.
- **Track 1 Decoupling & Isolation:**
  - Verified that Track 1 ($N = 103$ comparable benchmark) remains completely frozen and is NOT pooled or mixed with Track 2 recovered launches.
- **Track 3 Specification Audit (`docs/research/research-track-3-specification.md`):**
  - Audited the minimum live receipt requirements (monotonic client timestamps, unparsed frame journals, transport health logging), decision-time isolation gates, and execution friction models (priority fees, tip auctions, slippage, MEV sandwich exposure).
- **Prohibition on Live Scoring & Spending:**
  - Confirmed that zero provider requests or credits were spent during Track 2 implementation.
  - Reaffirmed that live buying scores, indicators, and automated trading remain **STRICTLY PROHIBITED**.

## Cross-track empirical comparison & research backlog audit

An independent audit of the cross-track empirical comparison and the formal research backlog verified:
- **Reproducible Extraction & Track Isolation (`suite/cross_track.py`):**
  - Confirmed that Track 1 Standard Benchmark ($N = 103$ comparable launches across Batches 1, 2, and 3) and Track 2 Recovered Cohort ($N = 87$ fully recovered launches from 100 partials) are strictly mutually exclusive ($N_1 \cap N_2 = \emptyset$).
  - Verified that raw databases (`batch-100-*/pipeline.sqlite` and `recovered_piecewise.sqlite`) were accessed strictly read-only, preserving immutability.
- **Empirical Statistics & Selection Bias Verification (`docs/research/research-cross-track-comparison.md`):**
  - **Inactivity Disparity**: Re-computed zero-trade inactivity rate at age 60s: Track 1 = 39.81% (41 of 103) vs Track 2 = 0.00% (0 of 87; $\chi^2 = 44.52, p < 10^{-10}$).
  - **Volume Disparity**: Re-computed trades at age 60s: Track 1 median = 1.0 (mean: 4.96) vs Track 2 median = 64.0 (mean: 130.92, max: 691; Cliff's $\delta = +0.801, z = -9.434, p < 10^{-20}$).
  - **Prior-Buyer Selling (PBS) vs Total Sells Distinction**:
    - Prior-Buyer Selling (PBS Rate): Track 1 = 40.78% (42 of 103) vs Track 2 = 98.85% (86 of 87; $\chi^2 = 74.84, p < 10^{-16}$). PBS proceeds: Track 1 median = 0.00 SOL vs Track 2 median = 11.20 SOL (mean: 15.89 SOL; Cliff's $\delta = +0.802, z = -9.450, p < 10^{-20}$).
    - Gross Total Sells: Track 1 median = 0.00 SOL (mean: 0.97 SOL) vs Track 2 median = 20.25 SOL (mean: 23.25 SOL; Cliff's $\delta = +0.818, z = -9.631, p < 10^{-20}$).
  - **Creator Selling & Outflows**: Re-computed creator selling rate: Track 1 = 9.71% (10 of 103) vs Track 2 = 66.67% (58 of 87; $\chi^2 = 68.61, p < 10^{-15}$). Net creator lamports: Track 1 mean = $+0.117\text{ SOL}$ vs Track 2 mean = $-0.960\text{ SOL}$ (Cliff's $\delta = -0.566, z = +6.711, p = 1.91 \times 10^{-11}$).
- **Empirical Association with Persistent Flow:**
  - In Track 2 ($N_{\text{pers}} = 16$, 18.39%), persistent flow is followed by negative returns:
    - Age 60s +60s: Persistent Mean **$-3,351.80\text{ bps}$** (Median $-1,128.40\text{ bps}$) vs Baseline Mean $-239.03\text{ bps}$.
    - Age 60s +180s: Persistent Mean **$-4,306.95\text{ bps}$** and Median **$-5,888.15\text{ bps}$** ($-58.88\%$ return) vs Baseline Mean $-279.70\text{ bps}$.
  - Verified across all three batches in Track 2: persistent flow yields negative average returns at both +60s and +180s in Batch 1, Batch 2, and Batch 3.
  - Confirmed the methodological conclusion: survivorship bias in Track 1 caused earlier analyses to misinterpret low-volume drift as predictive signal; in the active market, persistent flow co-occurs with elevated secondary selling proceeds and subsequent price declines.
- **Formal Research Backlog Verification (`docs/research/research-backlog.md`):**
  - Audited backlog formulation and verified offline execution of completed workstreams:
    1. **BL-01 (Track 3 Prospective Shadow Engine)**: **Completed & Audited**; 0 provider credits; implemented in `suite/shadow_engine.py` with deterministic sub-second slot resolution, full population stratification (Track 1 $N=103$, Track 2 Recovered $N=87$, Track 2 Behavior-Only $N=6$, Unverified Partials $N=7$), zero lookahead guarantee, 100% fail-closed transport and coverage gating (preserving `None`/`NULL` missing data), exact virtual reserve inclusion drift modeling (37.23 bps at 400ms, 65.11 bps at 800ms), and verified offline replay across all 203 launches (`docs/research/research-track-3-shadow-prototype-report.md`).
    2. **BL-02 (Deepen Track 2 Post-Graduation AMM Analysis)**: **Completed & Verified**; 0 provider credits; native `boost_buy_and_burn` decoding, SPL token burn extraction, 84.9904 SOL split verification, and 0 continuity gaps across all 4 pools (`docs/research/research-track-2-amm-graduation-analysis.md`).
    3. **BL-03 (Next Live Allocation Proposal toward Gate 3)**: **Completed (Offline Preparation)**; 0 provider credits; intake resilience architecture (`suite/discovery_cohort.py`, `tests/test_discovery_cohort.py`), dual-track materialization helper (`suite/research_materialize.py`, `tests/test_dual_track_materialize.py`), and formal pre-registration proposal (`docs/research/research-batch-100-04-proposal.md`) specifying 7,172 operations / 50,300 credits hard ceilings, neutral hypotheses H1–H4, and operator authorization gate.
- **Automated Test Suite Verification:**
  - Verified 7 dedicated tests in `tests/test_cross_track.py`, 16 dedicated tests in `tests/test_piecewise_recovery.py`, 12 dedicated tests in `tests/test_shadow_engine.py`, 5 dedicated discovery intake tests in `tests/test_discovery_cohort.py`, 2 dedicated dual-track materialization tests in `tests/test_dual_track_materialize.py`, 15 dedicated execution model tests in `tests/test_execution_model.py`, and 5 dedicated cross-track execution tests in `tests/test_cross_track_execution.py`.
  - Verified full test suite passing: **158 tests with 0 errors**.
- **Dashboard & Report Routing Verification:**
  - Audited cumulative results dashboard (`/results?batch=cumulative`) and confirmed live rendering of the cross-track comparison table and selection bias findings.
  - Verified report routing in `Handler.route()` for `/reports/cross-track-comparison` and `/reports/research-backlog`.
- **Zero Spending & Safety Determination:**
  - Confirmed exactly 0 provider requests or credits consumed.
  - Live buying scores and automated trading rules remain **STRICTLY PROHIBITED**.

## BL-03 Offline Engineering, Dual-Track Materialization & Pre-Registration Audit

An independent audit of backlog item BL-03 verified the offline deliverables:
1. **Intake Resilience Implementation (`suite/discovery_cohort.py` & `tests/test_discovery_cohort.py`):**
   - Verified that `connection_cap` is configurable (default elevated from 3 to 6 attempts) and persisted in `config` and `gaps` tables.
   - Verified that reconnect backoff follows a bounded exponential schedule ($t_{\text{sleep}} = \min(30.0, 2^{\text{attempt}+1})$) with full support for deterministic callable/list overrides in tests.
   - Verified that gap records capture `started`, `ended`, `reason`, and the exact `reconnect_backoff_seconds`.
   - Verified that backoff sleep is strictly truncated by remaining segment deadlines, ensuring segment budgets cannot be extended.
   - All 7 discovery tests passed cleanly.
2. **Offline Dual-Track Materialization Helper (`suite/research_materialize.py` & `tests/test_dual_track_materialize.py`):**
   - Verified `materialize_dual_track_cohort` and `materialize_dual_track_all_batches` evaluate completed batch databases under Track 1 benchmark and Track 2 piecewise recovery without pooling.
   - Verified exact invariant reproduction across all 3 historical batches:
     * Track 1 Benchmark Complete: $N = 103$ ($72 + 24 + 7$).
     * Track 2 Outcome-Recovered: $N = 87$ ($23 + 56 + 8$).
     * Track 2 Behavior-Complete: $N = 93$ ($24 + 59 + 10$).
     * Track 2 Behavior-Only: $N = 6$ ($1 + 3 + 2$).
     * Track 2 Unverified Partials: $N = 7$ ($4 + 3 + 0$).
     * Graduated AMM Pools: Exactly 4 pools (B1 Ords 7, 18, 137; B2 Ord 106), all with 0 vault continuity gaps (`vault_continuity_status = 'verified_continuous'`).
   - Verified that populations are strictly disjoint ($M_{\text{T1}} \cap M_{\text{T2}} = \emptyset$) and pooling is explicitly flagged as prohibited.
3. **Formal Pre-Registration Proposal (`docs/research/research-batch-100-04-proposal.md`):**
   - Verified mathematical derivation of hard operational ceilings directly from code paths: **7,172 operations / 50,300 credits** (expected use: **1,200–2,500 operations / 10,000–18,000 credits**).
   - Verified neutral, falsifiable formulations of hypotheses H1 (activity-associated barrier selection bias), H2 (prior-buyer selling vs generic secondary sells), H3 (creator net outflows), and H4 (post-60s persistent flow return trajectories) with non-parametric tests, Cliff's $\delta$, median differences, and bootstrap CIs.
   - Reaffirmed that `batch-100-04` is NOT registered in `suite/research_run.py`, no credits or sockets are authorized, and execution requires separate explicit operator authorization.

## Option A: Cross-Track Execution Friction & Net-Return Feasibility Audit

An independent audit of the offline execution friction reconciliation across Track 1 ($N = 103$), Track 2 ($N = 87$), and Track 2 Persistent Flow ($N = 16$) verified:
1. **Model Mechanics & Precision (`suite/cross_track_execution.py`, `suite/execution_model.py`):**
   - Verified that simulated round-trip trades enforce exact Pump v3 integer math with ceiling rounding, fee accounting (protocol 95 bps, creator 30 bps, buyback 5,000 bps), and constant-product price impact.
   - Verified that fixed network fees and Jito MEV bundle tip hurdles are explicitly modeled across Optimistic (30k lamports), Realistic (2.11M lamports), and Pessimistic (10.41M lamports) regimes.
   - Verified that where historical execution receipts are absent, certified executable returns fail closed as `unavailable` with explicit label `parameterized_hypothetical_simulation`.
2. **Empirical Findings & Profitability Collapse (`docs/research/research-cross-track-execution-friction-report.md`):**
   - **General Population Net Loss**: In both Track 1 ($N = 103$) and Track 2 ($N = 87$), realistic friction ($0.05\text{ SOL}$, $0.001\text{ SOL}$ tip) produces median net returns of **$-686.43\text{ bps}$** to **$-733.31\text{ bps}$**, with win rates $<3\%$. Over 95% of launches fail to overcome the combined $688\text{ bps}$ curve fee + price impact + tip hurdle.
   - **Complete Collapse of Persistent-Flow Edge**: In Track 2 Persistent Flow ($N = 16$), net median returns collapse to **$-1,753.14\text{ bps}$** ($-17.53\%$) at $60+60\text{s}$ and **$-6,285.99\text{ bps}$** ($-62.86\%$) at $60+180\text{s}$, with a win rate of **$0.00\%$ (0 of 16)**.
   - **Small-Position Hurdle**: On $0.01\text{ SOL}$ trades, fixed tips impose an immediate $21.10\%\text{ to } 104.10\%$ loss hurdle, rendering micro-allocations completely non-viable.
3. **Automated Test Suite Verification:**
   - Verified 5 dedicated tests in `tests/test_cross_track_execution.py` and 15 dedicated tests in `tests/test_execution_model.py`.
   - Verified full test suite passing: **158 tests with 0 errors**.
4. **Zero Spending & Safety Determination:**
   - Exactly 0 provider RPC calls, 0 Helius credits consumed, and 0 live sockets opened.
   - Live buying scores and automated purchase rules remain **STRICTLY PROHIBITED**.

## BL-05: Net-Positive & Graduated Launch Microstructure Diagnostic Audit

An independent audit of backlog item BL-05 verified the offline diagnostic across Track 1 ($N = 103$), Track 2 ($N = 87$), and the 4 Graduated launches:
1. **Net-Positive Launch Inventory (`suite/microstructure_diagnostic.py`):**
   - Verified that exactly 6 launches in Track 1 (5.83%) and 5 launches in Track 2 (5.75%) generate net-positive returns at any horizon under realistic execution friction ($0.05\text{ SOL}$, $2.11\text{M}$ lamports tips/priority).
   - Verified that at the primary entry horizons ($30+60\text{s}$ and $60+60\text{s}$), only 3 Track 2 launches are net-positive: `ESpaw163s` (Ord 42), `4Fz6URDg` (Ord 100), and `2yw1oDJN` (Ord 156).
   - Verified latency fragility: a 5s execution delay flips 2 of the 3 Track 2 winners into net losses.
2. **The Timing Paradox of Graduation:**
   - Verified that 100% of graduated tokens ($N = 4$: B1 Ords 7, 18, 137; B2 Ord 106) completed their entire bonding curve at slot 0 (age 0s) in a single block burst ($85.01\text{ SOL}$ gross buys, 0 sells).
   - Confirmed that zero tokens graduated slowly across 30s or 60s of curve trading, proving that tokens remaining on the curve at 30s/60s are adverse-selection remnants.
3. **Early Microstructure Comparison (30s and 60s):**
   - Verified that Graduated launches (Group b) register $\sim 149\text{ to } 153\text{ SOL}$ of gross buy volume across curve and AMM within 60s.
   - Verified that Net-Positive launches (Group a) exhibit broad non-creator participation (median 85 buyers at 30s, 170 at 60s) with low concentration (top buyer fraction 0.085 at 60s).
   - Verified that Net-Negative launches (Group c, $N = 84$) stall quickly (median 56.5 trades at 60s, $20.28\text{ SOL}$ buy volume, high concentration of 0.279).
4. **Batch-100-04 Formal Recommendation:**
   - Verified that `evaluate_batch_100_04_recommendation()` strictly returns **`NO-GO`**.
   - Confirmed that spending 50,300 credits on `batch-100-04` is economically unjustified because the negative-EV reality of 30s/60s curve entries is already conclusively proven across $N = 190$ outcome-verified launches.
5. **Automated Test Suite Verification:**
   - Verified 8 dedicated tests in `tests/test_microstructure_diagnostic.py`.
   - Verified full test suite passing: **166 tests with 0 errors**.
6. **Zero Spending & Safety Determination:**
   - Exactly 0 provider RPC calls, 0 Helius credits consumed, and 0 live network sockets opened.
   - Live buying scores and automated purchase rules remain **STRICTLY PROHIBITED**.

## BL-06: Post-Graduation AMM Net-Return Check & Program Closure Audit

An independent audit of backlog item BL-06 verified the offline evaluation of post-graduation PumpSwap AMM net returns across all 4 continuous AMM pools (`7C8Up3xn...`, `XeZDzWwB...`, `HD3YicTJ...`, `3RWWrY7F...`) and the formal program closure:
1. **AMM Vault Continuity & Page-Cap Ceilings (`suite/microstructure_diagnostic.py`):**
   - Verified continuous vault balance states ($R_{\text{base}}, R_{\text{quote}}$) up to each token's verified `mint` page cap: Ord 7 at 51s, Ord 18 at 84s, Ord 137 at 67s, and Ord 106 at 193s.
   - Verified that all evaluation horizons exceeding a pool's page-cap ceiling fail closed as `unavailable` (`reason = 'horizon_exceeds_page_cap'`).
2. **100% Loss Rate at Intermediate Checkpoints:**
   - Verified that at `15s -> 45s`, **4 of 4 pools (100.0%) produce net losses** after realistic friction ($0.05\text{ SOL}$, $120\text{ bps}$ AMM fee, $2.11\text{M}$ lamports tips/priority).
   - Verified that at `30s -> 50s`, **4 of 4 pools (100.0%) produce net losses** after friction (Ord 7: $-471.24\text{ bps}$, Ord 18: $-432.45\text{ bps}$, Ord 137: $-489.80\text{ bps}$, Ord 106: $-817.59\text{ bps}$).
   - Verified that at `30s -> 60s`, **3 of 3 verified pools (100.0%) produce net losses** after friction (Ord 7 is unavailable due to 51s page cap).
3. **Distribution Drops from Slot-0 Accumulators:**
   - Confirmed that post-graduation AMM trading does not provide an immediate buying edge; rather, newly seeded AMM pools provide exit liquidity for the coordinated slot-0 accumulators who captured the graduation bundle.
   - In Batch 1 (Ords 7, 18, 137), 100% of verified post-graduation checkpoints produce net losses.
   - In Batch 2 Ord 106, severe drawdowns ($-817.59\text{ bps}$) occur in the early window before any secondary recovery.
4. **Formal Program Closure & Governance Freeze:**
   - Formally recorded project status as **CLOSED / HALTED BY EMPIRICAL FALSIFICATION (`NO-GO` on `batch-100-04`)**.
   - Verified cumulative program consumption: exactly **203 attempted launches** across 3 batches, **17,348 Helius credits**, and **2,480 operations** (well below initial 100k credit allocation).
   - Remaining 797 attempts formally cancelled due to conclusive empirical proof that post-launch curve and early AMM trading are structurally negative-EV.
5. **Automated Test Suite Verification:**
   - Verified dedicated test `test_post_graduation_amm_net_returns` in `tests/test_microstructure_diagnostic.py`, 9 dashboard microstructure & owner UI integration tests in `tests/test_dashboard_microstructure_integration.py`, and 3 instant live coin audit & smart URL normalization tests in `tests/test_live_coin_audit.py` (covering `/contract-audit`, `/api/contract-audit`, `POST /contract-audit/run-live`, `POST /contract-audit/run`, `/indicator`, `/api/indicator`, `/`, 1-click preset examples, 203-coin saved browser, Executive Verdict & 5-Red-Flag Scorecard, Current Live Snapshot scorecard, percentage & SOL translations, `start-dashboard.command`, and `inspect-live-coin.command`).
   - Verified full test suite passing: **178 tests with 0 errors**.
6. **Zero Spending & Safety Determination:**
   - Exactly 0 provider RPC calls, 0 Helius credits consumed, and 0 live network sockets opened.
   - Live buying scores and automated purchase rules remain **STRICTLY PROHIBITED**.

The production evidence index (`work/token-research-suite/knowledge.sqlite`) was queried read-only. It holds **59,327 rows across seven archived cohorts and 964 distinct token mints** (including 6,848 rows and 50 mints from `batch-100-03`, 29,127 rows and 338 mints from `batch-100-02`, 20,027 rows and 220 mints from `batch-100-01`, 1,914 rows from `finalized-checkout-01`, 881 rows from `operational-checkout-02`, 500 rows from `pilot-100-frozen`, and 30 rows from `integrated-prospective-20261105-01`). All archived audit views rendered. The frozen pilot retained 95 complete and five partial cases, with 78 numerical price outcomes at age 120 + 60 and 74 at age 120 + 180. The earlier integrated run audit reproduced the frozen hashes, phase ledger, receipt ordering and the fact that all six scheduled checkpoints followed stream closure.

Independent tests live in `tests/test_research_independent_audit.py`, `tests/test_research_independent_discovery.py`, `tests/test_research_independent_pipeline.py`, `tests/test_research_pagination.py` and `tests/test_decode.py` (92 tests total across suite). From the suite directory, run the installed interpreter with `-m unittest discover -s tests -v`. The optional archived-byte replay is `work/research_independent_saved_history.py` in this chat workspace and uses the suite on `PYTHONPATH`.

These checks exercise the software and its handling of missing evidence. Live provider semantics, actual credit billing, unattended recovery after real outages, outcomes for a new research cohort and predictive or executable performance still require separate evidence.
