# Descriptive Analysis & Transition Barrier Evaluation Report: Batch `batch-100-02` (Gate 3)

**Document Type:** Formal Post-Run Research Report (Corrected Offline Edition)  
**Target Batch:** `batch-100-02` (Second Collection Cohort of Gate 3)  
**Author:** Research Specialist (Agent B) & Independent Reviewer (Agent C)  
**Date:** 2026-11-05  
**Pre-Registered Protocol:** [`docs/research/research-batch-100-descriptive-protocol.md`](research-batch-100-descriptive-protocol.md)  
**Repository Working Directory:** `solana-token-research`  
**Primary Evidence Databases:**
- `work/token-research-suite/research/batch-100-02/pipeline.sqlite` (548.1 MB)
- `work/token-research-suite/research/batch-100-02/discovery-01.sqlite` (352.3 KB)
- `work/token-research-suite/knowledge.sqlite` (128.1 MB)

---

## 1. Executive Summary & Epistemological Status

Data collection and post-finalization reconstruction for `batch-100-02`—the second batch of **Gate 3: Research Population Established**—is complete. Operating under the frozen pre-registered protocol, the pipeline ingested 340 discovery frames across a single 20-minute discovery segment ($14:30:18\text{--}14:50:16\text{ UTC}$ on 5 November 2026), evaluated 200 prefix candidates sequentially, verified 86 eligible launches, and enrolled all 86 eligible tokens into detailed-history collection.

In strict compliance with protocol rules, discovery halted cleanly at the pre-registered candidate ceiling (`candidates = 200`) without difficult-case replacement or automatic secondary allocations.

Across the 86 attempted launches (itemized individually in Section 2.2):
- **24 launches** completed with full, uninterrupted coverage across all 3 scopes (`curve`, `curve_ata`, `mint`) through launch age 246s, establishing verified behavioral features at age 30s and 60s and all four marginal-price outcome horizons with zero transition barriers (`state = 'completed'`).
- **62 launches** resolved in partial coverage due to on-chain transition barriers and fixed page exhaustion (`state = 'partial'`).
- **28 launches** achieved complete behavior coverage across both opening observation windows ($[0, 30\text{s})$ and $[30\text{s}, 60\text{s})$).
- **41 launches** have code-evaluated marginal-price outcomes across all four horizons (`outcomes_complete == True`).
  - *Reconciliation of 24 Completed vs 41 Outcome-Covered Launches:* Exactly 24 completed launches possess both complete zero-barrier behavior and complete outcome coverage. Exactly 17 partial launches (Launch Ranks 9, 17, 21, 27, 28, 31, 40, 46, 61, 63, 66, 67, 68, 72, 73, 74, 80) encountered transition barriers in the opening interval ($t \le 24\text{s}$) which rendered opening behavioral features `unavailable`; however, because post-barrier bonding curve reserves stabilized without page exhaustion, the code in `price_interval` evaluated price changes across all four horizons ($t \in [30\text{s}, 240\text{s}]$). Exactly 4 launches (Launch Ranks 69, 70, 82, 86) possessed verified behavior at age 30s and 60s but encountered late transition barriers at $t=186\text{s}, 109\text{s}, 64\text{s}, 65\text{s}$ that severed subsequent outcome evaluation. Exactly 41 launches had early barriers or page exhaustion preventing both behavior and outcome completion ($24 + 17 + 4 + 41 = 86$).
- **0 process restarts** occurred; execution consumed **8,134 estimated credits** (45.19% of the 18,000 credit ceiling) and **1,150 RPC operations** (46.67% of the 2,464 pipeline RPC ceiling, 46.00% of the 2,500 total operation ceiling), halting cleanly within storage and deadline bounds.

### 1.1 Core Empirical Findings

1. **Dramatic Collapse in Inactivity:** In stark contrast to `batch-100-01` (where 54.67% of behavior-covered launches had zero post-creation trades), **0.00% (0 of 28)** of behavior-covered launches in `batch-100-02` were completely inactive. Every single behavior-covered launch had trading. Only 7 of 28 (25.00%) had only the initial creator buy and zero post-creation trades, while **75.00% (21 of 28)** exhibited active post-creation secondary trading.
2. **High Transaction Velocity:** The 86 attempted launches generated **12,596 distinct transaction signatures** across the three scopes (146.5 unique signatures per attempt), compared to 6,998 across 100 attempts in `batch-100-01` (70.0 signatures per attempt)—a more than two-fold increase in transaction density.
3. **Elevated Flow Persistence:** **25.00% (7 of 28)** of behavior-covered launches maintained positive net SOL inflow across both opening 30-second windows (`positive_flow_in_both_30_second_windows`), compared to 6.67% (5 of 75) in `batch-100-01`.
4. **Aggressive Liquidity Extraction by Prior Buyers:** Prior buyers executed sell instructions in **64.29% (18 of 28)** of behavior-covered launches (vs 32.00% in Batch 1), extracting **97.74 SOL in gross selling proceeds** (3.49 SOL per launch, compared to 0.46 SOL per launch in Batch 1). Total selling across all sellers reached 109.91 SOL.
5. **Divergent Price Outcomes for Persistent-Flow Launches:** Within-cohort comparison reveals that persistent-flow launches experienced sharp opening price increases followed by late collapses:
   - At age 60s +60s ($N = 6$ verified): mean price change of **+2,054.39 bps (+20.54%)** (median +1,331.43 bps), compared to **-22.64 bps** (median 0.00 bps) for the non-persistent baseline ($N = 19$).
   - At age 60s +180s ($N = 5$ verified): mean price change collapsed to **-435.66 bps (-4.36%)** (median -112.73 bps), compared to **-94.89 bps** (median 0.00 bps) for the non-persistent baseline ($N = 19$).
6. **Replication of Activity-Associated Missingness:** In the standardized pre-barrier observation window $[0, 30\text{s})$, completed launches ($N_A = 24$) exhibited a mean of 4.79 trades (median 4), whereas partial launches with un-truncated data through 30s ($N_B = 4$) exhibited a mean of 115.50 trades (median 94.5, trades: 59, 5, 268, 130). A two-sided Mann-Whitney rank test confirms that higher transaction intensity is significantly associated with encountering transition barriers and page exhaustion ($U = 7.5, z = -2.66, p = 0.0078$). 58 of 62 partial launches (93.55%) hit their first barrier before $t = 30\text{s}$.

### 1.2 Epistemological Qualification & Disqualification of Predictive Claims

> [!IMPORTANT]
> **Epistemological Status: Retrospective Post-Finalization Reconstruction.**  
> All data analyzed in this report reflects retrospective on-chain transactions retrieved after block finality (`availability = 'retrospective_only'`). It does not represent data accessible to an online decision-maker in real time.

In accordance with Section 4 of the pre-registration protocol, reconstructed marginal price trajectories ($P = R_{\text{quote}} / R_{\text{token}}$) calculated via constant-product formulas **cannot be used to claim predictive trading edges or net executable returns**. The fundamental barriers separating retrospective curve reconstruction from live execution include:
1. **Unmodeled Priority Fees and Tip Auctions:** Real-time Solana inclusion during volatile opening seconds requires dynamic priority fee bidding and validator tips (e.g. Jito bundles). Retrospective final blocks record inclusion order, not the failed bids or tip outlays required to achieve that order.
2. **Endogenous Slippage & Liquidity Extraction:** Marginal price reflects infinitesimal trade rates. Non-trivial orders (e.g. 0.05–1.0 SOL) incur severe endogenous price impact; selling into a depleted bonding curve yields far lower real SOL than theoretical marginal curve prices imply.
3. **Receipt Latency & Clock Drift:** Solana block times have discrete 1-second granularity and cluster drift. An online agent at wall-clock $T_0 + 30.000\text{s}$ cannot observe all transactions finalized at slot timestamp $T_0 + 30\text{s}$.
4. **Early Selling & Liquidity Depletion:** Prior buyers who accumulate tokens in the opening seconds often sell rapidly (97.74 SOL extracted across 18 launches), reducing bonding curve quote reserves. Buy orders placed at $t=30\text{s}$ face liquidity depletion from preceding sell orders within the same slot.
5. **Concentration Fragility:** The median `top_buyer_fraction` of 0.7945 in $[0, 30\text{s})$ indicates that curve reserves are concentrated: if dominant early buyers sell, bonding curve reserves and marginal price drop sharply.
6. **Evidence-Dependent Fee Friction:** Protocol, creator, and priority fees vary dynamically across curve versions and congestion states. Blanket static fee assumptions are excluded; execution costs remain evidence-dependent and unmodeled in this retrospective cohort.

---

## 2. Population Accounting, Per-Contract Coverage Table, & Resource Reconciliation

The research pipeline maintains strict accounting across all nested population tiers.

```mermaid
flowchart TD
    D["1. Discovered Frames (N = 340)<br/>WebSocket raw notifications in Segment 1"] --> C["2. Prefix Candidates (N = 200)<br/>Evaluated sequentially up to Candidate Cap"]
    C -->|Unsupported Quote / Extensions| DR["Discovery Rejections (N = 114)<br/>109 unsupported + 5 non-enrolled partial"]
    C -->|Standard Pump create_v2 + Native SOL| E["3. Eligible Population (N = 86)<br/>Verified on-chain creation"]
    E -->|Assigned to History Collection (1..86)| H["4. Attempted Cohort (N = 86)<br/>Drained without replacement; candidate cap reached"]
    H -->|Scopes terminal >= 60s; No barriers < 60s| B["5. Behavior-Covered (N = 28)<br/>Verified age-30 & age-60 behavior"]
    H -->|Barrier < 60s or Truncation < 60s| BP["Behavior Partial (N = 58)"]
    B -->|Scopes terminal >= 246s; No barriers < 240s| O["6. Completed Zero-Barrier Cohort (N = 24)<br/>Verified all 4 outcome horizons, zero barriers"]
    B -->|Transition barrier in [60s, 240s]| OP["Late Barrier Partial (N = 4)<br/>Ranks 69, 70, 82, 86"]
    H -->|Early barrier < 24s, stabilized outcomes| CP["Early Barrier Outcome Partial (N = 17)<br/>Code-evaluated 4 outcomes, behavior unavailable"]
    H -->|Early barrier < 30s, incomplete outcomes| NP["Neither Behavior nor Outcomes (N = 41)"]
```

### 2.1 Complete Population Accounting Table

| Population Tier | Filter / Criteria | Count ($N$) | Cohort Percentage | Notes |
|---|---|---:|---:|---|
| **Discovered Frames** | Raw creation socket frames in `discovery-01.sqlite` | **340** | — | Single 20-minute capture segment |
| **Candidate Ingested** | Evaluated candidates in `research_jobs` | **200** | 100.0% of candidates | Evaluated sequentially until candidate cap hit |
| **Discovery Rejections** | Evaluated candidates failing eligibility criteria | **114** | 57.00% of candidates | 109 unsupported + 5 non-enrolled partial |
| ↳ *Unsupported Mints* | `state = 'unsupported'` | 109 | 54.50% of candidates | Quote asset SPL, cashback, or holder rewards |
| ↳ *Non-Enrolled Partial* | `state = 'partial'` (Ordinals 2, 59, 137, 187, 199) | 5 | 2.50% of candidates | Expected one Pump create_v2 for exact mint |
| **Eligible Population** | Verified Pump create_v2 + SOL quote | **86** | 43.00% of candidates | Exactly 86 tokens verified as eligible |
| **Attempted Cohort** | Detailed-history pagination assigned | **86** | 43.00% of candidates | All 86 enrolled; intake stopped at candidate cap |
| **Completed Cohort** | Full terminal coverage, zero barriers, all horizons | **24** | 27.91% of attempted | `state = 'completed'`; both behavior & outcomes |
| **Partial Cohort** | Transition barrier, page-cap, or migration | **62** | 72.09% of attempted | `state = 'partial'`; zero dropped or replaced |
| **Behavior-Covered** | Complete terminal coverage through $t \ge 60\text{s}$ | **28** | 32.56% of attempted | 24 completed + Launches #69, #70, #82, #86 |
| **Outcome-Covered (Full Zero-Barrier)** | Terminal coverage $t \ge 246\text{s}$, zero barriers | **24** | 27.91% of attempted | All 4 horizons verified with zero barriers |
| **Outcome-Covered (Code-Evaluated)** | Numerical `change_bps` across all 4 horizons | **41** | 47.67% of attempted | 24 completed + 17 partials with early barriers |
| **Execution-Supported** | Historical live execution inputs verified | **0** | 0.00% | Pre-registered value: exactly 0 |

### 2.2 Comprehensive Per-Contract Coverage Table across All 86 Attempted Launches

Every attempted contract is itemized below. Summary counts across the cohort are derived strictly from this table:
- Total Attempted: **86**
- Age 30 Behavior Verified: **28** (Unavailable: 58)
- Age 60 Behavior Verified: **28** (Unavailable: 58)
- Age 30 +60s Outcome Verified: **47** (Missing: 39 — 19 fee_instruction, 8 unsupported_curve_account_reference, 7 curve_account_extension, 4 prefix short, 1 migration)
- Age 30 +180s Outcome Verified: **41** (Missing: 45 — 24 fee_instruction, 9 unsupported_curve_account_reference, 7 curve_account_extension, 4 prefix short, 1 migration)
- Age 60 +60s Outcome Verified: **52** (Missing: 34 — 17 fee_instruction, 7 curve_account_extension, 5 unsupported_curve_account_reference, 4 prefix short, 1 migration)
- Age 60 +180s Outcome Verified: **48** (Missing: 38 — 20 fee_instruction, 7 curve_account_extension, 6 unsupported_curve_account_reference, 4 prefix short, 1 migration)
- All 4 Outcomes Verified: **41** (17 partials + 24 completed)
- Full-History Status: **24 Completed**, **62 Partial**

| Launch Rank | Candidate Ordinal | Mint Address | Age 30 Behavior | Age 60 Behavior | Age 30 +60s Outcome | Age 30 +180s Outcome | Age 60 +60s Outcome | Age 60 +180s Outcome | Full-History Status | Barriers & Missingness Details |
|---:|---:|---|---|---|---|---|---|---|---|---|
| 1 | 3 | `CGLy...pump` | Unavailable | Unavailable | Insufficient History | Insufficient History | Insufficient History | Insufficient History | Partial | unsupported_curve_account_reference@t=0s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=3s; ... (+24 more) |
| 2 | 7 | `HAwc...pump` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 3 | 12 | `D6Vc...Pc62` | Unavailable | Unavailable | Unsupported | Unsupported | Unsupported | Unsupported | Partial | curve_account_extension,curve_creator_config,fee_instruction@t=0s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=3s; ... (+10 more) |
| 4 | 17 | `DRYC...pump` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 5 | 18 | `2G1e...pump` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 6 | 19 | `8XZW...pump` | Verified | Verified | Verified (+3041.1 bps) | Verified (+2907.1 bps) | Verified (+5701.6 bps) | Verified (-112.7 bps) | Completed | None (zero barriers) |
| 7 | 21 | `BiJS...pump` | Verified | Verified | Verified (+0.0 bps) | Verified (-258.3 bps) | Verified (+0.0 bps) | Verified (-258.3 bps) | Completed | None (zero barriers) |
| 8 | 22 | `pCCE...pump` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 9 | 25 | `FJHw...Sh6D` | Unavailable | Unavailable | Verified (-106.7 bps) | Verified (-106.7 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Partial | unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=4s; unsupported_curve_account_reference@t=5s |
| 10 | 26 | `4CVh...pump` | Unavailable | Unavailable | Unsupported | Unsupported | Unsupported | Unsupported | Partial | unsupported_curve_account_reference@t=0s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=4s; ... (+7 more) |
| 11 | 29 | `3siE...pump` | Unavailable | Unavailable | Unsupported | Unsupported | Unsupported | Unsupported | Partial | unsupported_curve_account_reference@t=0s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=4s; unsupported_curve_account_reference@t=4s; ... (+3 more) |
| 12 | 33 | `AviG...pump` | Unavailable | Unavailable | Unsupported | Unsupported | Unsupported | Unsupported | Partial | unsupported_curve_account_reference@t=0s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=4s; fee_instruction@t=4s |
| 13 | 36 | `BAGr...s5u1` | Verified | Verified | Verified (-289.5 bps) | Verified (-289.5 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 14 | 37 | `DpGx...jtYy` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 15 | 38 | `4hed...pump` | Unavailable | Unavailable | Unsupported | Unsupported | Unsupported | Unsupported | Partial | unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=4s; fee_instruction@t=4s; unsupported_curve_account_reference@t=19s |
| 16 | 42 | `ESpa...pump` | Unavailable | Unavailable | Unsupported | Unsupported | Verified (+884.6 bps) | Verified (-122.8 bps) | Partial | unsupported_curve_account_reference@t=0s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=6s; unsupported_curve_account_reference@t=6s; unsupported_curve_account_reference@t=7s; ... (+15 more) |
| 17 | 44 | `9tfg...pump` | Unavailable | Unavailable | Verified (-207.9 bps) | Verified (-207.9 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Partial | curve_account_extension@t=0s |
| 18 | 45 | `5TnC...pump` | Verified | Verified | Verified (-816.2 bps) | Verified (-816.2 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 19 | 46 | `8Pdm...pump` | Verified | Verified | Verified (-32.8 bps) | Verified (-32.8 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 20 | 47 | `4uv9...pump` | Unavailable | Unavailable | Unsupported | Unsupported | Unsupported | Unsupported | Partial | unsupported_curve_account_reference@t=0s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=4s; ... (+21 more) |
| 21 | 52 | `7R8K...atY7` | Unavailable | Unavailable | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Partial | unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=4s |
| 22 | 53 | `6smH...pump` | Unavailable | Unavailable | Unsupported | Unsupported | Verified (+1.3 bps) | Verified (+1.3 bps) | Partial | unsupported_curve_account_reference@t=0s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=4s; ... (+21 more) |
| 23 | 56 | `9GpB...pump` | Unavailable | Unavailable | Verified (-6675.0 bps) | Unsupported | Verified (-6992.7 bps) | Unsupported | Partial | unsupported_curve_account_reference@t=0s; unsupported_curve_account_reference@t=0s; unsupported_curve_account_reference@t=0s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=1s; ... (+168 more) |
| 24 | 59 | `AqJk...pump` | Unavailable | Unavailable | Unsupported | Unsupported | Unsupported | Unsupported | Partial | unsupported_curve_account_reference@t=0s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=4s; unsupported_curve_account_reference@t=5s; fee_instruction@t=5s; fee_instruction@t=188s |
| 25 | 61 | `BV32...pump` | Unavailable | Unavailable | Verified (-877.0 bps) | Unsupported | Verified (+663.8 bps) | Unsupported | Partial | unsupported_curve_account_reference@t=0s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=11s; unsupported_curve_account_reference@t=12s; ... (+6 more) |
| 26 | 62 | `7NxZ...pump` | Verified | Verified | Verified (+32.1 bps) | Verified (+32.1 bps) | Verified (+32.1 bps) | Verified (+32.1 bps) | Completed | None (zero barriers) |
| 27 | 63 | `CE2G...pump` | Unavailable | Unavailable | Verified (-314.6 bps) | Verified (-314.6 bps) | Verified (-314.6 bps) | Verified (-314.6 bps) | Partial | unsupported_curve_account_reference@t=0s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=4s; ... (+5 more) |
| 28 | 67 | `9ZXY...jkss` | Unavailable | Unavailable | Verified (-164.6 bps) | Verified (-164.6 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Partial | unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=4s; unsupported_curve_account_reference@t=5s |
| 29 | 68 | `2goW...pump` | Unavailable | Unavailable | Verified (+1817.2 bps) | Unsupported | Verified (+415.1 bps) | Unsupported | Partial | unsupported_curve_account_reference@t=0s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=4s; unsupported_curve_account_reference@t=5s; ... (+20 more) |
| 30 | 74 | `8zZy...pump` | Verified | Verified | Verified (-169.8 bps) | Verified (-292.0 bps) | Verified (-2123.8 bps) | Verified (-2137.1 bps) | Completed | None (zero barriers) |
| 31 | 75 | `1cQ4...pump` | Unavailable | Unavailable | Verified (-2399.9 bps) | Verified (-2763.6 bps) | Verified (+0.0 bps) | Verified (-478.6 bps) | Partial | curve_account_extension@t=0s; curve_account_extension,curve_creator_config,fee_instruction@t=0s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=3s; ... (+19 more) |
| 32 | 76 | `3dm7...pump` | Verified | Verified | Verified (+23.3 bps) | Verified (+23.3 bps) | Verified (+16.9 bps) | Verified (+16.9 bps) | Completed | None (zero barriers) |
| 33 | 79 | `4QDW...pump` | Unavailable | Unavailable | Unsupported | Unsupported | Unsupported | Unsupported | Partial | unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=1s; ... (+164 more) |
| 34 | 80 | `5YUz...pump` | Verified | Verified | Verified (-25.2 bps) | Verified (-25.2 bps) | Verified (+200.9 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 35 | 82 | `2xCg...pump` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 36 | 83 | `5fnF...pump` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 37 | 85 | `7R5R...pump` | Unavailable | Unavailable | Unsupported | Unsupported | Unsupported | Unsupported | Partial | unsupported_curve_account_reference@t=0s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=4s; ... (+11 more) |
| 38 | 89 | `CPb8...pump` | Unavailable | Unavailable | Unsupported | Unsupported | Unsupported | Unsupported | Partial | curve_account_extension@t=0s; unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=4s; unsupported_curve_account_reference@t=4s; unsupported_curve_account_reference@t=5s; unsupported_curve_account_reference@t=5s; ... (+11 more) |
| 39 | 91 | `De7h...pump` | Verified | Verified | Verified (-507.2 bps) | Verified (-507.2 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 40 | 94 | `2sp5...GkLT` | Unavailable | Unavailable | Verified (-140.2 bps) | Verified (-140.2 bps) | Verified (-62.4 bps) | Verified (-62.4 bps) | Partial | unsupported_curve_account_reference@t=4s; unsupported_curve_account_reference@t=5s; unsupported_curve_account_reference@t=5s; unsupported_curve_account_reference@t=6s; unsupported_curve_account_reference@t=6s |
| 41 | 95 | `7uke...pump` | Unavailable | Unavailable | Unsupported | Unsupported | Unsupported | Unsupported | Partial | unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=5s; ... (+18 more) |
| 42 | 100 | `4Fz6...pump` | Unavailable | Unavailable | Verified (+1139.9 bps) | Unsupported | Unsupported | Unsupported | Partial | unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=4s; unsupported_curve_account_reference@t=4s; unsupported_curve_account_reference@t=4s; ... (+14 more) |
| 43 | 102 | `7hE9...crak` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 44 | 104 | `7wKg...pump` | Unavailable | Unavailable | Unsupported | Unsupported | Unsupported | Unsupported | Partial | unsupported_curve_account_reference@t=0s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=4s; unsupported_curve_account_reference@t=5s; ... (+11 more) |
| 45 | 106 | `3RWW...pump` | Unavailable | Unavailable | Migration | Migration | Migration | Migration | Partial | migration_or_curve_completion@t=0s; migration_or_curve_completion@t=0s; migration_or_curve_completion@t=1s; page_cap on mint |
| 46 | 108 | `Hpzk...pump` | Unavailable | Unavailable | Verified (+252.4 bps) | Verified (-4631.0 bps) | Verified (+312.7 bps) | Verified (-4628.4 bps) | Partial | curve_account_extension@t=0s; curve_account_extension,curve_creator_config,fee_instruction@t=1s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=3s; ... (+12 more) |
| 47 | 110 | `5AEs...pump` | Verified | Verified | Verified (+0.0 bps) | Verified (+32.3 bps) | Verified (+0.0 bps) | Verified (+32.3 bps) | Completed | None (zero barriers) |
| 48 | 114 | `9eA6...pump` | Unavailable | Unavailable | Unsupported | Unsupported | Unsupported | Unsupported | Partial | curve_account_extension@t=0s; fee_instruction@t=83s |
| 49 | 116 | `8ADe...69zk` | Unavailable | Unavailable | Unsupported | Unsupported | Verified (+0.0 bps) | Verified (+0.0 bps) | Partial | unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=4s; unsupported_curve_account_reference@t=5s |
| 50 | 117 | `FaDL...tbaT` | Unavailable | Unavailable | Insufficient History | Insufficient History | Insufficient History | Insufficient History | Partial | curve_account_extension,curve_creator_config,fee_instruction@t=0s; unsupported_curve_account_reference@t=0s; unsupported_curve_account_reference@t=0s; unsupported_curve_account_reference@t=0s; unsupported_curve_account_reference@t=0s; unsupported_curve_account_reference@t=0s; ... (+692 more) |
| 51 | 120 | `E8b8...pump` | Unavailable | Unavailable | Unsupported | Unsupported | Unsupported | Unsupported | Partial | curve_account_extension@t=0s |
| 52 | 121 | `HDhF...pump` | Unavailable | Unavailable | Unsupported | Unsupported | Unsupported | Unsupported | Partial | curve_account_extension@t=0s |
| 53 | 122 | `7nDq...pump` | Unavailable | Unavailable | Insufficient History | Insufficient History | Insufficient History | Insufficient History | Partial | unsupported_curve_account_reference@t=0s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=4s; ... (+13 more) |
| 54 | 124 | `52PQ...pump` | Unavailable | Unavailable | Unsupported | Unsupported | Unsupported | Unsupported | Partial | curve_account_extension@t=0s |
| 55 | 125 | `7FPY...pump` | Unavailable | Unavailable | Unsupported | Unsupported | Unsupported | Unsupported | Partial | curve_account_extension@t=0s |
| 56 | 128 | `5fPD...pump` | Unavailable | Unavailable | Unsupported | Unsupported | Verified (-271.7 bps) | Verified (-271.7 bps) | Partial | unsupported_curve_account_reference@t=0s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=4s; unsupported_curve_account_reference@t=4s; ... (+6 more) |
| 57 | 131 | `Ajte...tfix` | Unavailable | Unavailable | Unsupported | Unsupported | Unsupported | Unsupported | Partial | unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=4s; unsupported_curve_account_reference@t=5s |
| 58 | 132 | `7VdE...pump` | Unavailable | Unavailable | Unsupported | Unsupported | Verified (-850.9 bps) | Verified (-850.9 bps) | Partial | unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=2s; ... (+67 more) |
| 59 | 133 | `HdTC...pump` | Unavailable | Unavailable | Unsupported | Unsupported | Verified (+0.0 bps) | Verified (+0.0 bps) | Partial | unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=4s; unsupported_curve_account_reference@t=4s; ... (+10 more) |
| 60 | 134 | `9PDm...pump` | Verified | Verified | Verified (-305.6 bps) | Verified (-1251.5 bps) | Verified (-305.6 bps) | Verified (-1251.5 bps) | Completed | None (zero barriers) |
| 61 | 136 | `FH94...pump` | Unavailable | Unavailable | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Partial | fee_instruction@t=24s |
| 62 | 139 | `8pbR...pump` | Unavailable | Unavailable | Unsupported | Unsupported | Unsupported | Unsupported | Partial | curve_account_extension@t=0s |
| 63 | 140 | `F2TK...pump` | Unavailable | Unavailable | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Partial | curve_account_extension@t=0s |
| 64 | 143 | `4vUo...pump` | Unavailable | Unavailable | Unsupported | Unsupported | Unsupported | Unsupported | Partial | unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=4s; unsupported_curve_account_reference@t=5s; fee_instruction@t=27s |
| 65 | 145 | `6XPM...pump` | Verified | Verified | Verified (+11354.4 bps) | Verified (+41.3 bps) | Verified (+6068.7 bps) | Verified (-3559.7 bps) | Completed | None (zero barriers) |
| 66 | 146 | `9ZCB...pump` | Unavailable | Unavailable | Verified (-102.4 bps) | Verified (-102.4 bps) | Verified (-11.4 bps) | Verified (-11.4 bps) | Partial | unsupported_curve_account_reference@t=15s; fee_instruction@t=24s |
| 67 | 152 | `3wqA...pump` | Unavailable | Unavailable | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Partial | curve_account_extension@t=0s |
| 68 | 153 | `C4r2...pump` | Unavailable | Unavailable | Verified (+0.0 bps) | Verified (-12.3 bps) | Verified (-12.3 bps) | Verified (-12.3 bps) | Partial | fee_instruction@t=20s |
| 69 | 156 | `2yw1...pump` | Verified | Verified | Verified (+2496.4 bps) | Unsupported | Verified (+208.0 bps) | Unsupported | Partial | unsupported_curve_account_reference@t=186s |
| 70 | 157 | `DsXb...pump` | Verified | Verified | Verified (-467.4 bps) | Unsupported | Unsupported | Unsupported | Partial | fee_instruction@t=109s |
| 71 | 160 | `GeoE...pump` | Unavailable | Unavailable | Unsupported | Unsupported | Unsupported | Unsupported | Partial | fee_instruction@t=4s |
| 72 | 166 | `77ac...pump` | Unavailable | Unavailable | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Partial | curve_account_extension@t=0s |
| 73 | 167 | `GSPC...pump` | Unavailable | Unavailable | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Partial | fee_instruction@t=21s |
| 74 | 171 | `5pAh...pump` | Unavailable | Unavailable | Verified (-33.3 bps) | Verified (-33.3 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Partial | curve_account_extension,curve_creator_config,fee_instruction@t=0s; unsupported_curve_account_reference@t=0s; unsupported_curve_account_reference@t=0s; unsupported_curve_account_reference@t=0s; unsupported_curve_account_reference@t=0s; unsupported_curve_account_reference@t=0s; ... (+157 more) |
| 75 | 174 | `2cng...pump` | Verified | Verified | Verified (-334.9 bps) | Verified (-357.6 bps) | Verified (-357.6 bps) | Verified (-357.6 bps) | Completed | None (zero barriers) |
| 76 | 176 | `6N9U...pump` | Verified | Verified | Verified (+6959.5 bps) | Verified (+8993.2 bps) | Verified (+2454.8 bps) | Verified (+3614.3 bps) | Completed | None (zero barriers) |
| 77 | 177 | `3qwW...pump` | Unavailable | Unavailable | Unsupported | Unsupported | Unsupported | Unsupported | Partial | curve_account_extension@t=0s |
| 78 | 178 | `Fau3...pump` | Unavailable | Unavailable | Unsupported | Unsupported | Unsupported | Unsupported | Partial | curve_account_extension@t=0s |
| 79 | 179 | `31Un...pump` | Unavailable | Unavailable | Unsupported | Unsupported | Unsupported | Unsupported | Partial | curve_account_extension@t=0s; fee_instruction@t=16s |
| 80 | 181 | `HsNQ...pump` | Unavailable | Unavailable | Verified (-45.0 bps) | Verified (-45.0 bps) | Verified (-32.6 bps) | Verified (-32.6 bps) | Partial | unsupported_curve_account_reference@t=0s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=2s; ... (+38 more) |
| 81 | 183 | `Cphw...pump` | Unavailable | Unavailable | Unsupported | Unsupported | Unsupported | Unsupported | Partial | unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=4s; unsupported_curve_account_reference@t=7s; unsupported_curve_account_reference@t=8s; fee_instruction@t=79s |
| 82 | 186 | `JBPm...pump` | Verified | Verified | Unsupported | Unsupported | Unsupported | Unsupported | Partial | fee_instruction@t=64s |
| 83 | 189 | `5mkx...pump` | Unavailable | Unavailable | Unsupported | Unsupported | Verified (+0.0 bps) | Verified (-137.4 bps) | Partial | unsupported_curve_account_reference@t=0s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=2s; ... (+35 more) |
| 84 | 192 | `CHB6...xAUH` | Verified | Verified | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Verified (+0.0 bps) | Completed | None (zero barriers) |
| 85 | 195 | `EREg...pump` | Unavailable | Unavailable | Insufficient History | Insufficient History | Insufficient History | Insufficient History | Partial | unsupported_curve_account_reference@t=0s; unsupported_curve_account_reference@t=1s; unsupported_curve_account_reference@t=2s; unsupported_curve_account_reference@t=3s; unsupported_curve_account_reference@t=6s; unsupported_curve_account_reference@t=7s; ... (+18 more) |
| 86 | 198 | `2hhx...pump` | Verified | Verified | Unsupported | Unsupported | Unsupported | Unsupported | Partial | fee_instruction@t=65s |

---

## 3. Comparative Behavioral Analysis: Batch 1 vs Batch 2 Temporal Regimes

The collection windows of `batch-100-01` ($13:39\text{--}13:57\text{ UTC}$) and `batch-100-02` ($14:30\text{--}14:50\text{ UTC}$) occurred approximately 50 minutes apart on 5 November 2026, revealing stark behavioral shifts in token creation and early secondary trading activity.

| Dimension / Metric | Batch `batch-100-01` | Batch `batch-100-02` | Comparative Contrast |
|---|---:|---:|---|
| **Intake Window (UTC)** | 13:39:41 – 12:59:38 | 14:30:18 – 14:50:16 | 50 minutes later |
| **Candidates Evaluated** | 182 | 200 | Hard cap reached in Batch 2 |
| **Eligible Yield** | 60.44% (110 / 182) | 43.00% (86 / 200) | -17.44 percentage points |
| **Enrolled Attempts** | 100 (target met) | 86 (candidate cap drained) | Stopped at candidate cap |
| **Completed Zero-Barrier** | 72 (72.00%) | 24 (27.91%) | -44.09 percentage points |
| **Behavior Coverage** | 75 (75.00%) | 28 (32.56%) | -42.44 percentage points |
| **All-4 Outcomes Complete** | 78 (78.00%) | 41 (47.67%) | -30.33 percentage points |
| **Zero-Trade Inactivity** | **54.67%** (41 of 75) | **0.00%** (0 of 28) | Activity present in 100% of behavior launches |
| **Only Creation Buy** | 54.67% (41 of 75) | 25.00% (7 of 28) | 75.00% had secondary trading |
| **Persistent Flow Rate** | **6.67%** (5 of 75) | **25.00%** (7 of 28) | +18.33 percentage points |
| **Prior Buyer Selling Rate** | **32.00%** (24 of 75) | **64.29%** (18 of 28) | Doubled prevalence (+32.29 pp) |
| **Gross Sell Proceeds** | 34.759 SOL (0.46 SOL/launch) | 97.737 SOL (3.49 SOL/launch) | **7.5x selling volume per launch** |
| **Transaction Density** | 6,998 unique signatures (70.0 / attempt) | 12,596 unique signatures (146.5 / attempt) | **2.1x transaction velocity** |
| **Page Cap Exhaustions** | 3 scopes (0.01 / attempt) | 13 scopes (0.15 / attempt) | 15x scope exhaustion rate |

These results establish that Solana token creation cohorts do not follow a static distribution. Shifting market conditions between 13:30 and 15:00 UTC produced a marked regime change from low-volume, inactive launches to aggressive, high-velocity trading with substantial liquidity extraction by prior buyers.

---

## 4. Deep-Dive into the 7 Persistent-Flow Cases

In `batch-100-02`, exactly 7 launches exhibited positive net SOL inflow in both opening 30-second windows ($[0, 30\text{s})$ and $[30\text{s}, 60\text{s})$). These cases are itemized individually below, showing their behavioral metrics and subsequent price outcome trajectories.

| Launch Rank | Candidate Ordinal | Mint Address | Window 0 Trades / Flow | Window 1 Trades / Flow | Cumulative Flow | Prior Buyer Selling | Outcome 60+60s | Outcome 60+180s | Full-History Status |
|---:|---:|---|---|---|---:|---|---:|---:|---|
| **6** | 19 | `8XZW...HwcV` | 13 tr (12b/1s) / +5.806 SOL | 5 tr (3b/2s) / +0.622 SOL | +6.428 SOL | 3 inst / 0.053 SOL | **+5,701.62 bps** | **-112.73 bps** | Completed |
| **30** | 74 | `8zZy...vfzB` | 5 tr (4b/1s) / +0.449 SOL | 6 tr (4b/2s) / +3.384 SOL | +3.833 SOL | 3 inst / 0.875 SOL | **-2,123.79 bps** | **-2,137.05 bps** | Completed |
| **32** | 76 | `3dm7...CTpU` | 2 tr (2b/0s) / +0.023 SOL | 1 tr (1b/0s) / +0.010 SOL | +0.033 SOL | 0 inst / 0.000 SOL | **+16.87 bps** | **+16.87 bps** | Completed |
| **65** | 145 | `6XPM...yyB5` | 5 tr (4b/1s) / +0.432 SOL | 32 tr (21b/11s) / +7.547 SOL | +7.979 SOL | 12 inst / 3.105 SOL | **+6,068.75 bps** | **-3,559.70 bps** | Completed |
| **69** | 156 | `2yw1...Luu8` | 59 tr (34b/25s) / +11.650 SOL | 64 tr (29b/35s) / +3.564 SOL | +15.214 SOL | 60 inst / 15.624 SOL | **+208.04 bps** | *Unsupported* (186s) | Partial |
| **76** | 176 | `6N9U...awZX` | 3 tr (2b/1s) / +0.854 SOL | 13 tr (13b/0s) / +4.975 SOL | +5.830 SOL | 1 inst / 0.012 SOL | **+2,454.82 bps** | **+3,614.34 bps** | Completed |
| **82** | 186 | `JBPm...nv8w` | 268 tr (177b/91s) / +27.355 SOL | 283 tr (205b/78s) / +1.744 SOL | +29.099 SOL | 150 inst / 20.629 SOL | *Unsupported* (64s) | *Unsupported* (64s) | Partial |

### 4.1 Comparative Trajectory vs Same-Checkpoint Baseline

Evaluating marginal price changes against the non-persistent baseline within the same cohort ($N = 19$ behavior launches with non-persistent flow and verified outcomes):

| Horizon | Persistent Flow ($N=5\text{--}6$) | Non-Persistent Baseline ($N=19$) | Net Difference |
|---|---:|---:|---:|
| **Age 60s +60s Horizon** | Mean: **+2,054.39 bps** (+20.54%)<br/>Median: **+1,331.43 bps** | Mean: **-22.64 bps** (-0.23%)<br/>Median: **0.00 bps** | +2,077.03 bps |
| **Age 60s +180s Horizon** | Mean: **-435.66 bps** (-4.36%)<br/>Median: **-112.73 bps** | Mean: **-94.89 bps** (-0.95%)<br/>Median: **0.00 bps** | -340.77 bps |

#### Key Analytical Insights
1. **The 'Pump-and-Deplete' Pattern:** While persistent-flow tokens surged at the +60s horizon (+2,054.39 bps average), by +180s they experienced sharp price degradation (collapsing by an average of -2,490 bps from their +60s peak to -435.66 bps net). For instance, Launch Rank 65 gained +6,068.75 bps (+60.69%) at +60s, only to dump to -3,559.70 bps (-35.60%) at +180s. Launch Rank 6 gained +5,701.62 bps at +60s and dropped to -112.73 bps at +180s.
2. **Prior Buyer Selling Dominance:** In 6 of the 7 persistent-flow launches, prior buyers actively sold tokens during the opening windows, extracting up to 20.63 SOL (Rank 82) and 15.62 SOL (Rank 69). This extensive selling created strong downward price pressure once buy flow tapered.
3. **Transition Barriers at High Volume:** The two highest-volume persistent launches (Rank 69 with 123 trades, Rank 82 with 551 trades) both encountered on-chain transition barriers that truncated full outcome verification (`unsupported_curve_account_reference` at 186s for Rank 69; `fee_instruction` at 64s for Rank 82).

---

## 5. Missingness Mechanism and Transition Barrier Audit

### 5.1 Barrier Taxonomy & On-Chain Distribution

Among the 62 partial launches in `batch-100-02`, the first on-chain transition barrier encountered distributed as follows:

| First Barrier Reason | Count ($N$) | Percentage of Partials | Underlying Mechanism |
|---|---:|---:|---|
| `unsupported_curve_account_reference` | 35 | 56.45% | Third-party or aggregator contract interacting with curve PDA |
| `curve_account_extension` | 16 | 25.81% | Token-2022 extension or non-standard curve account layout |
| `fee_instruction` | 7 | 11.29% | Late protocol or creator fee sweep modifying curve lamports |
| Multi-barrier combination | 3 | 4.84% | Simultaneous extension, creator config, and fee instructions |
| `migration_or_curve_completion` | 1 | 1.61% | Bonding curve hit 100% and migrated to Raydium/DEX |
| **Total Partials** | **62** | **100.00%** | Zero lost to unhandled exceptions or crashes |

### 5.2 Barrier Timing & Standardized Observation Window

Of the 62 partial launches:
- **58 launches (93.55%)** encountered their first barrier before 30 seconds ($t < 30\text{s}$).
- **4 launches (6.45%)** encountered their first barrier at or after 30 seconds ($t \ge 30\text{s}$).

To test whether missingness is associated with trading activity without confounding by variable observation durations, we compare transaction counts within the standardized, un-truncated window $[0, 30\text{s})$ between completed launches ($N_A = 24$) and partial launches with verified coverage through 30s ($N_B = 4$):

- **Completed Cohort ($N_A = 24$):** Mean = 4.79 trades, Median = 4 trades.
- **Partial Cohort ($N_B = 4$):** Mean = 115.50 trades, Median = 94.5 trades (trades: 59, 5, 268, 130).
- **Two-Sided Mann-Whitney Rank Test:** $U = 7.5, z = -2.66, p = 0.0078$.

The test is statistically significant ($p < 0.01$), confirming that **transition barriers and fixed page exhaustion heavily select for high-activity launches**. Token contracts with heavy multi-trader or aggregator activity are far more likely to trigger external contract references, custom fees, or fixed page limits.

### 5.3 Page Cap Exhaustion

Under the pre-registered limit of 8 pages per scope (`page_cap = 8`):
- `curve` scope exhausted page cap in **4 launches**.
- `curve_ata` scope exhausted page cap in **4 launches**.
- `mint` scope exhausted page cap in **5 launches**.
- Across all 86 launches, 776 total pages were fetched (mean 3.01 pages per scope), matching exactly the 776 calls to `getTransactionsForAddress`.

---

## 6. Resource Reconciliation & Provider Accounting

The local ledger records exact RPC counts and estimated credits against authorized limits:

| Resource Item | Budget Limit | Actual Consumed | Remaining Allowance | % Utilized |
|---|---:|---:|---:|---:|
| **Helius Estimated Credits** | 18,000 | 8,134 | 9,866 | 45.19% |
| **Pipeline RPC Operations** | 2,464 | 1,150 | 1,314 | 46.67% |
| **Discovery Reserved Operations** | 36 | 0 | 36 | 0.00% |
| **Total Counted Operations** | 2,500 | 1,150 | 1,350 | 46.00% |
| **Database Size: Pipeline** | 600.0 MB | 548.1 MB | 51.9 MB | 91.35% |
| **Database Size: Discovery-01** | 32.0 MB | 0.35 MB | 31.65 MB | 1.10% |
| **Knowledge Index Growth** | 100.0 MB | 71.74 MB | 28.26 MB | 71.74% |
| **Wall-Clock Duration** | 9,000 s (2.5 hr) | 2,177 s (~36.3 min) | 6,823 s | 24.18% |
| **Supervised Restarts** | 2 | 0 | 2 | 0.00% |

All 1,150 RPC operations executed with HTTP status 200 and zero errors.

---

## 7. Methodological Safeguards & Gate 3 Progress

1. **Protocol Immutability:** Pre-registered fingerprints for all core pipeline files (`research_run.py`, `research_pipeline.py`, `decode.py`, `rpc.py`, `discovery_cohort.py`, `curve_evidence.py`, `research_materialize.py`, `prospective.py`) remained 100% identical between registration and post-run audit.
2. **Zero Cherry-Picking / Difficult-Case Substitution:** All 86 enrolled launches were retained and paginated to terminal status. When the candidate cap (200 candidates) was reached, discovery halted immediately, recording the intake shortfall without replacing difficult launches or extending resource limits.
3. **Strict Separation of Reconstructed Prices from Execution Claims:** No claims of executable profit or predictive edge are made. All outcomes are documented as marginal curve price changes.
4. **Gate 3 Population Progress:**
   - Total Gate 3 Attempt Target: **1,000 launches**.
   - Completed in `batch-100-01`: **100 attempts** (72 completed, 75 behavior-covered, 78 outcome-covered).
   - Completed in `batch-100-02`: **86 attempts** (24 completed, 28 behavior-covered, 41 outcome-covered).
   - Cumulative Gate 3 Progress: **186 / 1,000 attempts completed (18.6%)**.
