# Solana Token Research Backlog

This backlog formalizes unselected research options and future engineering workstreams. Every backlog item conforms to the strict safety protocol: zero live spending unless explicitly authorized, no unvetted live trading or automated buy scores, full reproducibility from local immutable evidence, and independent reviewer audits.

---

## Backlog Summary

| Item ID | Title | Track | Provider Credits Required | Prerequisites | Priority |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **BL-01** | Track 3 Prospective Shadow Engine | Track 3 | **0 Credits** (Offline Replay / Mock Sockets) | Track 3 Specification (`research-track-3-specification.md`) | High |
| **BL-02** | Deepen Track 2 Post-Graduation AMM Analysis | Track 2 | **0 Credits** (Offline Saved Histories) | Track 2 Recovery Report (`research-track-2-recovery-report.md`) | Medium |
| **BL-03** | Next Live Allocation Proposal (Gate 3 Milestone) | Track 1 & 2 | **Budgeted Cap Required** (Requires Operator Authorization) | Cross-Track Comparison (`research-cross-track-comparison.md`) | Planning |

---

## Item Details

### BL-01: Track 3 Prospective Real-Time Shadow Engine Prototype
* **Track**: Track 3 (Prospective Shadow Stream)
* **Status**: Backlog / Ready for Implementation
* **Provider Cost**: Exactly **0 provider credits** (Executed exclusively using local mock WebSocket test harnesses and recorded transaction streams).
* **Objective**:
  Implement the execution-separated shadow evaluation engine specified in `docs/research/research-track-3-specification.md`. Ingest simulated live stream frames without lookahead bias, compute decision-time behavioral features under simulated network arrival jitter, evaluate quote freshness, and record shadow decisions without executing trades or consuming credits.
* **Technical Scope**:
  1. **Shadow Pipeline Core**: Implement `suite/shadow_engine.py` consuming event-driven streams decoupled from retrospective block timestamps.
  2. **Arrival Watermark & Jitter Emulation**: Enforce strict wall-clock arrival boundaries; evaluate feature stability when transactions arrive out-of-order or with 100–500ms network jitter.
  3. **Quote Freshness & Slippage Accounting**: Emulate curve state transitions at the instant of signal evaluation versus execution receipt.
  4. **Mock Feed Test Fixtures**: Build offline unit and integration test fixtures simulating high-frequency PumpPortal WebSocket events, disconnects, reconnects, and message drops.
* **Safety & Governance Rules**:
  - Exactly 0 provider calls, 0 network sockets to external providers.
  - Zero buying scores or trade generation; outputs are logged to a dedicated `shadow_audit.sqlite` database.
  - Independent test suite validating zero lookahead bias (ensuring no future block data leaks into decision checkpoints).

---

### BL-02: Deepen Track 2 Post-Graduation AMM Token Flow Analysis
* **Track**: Track 2 (Active & Multi-Epoch Recovery)
* **Status**: Completed (Offline Analysis Verified - Zero Provider Spending)
* **Provider Cost**: Exactly **0 provider credits** (Saved raw transaction histories in batch archives).
* **Objective**:
  Deepen the piecewise outcome model to decode and reconstruct post-graduation liquidity pool dynamics for tokens that successfully complete the Pump curve and migrate to Raydium / AMM pools (specifically the 4 graduated launches identified in the 100-partial inventory:
  * `batch-100-01` Ord 7: `7C8Up3xn1S5AHngdBjY3CRF3tezbe9rR37UvtpRopump` (pool `DaC6odu43iP2Htc94eC5w8e9sbZHxT9Eo6Gh2KoVhdYN`, `mint` page_cap at 51s, 423 saved `PUMPSWAP_AMM` txs)
  * `batch-100-01` Ord 18: `XeZDzWwBB2boZCY68ggxKL1dp2nBCxXAiEENQYMpump` (pool `CfwaQ5ByFBy386p2XSVYZdZUrpKa2gS67RtxnkUwf9XA`, `mint` page_cap at 84s, 365 saved `PUMPSWAP_AMM` txs)
  * `batch-100-01` Ord 137: `HD3YicTJQ6feHEWx65Me9zZx4QADnufzgnaRxYrzpump` (pool `HuNZEPHgF1YNRuhnob9NVbmf4aKvpEaWHjCt7rxuWnxo`, `mint` page_cap at 67s, 786 saved `PUMPSWAP_AMM` txs)
  * `batch-100-02` Ord 106: `3RWWrY7FcyikEb9V2PFxR7PCBJU6ZW9kkE6pTSYqpump` (pool `4oGkmpQintwsBbhyUf6xS5jMzGKcuXn8Ju7qrQC9HzV3`, `mint` page_cap at 193s, 615 saved `PUMPSWAP_AMM` txs)).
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
* **Status**: Planning / Requires Explicit User Authorization
* **Provider Cost**: Subject to formal hard credit cap (e.g. 50,000 Helius credits / 7,100 operations), strictly zero spend until authorized.
* **Objective**:
  Design the protocol and registration proposal for Batch 4 to progress toward the research roadmap's Gate 3 target (1,000 attempted launches). Address intake resilience and integrate the verified piecewise recovery pipeline into the live collection workflow.
* **Technical Scope**:
  1. **Intake Resilience Architecture**: Resolve the PumpPortal connection drop defect identified in Batch 3 (implement persistent heartbeat monitors, multi-endpoint failover, and exponential reconnect backoff).
  2. **Hybrid Ingestion Engine**: Enable the piecewise multi-epoch decoder directly within the pipeline so that active, migrating, and multi-program tokens are fully captured rather than relegated to partial status.
  3. **Pre-Registered Hypothesis Testing**:
     - Pre-register formal hypotheses based on cross-track findings (e.g. testing whether high-activity tokens with creator dumping consistently experience severe price decay across multiple market windows).
     - Incorporate pre-defined interaction models between market time-of-day, activity stratum, and post-60s price trajectory.
  4. **Strict Safety Gates**:
     - Hard worst-case credit and RPC operation limits derived directly from code paths.
     - Single-allocation authorization model with zero automated renewals.
     - Predictive buying scores remain disabled throughout collection.
* **Safety & Governance Rules**:
  - Must not be executed until an explicit authorization request is formulated, audited by the independent reviewer, and approved by the user.
  - Retain all historical batches (Batches 1, 2, and 3) immutable.

---
*Document frozen as formal research backlog.*
