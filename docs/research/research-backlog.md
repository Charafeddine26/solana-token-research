# Solana Token Research Backlog

This backlog formalizes unselected research options and future engineering workstreams. Every backlog item conforms to the strict safety protocol: zero live spending unless explicitly authorized, no unvetted live trading or automated buy scores, full reproducibility from local immutable evidence, and independent reviewer audits.

---

## Backlog Summary

| Item ID | Title | Track | Provider Credits Required | Prerequisites | Priority |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **BL-01** | Track 3 Prospective Shadow Engine | Track 3 | **0 Credits** (Offline Replay / Mock Sockets) | Track 3 Report (`research-track-3-shadow-prototype-report.md`) | Completed |
| **BL-02** | Deepen Track 2 Post-Graduation AMM Analysis | Track 2 | **0 Credits** (Offline Saved Histories) | Track 2 AMM Report (`research-track-2-amm-graduation-analysis.md`) | Completed |
| **BL-03** | Next Live Allocation Proposal (Gate 3 Milestone) | Track 1 & 2 | **50,300 Credits Hard Cap** (Proposal Ready; Zero Spend Authorized) | Cross-Track Comparison (`research-cross-track-comparison.md`) | Completed (Preparation) |
| **BL-04** | Cross-Track Execution Friction Evaluation | Track 1 & 2 | **0 Credits** (Offline Simulation / Saved Histories) | Track 2 Recovery & Track 3 Specs | Completed |
| **BL-05** | Net-Positive & Graduated Launch Diagnostic | Track 1 & 2 | **0 Credits** (Offline Diagnostic / Saved Histories) | Cross-Track Friction (`research-cross-track-execution-friction-report.md`) | Completed |
| **BL-06** | Post-Graduation AMM Net-Return Check & Closure | Track 2 & Governance | **0 Credits** (Offline Simulation / Saved Histories) | BL-02 & BL-05 | Completed |

---

## Item Details

### BL-01: Track 3 Prospective Real-Time Shadow Engine Prototype
* **Track**: Track 3 (Prospective Shadow Stream)
* **Status**: Completed (Offline Analysis & Replay Verified - Zero Provider Spending)
* **Provider Cost**: Exactly **0 provider credits** (Executed exclusively using local mock WebSocket test harnesses and recorded transaction streams).
* **Objective**:
  Implement the execution-separated shadow evaluation engine specified in `docs/research/research-track-3-specification.md`. Ingest simulated live stream frames without lookahead bias, compute decision-time behavioral features under simulated network arrival jitter, evaluate quote freshness, and record shadow decisions without executing trades or consuming credits.
* **Technical Scope**:
  1. **Shadow Pipeline Core**: Implemented `suite/shadow_engine.py` consuming event-driven streams decoupled from retrospective block timestamps.
  2. **Arrival Watermark & Jitter Emulation**: Enforced strict wall-clock arrival boundaries; evaluated feature stability with sub-second slot progression ($t_{\text{chain}} \in [0.01, 0.99]$) when transactions arrive out-of-order or with 100–2500ms network jitter (288, 388, and 768 quarantined late frames across 250ms, 500ms, and spike latency profiles).
  3. **Quote Freshness & Slippage Accounting**: Evaluated marginal curve price drift across 400ms and 800ms inclusion lag windows (+37.23 to +65.11 bps baseline drift, up to +107.65 bps under spikes; ~15.3 bps price impact on 0.05 SOL) using exact post-trade virtual reserves.
  4. **Transport-Gap & Coverage Fail-Closed**: Enforced 100% fail-closed status (`unavailable`) during socket drops, unacknowledged subscriptions, or unverified history coverage (preserving `None` / `NULL` across all missing data fields).
  5. **Mock Feed Test Fixtures**: Built unit test suite (`tests/test_shadow_engine.py`) with 12 dedicated tests verifying zero lookahead leakage, out-of-order deduplication, disconnect gating, sub-second resolution, journal sell preservation, NULL preservation, and cohort invariants.
  6. **Population Stratification**: Strictly stratified all 203 launches into Track 1 Benchmark ($N = 103$), Track 2 Recovered ($N = 87$), Track 2 Behavior-Only ($N = 6$), and Unverified Partials ($N = 7$), recording full provenance (`batch`, `track`, `profile`) in `shadow_audit.sqlite`.
* **Safety & Governance Rules**:
  - Exactly 0 provider calls, 0 network sockets to external providers.
  - Zero buying scores or trade generation; outputs are logged to a dedicated `shadow_audit.sqlite` database.
  - Certified executable returns fail closed as `unavailable` (`reason = 'execution_boundary_evidence_missing'`).

---

### BL-02: Deepen Track 2 Post-Graduation AMM Token Flow Analysis
* **Track**: Track 2 (Active & Multi-Epoch Recovery)
* **Status**: Completed (Offline Analysis Verified - Zero Provider Spending)
* **Provider Cost**: Exactly **0 provider credits** (Saved raw transaction histories in batch archives).
* **Objective**:
  Deepen the piecewise outcome model to decode and reconstruct post-graduation liquidity pool dynamics for tokens that successfully complete the Pump curve and migrate to Raydium / AMM pools (specifically the 4 graduated launches identified in the 100-partial inventory:
  * `batch-100-01` Ord 7: `7C8Up3xn1S5AHngdBjY3CRF3tezbe9rR37UvtpRopump` (pool `DaC6odu43iP2Htc94eC5w8e9sbZHxT9Eo6Gh2KoVhdYN`, `mint` page_cap at 51s, 423 saved verified `PUMPSWAP_AMM` swaps)
  * `batch-100-01` Ord 18: `XeZDzWwBB2boZCY68ggxKL1dp2nBCxXAiEENQYMpump` (pool `CfwaQ5ByFBy386p2XSVYZdZUrpKa2gS67RtxnkUwf9XA`, `mint` page_cap at 84s, 365 saved verified `PUMPSWAP_AMM` swaps)
  * `batch-100-01` Ord 137: `HD3YicTJQ6feHEWx65Me9zZx4QADnufzgnaRxYrzpump` (pool `HuNZEPHgF1YNRuhnob9NVbmf4aKvpEaWHjCt7rxuWnxo`, `mint` page_cap at 67s, 786 saved verified `PUMPSWAP_AMM` swaps)
  * `batch-100-02` Ord 106: `3RWWrY7FcyikEb9V2PFxR7PCBJU6ZW9kkE6pTSYqpump` (pool `4oGkmpQintwsBbhyUf6xS5jMzGKcuXn8Ju7qrQC9HzV3`, `mint` page_cap at 193s, 616 saved verified `PUMPSWAP_AMM` swaps across 614 txs)).
* **Technical Scope**:
  1. **Raydium Migration & AMM Decoder**: Implement decoders for Raydium liquidity pool initialization, LP minting, and initial swap routing.
  2. **Cross-Protocol Liquidity Continuity**: Model liquidity bridging between the bonding curve migration transaction and the first AMM pool swap without assuming seamless price parity.
  3. **Post-Graduation Return & Dump Dynamics**: Analyze whether tokens that migrate experience continued capital inflow or immediate post-migration liquidity extraction by early curve accumulators.
  4. **Uncertainty Quantification**: Formalize error bounds and slippage differentials introduced by AMM pool fee tiers and LP burns.
* **Safety & Governance Rules**:
  - Read-only access to existing saved raw RPC responses.
  - No bridging across unverified epochs; unsupported instructions remain classified as `unavailable`.

---

### BL-03: Next Live Allocation Proposal toward Gate 3 (1,000-Attempt Target)
* **Track**: Cross-Track Integration (Track 1 & Track 2 Live Intake)
* **Status**: Completed (Offline Pre-Registration & Pipeline Preparation — Live Execution Requires Operator Authorization)
* **Provider Cost**: Exactly **0 provider credits** consumed during offline preparation. Proposal registers hard ceiling of **50,300 credits / 7,172 operations** (expected use: 10,000–18,000 credits / 1,200–2,500 operations).
* **Objective**:
  Design the protocol and pre-registration proposal for `batch-100-04` to progress toward the research roadmap's Gate 3 target (1,000 attempted launches). Address intake resilience and integrate the verified dual-track recovery pipeline into the live collection workflow.
* **Completed Offline Preparation**:
  1. **Intake Resilience Architecture (`suite/discovery_cohort.py`, `tests/test_discovery_cohort.py`)**:
     - Configurable `connection_cap` (raised from 3 to 6 attempts).
     - Bounded exponential backoff schedule ($t_{\text{sleep}} = \min(30.0, 2^{\text{attempt}+1})$) with callable/list test override support.
     - Auditable gap telemetry with `reconnect_backoff_seconds` and deadline truncation preventing segment budget extension.
  2. **Dual-Track Materialization Helper (`suite/research_materialize.py`, `tests/test_dual_track_materialize.py`)**:
     - Evaluates batch databases under Track 1 benchmark and Track 2 piecewise recovery separately.
     - Reproduces exact verified invariants across historical batches: Track 1 ($N = 103$), Track 2 ($N = 87$ outcome-recovered, $N = 93$ behavior-recovered, 4 graduated AMM pools with 0 vault continuity gaps).
     - Strict population disjointness invariant enforced; cross-track pooling prohibited.
  3. **Formal Pre-Registration Proposal (`docs/research/research-batch-100-04-proposal.md`)**:
     - Exact code-derived worst-case hard ceilings: 7,172 operations / 50,300 credits (expected: 1,200–2,500 ops / 10,000–18,000 credits).
     - Four neutral falsifiable hypotheses (H1: activity-associated barrier selection bias; H2: prior-buyer selling vs generic sells; H3: creator net outflows; H4: post-60s persistent flow trajectories) with non-parametric tests, Cliff's $\delta$, and bootstrap CIs.
     - Absolute prohibition on predictive buying scores, ranking models, and automated execution.
* **Safety & Governance Rules**:
  - Live collection must not start until an explicit authorization request is approved by the operator with confirmed funding.
  - Zero live sockets, zero RPC calls, and no registration of `batch-100-04` in `research_run.py` during offline preparation.
  - Retain all historical batches (Batches 1, 2, and 3), `recovered_piecewise.sqlite`, and `shadow_audit.sqlite` strictly immutable.

---

### BL-04: Cross-Track Execution Friction & Net-Return Feasibility Evaluation
* **Track**: Cross-Track Integration (Track 1 & Track 2 Retrospective Analysis)
* **Status**: Completed (Offline Analysis Verified - Zero Provider Spending)
* **Provider Cost**: Exactly **0 provider credits** (Executed exclusively using local saved timelines and exact Pump v3 integer math).
* **Objective**:
  Reconcile the parameterized execution friction model across Track 1 Benchmark ($N = 103$), Track 2 Recovered Active ($N = 87$), and Track 2 Opening Persistent-Flow ($N = 16$). Measure the impact of Pump v3 curve fees, constant-product price impact, priority fees, Jito MEV tips, and inclusion delay on net returns.
* **Technical Scope**:
  1. **Cross-Track Evaluation Engine (`suite/cross_track_execution.py`)**: Implemented parameterized simulation evaluating positions ($0.01, 0.05, 0.10\text{ SOL}$), horizons ($30+60, 30+180, 60+60, 60+180$), delays ($0\text{s}, 1\text{s}, 5\text{s}$), and tip regimes (Optimistic, Realistic, Pessimistic).
  2. **Pump SOL v3 Mechanics Integration (`suite/execution_model.py`, `suite/execution_observed.py`)**: Integrated exact integer arithmetic for quotes, fees, buybacks, and simulated round trips.
  3. **Empirical Findings (`docs/research/research-cross-track-execution-friction-report.md`)**:
     - Confirmed total collapse of net profitability: realistic friction imposes a mandatory $\ge 688\text{ bps}$ hurdle, reducing win rates to $<3\%$ in general populations.
     - Confirmed $0.00\%$ win rate on persistent-flow launches ($N = 16$) at $60+60\text{s}$ (net median: $-1,753.14\text{ bps}$) and $60+180\text{s}$ (net median: $-6,285.99\text{ bps}$).
     - Documented the retail micro-allocation barrier ($0.01\text{ SOL}$ positions suffer $21.10\%\text{ to } 104.10\%$ immediate drag).
  4. **Strict Safety Gates**:
     - 0 provider RPC calls, 0 credits consumed.
     - Certified executable returns fail closed as `unavailable` in the absence of live execution receipts.
     - Predictive buying scores remain strictly prohibited.
* **Unit Tests**:
  - 5 dedicated tests in `tests/test_cross_track_execution.py` and 15 dedicated tests in `tests/test_execution_model.py`.
  - Full test suite passes: 158 tests with 0 errors.

### BL-05: Net-Positive & Graduated Launch Microstructure Diagnostic
* **Track**: Cross-Track Integration (Track 1 & Track 2 Retrospective Analysis)
* **Status**: Completed (Offline Analysis Verified - Zero Provider Spending)
* **Provider Cost**: Exactly **0 provider credits** (Saved raw transaction histories in batch archives).
* **Objective**:
  Audit the microstructure and net-return feasibility of all launches that achieved positive net returns (`net_return_bps > 0`) at 0.05 SOL Realistic, compare the early microstructure features (30s and 60s) of Track 2 Net-Positive launches ($N = 3$), the 4 graduated launches ($N = 4$), and Track 2 Net-Negative launches ($N = 84$), and establish an objective Go / No-Go decision on the proposed 50,300-credit `batch-100-04` live collection.
* **Technical Scope**:
  1. **Diagnostic Core (`suite/microstructure_diagnostic.py`)**: Implemented `audit_net_positive_launches`, `extract_graduated_launches_microstructure`, `compare_microstructure_groups`, and `evaluate_batch_100_04_recommendation`.
  2. **Net-Positive Inventory**: Verified exact launch rosters: 6 launches in Track 1 (5.83%), 5 launches in Track 2 (5.75%), with only 3 Track 2 launches net-positive at $30+60\text{s}$ / $60+60\text{s}$.
  3. **The Graduation Timing Paradox**: Proved that 100% of graduated tokens (4 of 4) completed the curve in slot 0 (age 0s) in a single burst (85.01 SOL gross buys, 0 sells), proving that tokens lingering on the curve at 30s/60s are adverse-selection remnants.
  4. **Latency Vulnerability**: Verified that a 5-second execution delay flips 66.7% of Track 2 winners into net losses.
  5. **Strict No-Go Recommendation**: Formally recommended STRICT NO-GO for `batch-100-04` ($50,300$ credits), demonstrating that the negative-EV outcome of 30s/60s curve entries is already conclusively proven across $N = 190$ outcome-verified launches.
* **Unit Tests & Scripts**:
  - CLI Audit Tool: `scripts/audit_net_positive_and_graduated.py`.
  - Unit Tests: `tests/test_microstructure_diagnostic.py` (8 dedicated tests, all passing).
  - Full test suite passes: 166 tests with 0 errors.

---

### BL-06: Post-Graduation AMM Net-Return Check & Program Closure
* **Track**: Track 2 & Governance (Post-Graduation Retrospective Analysis & Program Freeze)
* **Status**: Completed (Offline Analysis & Program Formally Closed - Zero Provider Spending)
* **Provider Cost**: Exactly **0 provider credits** (Saved raw transaction histories in batch archives).
* **Objective**:
  Evaluate the gross marginal price trajectory and hypothetical $0.05\text{ SOL}$ realistic net return (accounting for constant-product AMM vault impact, standard PumpSwap $120\text{ bps}$ swap fees, and $2.11\text{M}$ lamports round-trip Jito tip/priority fee) across all 4 continuous AMM pools (`7C8Up3xn...`, `XeZDzWwB...`, `HD3YicTJ...`, `3RWWrY7F...`) at early checkpoints (`5s -> 30s`, `15s -> 45s`, `30s -> 50s`, `30s -> 60s`, up to each pool's `mint` page-cap ceiling). Formally freeze governance and record program closure at Gate 3 NO-GO.
* **Technical Scope**:
  1. **AMM Return Engine (`suite/microstructure_diagnostic.py`)**: Implemented `evaluate_post_graduation_amm_returns()` simulating parameterized constant-product swaps with exact IDL fee rates and fixed Jito tip hurdles.
  2. **100% Intermediate Loss Rates**: Proved that all 4 pools suffered immediate post-migration distribution drops from slot-0 curve accumulators, resulting in $100.0\%$ loss rates across available pools at `15s -> 45s` (4/4), `30s -> 50s` (4/4), and `30s -> 60s` (3/3).
  3. **Page-Cap Truncation Safety**: All horizons exceeding a pool's verified history ceiling (`51s`, `84s`, `67s`, `193s`) fail closed as `unavailable` (`reason = 'horizon_exceeds_page_cap'`).
  4. **Formal Program Closure**: Formally recorded program status as CLOSED / HALTED BY EMPIRICAL FALSIFICATION at 203 launches and 17,348 credits. Cancelled remaining 797 attempts.
* **Unit Tests & Verification**:
  - Unit Tests: `tests/test_microstructure_diagnostic.py` (`test_post_graduation_amm_net_returns`), `tests/test_dashboard_microstructure_integration.py` (9 dedicated tests), and `tests/test_live_coin_audit.py` (3 dedicated tests verifying `/contract-audit`, `POST /contract-audit/run-live`, `POST /contract-audit/run`, smart URL normalization, 40s-old live snapshot scorecard, `/indicator`, `/`, 1-click presets, 203-coin browser, SOL translator, `start-dashboard.command`, and `inspect-live-coin.command`).
  - Full test suite passes: 178 tests with 0 errors.

---
*Document frozen as formal research backlog.*
