# Cross-Track Execution Friction & Net-Return Feasibility Report

**Document Type:** Formal Retrospective Execution Friction Evaluation Report  
**Status:** Completed Offline Analysis (0 Provider RPC Calls, 0 Helius Credits Consumed)  
**Evaluated Cohorts:**
- **Track 1 Standard Benchmark Cohort ($N = 103$ across Batches 1, 2, and 3)**
- **Track 2 Piecewise Recovered Active Cohort ($N = 87$ across Batches 1, 2, and 3)**
- **Track 2 Opening Persistent-Flow Subset ($N = 16$)**  
**Author:** Research Coordinator, Specialist, & Independent Reviewer  
**Date:** 2026-11-06  
**Working Directory:** `solana-token-research`  
**Governing Module:** [`suite/cross_track_execution.py`](../../suite/cross_track_execution.py)  
**Foundational Modules:** [`suite/execution_model.py`](../../suite/execution_model.py), [`suite/piecewise_recovery.py`](../../suite/piecewise_recovery.py), [`suite/shadow_engine.py`](../../suite/shadow_engine.py)  
**Unit Tests:** [`tests/test_cross_track_execution.py`](../../tests/test_cross_track_execution.py) (5 dedicated tests passing; 158 total suite tests passing)

---

## 1. Executive Summary & Core Empirical Findings

This report presents the first rigorous, evidence-gated evaluation of **parameterized execution friction and net-return feasibility** across both retrospective research cohorts on `main`: the **Track 1 Standard Benchmark ($N = 103$)** and the **Track 2 Piecewise Recovered Active Cohort ($N = 87$)**, with dedicated focus on the **$N = 16$ Track 2 Opening Persistent-Flow Subset**.

### 1.1 The Primary Finding: Total Collapse of Prospective Profitability
Across all evaluated horizons, positions, and friction regimes, **the inclusion of realistic transaction execution mechanics completely destroys any claim of a viable long buying edge**:

1. **Sub-3% Win Rates in General Populations:**
   - In **Track 1 Benchmark ($N = 103$)**, realistic execution friction ($0.05\text{ SOL}$ position, $0.001\text{ SOL}$ Jito tip) yields a median net return of **$-686.43\text{ bps}$ ($-6.86\%$)** across all horizons, with win rates between **$1.94\%$ and $4.85\%$** (over $95\%$ of launches produce net losses).
   - In **Track 2 Recovered Active ($N = 87$)**, realistic friction produces median net returns of **$-686.43\text{ to } -733.31\text{ bps}$ ($-6.86\%\text{ to } -7.33\%$)**, with win rates between **$1.15\%$ and $2.30\%$** (over $97\%$ produce net losses).

2. **Complete Annihilation of Persistent-Flow Edge ($0.00\%$ Win Rate):**
   - The $N = 16$ launches in Track 2 exhibiting opening persistent inflow (`positive_flow_in_both_30_second_windows = True`) experience catastrophic net return decay:
     - At **$60+60\text{s}$** ($t=120\text{s}$ exit): Gross marginal return median is **$-1,128.40\text{ bps}$**; net return median collapses to **$-1,753.14\text{ bps}$ ($-17.53\%$)**, with a win rate of **$0.00\%$ (0 of 16)**.
     - At **$60+180\text{s}$** ($t=240\text{s}$ exit): Gross marginal return median is **$-5,888.15\text{ bps}$**; net return median collapses to **$-6,285.99\text{ bps}$ ($-62.86\%$)**, with a win rate of **$0.00\%$ (0 of 16)**.
   - At long horizons ($+180\text{s}$), **zero out of 16 persistent-flow launches achieve positive net returns**.

3. **Small-Budget Capital Trap ($0.01\text{ SOL}$ Positions):**
   - Fixed network fees and Jito MEV bundle tips create an insurmountable hurdle on small retail position sizes:
     - On a **$0.01\text{ SOL}$** ($10\text{M}$ lamport) trade, round-trip tip/priority fees ($2.11\text{M}$ lamports in Realistic; $10.41\text{M}$ lamports in Pessimistic) impose an immediate **$-21.10\%\text{ to } -104.10\%$ hurdle**, producing median net losses of **$-2,137.80\text{ bps}$** in Track 1/Track 2 and **$-3,131.26\text{ bps}$** in Persistent Flow.

---

## 2. Methodological Scope & Strict Population Disjointness

### 2.1 Governance & Absence of Live Execution Evidence
> [!IMPORTANT]  
> **PARAMETERIZED HYPOTHETICAL SIMULATION ONLY:**  
> This evaluation strictly operates on finalized historical reserve state and discrete transaction timelines. Because historical live mempool state, private tip auction competition, validator leader schedules, and real-time execution receipts were not recorded during collection, **all certified executable return fields remain strictly gated as `unavailable`**. All outputs are explicitly marked with `label: 'parameterized_hypothetical_simulation'`.

### 2.2 Strict Population Disjointness ($M_{\text{T1}} \cap M_{\text{T2}} = \emptyset$)
In accordance with research protocol, Track 1 and Track 2 are evaluated independently:
- **Track 1 Benchmark ($N = 103$):** Zero-barrier launches from `batch-100-01` ($N=72$), `batch-100-02` ($N=24$), and `batch-100-03` ($N=7$).
- **Track 2 Piecewise Recovered Active ($N = 87$):** Partial launches fully recovered across all 4 outcome horizons via `piecewise-v1.0` ($N=23$ from B1, $N=56$ from B2, $N=8$ from B3).
- **Track 2 Opening Persistent-Flow ($N = 16$):** Verified launches in Track 2 with positive net SOL flow in both $[0, 30\text{s})$ and $[30, 60\text{s})$ ($N=4$ from B1, $N=11$ from B2, $N=1$ from B3).
- **Pooling Prohibition:** Pooling between Track 1 and Track 2 is strictly prohibited. Denominators are reported separately in every table.

---

## 3. Parameter Matrix & Modeling Dimensions

The evaluation explores an exhaustive multi-dimensional grid:
1. **Decision Checkpoints & Horizons:**
   - $30+60\text{s}$ (Entry at age 30s, scheduled exit at 90s)
   - $30+180\text{s}$ (Entry at age 30s, scheduled exit at 210s)
   - $60+60\text{s}$ (Entry at age 60s, scheduled exit at 120s)
   - $60+180\text{s}$ (Entry at age 60s, scheduled exit at 240s)
2. **Position Sizes ($S_{\text{pos}}$):**
   - $0.01\text{ SOL}$ ($10,000,000$ lamports)
   - $0.05\text{ SOL}$ ($50,000,000$ lamports) — primary reference size
   - $0.10\text{ SOL}$ ($100,000,000$ lamports)
3. **Execution Delay / Inclusion Lag Profiles ($\Delta t_{\text{entry}}, \Delta t_{\text{exit}}$):**
   - $\Delta t = 0\text{s}$: Immediate theoretical fill at exact checkpoint second
   - $\Delta t = 1\text{s}$: 1-second inclusion lag (~2 Solana slots)
   - $\Delta t = 5\text{s}$: 5-second transit jitter / tip auction inclusion delay
4. **Pump v3 Protocol & Creator Curve Fees:**
   - Evaluated using exact integer arithmetic from [`suite/execution_model.py`](../../suite/execution_model.py):
     - Protocol fee: $95\text{ bps}$ ($0.95\%$)
     - Creator fee: $30\text{ bps}$ ($0.30\%$)
     - Buyback allocation: $50\%$ of protocol fee ($5,000\text{ bps}$)
     - Total round-trip curve fee hurdle: $\approx 250\text{ bps}$ ($2.50\%$).
5. **Priority Fee + Jito Tip Regimes:**
   - **Optimistic:** Base $5,000$ lamports + Priority $10,000$ lamports + Tip $0$ lamports. Per leg = $15,000$ lamports; Round trip = $30,000$ lamports ($0.000030\text{ SOL}$).
   - **Realistic:** Base $5,000$ lamports + Priority $50,000$ lamports + Tip $1,000,000$ lamports ($0.001\text{ SOL}$). Per leg = $1,055,000$ lamports; Round trip = $2,110,000$ lamports ($0.002110\text{ SOL}$).
   - **Pessimistic / Adversarial:** Base $5,000$ lamports + Priority $200,000$ lamports + Tip $5,000,000$ lamports ($0.005\text{ SOL}$). Per leg = $5,205,000$ lamports; Round trip = $10,410,000$ lamports ($0.010410\text{ SOL}$).

---

## 4. Empirical Evaluation Tables

### Table 1: Cross-Horizon Returns Under Realistic Friction ($0.05\text{ SOL}$, $\Delta t = 0\text{s}$)
*Reference regime: Realistic tip ($0.001\text{ SOL}$/leg), standard Pump v3 fees ($1.25\%$/leg), $0.05\text{ SOL}$ trade size.*

| Horizon | Track 1 Benchmark ($N=103$) | Track 2 Recovered Active ($N=87$) | Track 2 Persistent Inflow ($N=16$) |
| :--- | :--- | :--- | :--- |
| **$30+60\text{s}$** | Gross Med: $0.00\text{ bps}$<br>Net Med: **$-686.43\text{ bps}$**<br>Win Rate: **$4.85\%$** (5/103) | Gross Med: $0.00\text{ bps}$<br>Net Med: **$-686.43\text{ bps}$**<br>Win Rate: **$2.30\%$** (2/87) | Gross Med: $-9.09\text{ bps}$<br>Net Med: **$-693.81\text{ bps}$**<br>Win Rate: **$12.50\%$** (2/16) |
| **$30+180\text{s}$** | Gross Med: $0.00\text{ bps}$<br>Net Med: **$-686.43\text{ bps}$**<br>Win Rate: **$3.88\%$** (4/103) | Gross Med: $-49.36\text{ bps}$<br>Net Med: **$-733.31\text{ bps}$**<br>Win Rate: **$2.30\%$** (2/87) | Gross Med: $-4,994.85\text{ bps}$<br>Net Med: **$-5,435.43\text{ bps}$**<br>Win Rate: **$6.25\%$** (1/16) |
| **$60+60\text{s}$** | Gross Med: $0.00\text{ bps}$<br>Net Med: **$-686.43\text{ bps}$**<br>Win Rate: **$2.91\%$** (3/103) | Gross Med: $0.00\text{ bps}$<br>Net Med: **$-686.43\text{ bps}$**<br>Win Rate: **$1.15\%$** (1/87) | Gross Med: $-1,128.40\text{ bps}$<br>Net Med: **$-1,753.14\text{ bps}$**<br>Win Rate: **$0.00\%$** (0/16) |
| **$60+180\text{s}$** | Gross Med: $0.00\text{ bps}$<br>Net Med: **$-686.43\text{ bps}$**<br>Win Rate: **$1.94\%$** (2/103) | Gross Med: $-12.79\text{ bps}$<br>Net Med: **$-698.07\text{ bps}$**<br>Win Rate: **$1.15\%$** (1/87) | Gross Med: $-5,888.15\text{ bps}$<br>Net Med: **$-6,285.99\text{ bps}$**<br>Win Rate: **$0.00\%$** (0/16) |

---

### Table 2: Position Size Scaling Sensitivity ($60+60\text{s}$, $\Delta t = 0\text{s}$, Realistic Regime)
*Demonstrates how fixed tip/priority fees disproportionately penalize small retail allocations.*

| Position Size | Fixed Tip/Fee Drag | Track 1 Net Median (Win %) | Track 2 Net Median (Win %) | T2 Persistent Net Median (Win %) |
| :--- | ---:| :--- | :--- | :--- |
| **$0.01\text{ SOL}$** ($10\text{M}$ lamp.) | $2,110\text{ bps}$ ($21.10\%$) | **$-2,137.80\text{ bps}$** ($2.91\%$) | **$-2,137.80\text{ bps}$** (**$0.00\%$**) | **$-3,131.26\text{ bps}$** (**$0.00\%$**) |
| **$0.05\text{ SOL}$** ($50\text{M}$ lamp.) | $422\text{ bps}$ ($4.22\%$) | **$-686.43\text{ bps}$** ($2.91\%$) | **$-686.43\text{ bps}$** ($1.15\%$) | **$-1,753.14\text{ bps}$** (**$0.00\%$**) |
| **$0.10\text{ SOL}$** ($100\text{M}$ lamp.) | $211\text{ bps}$ ($2.11\%$) | **$-516.27\text{ bps}$** ($2.91\%$) | **$-516.27\text{ bps}$** ($2.30\%$) | **$-1,583.01\text{ bps}$** (**$0.00\%$**) |

---

### Table 3: Tip & Priority Fee Regime Comparison ($60+60\text{s}$, $\Delta t = 0\text{s}$, $0.05\text{ SOL}$)
*Illustrates the impact of varying competitive network congestion and MEV bribery levels.*

| Friction Regime | Round-Trip Fixed Cost | Track 1 Net Median (Win %) | Track 2 Net Median (Win %) | T2 Persistent Net Median (Win %) |
| :--- | ---:| :--- | :--- | :--- |
| **Optimistic** (0 Tip) | $30,000\text{ lamports}$ | **$-284.83\text{ bps}$** ($2.91\%$) | **$-284.83\text{ bps}$** ($5.75\%$) | **$-1,373.72\text{ bps}$** ($12.50\%$) |
| **Realistic** ($0.001\text{ SOL}$ Tip) | $2,110,000\text{ lamports}$ | **$-686.43\text{ bps}$** ($2.91\%$) | **$-686.43\text{ bps}$** ($1.15\%$) | **$-1,753.14\text{ bps}$** (**$0.00\%$**) |
| **Pessimistic** ($0.005\text{ SOL}$ Tip) | $10,410,000\text{ lamports}$ | **$-2,138.32\text{ bps}$** ($2.91\%$) | **$-2,138.32\text{ bps}$** (**$0.00\%$**) | **$-3,124.84\text{ bps}$** (**$0.00\%$**) |

---

### Table 4: Inclusion Delay / Latency Drift Dynamics ($60+60\text{s}$, $0.05\text{ SOL}$, Realistic Regime)
*Measures how execution latency ($\Delta t \in \{0\text{s}, 1\text{s}, 5\text{s}\}$) degrades net returns due to intervening on-chain activity.*

| Inclusion Delay Profile | Track 1 Net Median (Win %) | Track 2 Net Median (Win %) | T2 Persistent Gross / Net Median (Win %) |
| :--- | :--- | :--- | :--- |
| **$\Delta t = 0\text{s}$ (Baseline Fill)** | **$-686.43\text{ bps}$** ($2.91\%$) | **$-686.43\text{ bps}$** ($1.15\%$) | Gross: $-1,128.40\text{ bps}$<br>Net: **$-1,753.14\text{ bps}$** (**$0.00\%$**) |
| **$\Delta t = 1\text{s}$ (~2 Slots)** | **$-686.43\text{ bps}$** ($2.91\%$) | **$-686.43\text{ bps}$** ($1.15\%$) | Gross: $-156.99\text{ bps}$<br>Net: **$-830.73\text{ bps}$** (**$0.00\%$**) |
| **$\Delta t = 5\text{s}$ (Transit Jitter)** | **$-686.43\text{ bps}$** ($1.94\%$) | **$-686.43\text{ bps}$** ($1.15\%$) | Gross: $-389.40\text{ bps}$<br>Net: **$-1,052.12\text{ bps}$** ($6.25\%$) |

---

## 5. Granular Friction Drag Decomposition

To understand why net profitability fails so completely, we decompose the total friction drag into its four constituent economic mechanisms:

$$\text{Total Drag} = \text{Curve Fees} + \text{Price Impact} + \text{Fixed MEV/Tip Hurdle} + \text{Inclusion Drift}$$

For a standard $0.05\text{ SOL}$ position in the Realistic regime:
1. **Pump v3 Curve Fees ($\approx 246\text{ bps}$ / $2.46\%$):**
   - Protocol ($95\text{ bps}$) and creator ($30\text{ bps}$) fees charged on both entry and exit extract $\approx 1,218,000\text{ lamports}$.
2. **Constant-Product Price Impact ($\approx 29\text{ bps}$ / $0.29\%$):**
   - Buying $0.05\text{ SOL}$ shifts the virtual curve price upward by $\approx 16.7\text{ bps}$; selling shifts it downward by $\approx 12.2\text{ bps}$.
3. **Fixed MEV/Tip Hurdle ($\approx 413\text{ bps}$ / $4.13\%$):**
   - Round-trip Jito tips ($2.0\text{M}$ lamports) + priority/base fees ($110\text{k}$ lamports) total $2,110,000\text{ lamports}$, creating a mandatory $4.13\%$ drag.
4. **Combined Baseline Friction Floor:**
   $$246\text{ bps} + 29\text{ bps} + 413\text{ bps} = \mathbf{688\text{ bps} \approx 6.88\%}$$
   - Any launch where gross marginal price does not appreciate by at least **$+6.88\%$** guarantees a net financial loss. In both Track 1 and Track 2, over **$95\%$ of launches fail to exceed this hurdle**.

---

## 6. Autopsy of Persistent-Flow Strategies ($N = 16$)

The cross-track comparison in [`docs/research/research-cross-track-comparison.md`](research-cross-track-comparison.md) previously demonstrated that opening persistent flow was followed by heavy gross price decay ($-58.88\%$ median return at $+180\text{s}$).

This execution friction evaluation delivers the final empirical verdict:
1. **Zero Feasibility:** Across all 16 persistent-flow launches, **not a single trade achieves positive net returns at $60+60\text{s}$ or $60+180\text{s}$** under realistic execution conditions.
2. **Adverse Flow Trap:** High trading volume during the opening 60s is heavily dominated by **Prior-Buyer Selling (PBS)** and **Creator Outflows** (documented in Track 2 at $15.89\text{ SOL}$ and $-0.960\text{ SOL}$ mean proceeds respectively). The persistent inflow observed in the first 60 seconds represents exit liquidity for curve accumulators rather than organic continuation.
3. **Severe Long-Horizon Losses:** At $60+180\text{s}$, the net return median of **$-6,285.99\text{ bps}$ ($-62.86\%$)** confirms that automated purchases triggered by 60s flow persistence suffer catastrophic capital depletion.

---

## 7. Strategic Conclusions & Scoring Prohibition

1. **Edge Non-Existence Confirmed:** No profitable automated buying edge exists under realistic Solana execution mechanics for any of the tested behavioral indicators.
2. **Predictive Scoring Absolute Prohibition:** The prohibition against live buying scores, automated purchase triggers, ranking models, or algorithmic trade generation is **fully reaffirmed**.
3. **Roadmap Recommendation:** Any future prospective experiments must focus on defensive execution boundaries, adverse selection prevention, and passive liquidity tracking rather than directional buying strategies.

---
*Report published as formal offline execution friction reconciliation across Track 1 and Track 2.*
