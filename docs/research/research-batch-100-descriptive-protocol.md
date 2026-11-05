# Pre-Registration Protocol: Descriptive Analysis & Transition Barrier Evaluation for Batch `batch-100-01` (Gate 3)

**Document Type:** Formal Pre-Registration Protocol (Registered Prior to Batch Collection)  
**Author:** Agent B (Research Agent / Descriptive Analysis and Barriers Specialist)  
**Target Batch:** `batch-100-01` (First 100 Detailed-History Attempts of Gate 3)  
**Target Population:** Up to 100 Consecutive Eligible Finalized Solana Token Launches on Pump.fun (within 200 candidate cap)  
**Date:** 2026-11-05  
**Status:** Pre-Registered Protocol  
**Repository Working Directory:** `solana-token-research`  
**Core Code Dependencies:**
- [`suite/research_materialize.py`](../../suite/research_materialize.py) (Feature extraction, candidate patterns, barrier evaluation, timeline reconstruction)
- [`suite/research_pipeline.py`](../../suite/research_pipeline.py) (Discovery intake, candidate verification, 3-scope pagination, bounded continuation)
- [`suite/curve_evidence.py`](../../suite/curve_evidence.py) (Sealevel affirmative read-only validation, mutating barrier enforcement, reserve delta verification)
- [`suite/prospective.py`](../../suite/prospective.py) (Descriptive participation, flow, concentration, and selling behavior summarization)
- [`suite/decode.py`](../../suite/decode.py) (Pump instruction parsing, fee sweep event decoding, migration classification)

---

## 1. Executive Summary & Pre-Registration Scope

Following the formal completion and independent verification of Gate 2 live operational checkout ([`operational-checkout-02`](research-independent-acceptance.md)), the Solana Token Research Suite enters **Gate 3: Research Population Established**. Gate 3 requires establishing an evidence-backed cohort of **1,000 detailed research attempts with verified coverage**, rather than merely logging unverified mint creation events.

In accordance with scale execution recommendations ([`docs/research/research-next-live-and-scale-proposal.md`](research-next-live-and-scale-proposal.md)), data collection for Gate 3 is executed in discrete, strictly bounded cohorts of 100 detailed-history attempts. This document establishes the **pre-registered descriptive analysis protocol and transition barrier evaluation framework for the first 100-attempt batch (`batch-100-01`) prior to the initiation of data collection**.

### Pre-Registration Commitments
To eliminate retrospective selection bias, post-hoc metric alteration, or selective survivor reporting:
1. **Immutable Feature Definitions:** All checkpoints ($t=30\text{s}$, $t=60\text{s}$), observation windows ($[0, 30\text{s})$, $[30\text{s}, 60\text{s})$), and mathematical formulas for participation, flow persistence, concentration, and selling behavior are frozen in advance.
2. **Fixed Intake Cap and Cohort Accounting:** The batch operates under a strict, immutable cap of evaluating at most 200 prefix candidates (`candidates = 200`) across at most 6 segments of 1,200s to attempt up to 100 eligible launches (`target = 100`). **Evaluating 200 candidates does not guarantee yielding 100 eligible launches.** If candidate eligibility yield (historically 41.7%–66.7%) results in fewer than 100 eligible launches, the cohort will proceed with the resulting actual eligible attempts ($N_{\text{attempted}} \le 100$). Any shortfall in attempted histories will be reported explicitly and honestly. Under no circumstances will candidate caps be expanded, discovery segments extended automatically, or difficult/failed cases replaced.
3. **Formal Barrier & Missingness Taxonomy:** Every coverage gap across attempted, behavior-covered, and outcome-covered populations will be attributed to specific instruction barriers, page exhaustion, or on-chain events.
4. **Epistemological Separation & Frozen Definitions:** Reconstructed retrospective constant-product price paths are strictly labeled as descriptive curve diagnostics and explicitly disqualified from establishing predictive edges or executable returns. Collection and outcome definitions for this batch remain strictly frozen; execution modeling is developed independently on an isolated integration branch.

---

## 2. Distinction of Populations & Baseline Comparison Architecture

To maintain absolute accounting integrity across the research pipeline, all reporting for `batch-100-01` must explicitly differentiate between the six nested population tiers:

```mermaid
flowchart TD
    D["1. Discovered Population (N_disc)<br/>All creation socket events"] --> C["2. Candidate Population (N_cand)<br/>Prefix candidates evaluated in receipt order"]
    C -->|Unsupported Quote / Extension / Mode| DR["Discovery-Rejected Population<br/>(Recorded with rejection reason)"]
    C -->|Verified Pump create_v2 + SOL Quote| E["3. Eligible Population<br/>Verified on-chain creation"]
    E -->|Assigned to History Collection| H["4. Detailed-History Attempts (N_attempted <= 100)<br/>Intake bounded by 200 candidates"]
    E -->|Observed After Target Reached| NE["Non-Enrolled Eligible Baseline<br/>Concurrent comparative control"]
    H -->|Scopes reach t=60s; No barriers < 60s| B["5. Behavior-Covered Population (N_beh)<br/>Verified age-30 & age-60 behavior"]
    H -->|Barrier < 60s or Truncation < 60s| BP["Behavior Partial / Incomplete"]
    B -->|Scopes reach t=246s; No barriers < 240s| O["6. Outcome-Covered Population (N_out)<br/>Verified +60s & +180s marginal outcomes"]
    B -->|Barrier in [60s, 240s] or Truncation < 246s| OP["Outcome Partial / Incomplete"]
    O -->|Requires historical execution inputs| X["7. Execution-Supported Population (N = 0)<br/>Currently unmodeled on-chain"]
```

### 2.1 Formal Population Definitions & Evidence Boundaries

1. **Discovered Population ($N_{\text{disc}}$):** All token mint creation frames received across the raw creation WebSocket feed during the operational segment. **These records are unverified external notifications; they contain zero on-chain proof and must NEVER be called "eligible".**
2. **Outside-Cap Discovery Population:** Frames received after the registered intake cap is reached (`dispatch = 'outside_registered_candidate_cap'`) or after discovery stops. These are recorded into `knowledge.sqlite` as unverified creation frames and are never queried via RPC.
3. **Candidate Population ($N_{\text{cand}} \le 200$):** The ordered sequence of candidate mints whose finalized creation transactions are queried for eligibility on-chain.
4. **Discovery-Rejected Population:** Evaluated candidates failing eligibility criteria, permanently logged with explicit terminal reasons (`unsupported` or `partial`):
   - Non-Pump program deployment or unknown instruction variants (`Expected one Pump create_v2 for exact mint`).
   - Pump "Mayhem" mode tokens.
   - Non-SOL quote mints (e.g., USDC or custom token quotes).
   - SPL Token-2022 mints with non-standard extensions (e.g., transfer fees, confidential transfers, cashback, holder reward hooks).
   - Creation transaction unconfirmed after maximum retry bound ($REQUEST\_ATTEMPTS = 2$).
5. **Eligible Population:** Discovered mints whose finalized on-chain creation transaction affirmatively verifies via RPC as a standard Pump `create_v2` launch quoting native SOL with standard SPL parameters (`info is not None`).
6. **Detailed-History Attempted Cohort ($N_{\text{attempted}} \le 100$, `batch-100-01`):** Up to the first 100 eligible mints in strict chronological receipt order assigned to durable 3-scope historical pagination (`curve`, `curve_ata`, `mint`) with finality watermark anchoring. If the 200 evaluated candidates yield fewer than 100 eligible launches, $N_{\text{attempted}} < 100$ is reported as a shortfall without automatic extension or replacement.
7. **Evaluated Non-Enrolled Candidates:** Candidates evaluated in `verify_candidate` whose creation is verified, but where `assigned >= target` (`state = 'unselected'`, `reason = 'history_assignment_target_reached'`). **Evidence limitation: These records contain ONLY creation transaction evidence (`identity`). They contain ZERO detailed history (`getTransactionsForAddress`), NO trade decodes, NO 30s/60s behavioral bins, and NO price outcomes.**
8. **Behavior-Covered Population ($N_{\text{beh}}$):** Attempted launches where all three scopes achieve terminal status spanning through launch age 60s, reserve reconstruction anchors without conflicts, and no transition barriers occur prior to age 60s.
9. **Outcome-Covered Population ($N_{\text{out}}$):** Attempted launches where all three scopes achieve terminal status spanning through the entire 246-second scan window (`END_AGE = 246s`), and no transition barriers occur prior to age 240s, verifying all four marginal-price outcome horizons.
10. **Execution-Supported Population:** Historical launches possessing verified execution inputs (mempool queue position, priority fee telemetry, compute unit limits, validator tip requirements, and usable bilateral reserves). **Pre-registered value: exactly 0.**

### 2.2 Comparison Baseline Architecture

> [!IMPORTANT]
> **Strict Separation of Baselines:**  
> Non-enrolled candidates contain only creation metadata ($t=0$); they do not possess transaction histories or behavioral features. Calling unverified candidates "eligible" is strictly prohibited.

To ensure rigorous comparisons without conflating creation-time discovery with post-creation behavior:

1. **Within-Cohort, Same-Checkpoint Comparisons (Behavioral Patterns & Outcomes):**
   - All descriptive evaluations of trading participation, flow persistence, concentration, selling behavior, and marginal price outcomes are evaluated **strictly within-cohort at identical checkpoints** (e.g., comparing accelerating vs decelerating flow cohorts within the attempted launches ($N_{\text{attempted}} \le 100$) at age 30s/60s, or comparing high vs low buyer concentration at age 60s).
   - Outcomes (+60s and +180s from age 30s and age 60s) are analyzed against within-cohort behavioral states measured at the exact corresponding checkpoint.
2. **Creation-Time Intake Baseline (Macro Intake Only):**
   - Evaluated non-enrolled candidates that possess verified on-chain creation `identity` (and only those with confirmed creation transactions) may be compared against the enrolled cohort **exclusively on creation-time characteristics**:
     - Distribution of creation slots and block times (temporal clustering).
     - Initial creation buy size (SOL lamports committed in creation transaction at $t=0$).
     - Creator address re-occurrence rate (creator multiplicity at launch).
   - This comparison tests whether the enrolled cohort exhibits intake selection bias relative to concurrent verified launches, without pretending that non-enrolled candidates have behavioral or outcome evidence.

---

## 3. Pre-Registered Descriptive Analysis Protocol

The descriptive analysis evaluates trading flow, actor participation, capital concentration, and selling patterns during the opening 60 seconds of token life.

### 3.1 Checkpoints and Observation Windows

All temporal metrics are anchored to the finalized creation block timestamp $T_0 = \text{chain\_time}$ established by the on-chain `CreateEvent`:
- **Age 30 Checkpoint ($t = 30\text{s}$):**
  - Evaluates Window 0: $[T_0, T_0 + 30\text{s})$, representing launch age $[0, 30\text{s})$.
- **Age 60 Checkpoint ($t = 60\text{s}$):**
  - Evaluates Window 1: $[T_0 + 30\text{s}, T_0 + 60\text{s})$, representing launch age $[30\text{s}, 60\text{s})$.
  - Evaluates Cumulative Total: $[T_0, T_0 + 60\text{s})$, representing launch age $[0, 60\text{s})$.

Every trade instruction $k$ is mapped to a relative age:
$$\text{age}_k = \text{block\_time}_k - T_0$$
Window bin assignment is given by integer division:
$$\text{bin}_k = \lfloor \text{age}_k / 30 \rfloor, \quad \text{for } 0 \le \text{age}_k < 60$$

### 3.2 Participation Metrics

For each discrete window $w \in \{[0, 30), [30, 60)\}$ and the cumulative window $[0, 60)$:
1. **Distinct Buyers ($N_{\text{buyers}}^{(w)}$):**
   $$N_{\text{buyers}}^{(w)} = \left| \{ a \mid \exists \, \text{trade } k \in w : \text{address}_k = a \land \text{kind}_k = \text{'buy'} \} \right|$$
2. **Non-Creator Buyers ($N_{\text{non-creator}}^{(w)}$):**
   $$N_{\text{non-creator}}^{(w)} = \left| \{ a \mid \exists \, \text{trade } k \in w : \text{address}_k = a \land \text{kind}_k = \text{'buy'} \land a \ne \text{creator} \} \right|$$
3. **Distinct Sellers ($N_{\text{sellers}}^{(w)}$):**
   $$N_{\text{sellers}}^{(w)} = \left| \{ a \mid \exists \, \text{trade } k \in w : \text{address}_k = a \land \text{kind}_k = \text{'sell'} \} \right|$$
4. **Transaction Counts:**
   - $\text{buys}^{(w)} = \sum_{k \in w} \mathbb{I}(\text{kind}_k = \text{'buy'})$
   - $\text{sells}^{(w)} = \sum_{k \in w} \mathbb{I}(\text{kind}_k = \text{'sell'})$
5. **Gross Lamport Volume:**
   - $\text{buy\_lamports}^{(w)} = \sum_{k \in w, \, \text{kind}_k = \text{'buy'}} \text{curve\_lamports}_k$
   - $\text{sell\_lamports}^{(w)} = \sum_{k \in w, \, \text{kind}_k = \text{'sell'}} \text{curve\_lamports}_k$
6. **Net Lamports Inflow:**
   $$\text{net\_lamports}^{(w)} = \text{buy\_lamports}^{(w)} - \text{sell\_lamports}^{(w)}$$
   $$\text{net\_lamports}^{(\text{total})} = \text{net\_lamports}^{([0, 30))} + \text{net\_lamports}^{([30, 60))}$$

### 3.3 Flow Persistence Metrics

Flow persistence examines whether opening capital commitment sustains across consecutive measurement intervals.

1. **Binary Candidate Pattern (`positive_flow_in_both_30_second_windows`):**
   $$\text{positive\_flow\_in\_both\_30\_second\_windows} = \left( \text{net\_lamports}^{([0, 30))} > 0 \right) \land \left( \text{net\_lamports}^{([30, 60))} > 0 \right)$$
   This binary indicator evaluates the core hypothesis explored in the pilot study.
2. **Lamport Flow Trajectory Classification:**
   Let $\Delta_{\text{flow}} = \text{net\_lamports}^{([30, 60))} - \text{net\_lamports}^{([0, 30))}$. Every behavior-covered launch will be assigned to exactly one mutually exclusive trajectory category:
   - **Type I: Accelerating Inflow:** $\text{net\_lamports}^{([0, 30))} > 0 \land \Delta_{\text{flow}} > 0$
   - **Type II: Decelerating Inflow:** $\text{net\_lamports}^{([0, 30))} > 0 \land 0 < \text{net\_lamports}^{([30, 60))} \le \text{net\_lamports}^{([0, 30))}$
   - **Type III: Exhaustion / Reversal:** $\text{net\_lamports}^{([0, 30))} > 0 \land \text{net\_lamports}^{([30, 60))} \le 0$
   - **Type IV: Negative / Flat Continuation:** $\text{net\_lamports}^{([0, 30))} \le 0$

### 3.4 Capital Concentration Metrics

Measures whether observed buy volume represents organic distributed demand or concentrated single-wallet accumulation.

1. **Top Buyer Fraction (`top_buyer_fraction`):**
   Let $V_{\text{buy}}(a, w)$ be the total buy lamports by address $a$ in window $w$.
   $$\text{top\_buyer\_fraction}^{(w)} = \begin{cases} \frac{\max_{a} V_{\text{buy}}(a, w)}{\sum_{a} V_{\text{buy}}(a, w)} & \text{if } \text{buy\_lamports}^{(w)} > 0 \\ \text{null} & \text{otherwise} \end{cases}$$
   Evaluated for $[0, 30\text{s})$, $[30\text{s}, 60\text{s})$, and cumulative $[0, 60\text{s})$.
2. **Creator Net Lamports & Position:**
   - $\text{creator\_net\_lamports}^{(w)} = \sum_{k \in w, \, \text{address}_k = \text{creator}} \text{curve\_lamports}_k \times (1 \text{ if buy else } -1)$
   - Total creator position at $t = 60\text{s}$:
     $$\text{creator\_net\_lamports}^{(\text{total})} = \text{creator\_net\_lamports}^{([0, 30))} + \text{creator\_net\_lamports}^{([30, 60))}$$
   - Creator opening buy fraction: Fraction of initial virtual token supply acquired by creator at transaction ordinal 0.

### 3.5 Selling Behavior & Rapid Flipper Metrics

Evaluates immediate exit pressure and dumping by early participants.

1. **Prior Buyer Sell Behavior (`prior_buyer_sell`):**
   A sell instruction by address $a$ at time $t$ is classified as `prior_buyer_sell` if address $a$ executed an affirmative `buy` instruction at any time $t' < t$ within the observation history.
   - $\text{instructions}_{\text{prior\_sell}}^{(w)}$: Total count of `prior_buyer_sell` instructions in window $w$.
   - $\text{addresses}_{\text{prior\_sell}}^{(w)}$: Number of distinct addresses executing prior-buyer sells.
   - $\text{lamports}_{\text{prior\_sell}}^{(w)}$: Total SOL lamports extracted from the bonding curve via prior-buyer sells.
2. **Creator Sell Events:**
   - Count of creator sell instructions in $[0, 60\text{s})$.
   - Ratio of creator lamports extracted to initial creation SOL commitment.

### 3.6 Summary Statistics & Reporting Format

All metrics across the attempted cohort ($N_{\text{attempted}} \le 100$) will be published in `docs/research/batch-100-01-descriptive-report.md` reporting:
- Mean, standard deviation, median, 25th percentile, 75th percentile, and interquartile range (IQR).
- Distribution histograms of `distinct_buyers`, `net_lamports`, `top_buyer_fraction`, and `prior_buyer_sell` lamports.
- Contingency table: Trajectory Type vs Outcome-Covered Gain/Loss status at $+60\text{s}$ and $+180\text{s}$.

---

## 4. Explicit Epistemological Labeling & Disqualification of Predictive/Executable Claims

To maintain scientific rigor and prevent misinterpretation, all artifacts generated for `batch-100-01` must carry explicit epistemological qualification.

### 4.1 Retrospective Historical Status

> [!IMPORTANT]
> **Epistemological Status: Retrospective Post-Finalization Reconstruction.**  
> The data collected in `batch-100-01` consists of retrospective on-chain transactions retrieved after block finality (`availability = 'retrospective_only'`). It does not represent real-time data received by an online agent at launch age 30s or 60s.

### 4.2 Why Retrospective Price Reconstruction Does NOT Establish an Executable Edge

Reconstructed marginal price trajectories ($P = R_{\text{quote}} / R_{\text{token}}$) calculated via constant-product formulas **cannot be used to infer predictive power or profitable trading strategies**. The fundamental barriers separating retrospective curve reconstruction from live execution include:

1. **Unmodeled Priority Fees and Tip Auctions:**
   - In live Solana trading, transaction inclusion and ordering during high-demand launch windows depend entirely on priority fee bidding (micro-lamports per Compute Unit) and direct Jito validator bundle tips.
   - Retrospective history shows final block transaction ordering; it does not record failed bids, rejected bundles, or the out-of-band tip expenses required to secure front-of-block execution.
2. **Endogenous Slippage and Liquidity Impact:**
   - Marginal curve price reflects the exchange rate for an infinitesimal trade. Any real trade of non-trivial size (e.g., 0.05 SOL to 1.0 SOL) moves the curve endogenously.
   - Selling into a bonding curve with low real SOL reserves causes severe downward price impact not reflected in marginal price indices.
3. **Receipt Latency and Discrete Block Time Granularity:**
   - Solana block timestamps have discrete 1-second resolution and frequently exhibit clock drift relative to true UTC wall-clock time.
   - In an online trading environment, network transport jitter, RPC websocket buffering, and block commitment delays prevent an agent from observing transactions at exact chain timestamp $T_0 + 30.000\text{s}$. A decision evaluated retrospectively at $t=30\text{s}$ incorporates data that may not have been physically accessible in real time.
4. **Adverse Selection and Execution Race Conditions:**
   - The presence of rapid flippers (`prior_buyer_sell`) means that a live buy order placed at $t=30\text{s}$ faces adverse selection: the trader is routinely front-run by snipers or back-run by dumping creators.
5. **Holder Concentration and Illiquid Exit Collapses:**
   - High paper price gains frequently coincide with extreme concentration (`top_buyer_fraction` $> 0.50$). If the top buyer or creator sells, the bonding curve price collapses immediately, rendering retrospective "peak gains" entirely unexecutable.
6. **Evidence-Dependent Execution & Fee Friction:**
   - Fee structures on Solana are dynamic and contract-specific: protocol fees, creator fees, referral/buyback shares, priority fees, and token account rent exemptions vary across curve versions, deployment epochs, creator settings, and cluster congestion states.
   - Universal fee percentages (such as assuming static 1.0% protocol + 1.0% creator fees) or blanket static thresholds (e.g. claiming all gains below 4% are net-negative) are excluded from outcome interpretation.
   - Retrospective marginal curve reconstruction evaluates theoretical constant-product state ($P = R_{\text{quote}} / R_{\text{token}}$). Achievable net returns require separate, empirical execution evidence (such as exact fee config snapshots, priority fee bidding data, compute unit consumption, and account setup costs) that remains unmodeled in this retrospective batch. Execution costs remain evidence-dependent and separate.

---

## 5. Transition Barriers & Missingness Accounting Framework

Missing coverage in token launch research is rarely missing at random. High trading activity, rapid migrations, and complex multi-program contract interactions frequently trigger execution barriers or exhaust query caps. `batch-100-01` establishes a strict missingness accounting protocol.

### 5.1 Strict Preservation Principle

> [!CAUTION]
> **Zero Replacement Policy:** Under no circumstances will a failed, partial, or capped launch be dropped, omitted, or replaced with an additional launch. The attempted launches in `batch-100-01` ($N_{\text{attempted}} \le 100$) form an immutable, chronological research cohort. Every partial case must be accounted for with complete on-chain evidence.

### 5.2 Three-Tier Coverage Classification

Coverage across the attempted launches ($N_{\text{attempted}} \le 100$) will be classified into three formal tiers:

| Population Tier | Membership Criteria | Target / Baseline in `batch-100-01` |
|---|---|---|
| **Tier 1: Detailed-History Attempts** | Up to 100 eligible launches ($N_{\text{attempted}} \le 100$) assigned to durable 3-scope pagination | Target of up to 100 ($N_{\text{attempted}} \le 100$; intake capped at 200 candidates; shortfalls reported without replacement) |
| **Tier 2: Behavior-Covered Launches** | Terminal pagination through $t \ge 60\text{s}$; valid creation anchor; zero barriers before $t = 60\text{s}$ | Sensitivity baseline (est. 85–95% of attempted) |
| **Tier 3: Outcome-Covered Launches** | Terminal pagination through $t \ge 246\text{s}$; zero barriers before $t = 240\text{s}$; all 4 horizons reconstructed | Sensitivity baseline (est. 65–80% of attempted) |

### 5.3 Transition Barrier Taxonomy

Every transition barrier encountered during reserve reconstruction in `suite/curve_evidence.py` is logged with signature, instruction index, and age:

```mermaid
flowchart LR
    Tx["Historical Transaction"] --> Dec["decode(tx, token)"]
    Dec --> Cl["classify(token, tx, curve_signature)"]
    Cl -->|Read-Only Curve Ref & Invariant Balances| BP["Bypass Barrier<br/>(is_affirmative_readonly_curve_reference)"]
    Cl -->|Mutating Curve Ref| B1["Barrier: unsupported_curve_account_reference"]
    Cl -->|Fee Sweeps / Protocol Distributions| B2["Barrier: fee_instruction"]
    Cl -->|Migration / Pool Seeding| B3["Barrier: migration_or_curve_completion"]
    Cl -->|Account Extension| B4["Barrier: curve_account_extension"]
    Cl -->|Reserve Delta Inconsistency| B5["Barrier: reserve_delta_mismatch"]
    Cl -->|Terminal Scope Exhausted| B6["Missingness: page_cap (state='page_cap')"]
```

#### Detailed Barrier Definitions:
1. **Fee Sweeps (`fee_instruction`):**
   - *Instruction Signatures:* `sweep_creator_fee`, `sweep_protocol_fee`, `distribute_creator_fees`, `distribute_creator_fees_v2`.
   - *Accounting Impact:* Fee sweeps extract native SOL lamports from the bonding curve PDA outside standard trade reserve formulas. Because unmodeled fee disbursements alter curve balance invariance, `fee_instruction` is actively enforced as an absolute barrier in `suite/curve_evidence.py`.
   - *Audit Target:* Document whether fee sweeps occur during $[0, 60\text{s})$ (blocking behavior) or $[60\text{s}, 246\text{s})$ (blocking outcomes only, as observed in `operational-checkout-02` Ordinal 1 at $t=88\text{s}$).
2. **Mutating External Curve References (`unsupported_curve_account_reference`):**
   - *Instruction Signatures:* Any non-Pump instruction where `bonding_curve` PDA is targeted as a writable account or where curve lamports change.
   - *Accounting Impact:* External contracts (arbitrage bots, custom escrows, multi-hop routers) modifying curve balances invalidate the isolated constant-product assumption.
   - *Audit Target:* Identify offending external program IDs, instruction types, and timestamps (as observed in `operational-checkout-02` Ordinal 2 at $t=66\text{s}$).
3. **Read-Only Curve Reference Bypass Verification:**
   - *Verification Routine:* `is_affirmative_readonly_curve_reference(tx, curve_pubkey)`.
   - *Accounting Impact:* External programs reading the curve state without mutating accounts or lamport balances are benign and should not halt reconstruction.
   - *Audit Target:* Audit every bypassed transaction to confirm:
     - Curve account is explicitly and affirmatively marked `writable: false`.
     - `preBalances[curve_idx] == postBalances[curve_idx]` with zero lamport change.
     - Curve ATA is not targeted.
     - Address Table Lookups (ALTs) are fully resolved and verified non-writable.
     - Affirmative fail-closed behavior on any missing or malformed metadata.
4. **Page-Capped Scopes (`page_cap = 8`):**
   - *Mechanism:* Each scope (`curve`, `curve_ata`, `mint`) retrieves up to 8 pages of 100 transactions (800 transactions per scope, 2,400 per launch).
   - *Accounting Impact:* When a high-frequency trading curve exceeds 800 transactions before reaching age 246s, the scope ends in `state = 'page_cap'`. In `suite/research_materialize.py`, `scopes_complete` evaluates to `False`, setting `history_end = 0` and marking outcomes `unavailable`.
   - *Audit Target:* Record exact truncation age, final cursor, remaining time to 246s, and credit cost required to resume via `continue_history`.
5. **Curve Migration / Completion (`migration_or_curve_completion`):**
   - *Instruction Signatures:* `migrate`, `migrate_v2`, `curve_complete`, or automated liquidity pool creation on Raydium.
   - *Accounting Impact:* The bonding curve is finalized; all remaining SOL and tokens are transferred to an AMM pool. Post-migration trading occurs off-curve.
   - *Audit Target:* Log exact migration age and final virtual reserves.

### 5.4 Formal Evaluation of Activity vs Missingness Associations

To determine whether missingness introduces structural survival bias (e.g., systematically censoring high-volume, liquid tokens while over-representing quiet, abandoned tokens), the descriptive report will execute formal statistical evaluations governed by strict comparative comparability rules.

> [!CAUTION]
> **Prohibition of Truncated Totals:**  
> A launch truncated early by `page_cap = 8` or severed by a barrier at $t_{\text{barrier}}$ has an incomplete transaction ledger. Comparing raw unadjusted transaction totals or cumulative lamports across unequal or truncated intervals is mathematically invalid: an active launch truncated at $t=40\text{s}$ might show fewer cumulative transactions than a quiet launch observed through $t=246\text{s}$, falsely masking its true volume. Truncated totals will **never** be treated as complete lifecycle activity measures.

#### Comparable Window & Rate Metrics:
1. **Standardized Pre-Barrier Windows:**
   - Group A: Fully Outcome-Covered Launches ($N_{\text{out}}$).
   - Group B: Partial / Barrier Launches ($N_{\text{attempted}} - N_{\text{out}}$).
   - Metrics are computed **exclusively over standardized windows where both groups possess complete, verified coverage**:
     - *Window $[0, 30\text{s})$*: Evaluated across all launches whose coverage extends through at least age 30s.
     - *Window $[0, 60\text{s})$*: Evaluated across all behavior-covered launches (comparing outcome-complete vs outcome-partial launches where $t_{\text{barrier}} \ge 60\text{s}$).
2. **Normalized Activity Intensity Rates:**
   - For launches truncated or terminated at heterogeneous times $t_{\text{verified}}$:
     $$\text{rate}_{\text{tx}} = \frac{\text{transactions}_{[0, t_{\text{verified}}]}}{t_{\text{verified}}}, \quad \text{rate}_{\text{lamports}} = \frac{\text{lamports}_{[0, t_{\text{verified}}]}}{t_{\text{verified}}}$$
   - These rate metrics normalize for observation duration, measuring true instantaneous transaction intensity and capital velocity prior to truncation.
3. **Statistical Hypothesis Testing:**
   - Non-parametric Mann-Whitney U test and Kolmogorov-Smirnov two-sample test comparing normalized intensity rates ($\text{rate}_{\text{tx}}$, $\text{rate}_{\text{lamports}}$) and standardized Window $[0, 30\text{s})$ volumes between fully covered and partial cohorts.
   - Hypothesis $H_0$: Activity rate distribution is identical between fully covered and partial cohorts.
   - Hypothesis $H_1$: Missingness is positively correlated with trading activity rate and transaction intensity.
4. **Barrier Age Distribution Analysis:**
   - Plot the empirical cumulative distribution function (ECDF) of barrier occurrence times $t_{\text{barrier}} \in [0, 246\text{s}]$.
   - Itemize barriers occurring in:
     - Interval 1: $[0, 30\text{s})$ (destroys behavior coverage at age 30 and all outcomes)
     - Interval 2: $[30\text{s}, 60\text{s})$ (preserves age-30 behavior; destroys age-60 behavior and outcomes)
     - Interval 3: $[60\text{s}, 240\text{s})$ (preserves behavior coverage; destroys outcome coverage)
     - Interval 4: $[240\text{s}, 246\text{s})$ (preserves behavior and $+180\text{s}$ outcomes; buffers finality)

---

## 6. Execution Protocol, Ledger Bounds & Preflight Limits

Execution of `batch-100-01` adheres to the strict resource ceilings established in [`docs/research/research-next-live-and-scale-proposal.md`](research-next-live-and-scale-proposal.md):

### 6.1 Configuration Parameters
- **Target Attempt Count:** Target of up to 100 eligible enrolled launches (`target = 100`). If evaluating the 200 candidate limit yields fewer than 100 eligible launches, the actual count ($N_{\text{attempted}} < 100$) will be retained and reported as a shortfall without automatic extension or launch replacement.
- **Max Candidate Scans:** Fixed cap of evaluating at most 200 prefix candidates in receipt order (`candidates = 200`). This is an immutable intake bound, not a guarantee of 100 eligible launches.
- **Discovery Segments:** 6 segments of 1,200 seconds each (`segments = 6`, `seconds = 1200`), up to 2.0 hours of discovery capture, automatically stopping when `history_assigned >= target`.
- **Pagination Depth:** `page_cap = 8` (configurable capacity: up to 800 txs/scope, 2,400 txs/launch across 3 scopes).
- **Scan Horizon:** `END_AGE = 246s` (providing verified coverage through age 60s + 180s = 240s, plus 6s buffer).
- **Retry Bound:** `REQUEST_ATTEMPTS = 2` (strict deterministic 1:1 request/operation matching; no unbudgeted buffer).
- **Supervisor Wall Deadline:** 14,400 seconds (4.0 hours) from start.
- **Frozen Collection & Outcome Definitions:** Collection mechanisms, verification criteria, and outcome definitions are frozen during execution. Modeling of net executable returns and priority fee auctions is developed on an isolated integration branch.

### 6.2 Hard Resource Ceilings (Derived from Actual Configuration)

> [!IMPORTANT]
> Ceilings are derived from the actual pipeline configuration and retry policy ($REQUEST\_ATTEMPTS = 2$). The earlier scale sensitivity estimates (e.g., 14,500 credits / 1,800 ops) represent expected average-case projections; they are **not automatically enforceable worst-case budgets**. The hard authorization ceilings below represent the strict, mathematically provable worst-case bound across all attempts:

| Pipeline Component | Scope / Target Dimensions | Multiplier & Retries | Maximum Operations | Unit Cost (credits/op) | Hard Credit Ceiling |
|---|---|---|---:|---:|---:|
| **Candidate Verification** (`getTransaction`) | 200 candidates | 3 hints/candidate × 2 attempts | **1,200** | 1 | **1,200** |
| **Finality Watermark** (`getSlot` + `getBlockTime`) | 100 assigned launches | 2 observations × 2 checkpoints (`WATERMARK_TRIES=2`) × 2 attempts | **800** | 1 | **800** |
| **Detailed History** (`getTransactionsForAddress`) | 100 attempted launches | 3 scopes (`curve`, `curve_ata`, `mint`) × 8 pages (`page_cap=8`) × 2 attempts | **4,800** | 10 | **48,000** |
| **Subtotal Pipeline RPC** | — | — | **6,800** | — | **50,000** |
| **Discovery Operations** (PumpPortal WebSocket) | 6 segments (or 8 segments) | `segments × ATTEMPTS (3) × 2` | **36** (or 48) | 0 | **0** |
| **Total Registered Ceilings (6 segments)** | — | — | **6,836** | — | **50,000** |
| **Total Registered Ceilings (8 segments)** | — | — | **6,848** | — | **50,000** |

*Strict 1:1 Request/Operation Matching:* Every single counted RPC operation (6,800) maps directly to an explicit credit allocation ($1,200 \times 1 + 800 \times 1 + 4,800 \times 10 = 50,000$). The zero-operation credit buffer is exactly 0.

### 6.3 Storage & Execution Limits
| Storage / Runtime Component | Registered Limit | Hard Stop Condition |
|---|---|---|
| **Pipeline Database (`pipeline.sqlite`)** | 1,000,000,000 bytes (1.0 GB) | Enforced via `PRAGMA max_page_count` |
| **Discovery Segments (`discovery-*.sqlite`)** | 32 MB per segment (max 192 MB across 6) | Enforced via `PRAGMA max_page_count` |
| **Knowledge Index Growth (`knowledge.sqlite`)** | +100,000,000 bytes (+100 MB) | Enforced via `knowledge.limit_storage()` |
| **Supervisor Runtime Deadline** | 14,400 seconds (4.0 hours) | Wall-clock execution limit (`deadline`) |
| **Max Process Restarts** | 2 supervised restarts | Crash recovery bound |

### 6.4 Hard Stop Conditions
The execution daemon will halt immediately upon encountering any of the following:
1. Reaching the credit ceiling (50,000 credits) or operation ceiling (6,836 ops for 6 segments / 6,848 ops for 8 segments).
2. Reaching the SQLite database ceiling (1.0 GB for `pipeline.sqlite`).
3. Reaching the wall-clock deadline (14,400 seconds = 4.0 hours from start).
4. Process crash count exceeding 2 restarts.
5. Ingestion of manual operator halt flag (`touch stop`).

---

## 7. Deliverables & Verification Checklist

Upon conclusion of data collection for `batch-100-01`, Agent B will produce and verify the following formal outputs:

1. **Immutable Databases:**
   - `work/token-research-suite/research/batch-100-01/pipeline.sqlite`
   - `work/token-research-suite/research/batch-100-01/discovery.sqlite`
2. **Pre-Registered Analysis Report:**
   - `docs/research/batch-100-01-descriptive-report.md` containing all pre-registered tables, participation metrics, flow persistence classifications, concentration measures, and baseline comparisons.
3. **Transition Barrier & Missingness Audit:**
   - Complete itemized catalog of every partial launch, page-capped scope, fee sweep, and mutating reference.
   - Non-parametric statistical test results evaluating activity vs missingness correlation.
4. **Defect Log & Acceptance Updates:**
   - Record findings in `docs/research/research-defect-log.md`.
   - Update `docs/research/research-acceptance-matrix.md` with progress toward Gate 3 (100 of 1,000 attempts completed).

---

## 8. Summary Table of Pre-Registered Descriptive Metrics

| Metric Category | Field Name | Window | Type | Formal Purpose |
|---|---|---|---|---|
| **Participation** | `distinct_buyers` | $[0, 30)$, $[30, 60)$, $[0, 60)$ | Integer | Unique buying wallets |
| | `non_creator_buyers` | $[0, 30)$, $[30, 60)$, $[0, 60)$ | Integer | Unique buying wallets excluding creator |
| | `distinct_sellers` | $[0, 30)$, $[30, 60)$, $[0, 60)$ | Integer | Unique selling wallets |
| | `buys` / `sells` | $[0, 30)$, $[30, 60)$, $[0, 60)$ | Integer | Instruction counts |
| | `buy_lamports` / `sell_lamports` | $[0, 30)$, $[30, 60)$, $[0, 60)$ | Lamports | Gross trading volume |
| | `net_lamports` | $[0, 30)$, $[30, 60)$, $[0, 60)$ | Lamports | Net SOL capital inflow |
| **Flow Persistence** | `positive_flow_in_both_30_second_windows` | $[0, 60)$ | Boolean | Sustained buying across both 30s bins |
| | `trajectory_type` | $[0, 60)$ | Enum (I–IV) | Inflow acceleration, deceleration, reversal, or flat |
| **Concentration** | `top_buyer_fraction` | $[0, 30)$, $[30, 60)$, $[0, 60)$ | Float [0, 1] | Dominance of single largest buyer |
| | `creator_net_lamports` | $[0, 30)$, $[30, 60)$, $[0, 60)$ | Lamports | Net SOL commitment/extraction by creator |
| | `creator_opening_buy_fraction` | $t = 0$ | Float [0, 1] | Initial supply acquired in creation tx |
| **Selling Behavior** | `prior_buyer_sell.instructions` | $[0, 30)$, $[30, 60)$, $[0, 60)$ | Integer | Sell instructions by prior buyers |
| | `prior_buyer_sell.addresses` | $[0, 30)$, $[30, 60)$, $[0, 60)$ | Integer | Unique flipping/dumping wallets |
| | `prior_buyer_sell.lamports` | $[0, 30)$, $[30, 60)$, $[0, 60)$ | Lamports | SOL proceeds extracted by prior buyers |
| | `creator_sell_count` | $[0, 60)$ | Integer | Count of creator sell transactions |
| **Barriers & Missingness** | `barrier_kind` | $[0, 246)$ | Enum | `fee_instruction`, `unsupported_curve_account_reference`, etc. |
| | `barrier_age` | $[0, 246)$ | Integer (sec) | Relative launch age at barrier |
| | `page_cap_hit` | $[0, 246)$ | Boolean | Whether any scope hit `page_cap = 8` |
| | `coverage_status` | Cohort-wide | Enum | `attempted`, `behavior_covered`, `outcome_covered` |
