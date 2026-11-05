# Research Next Live Step & Calibrated Scale Proposal

**Date:** 2026-11-05  
**Status:** Proposal pending explicit user authorization (offline analysis only; no provider calls initiated).  
**Dependencies:** Incorporates findings from `finalized-checkout-01` addendum (`docs/research/research-checkout-addendum.md`), pagination analysis (`docs/research/research-pagination-diagnosis-and-improvements.md`), and independent audit (`docs/research/research-independent-acceptance.md`).

---

## 1. Reconciled Cost Accounting for finalized-checkout-01

All figures are independently verified from `work/token-research-suite/research/finalized-checkout-01/pipeline.sqlite` (`usage`, `research_jobs`, `research_pages` tables):

| Stage / Metric | Value | Authorization Ceiling | Status / Notes |
|---|---|---|---|
| **Estimated Credits Reserved** | **516** | 1,632 | 31.6% of ceiling utilized |
| **Counted RPC Operations** | **84** | 342 | 24.6% of ceiling utilized |
| - `getTransaction` (Candidate Eligibility) | 24 | 144 max | 1 op / 1 credit per candidate (Ordinals 1–24) |
| - `getTransactionsForAddress` (History Pages) | 48 | 144 max | 10 credits / page (48 pages retrieved) |
| - `getSlot` (Finality Watermark Anchor) | 6 | 24 max | 1 op / 1 credit per attempted launch |
| - `getBlockTime` (Finality Watermark Anchor) | 6 | 24 max | 1 op / 1 credit per attempted launch |
| **Provider-Billed Usage** | Unverified | — | Local receipt accounting only; no live billing API check |
| **Supervisor Restarts** | **0** | 2 | Execution completed uninterrupted |
| **Database Storage** | | | |
| - `discovery-01.sqlite` | 120 KB | 32 MB | 101 observed mints, 80 candidates, 2 gaps |
| - `pipeline.sqlite` | 39.46 MB | 160 MB | 48 raw RPC pages, 84 usage rows, 24 job states |
| - `knowledge.sqlite` Growth | +4.35 MB | +64 MB | Index expanded from 4.38 MB to 8.73 MB |

### Population Denominators and Unit Costs
- **Detailed-History Attempts:** 6 launches (Ordinals 2, 6, 9, 10, 11, 12)
- **Behavior-Covered Launches:** 3 launches (Ordinals 6, 9, 11)
- **Outcome-Covered Launches:** 3 launches (Ordinals 6, 9, 11)
- **Execution-Supported Launches:** 0 launches (execution inputs unavailable)

**Unit Costs:**
- **Cost per History Attempt:** $516 / 6 =$ **86.0 estimated credits**, $84 / 6 =$ **14.0 operations**
- **Cost per Behavior-Covered Launch:** $516 / 3 =$ **172.0 estimated credits**, $84 / 3 =$ **28.0 operations**
- **Cost per Outcome-Covered Launch:** $516 / 3 =$ **172.0 estimated credits**, $84 / 3 =$ **28.0 operations**

---

## 2. Distinction of the Six Research Populations

To maintain honesty in research accounting, all metrics and scale sizing must distinguish the following six levels:

1. **Discovered Population:** All mint creation events observed over the raw creation socket within a given capture segment. (In checkout-01: 101 mints in 1,200s).
2. **Eligible Population:** Discovered mints whose on-chain creation transaction verifies as a supported variant (Pump `create_v2`, standard SPL Token-2022, SOL quote mint, non-mayhem, no cashback/holder-reward). In checkout-01, 16 of 24 candidate prefixes were eligible (66.7%). Across wider discovery, eligibility averages 25%–35%.
3. **Detailed-History Attempts:** Eligible mints assigned to durable 3-scope historical transaction collection (`curve`, `curve_ata`, `mint`) with finality watermark anchoring. (In checkout-01: exactly 6).
4. **Behavior-Covered Population:** History attempts where all scopes reached terminal pages within the required observation window (0 to 60s) and where reserve reconstruction verified the creation anchor without opening barriers. (In checkout-01: 3).
5. **Outcome-Covered Population:** History attempts where terminal scope pagination covers both the +60s and +180s horizons post-checkpoint (total $t \ge 300\text{s}$), enabling mathematical reconstruction of marginal constant-product price movement. (In checkout-01: 3).
6. **Execution-Supported Population:** Launches with verified historical executable liquidity, priority fees, route permissions, and bilateral reserve depth for actual trading simulation. (Currently 0).

The target of Gate 3 remains **1,000 detailed research attempts with verified coverage**, not merely 1,000 discovered mint addresses.

---

## 3. Calibrated 1,000-Launch Scale Projections

### Why the 88,000–100,000 Credit Projection is Inadequate
The optimistic projection of ~88,000–100,000 credits in `HANDOFF.md` assumed:
- An average of ~8 RPC pages per launch ($\approx 80$ credits) + 2 watermark credits $\approx 82$ credits.
- A fixed 4-page cap per scope.

This projection suffers from a critical defect:
In checkout-01, **33.3% of launches (2 out of 6) were active curves that exhausted the 4-page cap**. Under a 4-page cap, those active launches were truncated at $t \approx 171\text{s}$ and $t \approx 209\text{s}$, preventing outcome coverage. If active launches are allowed to paginate to completion (requiring 5 to 10 pages per scope, i.e., 15 to 30 pages total = 150 to 300 credits per active launch), credit consumption rises significantly.

### Conservative Bounded Sensitivity Table (1,000 Detailed-History Attempts)
Assumptions:
- 1,500 candidate verifications to yield 1,000 eligible attempts (1,500 credits / 1,500 ops).
- Quiet launches: 2 pages per scope $\times 3$ scopes = 6 pages = 60 credits + 2 watermark credits = 62 credits / 8 ops.
- Active launches: evaluated across page depths of 4 pages (120 credits), 6 pages (180 credits), and 10 pages (300 credits) per scope.

| Scenario | Active % | Quiet Attempts | Active Attempts | Candidate + Watermark Credits | History Page Credits | Total Estimated Credits | Total RPC Operations | Est. `pipeline.sqlite` Size | Est. `knowledge.sqlite` Growth |
|---|---|---|---|---|---|---|---|---|---|
| **Optimistic (4-page cap)** | 20% | 800 | 200 | 3,500 | 72,000 | **75,500** | 10,700 | 4.8 GB | +35 MB |
| **Observed Baseline (4-page cap)** | 33.3% | 667 | 333 | 3,500 | 80,000 | **83,500** | 11,500 | 5.6 GB | +44 MB |
| **Moderate Volume (6-page depth)** | 33.3% | 667 | 333 | 3,500 | 100,000 | **103,500** | 13,500 | 6.8 GB | +44 MB |
| **High Volume (10-page depth)** | 33.3% | 667 | 333 | 3,500 | 140,000 | **143,500** | 17,500 | 9.2 GB | +44 MB |
| **Heavy Trading Cohort (6-page depth)**| 50% | 500 | 500 | 3,500 | 120,000 | **123,500** | 15,500 | 8.2 GB | +50 MB |
| **Conservative Ceiling (10-page depth)**| 50% | 500 | 500 | 3,500 | 180,000 | **183,500** | 21,500 | 11.5 GB | +50 MB |

**Scale Execution Recommendation:**
Do not authorize a monolithic 1,000-attempt run with an 88k budget. Instead, schedule batched segments of **50 to 100 detailed attempts each** with discrete checkpoints. Sizing budget per 100 attempts:
- **11,000–14,500 estimated credits**
- **1,400–1,800 operations**
- **~750 MB–1.0 GB database storage**

---

## 4. Concrete Proposals for the Next Live Step

Two distinct live runs are formulated, separating diagnostic research from representative validation:

### Option A: Capped Diagnostic Supplement (`diagnostic-supplement-01`)
- **Purpose & Hypothesis:** Test the `continue_history` API on real chain data. Determine whether the 2 capped launches from `finalized-checkout-01` (Ordinal 2 with 37s remaining; Ordinal 12 with 75s remaining) can be cleanly paginated to terminal without error or duplicate requests, and verify if their final outcome windows close.
- **Target Cases:** Exactly the 2 partial launches from checkout-01:
  - `35TVjidU7ePGMWLM1r2UwEXXWCWH77kFyFndJ57xpump` (Ordinal 2, cursor `465642102:52`)
  - `DgoVJ1Up6gi9uZM2cLjTeENZ3GdefXVVnKHtidokpump` (Ordinal 12, cursor `465642594:13`)
- **Allocation Ceiling:**
  - Ordinal 2: 6 pages max across 3 scopes = 60 credits, 6 ops.
  - Ordinal 12: 9 pages max across 3 scopes = 90 credits, 9 ops.
  - **Total Requested Ceiling:** **150 estimated credits**, **15 operations**, **30 MB database storage**, **15 minutes runtime**.
- **Predefined Acceptance Criteria:**
  1. Both launches resume from exact persisted cursors with 0 duplicate RPC calls.
  2. Both launches either reach terminal pages or exhaust the supplemental cap.
  3. No disruption or mutation of original `finalized-checkout-01` records.
- **What it Cannot Establish:** Does not satisfy Gate 2 coverage criteria (it is a post-hoc diagnostic supplement, not a fresh cohort).

---

### Option B: Fresh Operational Checkout of Improved Design (`operational-checkout-02`)
- **Purpose & Hypothesis:** Execute a fresh operational checkout of the updated pipeline software (with configurable `page_cap = 8` and Sealevel read-only curve reference bypass active) to formally achieve Gate 2 live operational acceptance under registered criteria.
- **Cohort Selection Rule:** One 20-minute creation capture segment on PumpPortal. Evaluate first 24 candidate prefixes in receipt order. Assign detailed history to the first **six eligible distinct mints**.
- **Observation Windows:** 0 to 246 seconds relative to creation for each launch. Checkpoints at age 30s and 60s; horizons at +60s and +180s.
- **Configured Depth:** `page_cap = 8` (800 transactions per scope, up to 2,400 transactions per launch).
- **Allocation Requested:**
  | Component | Maximum Reservation | Counted Operations |
  |---|---:|---:|
  | Discovery connection and subscription | 0 credits | 6 |
  | Finalized identity: 24 candidates × 3 hints × 2 attempts | 144 | 144 |
  | Finality watermark: 6 launches × 2 observations × 2 attempts | 48 | 48 |
  | Detailed history: 6 launches × 3 scopes × 8 pages × 10 credits | 1,440 | 144 |
  | Supplemental depth buffer (for up to 2 very active curves) | 864 | 0 |
  | **Hard Ceiling** | **2,496 estimated credits** | **342** |
- **Storage and Runtime Limits:**
  - `discovery-02.sqlite`: 32 MB ceiling.
  - `pipeline-02.sqlite`: 200 MB ceiling.
  - Runtime deadline: 90 minutes from first start.
  - Process restarts: at most 2 supervised restarts.
- **Stop Conditions:**
  - Credit ceiling (2,496 credits) or operation ceiling (342 ops) reached.
  - Wall deadline (90 minutes) reached.
  - Process crash count exceeds 2 restarts.
  - Operator stop command (`touch stop`).
- **Predefined Acceptance Criteria (Unchanged Gate 2 Standards):**
  1. Exactly 6 actual detailed-history attempts.
  2. **At least 4 launches with verified behavior at both checkpoints (age 30 and age 60).**
  3. **At least 4 launches with verified marginal curve outcomes at both horizons (+60s and +180s) for both checkpoints.**
  4. Strict budget, storage, and ledger compliance.
  5. Any reconnect/restart claims must be supported by an observed physical interruption and verified gap log.
- **Expected Deliverables:**
  - Immutable database `pipeline-02.sqlite` and raw discovery journal.
  - Independent verification audit verifying criteria compliance.
  - Updated acceptance matrix formally closing Gate 2 upon satisfaction.
- **What the Run Cannot Establish:**
  - Does not establish Gate 3 (1,000 launches).
  - Does not evaluate prospective indicator performance (Gate 4).
  - Does not model execution net returns or trading profitability.

---

## 5. Consolidated Authorization Request

**This prompt authorizes local implementation, analysis, and testing—not additional provider spending.**  
To proceed with live validation, explicit user authorization is requested for:

- **Option B (`operational-checkout-02`):** **2,496 estimated Helius credits / 342 operations** (Hard Ceiling).
- Optional addition: **Option A (`diagnostic-supplement-01`):** **150 estimated credits / 15 operations**.
- Total consolidated request if both are authorized: **2,646 estimated credits / 357 operations**.

*No real trades, funding, launches, or social posts will occur.*
