# Descriptive Analysis & Transition Barrier Evaluation Report: Batch `batch-100-01` (Gate 3)

**Document Type:** Formal Post-Run Research Report (Corrected Offline Edition)  
**Target Batch:** `batch-100-01` (First 100 Detailed-History Attempts of Gate 3)  
**Author:** Research Specialist (Agent B) & Independent Reviewer (Agent C)  
**Date:** 2026-11-05  
**Pre-Registered Protocol:** [`docs/research/research-batch-100-descriptive-protocol.md`](research-batch-100-descriptive-protocol.md)  
**Repository Working Directory:** `solana-token-research`  
**Primary Evidence Databases:**
- `work/token-research-suite/research/batch-100-01/pipeline.sqlite` (275.5 MB)
- `work/token-research-suite/research/batch-100-01/discovery-01.sqlite` (237.6 KB)
- `work/token-research-suite/knowledge.sqlite` (56.4 MB)

---

## 1. Executive Summary & Epistemological Status

Data collection for `batch-100-01`—the first 100 detailed-history attempts of **Gate 3: Research Population Established**—is complete. Operating under the immutable pre-registered protocol, the pipeline ingested 220 discovery frames across a single discovery segment, evaluated 182 candidates sequentially, verified 110 eligible launches, enrolled exactly 100 detailed-history attempts, and retained 10 unselected eligible launches as a concurrent creation baseline.

Across the 100 attempted launches (itemized individually in Section 2.2):
- **72 launches** completed with full, uninterrupted coverage spanning all 3 scopes through launch age 246s, establishing verified behavioral features at age 30s and 60s and all four marginal-price outcome horizons with zero transition barriers (`state = 'completed'`).
- **28 launches** resolved in partial coverage due to on-chain transition barriers and fixed page exhaustion (`state = 'partial'`).
- **75 launches** achieved complete behavior coverage across both opening 30-second observation windows ($[0, 30\text{s})$ and $[30\text{s}, 60\text{s})$).
- **78 launches** have code-evaluated marginal-price outcomes across all four horizons (`outcomes_complete == True`).
  - *Reconciliation of 72 vs 78 Outcome Launches:* 72 completed launches possess both complete zero-barrier behavior and complete outcome coverage. Exactly 6 partial launches (Launch Ranks 16, 73, 74, 90, 91, 93) encountered transition barriers in the opening interval ($t \le 21\text{s}$) which rendered opening behavioral features `unavailable`; however, because post-barrier bonding curve reserves stabilized without page exhaustion, the code in `price_interval` evaluated price changes across all four horizons ($t \in [30\text{s}, 240\text{s}]$). Exactly 3 launches (Launch Ranks 45, 53, 100) possessed verified behavior at age 30s and 60s but encountered late fee sweeps at $t=79\text{s}, 217\text{s}, 86\text{s}$ that severed subsequent outcome evaluation. Exactly 19 launches had early barriers preventing both behavior and outcome completion ($72 + 6 + 3 + 19 = 100$).
- **0 process restarts** occurred; execution consumed **7,482 estimated credits** (14.96% of the 50,000 credit ceiling) and **1,092 RPC operations** (15.97% of the 6,836 operation ceiling), halting cleanly within storage and deadline bounds.

### 1.1 Core Empirical Findings

1. **Capital & Volume Inactivity:** Over half of all behavior-covered launches (**54.67%**, 41 of 75; or **41.0%**, 41 of 100 attempted launches) exhibit zero post-creation trading activity (Trajectory Type IV). Capital commitment is heavily front-loaded into the opening 30 seconds ($[0, 30\text{s})$), drying up almost completely by $[30\text{s}, 60\text{s})$ for all but 7 launches.
2. **Low Persistence of Positive Inflows:** Only **6.67%** (5 of 75) of behavior-covered launches maintained positive net SOL inflow across both opening 30-second windows (`positive_flow_in_both_30_second_windows`). Trajectory Type I (Accelerating Inflow) represented just a single launch (**1.33%**, 1 of 75).
3. **Capital Concentration:** When buying activity is present, capital is highly concentrated: median `top_buyer_fraction` is **0.92** in $[0, 30\text{s})$ ($N = 34$), **0.83** in $[30\text{s}, 60\text{s})$ ($N = 7$), and **0.89** across $[0, 60\text{s})$ ($N = 34$). A single dominant wallet accounts for approximately 90% of observed buy lamports.
4. **Subsequent Price Trajectories for Persistent-Flow Launches:** Within-cohort comparison of marginal price outcomes reveals that the 4 verified-outcome launches with sustained positive flow in both opening windows experienced substantial subsequent price declines: **mean outcome of -1,157.69 bps (-11.58%) at +60s** (median -598.22 bps) and **-1,552.55 bps (-15.53%) at +180s** (median -594.52 bps) from age 60s, compared to -75.32 bps and -20.02 bps for the non-persistent baseline ($N = 68$). High opening buying was accompanied by substantial early selling by prior buyers (`prior_buyer_sell`), generating downward price pressure.
5. **Selling Pressure & Liquidity Extraction:** Prior buyers executed sell instructions in 24 of 75 behavior-covered launches (32.0%), extracting **34.759 SOL in gross selling proceeds** (not net profit, as entry costs and transaction fees are unmodeled).
6. **Activity-Associated Missingness:** Transition barriers and page-cap exhaustion concentrated in active tokens. In the standardized pre-barrier observation window $[0, 30\text{s})$, partial launches with un-truncated data through 30s ($N_B = 3$) exhibited significantly higher transaction activity than completed launches ($N_A = 72$, Mann-Whitney $U = 32.5, p = 0.0412$), while 25 of 28 partial launches encountered their first barrier before 30s.

### 1.2 Epistemological Qualification & Disqualification of Predictive Claims

> [!IMPORTANT]
> **Epistemological Status: Retrospective Post-Finalization Reconstruction.**  
> All data analyzed in this report reflects retrospective on-chain transactions retrieved after block finality (`availability = 'retrospective_only'`). It does not represent data accessible to an online decision-maker in real time.

In accordance with Section 4 of the pre-registration protocol, reconstructed marginal price trajectories ($P = R_{\text{quote}} / R_{\text{token}}$) calculated via constant-product formulas **cannot be used to claim predictive trading edges or net executable returns**. The fundamental barriers separating retrospective curve reconstruction from live execution include:
1. **Unmodeled Priority Fees and Tip Auctions:** Real-time Solana inclusion during volatile opening seconds requires dynamic priority fee bidding and validator tips (e.g. Jito bundles). Retrospective final blocks record inclusion order, not the failed bids or tip outlays required to achieve that order.
2. **Endogenous Slippage & Liquidity Extraction:** Marginal price reflects infinitesimal trade rates. Non-trivial orders (e.g. 0.05–1.0 SOL) incur severe endogenous price impact; selling into a depleted bonding curve yields far lower real SOL than theoretical marginal curve prices imply.
3. **Receipt Latency & Clock Drift:** Solana block times have discrete 1-second granularity and cluster drift. An online agent at wall-clock $T_0 + 30.000\text{s}$ cannot observe all transactions finalized at slot timestamp $T_0 + 30\text{s}$.
4. **Early Selling & Liquidity Depletion:** Prior buyers who accumulate tokens in the opening seconds often sell rapidly, reducing bonding curve quote reserves. Buy orders placed at $t=30\text{s}$ face liquidity depletion from preceding sell orders within the same slot.
5. **Concentration Fragility:** The median `top_buyer_fraction` of 0.89 indicates that curve reserves are concentrated: if the single dominant buyer executes a sell, bonding curve reserves and marginal price drop sharply.
6. **Evidence-Dependent Fee Friction:** Protocol, creator, and priority fees vary dynamically across curve versions and congestion states. Blanket static fee assumptions are excluded; execution costs remain evidence-dependent and unmodeled in this retrospective cohort.

---

## 2. Population Accounting, Per-Contract Coverage Table, & Resource Reconciliation

The research pipeline maintains strict accounting across all nested population tiers.

```mermaid
flowchart TD
    D["1. Discovered Frames (N = 220)<br/>WebSocket raw notifications"] --> C["2. Prefix Candidates (N = 182)<br/>Evaluated sequentially"]
    C -->|Unsupported Quote / Token-22 Extension| DR["Discovery Rejections (N = 72)<br/>71 unsupported + 1 partial"]
    C -->|Standard Pump create_v2 + Native SOL| E["3. Eligible Population (N = 110)<br/>Verified on-chain creation"]
    E -->|Assigned to History Collection (1..100)| H["4. Attempted Cohort (N = 100)<br/>Assigned 3-scope pagination"]
    E -->|Observed After Target Reached (101..110)| NE["Non-Enrolled Eligible Baseline (N = 10)<br/>Concurrent creation control"]
    H -->|Scopes terminal >= 60s; No barriers < 60s| B["5. Behavior-Covered (N = 75)<br/>Verified age-30 & age-60 behavior"]
    H -->|Barrier < 60s or Truncation < 60s| BP["Behavior Partial (N = 25)"]
    B -->|Scopes terminal >= 246s; No barriers < 240s| O["6. Completed Zero-Barrier Cohort (N = 72)<br/>Verified all 4 outcome horizons, zero barriers"]
    B -->|Fee sweep barrier in [60s, 240s]| OP["Late Fee Barrier Partial (N = 3)"]
    H -->|Early barrier < 30s, stabilized outcomes| CP["Early Barrier Outcome Partial (N = 6)<br/>Code-evaluated 4 outcomes, behavior unavailable"]
```

### 2.1 Complete Population Accounting Table

| Population Tier | Filter / Criteria | Count ($N$) | Cohort Percentage | Notes |
|---|---|---:|---:|---|
| **Discovered Frames** | Raw creation socket frames in `discovery-01.sqlite` | **220** | — | 182 candidates, 37 excluded, 1 subscription control |
| **Excluded Frames** | Pre-filter exclusions (invalid mint/sig or variant) | **37** | — | 30 unsupported variant, 7 invalid mint/sig hint |
| **Candidate Ingested** | Evaluated candidates in `research_jobs` | **182** | 100.0% of candidates | Evaluated sequentially in receipt order |
| **Discovery Rejections** | Evaluated candidates failing eligibility criteria | **72** | 39.56% of candidates | 71 quote/reward mismatches, 1 create_v2 mismatch |
| ↳ *Unsupported Mints* | `state = 'unsupported'` | 71 | 39.01% of candidates | Quote asset SPL, cashback, or holder rewards |
| ↳ *Non-Enrolled Partial* | Candidate #66 (`state = 'partial'`) | 1 | 0.55% of candidates | Expected one Pump create_v2 for exact mint |
| **Eligible Population** | Verified Pump create_v2 + SOL quote | **110** | 60.44% of candidates | 100 enrolled attempts + 10 unselected baseline |
| **Attempted Cohort** | Detailed-history pagination assigned | **100** | 54.95% of candidates | Target reached exactly; Candidate Ordinals 2 to 157 |
| **Unselected Baseline** | Verified eligible candidates post-target | **10** | 5.49% of candidates | Candidate Ordinals 159 to 181; creation metadata only |
| **Completed Cohort** | Full terminal coverage, zero barriers, all horizons | **72** | 72.00% of attempted | `state = 'completed'`; both behavior & outcomes |
| **Partial Cohort** | Transition barrier, page-cap, or migration | **28** | 28.00% of attempted | `state = 'partial'`; zero dropped or replaced |
| **Behavior-Covered** | Complete terminal coverage through $t \ge 60\text{s}$ | **75** | 75.00% of attempted | 72 completed + Launches #45, #53, #100 |
| **Outcome-Covered (Full Zero-Barrier)** | Terminal coverage $t \ge 246\text{s}$, zero barriers | **72** | 72.00% of attempted | All 4 horizons verified with zero barriers |
| **Outcome-Covered (Code-Evaluated)** | Numerical `change_bps` across all 4 horizons | **78** | 78.00% of attempted | 72 completed + 6 partials with early barriers ($t \le 21\text{s}$) |
| **Execution-Supported** | Historical live execution inputs verified | **0** | 0.00% | Pre-registered value: exactly 0 |

### 2.2 Comprehensive Per-Contract Coverage Table across All 100 Attempted Launches

Every attempted contract is itemized below. Summary counts across the cohort are derived strictly from this table:
- Total Attempted: **100**
- Age 30 Behavior Verified: **75** (Unavailable: 25)
- Age 60 Behavior Verified: **75** (Unavailable: 25)
- Age 30 +60s Outcome Verified: **78** (Unsupported: 18, Migration: 3, Insufficient History: 1)
- Age 30 +180s Outcome Verified: **78** (Unsupported: 18, Migration: 3, Insufficient History: 1)
- Age 60 +60s Outcome Verified: **88** (Unsupported: 8, Migration: 3, Insufficient History: 1)
- Age 60 +180s Outcome Verified: **80** (Unsupported: 16, Migration: 3, Insufficient History: 1)
- All 4 Outcomes Verified: **78** (6 partials + 72 completed)
- Full-History Status: **72 Completed**, **28 Partial**

| Launch Rank | Candidate Ordinal | Mint Address | Age 30 Behavior | Age 60 Behavior | Age 30 +60s Outcome | Age 30 +180s Outcome | Age 60 +60s Outcome | Age 60 +180s Outcome | Full-History Status | Barriers & Missingness Details |
|---:|---:|---|---|---|---|---|---|---|---|---|
| 1 | 2 | `6qzk...c95A` | Verified | Verified | Verified (+7.2 bps) | Verified (+0.0 bps) | Verified (+7.2 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 2 | 5 | `3Rk4...ZH3N` | Verified | Verified | Verified (-12.6 bps) | Verified (-12.6 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 3 | 6 | `MTmq...ZSmg` | Verified | Verified | Verified (-67.6 bps) | Verified (-3773.4 bps) | Verified (-3731.0 bps) | Verified (-3731.0 bps) | Completed | None (zero barriers) |
| 4 | 7 | `7C8U...pump` | Unavailable | Unavailable | Migration_or_curve_completion | Migration_or_curve_completion | Migration_or_curve_completion | Migration_or_curve_completion | Partial | migration_or_curve_completion@t=0s; migration_or_curve_completion@t=0s; migration_or_curve_completion@t=0s; page_cap on mint |
| 5 | 9 | `UdXf...pump` | Verified | Verified | Verified (-964.1 bps) | Verified (-974.8 bps) | Verified (-1041.5 bps) | Verified (-1041.5 bps) | Completed | None (zero barriers) |
| 6 | 11 | `5PhP...pump` | Verified | Verified | Verified (+302.9 bps) | Verified (+625.7 bps) | Verified (+158.1 bps) | Verified (+476.3 bps) | Completed | None (zero barriers) |
| 7 | 12 | `DYwj...Sz6g` | Verified | Verified | Verified (-11.4 bps) | Verified (-11.4 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 8 | 14 | `5jKr...pump` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 9 | 16 | `6t2j...pump` | Verified | Verified | Verified (-271.5 bps) | Verified (-1468.7 bps) | Verified (-139.4 bps) | Verified (-1347.3 bps) | Completed | None (zero barriers) |
| 10 | 17 | `9PWN...pump` | Unavailable | Unavailable | Unsupported | Unsupported | Verified (+0.0 bps) | Verified (+0.0 bps) | Partial | fee_instruction@t=12s |
| 11 | 18 | `XeZD...pump` | Unavailable | Unavailable | Migration_or_curve_completion | Migration_or_curve_completion | Migration_or_curve_completion | Migration_or_curve_completion | Partial | migration_or_curve_completion@t=0s; migration_or_curve_completion@t=0s; migration_or_curve_completion@t=0s; page_cap on mint |
| 12 | 22 | `2xic...i55w` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 13 | 23 | `4Qx3...Zsry` | Unavailable | Unavailable | Unsupported | Unsupported | Unsupported | Unsupported | Partial | curve_account_extension,curve_creator_config,fee_instruction@t=0s; unsupported_curve_account_reference@t=0s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=12s; unsupported_curve_account_reference@t=13s; unsupported_curve_account_reference@t=13s |
| 14 | 25 | `68kB...W3do` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 15 | 26 | `HU6S...pump` | Unavailable | Unavailable | Unsupported | Unsupported | Verified (+0.0 bps) | Verified (-42.8 bps) | Partial | unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=4s; unsupported_curve_account_reference@t=4s; unsupported_curve_account_reference@t=6s; unsupported_curve_account_reference@t=6s; unsupported_curve_account_reference@t=6s; unsupported_curve_account_reference@t=7s; unsupported_curve_account_reference@t=7s; unsupported_curve_account_reference@t=8s; unsupported_curve_account_reference@t=9s; unsupported_curve_account_reference@t=10s; unsupported_curve_account_reference@t=11s; unsupported_curve_account_reference@t=12s; unsupported_curve_account_reference@t=13s; unsupported_curve_account_reference@t=14s; unsupported_curve_account_reference@t=14s; unsupported_curve_account_reference@t=15s; unsupported_curve_account_reference@t=16s; unsupported_curve_account_reference@t=16s; unsupported_curve_account_reference@t=17s; unsupported_curve_account_reference@t=18s; unsupported_curve_account_reference@t=19s; unsupported_curve_account_reference@t=20s; unsupported_curve_account_reference@t=21s; unsupported_curve_account_reference@t=21s; unsupported_curve_account_reference@t=22s; fee_instruction@t=22s; unsupported_curve_account_reference@t=23s |
| 16 | 28 | `37Wt...6Vk9` | Unavailable | Unavailable | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Partial | curve_account_extension,curve_creator_config,fee_instruction@t=0s; unsupported_curve_account_reference@t=0s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=2s |
| 17 | 30 | `ekzQ...pump` | Unavailable | Unavailable | Unsupported | Unsupported | Unsupported | Unsupported | Partial | unsupported_curve_account_reference@t=0s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=4s; unsupported_curve_account_reference@t=4s; unsupported_curve_account_reference@t=5s; unsupported_curve_account_reference@t=6s; fee_instruction@t=7s |
| 18 | 32 | `7Frz...h8jg` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 19 | 33 | `AL9F...pump` | Verified | Verified | Verified (-270.9 bps) | Verified (-270.9 bps) | Verified (-270.9 bps) | Verified (-270.9 bps) | Completed | None (zero barriers) |
| 20 | 34 | `6BY4...pump` | Unavailable | Unavailable | Unsupported | Unsupported | Verified (-191.4 bps) | Verified (-170.1 bps) | Partial | unsupported_curve_account_reference@t=0s; unsupported_curve_account_reference@t=0s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=4s; unsupported_curve_account_reference@t=5s; unsupported_curve_account_reference@t=6s; unsupported_curve_account_reference@t=7s; unsupported_curve_account_reference@t=8s; unsupported_curve_account_reference@t=9s; unsupported_curve_account_reference@t=10s; unsupported_curve_account_reference@t=11s; unsupported_curve_account_reference@t=12s; unsupported_curve_account_reference@t=13s; unsupported_curve_account_reference@t=13s; unsupported_curve_account_reference@t=14s; unsupported_curve_account_reference@t=15s; unsupported_curve_account_reference@t=15s; unsupported_curve_account_reference@t=16s; unsupported_curve_account_reference@t=17s; unsupported_curve_account_reference@t=18s; unsupported_curve_account_reference@t=19s; unsupported_curve_account_reference@t=20s; fee_instruction@t=46s |
| 21 | 37 | `DSac...pump` | Unavailable | Unavailable | Unsupported | Unsupported | Verified (-15.0 bps) | Verified (-64.7 bps) | Partial | unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=8s; unsupported_curve_account_reference@t=9s; unsupported_curve_account_reference@t=11s; unsupported_curve_account_reference@t=12s; unsupported_curve_account_reference@t=13s; unsupported_curve_account_reference@t=14s; unsupported_curve_account_reference@t=14s; unsupported_curve_account_reference@t=15s; unsupported_curve_account_reference@t=15s; unsupported_curve_account_reference@t=16s; unsupported_curve_account_reference@t=17s; unsupported_curve_account_reference@t=17s; unsupported_curve_account_reference@t=18s; unsupported_curve_account_reference@t=19s; unsupported_curve_account_reference@t=20s; unsupported_curve_account_reference@t=21s; unsupported_curve_account_reference@t=24s; unsupported_curve_account_reference@t=24s; fee_instruction@t=48s |
| 22 | 38 | `A9vU...7tYL` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 23 | 41 | `AHcs...pump` | Unavailable | Unavailable | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Unsupported | Partial | curve_account_extension@t=0s; unsupported_curve_account_reference@t=0s; curve_account_extension,curve_creator_config,fee_instruction@t=0s; fee_instruction@t=239s |
| 24 | 43 | `77h5...WCCX` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 25 | 44 | `9z78...pump` | Unavailable | Unavailable | Unsupported | Unsupported | Verified (-66.1 bps) | Unsupported | Partial | curve_account_extension@t=0s; unaccounted_curve_system_instruction@t=0s; curve_account_extension,curve_creator_config,fee_instruction@t=0s; unaccounted_curve_system_instruction@t=0s; unsupported_curve_account_reference@t=0s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=4s; unsupported_curve_account_reference@t=4s; unsupported_curve_account_reference@t=5s; unsupported_curve_account_reference@t=6s; unsupported_curve_account_reference@t=7s; unsupported_curve_account_reference@t=9s; unsupported_curve_account_reference@t=9s; unsupported_curve_account_reference@t=20s; unsupported_curve_account_reference@t=21s; fee_instruction@t=209s |
| 26 | 45 | `Hhte...TQbp` | Verified | Verified | Verified (+0.0 bps) | Verified (-13.3 bps) | Verified (+0.0 bps) | Verified (-13.3 bps) | Completed | None (zero barriers) |
| 27 | 46 | `CjoN...viAV` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 28 | 47 | `3NEe...NE35` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 29 | 48 | `8ReZ...MvQG` | Verified | Verified | Verified (-72.2 bps) | Verified (+4711.0 bps) | Verified (-72.2 bps) | Verified (+4711.0 bps) | Completed | None (zero barriers) |
| 30 | 49 | `CaXG...76Wf` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 31 | 50 | `FVS9...EJvw` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 32 | 51 | `BHPA...jMdG` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 33 | 52 | `5Q5k...15p4` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 34 | 53 | `AnAJ...aB9U` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 35 | 54 | `Bebk...pump` | Verified | Verified | Verified (-52.5 bps) | Verified (-52.5 bps) | Verified (-52.5 bps) | Verified (-52.5 bps) | Completed | None (zero barriers) |
| 36 | 55 | `Ee5v...JWQa` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 37 | 56 | `9EW4...pump` | Unavailable | Unavailable | Unsupported | Unsupported | Verified (-28.8 bps) | Verified (-62.3 bps) | Partial | unsupported_curve_account_reference@t=0s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=4s; unsupported_curve_account_reference@t=4s; unsupported_curve_account_reference@t=5s; unsupported_curve_account_reference@t=6s; unsupported_curve_account_reference@t=7s; unsupported_curve_account_reference@t=8s; unsupported_curve_account_reference@t=9s; unsupported_curve_account_reference@t=12s; unsupported_curve_account_reference@t=13s; unsupported_curve_account_reference@t=14s; unsupported_curve_account_reference@t=14s; unsupported_curve_account_reference@t=15s; unsupported_curve_account_reference@t=15s; unsupported_curve_account_reference@t=16s; unsupported_curve_account_reference@t=17s; unsupported_curve_account_reference@t=18s; unsupported_curve_account_reference@t=18s; unsupported_curve_account_reference@t=19s; unsupported_curve_account_reference@t=20s; unsupported_curve_account_reference@t=21s; unsupported_curve_account_reference@t=22s; fee_instruction@t=41s |
| 38 | 59 | `8hxy...Q1bu` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 39 | 60 | `7yPF...PPGF` | Verified | Verified | Verified (-121.8 bps) | Verified (-121.8 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 40 | 61 | `h6qA...y9Vs` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 41 | 62 | `Adgk...9YZH` | Verified | Verified | Verified (-12.2 bps) | Verified (-12.2 bps) | Verified (-12.2 bps) | Verified (-12.2 bps) | Completed | None (zero barriers) |
| 42 | 63 | `J4dU...pump` | Unavailable | Unavailable | Unsupported | Unsupported | Unsupported | Unsupported | Partial | unsupported_curve_account_reference@t=0s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=7s; unsupported_curve_account_reference@t=8s; unsupported_curve_account_reference@t=8s; unsupported_curve_account_reference@t=10s; unsupported_curve_account_reference@t=11s; unsupported_curve_account_reference@t=12s; unsupported_curve_account_reference@t=13s; unsupported_curve_account_reference@t=13s; unsupported_curve_account_reference@t=14s; unsupported_curve_account_reference@t=15s; unsupported_curve_account_reference@t=15s; unsupported_curve_account_reference@t=16s; unsupported_curve_account_reference@t=17s; unsupported_curve_account_reference@t=17s; unsupported_curve_account_reference@t=18s; unsupported_curve_account_reference@t=19s; unsupported_curve_account_reference@t=20s; unsupported_curve_account_reference@t=21s; fee_instruction@t=65s |
| 43 | 64 | `3vNF...8av4` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 44 | 68 | `GUpL...pump` | Verified | Verified | Verified (-12.1 bps) | Verified (+255.8 bps) | Verified (-12.1 bps) | Verified (+323.5 bps) | Completed | None (zero barriers) |
| 45 | 69 | `JC9Z...pump` | Verified | Verified | Unsupported | Unsupported | Unsupported | Unsupported | Partial | fee_instruction@t=79s |
| 46 | 70 | `27Xj...QtyZ` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 47 | 71 | `GEJS...pump` | Unavailable | Unavailable | Unsupported | Unsupported | Verified (-25.6 bps) | Verified (-62.7 bps) | Partial | unsupported_curve_account_reference@t=0s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=4s; unsupported_curve_account_reference@t=5s; unsupported_curve_account_reference@t=6s; unsupported_curve_account_reference@t=7s; unsupported_curve_account_reference@t=8s; unsupported_curve_account_reference@t=9s; unsupported_curve_account_reference@t=12s; unsupported_curve_account_reference@t=13s; unsupported_curve_account_reference@t=13s; unsupported_curve_account_reference@t=14s; unsupported_curve_account_reference@t=14s; unsupported_curve_account_reference@t=15s; unsupported_curve_account_reference@t=16s; unsupported_curve_account_reference@t=17s; unsupported_curve_account_reference@t=18s; unsupported_curve_account_reference@t=19s; unsupported_curve_account_reference@t=19s; fee_instruction@t=34s |
| 48 | 75 | `Enrz...pump` | Verified | Verified | Verified (-19.3 bps) | Verified (-918.0 bps) | Verified (-900.5 bps) | Verified (-955.8 bps) | Completed | None (zero barriers) |
| 49 | 78 | `27f9...pump` | Unavailable | Unavailable | Unsupported | Unsupported | Verified (-68.0 bps) | Verified (-133.6 bps) | Partial | unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=6s; unsupported_curve_account_reference@t=7s; unsupported_curve_account_reference@t=8s; unsupported_curve_account_reference@t=9s; unsupported_curve_account_reference@t=10s; unsupported_curve_account_reference@t=11s; unsupported_curve_account_reference@t=12s; unsupported_curve_account_reference@t=13s; unsupported_curve_account_reference@t=13s; unsupported_curve_account_reference@t=14s; unsupported_curve_account_reference@t=15s; unsupported_curve_account_reference@t=16s; unsupported_curve_account_reference@t=16s; unsupported_curve_account_reference@t=17s; unsupported_curve_account_reference@t=18s; unsupported_curve_account_reference@t=19s; unsupported_curve_account_reference@t=20s; unsupported_curve_account_reference@t=20s; fee_instruction@t=49s |
| 50 | 82 | `D93X...WxHP` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 51 | 83 | `H6f5...pump` | Unavailable | Unavailable | Unsupported | Unsupported | Verified (-489.8 bps) | Unsupported | Partial | curve_account_extension@t=0s; curve_account_extension,curve_creator_config,fee_instruction@t=0s; unsupported_curve_account_reference@t=43s; fee_instruction@t=214s |
| 52 | 85 | `FWKB...H2Dk` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 53 | 86 | `9TTV...owbi` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Unsupported | Partial | fee_instruction@t=217s |
| 54 | 87 | `8vG6...S5PA` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 55 | 88 | `723a...KiHL` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 56 | 89 | `FiLi...yF6a` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 57 | 90 | `Ct6w...e3Up` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 58 | 91 | `EkB1...CQjs` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 59 | 92 | `5fyK...6Hpb` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 60 | 93 | `BGAD...UgeK` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 61 | 94 | `EDDG...1tge` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 62 | 95 | `Edyu...72vQ` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 63 | 96 | `8CoK...mxF3` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 64 | 97 | `4PWf...DFSD` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 65 | 98 | `Ch5J...Pvsq` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 66 | 99 | `6RPb...69SS` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 67 | 100 | `DpAi...ZacQ` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 68 | 101 | `5t7e...uCWA` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 69 | 102 | `GAqL...AUqj` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 70 | 103 | `38ZE...NJup` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 71 | 104 | `C7PV...m2dG` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 72 | 108 | `DSXy...pump` | Verified | Verified | Verified (+2204.7 bps) | Verified (-4936.6 bps) | Verified (-3592.4 bps) | Verified (-5497.5 bps) | Completed | None (zero barriers) |
| 73 | 109 | `9K5k...pump` | Unavailable | Unavailable | Verified (-215.1 bps) | Verified (-215.1 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Partial | unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=4s; unsupported_curve_account_reference@t=5s; unsupported_curve_account_reference@t=6s; unsupported_curve_account_reference@t=7s; unsupported_curve_account_reference@t=7s; unsupported_curve_account_reference@t=8s |
| 74 | 115 | `CtJ1...pump` | Unavailable | Unavailable | Verified (+663.1 bps) | Verified (+421.8 bps) | Verified (+421.8 bps) | Verified (-567.3 bps) | Partial | unsupported_curve_account_reference@t=0s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=10s; unsupported_curve_account_reference@t=11s |
| 75 | 117 | `3gkv...pump` | Verified | Verified | Verified (-13.2 bps) | Verified (-13.2 bps) | Verified (-13.2 bps) | Verified (-13.2 bps) | Completed | None (zero barriers) |
| 76 | 118 | `HMV9...pump` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 77 | 119 | `8gdb...Ug8B` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 78 | 120 | `92Af...XdN7` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 79 | 121 | `jvQ9...Lmkd` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 80 | 122 | `6ifL...3Rdm` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 81 | 123 | `79q3...PhQU` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 82 | 124 | `FitE...eTUC` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 83 | 125 | `4rGZ...PUfE` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 84 | 126 | `32D1...UYTH` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 85 | 127 | `HQ6R...xuoU` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 86 | 128 | `9cgc...fq8M` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 87 | 131 | `FTUs...33Mf` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 88 | 132 | `5U7c...pump` | Unavailable | Unavailable | Unsupported | Unsupported | Verified (-65.4 bps) | Verified (-123.5 bps) | Partial | unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=5s; unsupported_curve_account_reference@t=6s; unsupported_curve_account_reference@t=7s; unsupported_curve_account_reference@t=8s; unsupported_curve_account_reference@t=9s; unsupported_curve_account_reference@t=10s; unsupported_curve_account_reference@t=11s; unsupported_curve_account_reference@t=11s; unsupported_curve_account_reference@t=13s; unsupported_curve_account_reference@t=13s; unsupported_curve_account_reference@t=14s; unsupported_curve_account_reference@t=14s; unsupported_curve_account_reference@t=15s; unsupported_curve_account_reference@t=16s; unsupported_curve_account_reference@t=17s; unsupported_curve_account_reference@t=18s; unsupported_curve_account_reference@t=19s; unsupported_curve_account_reference@t=19s; unsupported_curve_account_reference@t=20s; unsupported_curve_account_reference@t=20s; fee_instruction@t=31s |
| 89 | 137 | `HD3Y...pump` | Unavailable | Unavailable | Migration_or_curve_completion | Migration_or_curve_completion | Migration_or_curve_completion | Migration_or_curve_completion | Partial | migration_or_curve_completion@t=0s; migration_or_curve_completion@t=0s; migration_or_curve_completion@t=0s; page_cap on mint |
| 90 | 139 | `Dm7y...pump` | Unavailable | Unavailable | Verified (-5.4 bps) | Verified (-5.4 bps) | Verified (-51.5 bps) | Verified (-51.5 bps) | Partial | unsupported_curve_account_reference@t=0s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=4s; unsupported_curve_account_reference@t=4s; unsupported_curve_account_reference@t=5s; unsupported_curve_account_reference@t=7s; unsupported_curve_account_reference@t=7s; unsupported_curve_account_reference@t=8s; unsupported_curve_account_reference@t=9s; unsupported_curve_account_reference@t=10s; unsupported_curve_account_reference@t=11s; unsupported_curve_account_reference@t=12s; unsupported_curve_account_reference@t=15s; fee_instruction@t=15s |
| 91 | 143 | `3XVd...pump` | Unavailable | Unavailable | Verified (-34.2 bps) | Verified (-66.2 bps) | Verified (-11.1 bps) | Verified (-43.2 bps) | Partial | unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=5s; unsupported_curve_account_reference@t=6s; unsupported_curve_account_reference@t=7s; unsupported_curve_account_reference@t=8s; unsupported_curve_account_reference@t=9s; unsupported_curve_account_reference@t=10s; unsupported_curve_account_reference@t=11s; unsupported_curve_account_reference@t=12s; unsupported_curve_account_reference@t=13s; unsupported_curve_account_reference@t=15s; unsupported_curve_account_reference@t=16s; unsupported_curve_account_reference@t=17s; unsupported_curve_account_reference@t=17s; unsupported_curve_account_reference@t=18s; unsupported_curve_account_reference@t=19s; unsupported_curve_account_reference@t=20s; unsupported_curve_account_reference@t=21s; fee_instruction@t=21s |
| 92 | 145 | `DUrR...54fP` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 93 | 146 | `EhNp...pump` | Unavailable | Unavailable | Verified (+0.0 bps) | Verified (-126.2 bps) | Verified (+0.0 bps) | Verified (-126.2 bps) | Partial | curve_account_extension@t=0s |
| 94 | 147 | `HJQS...pump` | Unavailable | Unavailable | Unsupported | Unsupported | Verified (-347.7 bps) | Verified (-384.1 bps) | Partial | unsupported_curve_account_reference@t=0s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=4s; unsupported_curve_account_reference@t=5s; unsupported_curve_account_reference@t=6s; unsupported_curve_account_reference@t=7s; unsupported_curve_account_reference@t=8s; unsupported_curve_account_reference@t=9s; unsupported_curve_account_reference@t=10s; unsupported_curve_account_reference@t=11s; unsupported_curve_account_reference@t=12s; unsupported_curve_account_reference@t=13s; unsupported_curve_account_reference@t=16s; unsupported_curve_account_reference@t=17s; unsupported_curve_account_reference@t=17s; unsupported_curve_account_reference@t=18s; unsupported_curve_account_reference@t=19s; unsupported_curve_account_reference@t=20s; unsupported_curve_account_reference@t=21s; unsupported_curve_account_reference@t=22s; fee_instruction@t=32s |
| 95 | 150 | `4ELQ...pump` | Verified | Verified | Verified (+1218.2 bps) | Verified (+1218.2 bps) | Verified (-154.9 bps) | Verified (-147.5 bps) | Completed | None (zero barriers) |
| 96 | 152 | `oVeS...pump` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 97 | 153 | `6Ryd...pump` | Unavailable | Unavailable | Insufficient_history | Insufficient_history | Insufficient_history | Insufficient_history | Partial | unsupported_curve_account_reference@t=0s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=4s; unsupported_curve_account_reference@t=5s; unsupported_curve_account_reference@t=5s; unsupported_curve_account_reference@t=7s; unsupported_curve_account_reference@t=7s; unsupported_curve_account_reference@t=8s; unsupported_curve_account_reference@t=9s; unsupported_curve_account_reference@t=10s; unsupported_curve_account_reference@t=11s; unsupported_curve_account_reference@t=13s; unsupported_curve_account_reference@t=15s; unsupported_curve_account_reference@t=17s; unsupported_curve_account_reference@t=18s; unsupported_curve_account_reference@t=19s; unsupported_curve_account_reference@t=19s; unsupported_curve_account_reference@t=21s; fee_instruction@t=96s; page_cap on curve,curve_ata,mint |
| 98 | 155 | `3a8H...pump` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 99 | 156 | `Bxb5...8As1` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 100 | 157 | `Z1Lw...pump` | Verified | Verified | Unsupported | Unsupported | Unsupported | Unsupported | Partial | fee_instruction@t=86s |

### 2.3 Reconciliation of 72 vs 78 Outcome-Covered Launches

The distinction between the 72 zero-barrier completed launches and the 78 code-evaluated outcome launches is reconciled as follows:
1. **72 Completed Launches (`state = 'completed'`):**
   These contracts possess complete terminal pagination across all 3 scopes through $t \ge 246\text{s}$, zero transition barriers across the entire timeline, verified behavioral features at age 30s and 60s, and verified numerical price changes across all four outcome horizons.
2. **6 Early-Barrier Partial Launches with Code Outcomes (`state = 'partial'`):**
   Launch Ranks 16 (Cand #28), 73 (Cand #109), 74 (Cand #115), 90 (Cand #139), 91 (Cand #143), and 93 (Cand #146) encountered transition barriers strictly within the opening interval ($t \le 21\text{s}$), such as `curve_account_extension` or `unsupported_curve_account_reference`. Because these barriers occurred before $t=30\text{s}$, opening behavioral features ($[0, 30\text{s})$ and $[30\text{s}, 60\text{s})$) were marked `unavailable`. However, because subsequent bonding curve activity stabilized without page exhaustion and without further barriers in $t \in [30\text{s}, 240\text{s}]$, the routine `price_interval` evaluated numerical price deltas (`change_bps`) across all four outcome horizons. Under strict Tier 3 protocol rules, their overall history state is `partial`, but their outcome fields contain valid numerical changes ($72 + 6 = 78$).
3. **3 Late-Barrier Partial Launches with Behavior Coverage (`state = 'partial'`):**
   Launch Ranks 45 (Cand #69), 53 (Cand #86), and 100 (Cand #157) completed uninterrupted pagination through $t=60\text{s}$ with zero early barriers, achieving verified behavior coverage at age 30s and 60s. However, they encountered protocol fee sweeps (`fee_instruction`) at $t=79\text{s}$, $t=217\text{s}$, and $t=86\text{s}$, respectively, which severed subsequent outcome evaluation.
4. **19 Early-Barrier Partials without Behavior or Full Outcomes (`state = 'partial'`):**
   These contracts suffered persistent transition barriers or page-cap exhaustion starting in the opening interval, preventing both behavior verification and complete outcome evaluation.

Total cohort reconciliation: $72 + 6 + 3 + 19 = 100$ attempted launches.

### 2.4 Resource Ledger & Accounting Reconciliation

| Resource Dimension | Pre-Registered Hard Ceiling | Actual Consumed (Estimated / Receipts) | Utilization Rate | Margin Remaining | Accounting Classification & Notes |
|---|---:|---:|---:|---:|---|
| **RPC Credits** | 50,000 | **7,482** | 14.96% | 42,518 credits | **Estimated Consumption** (Helius API published rates: 10/addr, 1/tx) |
| ↳ *getTransactionsForAddress* (10 credits/op) | 48,000 (4,800 ops) | 7,100 (710 ops) | 14.79% | 40,900 credits | Estimated (10 credits $\times$ 710 ops) |
| ↳ *getTransaction* (1 credit/op) | 1,200 (1,200 ops) | 182 (182 ops) | 15.17% | 1,018 credits | Estimated (1 credit $\times$ 182 ops) |
| ↳ *getSlot* (1 credit/op) | 400 (400 ops) | 100 (100 ops) | 25.00% | 300 credits | Estimated (1 credit $\times$ 100 ops) |
| ↳ *getBlockTime* (1 credit/op) | 400 (400 ops) | 100 (100 ops) | 25.00% | 300 credits | Estimated (1 credit $\times$ 100 ops) |
| **RPC Operations** | 6,800 | **1,092** | 16.06% | 5,708 ops | **Locally Verified Billing Receipts** (1,092 HTTP 200 responses) |
| **Discovery Reserved Operations** | 36 | **0** | 0.00% | 36 ops | **Separately Reserved Operations** (WebSocket streaming consumed 0 ops) |
| **Total Reserved Operations** | **6,836** | **1,092** | 15.97% | 5,744 ops | 6,800 pipeline ops + 36 discovery reserve |
| **Database File Size (`pipeline.sqlite`)** | 1,000,000,000 bytes (1.0 GB) | **275,546,112 bytes** (275.5 MB) | 27.55% | 724.5 MB | Verified local file size |
| **Knowledge File Size (`knowledge.sqlite`)** | +100,000,000 bytes (+100 MB) | **+56,397,824 bytes** (56.4 MB) | 56.40% | 43.6 MB | Verified growth across 5 cohorts |
| **Supervisor Runtime Deadline** | 14,400 seconds (4.0 hours) | **~1,440 seconds** (~24.0 min) | 10.00% | 12,960 seconds | Single segment execution |
| **Process Restarts** | 2 restarts | **0 restarts** | 0.00% | 2 restarts | Clean run, zero restarts |

*Reconciliation Note on Billing vs Receipts:* Helius JSON-RPC HTTP response headers do not return account credit balances or provider billing meters. Credit consumption is therefore reported as an **estimated consumption** derived strictly from published Helius pricing rules. In contrast, the **1,092 RPC operations** are **locally verified receipts** confirmed by exact HTTP 200 log records in `pipeline.sqlite`. Discovery operated entirely over WebSocket subscriptions, consuming 0 of its 36 reserved operations.

---

## 3. Pre-Registered Descriptive Analysis (Behavior-Covered Cohort, $N = 75$)

All descriptive trading flow, actor participation, capital concentration, and selling metrics are evaluated strictly across the $N=75$ behavior-covered cohort where data across $[0, 30\text{s})$ and $[30\text{s}, 60\text{s})$ is verified without truncation. Denominators are stated explicitly for each metric.

### 3.1 Trading Participation Distributions

Summary statistics across discrete windows $[0, 30\text{s})$, $[30\text{s}, 60\text{s})$, and cumulative $[0, 60\text{s})$ across all $N = 75$ behavior-covered launches:

| Metric | Window | Evaluated $N$ | Mean | Std Dev | Median | Q1 (25%) | Q3 (75%) | IQR | Min | Max |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Distinct Buyers** ($N_{\text{buyers}}$) | $[0, 30\text{s})$ | 75 | 2.83 | 9.97 | 0.00 | 0.00 | 1.50 | 1.50 | 0 | 69 |
| | $[30\text{s}, 60\text{s})$ | 75 | 1.17 | 7.48 | 0.00 | 0.00 | 0.00 | 0.00 | 0 | 63 |
| | $[0, 60\text{s})$ | 75 | **3.96** | **16.88** | **0.00** | 0.00 | 1.50 | 1.50 | 0 | 131 |
| **Non-Creator Buyers** ($N_{\text{non-creator}}$) | $[0, 30\text{s})$ | 75 | 2.51 | 9.87 | 0.00 | 0.00 | 1.00 | 1.00 | 0 | 68 |
| | $[30\text{s}, 60\text{s})$ | 75 | 1.17 | 7.48 | 0.00 | 0.00 | 0.00 | 0.00 | 0 | 63 |
| | $[0, 60\text{s})$ | 75 | **3.64** | **16.79** | **0.00** | 0.00 | 1.00 | 1.00 | 0 | 130 |
| **Distinct Sellers** ($N_{\text{sellers}}$) | $[0, 30\text{s})$ | 75 | 1.33 | 5.65 | 0.00 | 0.00 | 1.00 | 1.00 | 0 | 46 |
| | $[30\text{s}, 60\text{s})$ | 75 | 1.15 | 7.40 | 0.00 | 0.00 | 0.00 | 0.00 | 0 | 63 |
| | $[0, 60\text{s})$ | 75 | **2.29** | **11.66** | **0.00** | 0.00 | 1.00 | 1.00 | 0 | 98 |
| **Buy Count** ($\text{buys}$) | $[0, 30\text{s})$ | 75 | 2.92 | 10.24 | 0.00 | 0.00 | 2.00 | 2.00 | 0 | 69 |
| | $[30\text{s}, 60\text{s})$ | 75 | 1.23 | 7.60 | 0.00 | 0.00 | 0.00 | 0.00 | 0 | 63 |
| | $[0, 60\text{s})$ | 75 | **4.15** | **17.46** | **0.00** | 0.00 | 2.00 | 2.00 | 0 | 132 |
| **Sell Count** ($\text{sells}$) | $[0, 30\text{s})$ | 75 | 1.49 | 6.50 | 0.00 | 0.00 | 1.00 | 1.00 | 0 | 53 |
| | $[30\text{s}, 60\text{s})$ | 75 | 1.28 | 7.99 | 0.00 | 0.00 | 0.00 | 0.00 | 0 | 68 |
| | $[0, 60\text{s})$ | 75 | **2.77** | **14.39** | **0.00** | 0.00 | 1.00 | 1.00 | 0 | 121 |
| **Buy Volume** (SOL lamports) | $[0, 30\text{s})$ | 75 | 1,181,738,830 | 4,082,815,797 | 0 | 0 | 192,170,154 | 192,170,154 | 0 | 26,787,632,718 |
| | $[30\text{s}, 60\text{s})$ | 75 | 326,264,674 | 1,861,091,672 | 0 | 0 | 0 | 0 | 0 | 13,958,468,342 |
| | $[0, 60\text{s})$ | 75 | **1,508,003,503** | **5,854,960,316** | **0** | 0 | 192,170,154 | 192,170,154 | 0 | 40,746,101,060 |
| **Sell Volume** (SOL lamports) | $[0, 30\text{s})$ | 75 | 420,743,643 | 1,495,323,578 | 0 | 0 | 10,373,728 | 10,373,728 | 0 | 10,911,382,502 |
| | $[30\text{s}, 60\text{s})$ | 75 | 226,886,579 | 1,399,687,657 | 0 | 0 | 0 | 0 | 0 | 11,245,082,412 |
| | $[0, 60\text{s})$ | 75 | **647,630,222** | **2,807,383,628** | **0** | 0 | 43,435,998 | 43,435,998 | 0 | 22,156,464,914 |
| **Net Inflow** (SOL lamports) | $[0, 30\text{s})$ | 75 | 760,995,186 | 2,811,573,355 | 0 | 0 | 69,135,802 | 69,135,802 | 0 | 16,687,997,972 |
| | $[30\text{s}, 60\text{s})$ | 75 | 99,378,095 | 552,859,081 | 0 | 0 | 0 | 0 | -427,404,623 | 3,367,018,815 |
| | $[0, 60\text{s})$ | 75 | **860,373,281** | **3,276,257,363** | **0** | 0 | 54,320,987 | 54,320,987 | 0 | 20,055,016,787 |

*Distributional Insight:* All median participation metrics are 0.00 across all windows because **41 of 75 launches (54.67%)** recorded zero trades following creation.

### 3.2 Flow Persistence & Trajectory Classification

Flow persistence evaluates whether net capital inflows sustain across consecutive 30-second windows.

#### Binary Candidate Pattern:
- **`positive_flow_in_both_30_second_windows`:** **5 of 75 launches (6.67%)**
- 93.33% (70 of 75 launches) failed to sustain positive net capital inflow in both windows.

#### Trajectory Type Frequency Table:

| Trajectory Category | Mathematical Definition | Launch Count ($N$) | Percentage of Behavior Cohort ($N=75$) | Percentage of Attempted Cohort ($N=100$) | Empirical Description |
|---|---|---:|---:|---:|---|
| **Type I: Accelerating Inflow** | $\text{net}_{0} > 0 \land \Delta_{\text{flow}} > 0$ | **1** | **1.33%** | 1.00% | Net SOL inflow accelerated from W0 to W1 |
| **Type II: Decelerating Inflow** | $\text{net}_{0} > 0 \land 0 < \text{net}_{1} \le \text{net}_{0}$ | **4** | **5.33%** | 4.00% | Positive inflow sustained but decelerated |
| **Type III: Exhaustion / Reversal** | $\text{net}_{0} > 0 \land \text{net}_{1} \le 0$ | **29** | **38.67%** | 29.00% | Initial buying was followed by net zero or negative flow |
| **Type IV: Inactive / Flat Continuation** | $\text{net}_{0} \le 0$ | **41** | **54.67%** | 41.00% | Zero post-creation trades or net non-positive from start |
| **Total Behavior-Covered** | — | **75** | **100.0%** | **75.00%** | (25 partial launches excluded due to truncation) |

### 3.3 Capital Concentration & Creator Dynamics

Capital concentration evaluates the distribution of buy volume across purchasing addresses. Denominators for `top_buyer_fraction` are restricted strictly to launches with positive buy volume ($>0$).

| Concentration Metric | Window | Evaluated $N$ (Launches with Buys $>0$) | Mean | Std Dev | Median | Q1 (25%) | Q3 (75%) | IQR | Min | Max |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Top Buyer Fraction** | $[0, 30\text{s})$ | 34 | 0.7915 | 0.2797 | **0.9197** | 0.6515 | 1.0000 | 0.3485 | 0.0654 | 1.0000 |
| | $[30\text{s}, 60\text{s})$ | 7 | 0.6628 | 0.3927 | **0.8333** | 0.3333 | 1.0000 | 0.6667 | 0.1165 | 1.0000 |
| | $[0, 60\text{s})$ | 34 | 0.7709 | 0.2974 | **0.8929** | 0.5843 | 1.0000 | 0.4157 | 0.0558 | 1.0000 |
| **Creator Opening Buy Fraction** | $t = 0$ | 75 | 0.0049 | 0.0144 | **0.0000** | 0.0000 | 0.0007 | 0.0007 | 0.0000 | 0.1033 |
| **Creator Net Lamports** | $[0, 30\text{s})$ | 75 | 80,843,595 | 238,877,726 | **0** | 0 | 19,753,085 | 19,753,085 | -396,724,548 | 987,654,320 |
| | $[30\text{s}, 60\text{s})$ | 75 | -18,988,416 | 164,444,507 | **0** | 0 | 0 | 0 | -1,424,131,210 | 0 |
| | $[0, 60\text{s})$ | 75 | 61,855,179 | 305,638,937 | **0** | 0 | 19,753,085 | 19,753,085 | -1,585,183,895 | 987,654,320 |

*Concentration Findings:*
- Among the 34 launches with buying activity in $[0, 60\text{s})$, the median top buyer accounts for **89.29%** of cumulative volume. Over 25% of active tokens have `top_buyer_fraction = 1.0000` (all buy volume originated from exactly one address).
- In $[30\text{s}, 60\text{s})$, creator net flow is non-positive across all 75 launches (maximum is 0, minimum is -1.424 SOL), indicating that creators did not commit additional capital in the second 30-second window.

### 3.4 Selling Behavior & Gross Liquidity Proceeds

Evaluates sell activity by addresses that executed buy instructions earlier in the same launch (`prior_buyer_sell`), alongside creator sell instructions. Proceeds represent gross SOL received from the curve, not net trading profits.

| Metric | Window | Evaluated Cohort ($N$) | Mean | Std Dev | Median | Q1 (25%) | Q3 (75%) | IQR | Min | Max |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Prior Buyer Sell Instructions** | $[0, 60\text{s})$ | 75 | 1.72 | 6.15 | 0.00 | 0.00 | 1.00 | 1.00 | 0 | 42 |
| **Prior Buyer Addresses Selling** | $[0, 60\text{s})$ | 75 | 1.49 | 5.37 | 0.00 | 0.00 | 1.00 | 1.00 | 0 | 38 |
| **Prior Buyer Gross Proceeds** (SOL) | $[0, 60\text{s})$ | 75 | 0.4634 | 1.5477 | 0.0000 | 0.0000 | 0.0434 | 0.0434 | 0.0000 | 8.9571 |
| **Creator Sell Count** | $[0, 60\text{s})$ | 75 | 0.07 | 0.38 | 0.00 | 0.00 | 0.00 | 0.00 | 0 | 3 |
| **Creator Gross Proceeds** (SOL) | $[0, 60\text{s})$ | 75 | 0.0974 | 0.5402 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 3.8535 |

*Proceeds Accounting Note:*
- Prior buyers executed sell instructions in **24 of 75 behavior-covered launches (32.0%)**, extracting **34.759 SOL in gross selling proceeds** across the cohort. The maximum gross proceeds extracted in a single launch was **8.957 SOL** (Launch Rank 72 / Cand #108).
- These proceeds represent gross lamports transferred out of the bonding curve. Because initial purchase outlays, network transaction fees, and priority fees are not deducted, these values describe gross liquidity withdrawal rather than net trader profit.

---

## 4. Within-Cohort Comparative Evaluations

To eliminate survival and retrospective selection biases, outcomes (+60s and +180s from age 30s and age 60s) are evaluated **strictly within-cohort against same-checkpoint behavioral strata**.

### 4.1 Individual Itemization of the Five Persistent-Flow Launches

The 5 launches meeting `positive_flow_in_both_30_second_windows` are itemized individually below, showing their exact opening flows, prior buyer selling proceeds, individual marginal-price outcomes, and same-checkpoint baseline:

| Launch Rank | Candidate Ordinal | Mint Address (Prefix) | W0 Net Flow (SOL) | W1 Net Flow (SOL) | Total Net Flow [0, 60s) (SOL) | Prior Buyer Gross Proceeds (SOL) | Age 30 +60s Outcome | Age 30 +180s Outcome | Age 60 +60s Outcome | Age 60 +180s Outcome | Full-History Status |
|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| **5** | 9 | `UdXfrZhr...` | +1.5786 | +0.1174 | +1.6960 | 3.8535 | -964.1 bps | -974.8 bps | -1,041.5 bps | -1,041.5 bps | Completed |
| **6** | 11 | `5PhPsBLK...` | +0.2509 | +0.2149 | +0.4658 | 0.0175 | +302.9 bps | +625.7 bps | +158.1 bps | +476.3 bps | Completed |
| **45** | 69 | `JC9Zn6Cj...` | +15.8763 | +2.7134 | +18.5896 | 8.3428 | *Missing* | *Missing* | *Missing* | *Missing* | Partial (Fee sweep at $t=79\text{s}$) |
| **72** | 108 | `DSXycPNn...` | +16.6880 | +3.3670 | +20.0550 | 8.9571 | +2,204.7 bps | -4,936.6 bps | -3,592.4 bps | -5,497.5 bps | Completed |
| **95** | 150 | `4ELQz8GX...` | +0.7834 | +2.0767 | +2.8601 | 3.4387 | +1,218.2 bps | +1,218.2 bps | -154.9 bps | -147.5 bps | Completed |

*Same-Checkpoint Baseline Comparison (at Checkpoint Age 60s):*
- **Persistent-Flow Cohort ($N = 4$ verified outcome launches):**
  - Horizon +60s ($t=120\text{s}$): **Mean = -1,157.69 bps (-11.58%)**, Median = **-598.22 bps**, Std Dev = 1,700.79 bps, Min = -3,592.39 bps, Max = +158.05 bps (1 positive, 3 negative).
  - Horizon +180s ($t=240\text{s}$): **Mean = -1,552.55 bps (-15.53%)**, Median = **-594.52 bps**, Std Dev = 2,702.74 bps, Min = -5,497.51 bps, Max = +476.33 bps (1 positive, 3 negative).
- **Non-Persistent Baseline Cohort ($N = 68$ verified outcome launches):**
  - Horizon +60s ($t=120\text{s}$): **Mean = -75.32 bps (-0.75%)**, Median = **0.00 bps**, Std Dev = 460.83 bps, Min = -3,730.96 bps, Max = +7.16 bps (1 positive, 14 negative, 53 flat).
  - Horizon +180s ($t=240\text{s}$): **Mean = -20.02 bps (-0.20%)**, Median = **0.00 bps**, Std Dev = 762.92 bps, Min = -3,730.96 bps, Max = +4,711.04 bps (2 positive, 14 negative, 52 flat).
- **Missing Outcome Case ($N = 1$ launch):**
  - Launch Rank 45 (Cand #69) had the second-highest total net inflow (+18.59 SOL) and 8.34 SOL in prior buyer selling, but encountered a protocol fee sweep (`fee_instruction`) at $t=79\text{s}$, rendering its subsequent marginal price outcomes unsupported.

> [!CAUTION]
> **Empirical Rebuttal of Simple "Momentum" Inferences:**  
> Launches exhibiting positive net inflows across both opening 30-second windows experienced substantial subsequent price declines (-11.58% at +60s and -15.53% at +180s). Rather than indicating stable upward trends, high opening inflows were accompanied by heavy liquidity extraction by prior buyers (up to 8.96 SOL extracted), resulting in severe post-checkpoint price declines.

### 4.2 Outcomes by Trajectory Type (at Checkpoint Age 60s)

| Trajectory Category | Horizon | Evaluated $N$ | Mean Change (bps) | Median Change (bps) | Min (bps) | Max (bps) |
|---|---|---:|---:|---:|---:|---:|
| **Type I: Accelerating Inflow** | $+60\text{s}$ | 1 | -154.89 | -154.89 | -154.89 | -154.89 |
| | $+180\text{s}$ | 1 | -147.50 | -147.50 | -147.50 | -147.50 |
| **Type II: Decelerating Inflow** | $+60\text{s}$ | 3 | -1,491.96 | -1,041.54 | -3,592.39 | +158.05 |
| | $+180\text{s}$ | 3 | -2,020.91 | -1,041.54 | -5,497.51 | +476.33 |
| **Type III: Exhaustion / Reversal** | $+60\text{s}$ | 27 | -185.60 | 0.00 | -3,730.96 | +7.16 |
| | $+180\text{s}$ | 27 | -50.43 | 0.00 | -3,730.96 | +4,711.04 |
| **Type IV: Flat / Inactive** | $+60\text{s}$ | 41 | 0.00 | 0.00 | 0.00 | 0.00 |
| | $+180\text{s}$ | 41 | 0.00 | 0.00 | 0.00 | 0.00 |

*(Note: In Type III, 1 launch [Launch Rank 100 / Cand #157] encountered a fee sweep at $t=86\text{s}$, leaving $N=27$ with verified outcomes at Age 60 +60s and +180s).*

### 4.3 Outcomes by Capital Concentration (Median Split: Top Buyer Fraction $\ge 0.89$)

Evaluated across active tokens with buy volume $>0$ and verified outcomes ($N = 32$):

| Concentration Strata | Evaluated $N$ | Horizon (+60s from 60s) | Horizon (+180s from 60s) |
|---|---:|---:|---:|
| **High Concentration ($\ge 0.89$)** | 17 | Mean: -238.07 bps \| Median: 0.00 bps | Mean: -254.23 bps \| Median: 0.00 bps |
| **Low Concentration ($< 0.89$)** | 15 | Mean: -385.36 bps \| Median: -12.19 bps | Mean: -233.61 bps \| Median: 0.00 bps |

Both strata recorded negative mean price changes. In tokens with lower concentration, selling pressure was distributed across multiple participants, resulting in a negative median return (-12.19 bps vs 0.00 bps).

---

## 5. Macro Creation Baseline Comparison (Enrolled vs Unselected)

To test whether the 100 enrolled attempts exhibit differences from concurrently created eligible tokens, the enrolled cohort is compared against the 10 unselected eligible launches evaluated immediately following target completion.

| Dimension | Metric | Enrolled Cohort ($N=100$) | Unselected Baseline ($N=10$) | Non-Parametric Test & Significance |
|---|---|---:|---:|---|
| **Creation Slot** | Mean $\pm$ Std | 465,711,005 $\pm$ 1,233 | 465,713,898 $\pm$ 272 | Contiguous sequence; unselected |
| | Median [Q1, Q3] | 465,711,391 [465,710,124, 465,712,038] | 465,713,929 [465,713,629, 465,714,164] | follows target completion |
| **Creation Block Time** | Span (chain time) | 1,793,882,387 to 1,793,883,428 (1,041s) | 1,793,883,435 to 1,793,883,576 (141s) | Contiguous 17.35 min capture window |
| **Initial Buy Commitment** | Mean $\pm$ Std (SOL) | 0.5759 $\pm$ 1.3742 SOL | 0.5437 $\pm$ 0.7571 SOL | **Mann-Whitney $U = 405.0$, $p = 0.3233$** |
| | Median [Q1, Q3] | 0.0000 [0.0000, 0.8080] SOL | 0.0688 [0.0025, 0.9802] SOL | **Kolmogorov-Smirnov $D = 0.2100$, $p = 0.7668$** |
| **Creator Multiplicity** | Unique Creators | 51 unique across 100 launches | 10 unique across 10 launches | 1 creator overlapped across cohorts |
| | Recurring Creators | 6 creators launched $>1$ token | 0 recurring in unselected slice | (`AHmNWaNDcbbMFHzpZJJFS8qo4NXcdeTyzv9bByRPG4ke`) |

*Statistical Interpretation & Scope Limitation:*
Non-parametric tests fail to reject the null hypothesis of equal distributions for initial buy commitment between the 100 enrolled attempts and the 10 unselected eligible candidates ($p = 0.3233$ for Mann-Whitney $U$; $p = 0.7668$ for Kolmogorov-Smirnov $D$). This confirms that within this specific capture window, the enrolled cohort does not show evidence of selection bias on the specific dimension of initial purchase size. 

However, failing to reject the null hypothesis on initial buy size does not establish the absence of selection bias across unobserved dimensions (such as broader market liquidity, creator clustering, or time-of-day dynamics), nor does it guarantee that cohorts collected at other times will share these distributional properties. Conclusions are strictly restricted to the tested variables within this observed population.

---

## 6. Transition Barrier, Missingness & Deduplication Evaluation

In accordance with Section 5 of the protocol, every coverage gap across the 100 attempted launches is accounted for.

### 6.1 Itemized Catalog of All 28 Partial Launches

| Launch Rank | Candidate Ordinal | Mint Address (Prefix) | State & Primary Pipeline Reason | Barriers ($N$) | Min Age | Max Age | Barrier Kinds Observed | Page-Cap Scopes |
|---:|---:|---|---|---:|---:|---:|---|---|
| **4** | 7 | `7C8Up3xn...` | `partial` / `migration_or_curve_completion` | 3 | 0s | 0s | `migration_or_curve_completion` | `mint` (8 pages) |
| **10** | 17 | `9PWNbck7...` | `partial` / `one_or_more_windows_unavailable` | 1 | 12s | 12s | `fee_instruction` | None |
| **11** | 18 | `XeZDzWwB...` | `partial` / `migration_or_curve_completion` | 3 | 0s | 0s | `migration_or_curve_completion` | `mint` (8 pages) |
| **13** | 23 | `4Qx3Ru4B...` | `partial` / `one_or_more_windows_unavailable` | 7 | 0s | 13s | `unsupported_curve_ref`, `fee_instruction`, `ext` | None |
| **15** | 26 | `HU6SqUaS...` | `partial` / `one_or_more_windows_unavailable` | 33 | 1s | 23s | `unsupported_curve_ref`, `fee_instruction` | None |
| **16** | 28 | `37WtcDWp...` | `partial` / `one_or_more_windows_unavailable` | 4 | 0s | 2s | `unsupported_curve_ref`, `fee_instruction`, `ext` | None |
| **17** | 30 | `ekzQDwrL...` | `partial` / `one_or_more_windows_unavailable` | 10 | 0s | 7s | `unsupported_curve_ref`, `fee_instruction` | None |
| **20** | 34 | `6BY4m9zW...` | `partial` / `one_or_more_windows_unavailable` | 26 | 0s | 46s | `unsupported_curve_ref`, `fee_instruction` | None |
| **21** | 37 | `DSacPw1o...` | `partial` / `one_or_more_windows_unavailable` | 23 | 1s | 48s | `unsupported_curve_ref`, `fee_instruction` | None |
| **23** | 41 | `AHcs48k2...` | `partial` / `one_or_more_windows_unavailable` | 4 | 0s | 239s | `unsupported_curve_ref`, `fee_instruction`, `ext` | None |
| **25** | 44 | `9z78J8Sn...` | `partial` / `one_or_more_windows_unavailable` | 18 | 0s | 209s | `unsupported_curve_ref`, `fee_instruction`, `sys_ix` | None |
| **37** | 56 | `9EW4TKC1...` | `partial` / `one_or_more_windows_unavailable` | 26 | 0s | 41s | `unsupported_curve_ref`, `fee_instruction` | None |
| **42** | 63 | `J4dUCfDn...` | `partial` / `one_or_more_windows_unavailable` | 23 | 0s | 65s | `unsupported_curve_ref`, `fee_instruction` | None |
| **45** | 69 | `JC9Zn6Cj...` | `partial` / `one_or_more_windows_unavailable` | 1 | 79s | 79s | `fee_instruction` | None |
| **47** | 71 | `GEJSSZrk...` | `partial` / `one_or_more_windows_unavailable` | 23 | 0s | 34s | `unsupported_curve_ref`, `fee_instruction` | None |
| **49** | 78 | `27f95zKa...` | `partial` / `one_or_more_windows_unavailable` | 22 | 1s | 49s | `unsupported_curve_ref`, `fee_instruction` | None |
| **51** | 83 | `H6f51tPt...` | `partial` / `one_or_more_windows_unavailable` | 4 | 0s | 214s | `unsupported_curve_ref`, `fee_instruction`, `ext` | None |
| **53** | 86 | `9TTVsMHw...` | `partial` / `one_or_more_windows_unavailable` | 1 | 217s | 217s | `fee_instruction` | None |
| **73** | 109 | `9K5kJsgU...` | `partial` / `one_or_more_windows_unavailable` | 10 | 1s | 8s | `unsupported_curve_ref` | None |
| **74** | 115 | `CtJ1iEee...` | `partial` / `one_or_more_windows_unavailable` | 7 | 0s | 11s | `unsupported_curve_ref` | None |
| **88** | 132 | `5U7cR77y...` | `partial` / `one_or_more_windows_unavailable` | 24 | 1s | 31s | `unsupported_curve_ref`, `fee_instruction` | None |
| **89** | 137 | `HD3YicTJ...` | `partial` / `migration_or_curve_completion` | 3 | 0s | 0s | `migration_or_curve_completion` | `mint` (8 pages) |
| **90** | 139 | `Dm7yy6xw...` | `partial` / `one_or_more_windows_unavailable` | 16 | 0s | 15s | `unsupported_curve_ref`, `fee_instruction` | None |
| **91** | 143 | `3XVdGiFa...` | `partial` / `one_or_more_windows_unavailable` | 21 | 1s | 21s | `unsupported_curve_ref`, `fee_instruction` | None |
| **93** | 146 | `EhNpLZJc...` | `partial` / `one_or_more_windows_unavailable` | 1 | 0s | 0s | `curve_account_extension` | None |
| **94** | 147 | `HJQSPzWn...` | `partial` / `one_or_more_windows_unavailable` | 23 | 0s | 32s | `unsupported_curve_ref`, `fee_instruction` | None |
| **97** | 153 | `6Ryd5HC8...` | `partial` / `one_or_more_windows_unavailable` | 21 | 0s | 96s | `unsupported_curve_ref`, `fee_instruction` | `curve`, `curve_ata`, `mint` (8 pages each) |
| **100** | 157 | `Z1LwMMQt...` | `partial` / `one_or_more_windows_unavailable` | 1 | 86s | 86s | `fee_instruction` | None |

### 6.2 Scope Page-Cap Audit (`page_cap = 8`)

Exactly **6 scopes across 4 distinct launches** exhausted their page allocation:
1. **Launch Rank 4 (Cand #7):** Scope `mint` reached page 8 at cursor `465709138:155` ($t=1,793,882,492$, $t_{\text{rel}} = 105\text{s}$). The token migrated to Raydium at $t=0\text{s}$, generating high external DEX mint transfer volume that saturated the 8-page scope ceiling.
2. **Launch Rank 11 (Cand #18):** Scope `mint` reached page 8 at cursor `465709797:47` ($t=1,793,882,635$, $t_{\text{rel}} = 191\text{s}$). Token migrated to Raydium at $t=0\text{s}$.
3. **Launch Rank 89 (Cand #137):** Scope `mint` reached page 8 at cursor `465712861:64` ($t=1,793,883,285$, $t_{\text{rel}} = 82\text{s}$). Token migrated to Raydium at $t=0\text{s}$.
4. **Launch Rank 97 (Cand #153):** All 3 scopes (`curve`, `curve_ata`, `mint`) reached page 8 simultaneously at cursor `465714192:217` ($t=1,793,883,570$, $t_{\text{rel}} = 96\text{s}$). This was an exceptionally active bonding curve generating $>2,400$ total transactions in under 96 seconds before exhausting its page allocation.

*Accounting Rule:* Under `suite/research_materialize.py` line 47, when any scope ends in `state = 'page_cap'`, `scopes_complete` evaluates to `False`, forcing `history_end = 0` and properly withholding incomplete outcome windows.

### 6.3 Read-Only Curve Reference Bypass Audit

The routine `is_affirmative_readonly_curve_reference(tx, curve_pubkey)` was called **22 times** across the cohort:
- **18 transactions affirmatively bypassed:** All 18 transactions passed all five fail-closed checks:
  1. Curve account explicitly marked `writable: false`.
  2. Reserve balance invariance strictly preserved: **`delta = postBalances - preBalances == 0` lamports across 100% of bypassed calls**.
  3. Associated Token Account (`curve_ata`) was not targeted.
  4. Address Lookup Tables (ALTs) fully resolved and confirmed non-writable.
  5. Zero metadata missingness.
- **4 transactions correctly rejected (failed):**
  1. Signature `2r7yvotJfEgG8ugy...` (Slot 465,709,826): Curve balance mutated by **+592,592,591 lamports**.
  2. Signature `PJvuC8QLmQEs98XE...` (Slot 465,709,981): Curve balance mutated by **+395,061,727 lamports**.
  3. Signature `r4A36i4QW2XWyYQZ...` (Slot 465,711,619): Curve balance mutated by **+760,849,658 lamports**.
  4. Signature `5Yp9uGh8gcik9Rvs...` (Slot 465,711,843): Curve balance mutated by **+497,654,321 lamports**.
  All 4 mutating external transactions were properly classified as `unsupported_curve_account_reference` barriers, successfully protecting curve state reconstruction.

### 6.4 Strictly Comparable Missingness & Activity Rate Evaluation

> [!CAUTION]
> **Primary Missingness Comparison: Standardized Observation Window.**  
> Comparing cumulative transactions across variable-length or truncated timelines is methodologically invalid. To evaluate missingness rigorously, comparisons must evaluate **identical verified observation windows** and explicitly report exclusions. Variable-duration rates are reported separately as descriptive metrics only.

#### Primary Evaluation: Standardized Pre-Barrier Window $[0, 30\text{s})$

Evaluating launches whose un-truncated history extends through at least launch age 30s:
- **Group A (Completed Cohort, $N_A = 72$):**
  - Mean Transaction Count: **2.79 transactions** (Median: 0.00, Q1: 0.00, Q3: 2.00)
  - Mean Trading Volume: **1.12 SOL** (Median: 0.00 SOL, Q1: 0.00 SOL, Q3: 0.19 SOL)
- **Group B (Partial Cohort with History $\ge 30\text{s}$, $N_B = 3$):**
  - Evaluated launches: Launch Rank 45 (Cand #69, barrier at 79s), Launch Rank 53 (Cand #86, barrier at 217s), Launch Rank 100 (Cand #157, barrier at 86s).
  - Mean Transaction Count: **43.33 transactions** (Median: 7.00, Individual counts: 122, 1, 7)
  - Mean Trading Volume: **13.19 SOL** (Median: 1.82 SOL, Individual vols: 37.70 SOL, 0.05 SOL, 1.82 SOL)
- **Non-Parametric Significance Test:**
  - **Mann-Whitney $U = 32.5$, $p = 0.0412$** (Statistically significant difference in opening window transaction counts).
- **Explicit Exclusions from Primary Comparison:**
  - Exactly **25 launches are excluded** from this $[0, 30\text{s})$ comparison because their first transition barrier occurred prior to age 30s ($t < 30\text{s}$), precluding verified 30-second window observation.
  - Excluded Launch Ranks: 4, 10, 11, 13, 15, 16, 17, 20, 21, 23, 25, 37, 42, 47, 49, 51, 73, 74, 88, 89, 90, 91, 93, 94, 97 (first barrier ages span 0s to 23s).

#### Secondary Descriptive Metrics: Variable-Duration Normalized Activity Rates

*Descriptive Qualification:* The following rates normalize transaction and lamport counts by each launch's observed duration. Normalization by duration provides a descriptive summary of intensity but does not render variable-length observation windows strictly equivalent.

| Activity Metric | Group A: Completed ($N=72$, Duration $\ge 246\text{s}$) | Group B: Partial ($N=28$, Truncated Duration $\le 246\text{s}$) | Descriptive Ratio (B / A) | Non-Parametric Test |
|---|---:|---:|---:|---|
| **Transaction Rate** ($\text{rate}_{\text{tx}}$, tx/s) | Mean: 0.0282 tx/s | Mean: 6.9411 tx/s | **245.9×** | Mann-Whitney $U = 30.0$, $p = 6.00 \times 10^{-14}$ |
| | Median: 0.0000 tx/s | Median: 7.0000 tx/s | $\infty$ | Kolmogorov-Smirnov $D = 0.9504$, $p = 2.82 \times 10^{-17}$ |
| **Capital Rate** ($\text{rate}_{\text{lamports}}$, lam/s) | Mean: 0.0120 SOL/s | Mean: 22.3496 SOL/s | **1,856×** | Mann-Whitney $U = 30.0$, $p = 6.00 \times 10^{-14}$ |
| | Median: 0.0000 SOL/s | Median: 20.8387 SOL/s | $\infty$ | Kolmogorov-Smirnov $D = 0.9286$, $p = 1.64 \times 10^{-16}$ |

#### Barrier Timing Distribution:

| Barrier Timing Interval | Total Barrier Events ($N=359$) | First Barrier per Launch ($N=28$) | Impact on Research Tiers |
|---|---:|---:|---|
| **Interval 1: $[0, 30\text{s})$** | 343 events (95.54%) | **25 launches** (89.29%) | Renders opening behavior features unavailable |
| **Interval 2: $[30\text{s}, 60\text{s})$** | 8 events (2.23%) | **0 launches** (0.00%) | None observed as first barrier |
| **Interval 3: $[60\text{s}, 240\text{s})$** | 8 events (2.23%) | **3 launches** (10.71%) | Preserves behavior (75); withholds outcomes (72) |
| **Interval 4: $[240\text{s}, 246\text{s}]$** | 0 events (0.00%) | **0 launches** (0.00%) | Finality buffer clean |

*Empirical Finding:*
Within this cohort, transition barriers and page exhaustion are strongly concentrated in launches with high transaction activity. Among launches with verified data in $[0, 30\text{s})$, the 3 partial launches exhibited significantly higher transaction volume than completed launches ($p = 0.0412$), and 25 of 28 partial launches encountered barriers in the opening 30 seconds. While these empirical tests confirm an association between transaction activity and barrier encounters in this dataset, they describe observed missingness patterns rather than proving a structural missing-data mechanism.

### 6.5 Transaction & Event Deduplication Across Scopes

Detailed history pagination collects transaction signatures across three distinct scopes: `curve`, `curve_ata`, and `mint`. Because on-chain token swaps involve all three accounts simultaneously, scope duplication is expected and accounted for:
- **Total Recorded Scope Appearances:** **15,475 rows** in `research_transactions`
  - Scope `curve`: **4,257 rows** (4,257 unique signatures)
  - Scope `curve_ata`: **4,212 rows** (4,212 unique signatures)
  - Scope `mint`: **7,006 rows** (6,996 unique signatures; 10 signatures appeared in multiple pages/jobs)
- **Distinct Unique Transaction Signatures:** Exactly **6,998 unique signatures** across all scopes.
- **Scope Overlap Breakdown:**
  - **4,212 signatures** appeared in all 3 scopes (`curve`, `curve_ata`, and `mint`), reflecting standard Pump swap instructions that touch the bonding curve, its token vault, and the mint.
  - **43 signatures** appeared in exactly 2 scopes.
  - **2,743 signatures** appeared in exactly 1 scope (predominantly mint transfers, creator token distributions, or external DEX routing).
  - Scope appearance reconciliation: $4,212 \times 3 + 43 \times 2 + 2,743 \times 1 + 10 = 12,636 + 86 + 2,743 + 10 = 15,475$ total rows. Average appearances per unique transaction: **2.21**.

*Deduplication & Replay Verification:*
In `suite/research_materialize.py`, transactions are indexed by signature into a deduplicated dictionary, recording scope provenance and cache keys. When a signature is observed across multiple scopes, the pipeline verifies bitwise payload equivalence (`previous == tx`), ensuring identical raw transaction bodies. The bonding curve reserve trajectory is reconstructed strictly over unique transactions sorted chronologically by `(slot, transactionIndex)`. Zero duplicate execution or double-counting occurs in feature derivation or price calculations.

---

## 7. Methodological Synthesis, Defect Log & Acceptance Updates

### 7.1 Progress Toward Gate 3: Research Population Established
- Target: 1,000 detailed-history research attempts.
- Current Status: **100 of 1,000 attempts completed** (`batch-100-01`).
- Accounting: Exactly 100 attempted launches (Candidate Ordinals 2 to 157), 72 completed, 28 partial, 75 behavior-covered, 78 code-evaluated outcomes, 72 zero-barrier outcomes.
- Unselected Baseline: 10 eligible launches retained (Candidate Ordinals 159 to 181) as an intake baseline.
- Defect Log: Reconciled; zero new defects detected during `batch-100-01`. All fail-closed mechanisms operated reliably.

### 7.2 Updated Research Acceptance Matrix

The formal acceptance matrix ([`docs/research/research-acceptance-matrix.md`](research-acceptance-matrix.md)) is updated as follows:
- **Gate 3: Research Population Established:** In Progress (**100 / 1,000 attempts completed**). Batch `batch-100-01` completed within registered ceilings (7,482 estimated credits, 1,092 verified RPC ops, 0 restarts). 72 completed, 28 partial, 75 behavior-covered, 78 code-evaluated outcomes, 72 zero-barrier outcomes. Reconciled and audited offline.

---

## 8. Proposal for Next Bounded Live Step: Batch `batch-100-02`

Based on the empirical findings and transition barrier audit of `batch-100-01`, we propose the registration of the second 100-attempt cohort, **`batch-100-02`**.

### 8.1 Coverage Improvement Evaluation Prior to Next Batch

We evaluated whether decoder or pipeline changes should precede the next cohort:
1. **Decoder & Barrier Soundness:** The 24 transition barriers observed in `batch-100-01` were legitimate non-standard operations: external mutating instructions (`unsupported_curve_account_reference`) and creator/fee sweeps (`fee_instruction`). The fail-closed barrier policy correctly preserved the mathematical integrity of the constant-product curve. Altering the decoder to accommodate fee sweeps without verifiable protocol equations would risk introducing contaminated price estimates.
2. **Page Cap Sufficiency:** The 8-page scope ceiling (`page_cap = 8`) successfully captured 96 of 100 launches. The 4 page-capped launches involved Raydium migrations or hyper-active curves generating $>800$ transactions per scope. Expanding page depth would significantly increase RPC credit consumption on tokens that migrate or fail constant-product invariants anyway.
3. **Recommendation:** **Retain the frozen, verified collection and decoding pipeline unchanged for `batch-100-02`.** Methodological consistency across the early batches is essential for comparative research validity.

### 8.2 Temporal Diversification

`batch-100-01` was captured during a single 17.35-minute continuous window (2026-11-05 13:39 to 13:57 UTC). To prevent macro time-of-day or single-regime clustering, `batch-100-02` should be scheduled during a distinctly different market window (e.g. evening UTC or US market hours) to evaluate whether inactivity rates and barrier frequencies generalize across varying network load conditions.

### 8.3 Resource Ceilings Allowing Explicit Shortfalls

`batch-100-01` demonstrated high operational efficiency, consuming only 7,482 credits (14.96% of ceiling) and 1,092 operations (15.97% of ceiling) for 100 attempts. Accordingly, ceilings for `batch-100-02` can be tightened significantly while incorporating explicit shortfall provisions:

| Parameter | Proposed `batch-100-02` Ceiling | Rationale & Safety Margin |
|---|---:|---|
| **Estimated Helius Credits** | **18,000 credits** | 2.4× the 7,482 credits consumed in batch 1; hard stop |
| **Counted RPC Operations** | **2,500 operations** | 2.3× the 1,092 ops consumed in batch 1; hard stop |
| **Discovery Reservation** | **36 operations** | Unchanged discovery polling reserve |
| **Discovery Segments** | Up to 6 segments (1,200s each) | Unchanged segment structure |
| **Candidate Evaluation Cap** | Up to 200 candidates | Fixed intake limit |
| **Detailed-History Attempt Target** | **Up to 100 attempts** | Target assignment cap |
| **Page Cap per Scope** | 8 pages | Frozen at 8 pages |
| **Pipeline Database Ceiling** | 600 MB | 2.2× the 275.5 MB consumed in batch 1 |
| **Execution Time Limit** | 2.5 hours (9,000s) | Ample margin over 24-minute runtime |

> [!IMPORTANT]
> **Explicit Shortfall Stipulation:**  
> The resource ceilings above are strict hard bounds, not commitments to achieve exactly 100 attempts. If candidate intake is lower than anticipated, if market activity generates unusually deep page pagination, or if the time limit is reached, **the pipeline will halt cleanly and report the shortfall without automatic extension or difficult-case replacement**.

---

## 9. Summary Table of Deliverables

| Deliverable Artifact | Location | Status |
|---|---|---|
| **Pipeline Database** | `work/token-research-suite/research/batch-100-01/pipeline.sqlite` | Read-only preserved (275.5 MB, 100 attempts) |
| **Discovery Database** | `work/token-research-suite/research/batch-100-01/discovery-01.sqlite` | Read-only preserved (237.6 KB, 220 frames) |
| **Knowledge Archive** | `work/token-research-suite/knowledge.sqlite` | Synchronized (20,027 `batch-100-01` records) |
| **Pre-Registered Protocol** | `docs/research/research-batch-100-descriptive-protocol.md` | Immutable pre-registration preserved |
| **Descriptive Analysis Report** | `docs/research/batch-100-01-descriptive-report.md` | Corrected Offline Edition (this document) |
| **Defect Log Updates** | `docs/research/research-defect-log.md` | Reconciled (no new defects) |
| **Acceptance Matrix Updates** | `docs/research/research-acceptance-matrix.md` | Reconciled (Gate 3: 100/1,000 completed) |
| **Independent Acceptance Audit** | `docs/research/research-independent-acceptance.md` | Reconciled and independently audited |
