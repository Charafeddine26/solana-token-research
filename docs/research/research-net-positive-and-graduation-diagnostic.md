# Net-Positive & Graduated Launch Microstructure Diagnostic (`BL-05`)

**Document Reference**: `docs/research/research-net-positive-and-graduation-diagnostic.md`  
**Execution Context**: Strictly Offline Research (0 Provider RPC Calls, 0 Helius Credits Consumed)  
**Model Version**: `bl-05-microstructure-diagnostic/1.0.0`  
**Target Backlog Item**: `BL-05` (Net-Positive & Graduated Launch Microstructure Diagnostic)  
**Safety & Governance Status**: Live scoring, automated trade execution, and predictive buying signals remain strictly disabled (`unavailable` / `None`). Retrospective evaluation models finalized on-chain state and parameterized execution friction only.

---

## 1. Executive Summary

This diagnostic evaluates the microstructure features and net-return feasibility of all launches that achieved positive net returns (`net_return_bps > 0`), the 4 tokens that completed the bonding curve and graduated to secondary AMM pools, and the broad population of net-negative launches across the 203 saved launch records in `batch-100-01`, `batch-100-02`, and `batch-100-03`.

```
========================================================================================
                               POPULATION STRATIFICATION
========================================================================================
  Track 1 Standard Benchmark      Track 2 Outcome-Recovered        Graduated Launches
       (N = 103 Launches)              (N = 87 Launches)             (N = 4 Launches)
  ─────────────────────────────   ────────────────────────────   ───────────────────────
  6 Net-Positive (5.83%)          5 Net-Positive (5.75%)         100% Completed at Age 0s
  97 Net-Negative (94.17%)        82 Net-Negative (94.25%)       Hit Page Caps < 240s
  Win Rate: 2.91% to 4.85%        Win Rate: 1.15% to 2.30%       Not Pooled with T1/T2
========================================================================================
```

### Key Empirical Findings:
1. **Rarity of Net-Positive Feasibility**:
   - Across $N = 103$ Track 1 launches, only **6 distinct launches (5.83%)** achieve net-positive returns at any horizon under realistic execution friction ($0.05\text{ SOL}$ size, $2.11\text{M}$ lamports tip/priority fee). Win rates per horizon range from **$1.94\%$ to $4.85\%$**.
   - Across $N = 87$ Track 2 outcome-recovered launches, only **5 distinct launches (5.75%)** achieve net-positive returns at any horizon. Win rates per horizon range from **$1.15\%$ to $2.30\%$**.
   - At the core entry horizons ($30+60\text{s}$ and $60+60\text{s}$), only **3 Track 2 launches** are net-positive: Batch 2 Ordinal 42, Ordinal 100, and Ordinal 156.
2. **The Timing Paradox of Graduation**:
   - **100% of tokens that graduated to AMM pools (4 of 4) completed their entire bonding curve at slot 0 (age 0s)** in a single transaction burst (7 to 11 buy trades, $85.01\text{ SOL}$ gross buy volume, 0 sells).
   - Zero tokens in the entire 203-launch dataset took 30 seconds or 60 seconds of organic curve trading to graduate.
   - Consequently, any token still trading on the Pump bonding curve at $t = 30\text{s}$ or $t = 60\text{s}$ is an **adverse-selection remnant**: a token whose initial burst failed to graduate the curve and where early snipers/bundlers are actively exiting via prior-buyer selling.
3. **Severe Latency Fragility**:
   - Even among the rare 3 net-positive Track 2 launches, introducing a realistic $5\text{s}$ execution delay ($\Delta t_{\text{in}} = 5\text{s}, \Delta t_{\text{out}} = 5\text{s}$) causes **$66.7\%$ of them (2 of 3)** to flip into net losses.
4. **Go / No-Go Recommendation for `batch-100-04` ($50,300$ Credits)**:
   - **STRICT NO-GO**. There is no identifiable, falsifiable positive-EV hypothesis for entering Pump bonding curves at 30s or 60s post-launch. Spending up to $50,300$ credits on a live collection run would merely burn budget to reaffirm an already conclusive $95\%+$ failure rate.

---

## 2. Inventory of Net-Positive Launches

All returns are evaluated under the **Realistic Execution Regime** ($0.05\text{ SOL}$ / $50\text{M}$ lamports outlay, $2.11\text{M}$ lamports round-trip fixed Jito MEV tip and priority fee, $246\text{ bps}$ Pump v3 round-trip curve fees, and exact constant-product price impact) via [`suite/cross_track_execution.py`](file:///Users/charafeddine/.gemini/antigravity/scratch/solana-token-research/suite/cross_track_execution.py).

### Track 1 Standard Benchmark Cohort ($N = 103$)
In Track 1, exactly **6 distinct launches (5.83%)** generated net-positive returns across one or more standardized horizons:

| Batch | Ord | Mint Address | Horizon | Gross Return | Net Return ($\Delta t = 0\text{s}$) | Net Return ($\Delta t = 1\text{s}$) | Net Return ($\Delta t = 5\text{s}$) | Survives $1\text{s}$ | Survives $5\text{s}$ |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `batch-100-01` | 48 | `8ReZDWoXiuryeEXpJQkDfUwKtMqBp97AqU5jdfqTMvQG` | $30+180\text{s}$ | $+4,711.04\text{ bps}$ | **$+3,799.79\text{ bps}$** | $+3,799.79\text{ bps}$ | $+3,799.79\text{ bps}$ | PASS | PASS |
| `batch-100-01` | 48 | `8ReZDWoXiuryeEXpJQkDfUwKtMqBp97AqU5jdfqTMvQG` | $60+180\text{s}$ | $+4,711.04\text{ bps}$ | **$+3,799.79\text{ bps}$** | $+3,799.79\text{ bps}$ | $+3,816.84\text{ bps}$ | PASS | PASS |
| `batch-100-01` | 108 | `DSXycPNngXFGvqdcyi594KVGYvLeGw3HbgB1BsKgpump` | $30+60\text{s}$ | $+2,421.73\text{ bps}$ | **$+1,631.33\text{ bps}$** | $+1,142.58\text{ bps}$ | $+1,508.62\text{ bps}$ | PASS | PASS |
| `batch-100-01` | 150 | `4ELQz8GXN2PTxxzfXehKTPoD7uQTTQqDaCzdBbitpump` | $30+60\text{s}$ | $+1,218.24\text{ bps}$ | **$+473.23\text{ bps}$** | $+473.23\text{ bps}$ | $+473.23\text{ bps}$ | PASS | PASS |
| `batch-100-01` | 150 | `4ELQz8GXN2PTxxzfXehKTPoD7uQTTQqDaCzdBbitpump` | $30+180\text{s}$ | $+1,218.24\text{ bps}$ | **$+473.23\text{ bps}$** | $+473.23\text{ bps}$ | $+473.23\text{ bps}$ | PASS | PASS |
| `batch-100-02` | 19 | `8XZWshUW86S1zhFZWzMYs7a9N5UvWA9rqf9zHwcVpump` | $30+60\text{s}$ | $+3,055.49\text{ bps}$ | **$+2,226.62\text{ bps}$** | $+2,226.62\text{ bps}$ | $+1,966.30\text{ bps}$ | PASS | PASS |
| `batch-100-02` | 19 | `8XZWshUW86S1zhFZWzMYs7a9N5UvWA9rqf9zHwcVpump` | $30+180\text{s}$ | $+2,566.09\text{ bps}$ | **$+1,760.90\text{ bps}$** | $+1,751.95\text{ bps}$ | $+1,322.55\text{ bps}$ | PASS | PASS |
| `batch-100-02` | 19 | `8XZWshUW86S1zhFZWzMYs7a9N5UvWA9rqf9zHwcVpump` | $60+60\text{s}$ | $+6,388.45\text{ bps}$ | **$+5,398.63\text{ bps}$** | $+6,317.45\text{ bps}$ | $+5,776.44\text{ bps}$ | PASS | PASS |
| `batch-100-02` | 145 | `6XPMGLYAxCM9cLFsBDoaXSpBNx6LMfXERugpyyB5pump` | $30+60\text{s}$ | $+11,840.87\text{ bps}$ | **$+10,571.22\text{ bps}$** | $+10,031.86\text{ bps}$ | $+10,746.82\text{ bps}$ | PASS | PASS |
| `batch-100-02` | 145 | `6XPMGLYAxCM9cLFsBDoaXSpBNx6LMfXERugpyyB5pump` | $60+60\text{s}$ | $+4,142.63\text{ bps}$ | **$+3,265.35\text{ bps}$** | $+3,438.64\text{ bps}$ | $+4,308.79\text{ bps}$ | PASS | PASS |
| `batch-100-02` | 176 | `6N9UCLXPFFd2JubShE7kGTv13D5zgQ64qK8eawZXpump` | $30+60\text{s}$ | $+6,959.48\text{ bps}$ | **$+5,932.81\text{ bps}$** | $+5,932.81\text{ bps}$ | $+2,913.32\text{ bps}$ | PASS | PASS |
| `batch-100-02` | 176 | `6N9UCLXPFFd2JubShE7kGTv13D5zgQ64qK8eawZXpump` | $30+180\text{s}$ | $+8,993.21\text{ bps}$ | **$+7,866.03\text{ bps}$** | $+7,866.03\text{ bps}$ | $+4,485.19\text{ bps}$ | PASS | PASS |
| `batch-100-02` | 176 | `6N9UCLXPFFd2JubShE7kGTv13D5zgQ64qK8eawZXpump` | $60+60\text{s}$ | $+2,454.82\text{ bps}$ | **$+1,655.05\text{ bps}$** | $+1,655.05\text{ bps}$ | $-547.28\text{ bps}$ | PASS | **FAIL** |
| `batch-100-02` | 176 | `6N9UCLXPFFd2JubShE7kGTv13D5zgQ64qK8eawZXpump` | $60+180\text{s}$ | $+3,614.34\text{ bps}$ | **$+2,758.44\text{ bps}$** | $+2,766.60\text{ bps}$ | $+319.94\text{ bps}$ | PASS | PASS |

- **Track 1 Win Rates**:
  * $30+60\text{s}$: $4.85\%$ (5 of 103)
  * $30+180\text{s}$: $3.88\%$ (4 of 103)
  * $60+60\text{s}$: $2.91\%$ (3 of 103)
  * $60+180\text{s}$: $1.94\%$ (2 of 103)

---

### Track 2 Piecewise Recovered Active Cohort ($N = 87$)
In Track 2, exactly **5 distinct launches (5.75%)** generated net-positive returns across one or more standardized horizons:

| Batch | Ord | Mint Address | Horizon | Gross Return | Net Return ($\Delta t = 0\text{s}$) | Net Return ($\Delta t = 1\text{s}$) | Net Return ($\Delta t = 5\text{s}$) | Survives $1\text{s}$ | Survives $5\text{s}$ |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `batch-100-01` | 83 | `H6f51tPtV2fBKbiXurMnfXpJE7b6syj8TDQYDNnpump` | $30+180\text{s}$ | $+3,742.24\text{ bps}$ | **$+2,885.26\text{ bps}$** | $+2,885.26\text{ bps}$ | $+2,298.75\text{ bps}$ | PASS | PASS |
| `batch-100-02` | 42 | `ESpaw163sCWfjP8FAv3LheqGQNUge1XbiCn9xKuipump` | $60+60\text{s}$ | $+884.55\text{ bps}$ | **$+155.24\text{ bps}$** | $+194.40\text{ bps}$ | $-769.98\text{ bps}$ | PASS | **FAIL** |
| `batch-100-02` | 61 | `BV32JukBNNC3cn2zoG4yGrxESiZ7m8uxHUVVbJzhpump` | $30+180\text{s}$ | $+881.41\text{ bps}$ | **$+158.12\text{ bps}$** | $+158.12\text{ bps}$ | $+187.54\text{ bps}$ | PASS | PASS |
| `batch-100-02` | 61 | `BV32JukBNNC3cn2zoG4yGrxESiZ7m8uxHUVVbJzhpump` | $60+180\text{s}$ | $+5,192.86\text{ bps}$ | **$+4,258.97\text{ bps}$** | $+4,258.97\text{ bps}$ | $+4,258.97\text{ bps}$ | PASS | PASS |
| `batch-100-02` | 100 | `4Fz6URDgzB8nJnLcVbxcGoc6QskzRV7TrtxcxSTFpump` | $30+60\text{s}$ | $+1,223.34\text{ bps}$ | **$+495.04\text{ bps}$** | $+1,035.25\text{ bps}$ | $-435.17\text{ bps}$ | PASS | **FAIL** |
| `batch-100-02` | 156 | `2yw1oDJNEJJpZGN1rqaj3mVVLK4M1MmXEKBfLuu8pump` | $30+60\text{s}$ | $+2,629.05\text{ bps}$ | **$+1,825.38\text{ bps}$** | $+1,825.38\text{ bps}$ | $+2,165.60\text{ bps}$ | PASS | PASS |

- **Track 2 Win Rates**:
  * $30+60\text{s}$: $2.30\%$ (2 of 87)
  * $30+180\text{s}$: $2.30\%$ (2 of 87)
  * $60+60\text{s}$: $1.15\%$ (1 of 87)
  * $60+180\text{s}$: $1.15\%$ (1 of 87)
- **Net-Positive Union at $30+60\text{s}$ or $60+60\text{s}$**: Exactly **3 launches** (B2 Ord 42, B2 Ord 100, B2 Ord 156).

> [!WARNING]
> **Latency Destroys 66.7% of Track 2 Winners**: At $\Delta t = 5\text{s}$, 2 of the 3 net-positive launches at $30+60\text{s}$ / $60+60\text{s}$ (Ord 42 and Ord 100) flip to net negative. Only Ord 156 survives $5\text{s}$ execution latency.

---

## 3. Early Microstructure Feature Comparison ($30\text{s}$ and $60\text{s}$)

To understand what distinguishes tokens that appreciate from the broader market, we compare three distinct strata:
- **Group a**: Track 2 Net-Positive launches at $30+60\text{s}$ / $60+60\text{s}$ ($N = 3$: Ord 42, Ord 100, Ord 156).
- **Group b**: The 4 Graduated launches ($N = 4$: B1 Ords 7, 18, 137; B2 Ord 106).
- **Group c**: Track 2 Net-Negative launches ($N = 84$).

```
                      EARLY BUY VOLUME DISTRIBUTION AT 30s
     ┌──────────────────────────────────────────────────────────────────┐
     │ Group b (Graduated, Combined)   ████████████████████  149.12 SOL │
     │ Group a (Track 2 Net-Positive)  █████  41.08 SOL                 │
     │ Group c (Track 2 Net-Negative)  ██  19.63 SOL                    │
     └──────────────────────────────────────────────────────────────────┘
```

### Microstructure Features at Age 30s

| Metric | Group a: Net-Positive ($N = 3$)<br>Median (Mean) | Group b: Graduated ($N = 4$)<br>Combined Stream Median (Mean) | Group b: Graduated ($N = 4$)<br>Bonding Curve Alone | Group c: Net-Negative ($N = 84$)<br>Median (Mean) |
| :--- | :---: | :---: | :---: | :---: |
| **Total Trades (Count)** | **118.0** (144.7) | **207.0** (197.8) | **7.0** (8.0) | **52.0** (84.3) |
| **Non-Creator Buyers (Count)** | **85.0** (90.0) | **105.0** (93.3) | **6.0** (7.0) | **17.0** (37.5) |
| **Top Buyer Fraction** | **0.1250** (0.1181) | **0.4015** (0.3787) | **0.4407** (0.3833) | **0.2824** (0.4139) |
| **Creator Net SOL** | **+1.3337** (+0.1714) | **-0.1837** (-0.2851) | **+0.0494** (+0.0519) | **-0.2141** (-0.8440) |
| **Prior-Buyer Sell SOL** | **12.4916** (12.4462) | **3.3053** (3.4822) | **0.0000** (0.0000) | **7.2061** (11.7786) |
| **Gross Buy Volume (SOL)** | **41.0767** (35.5284) | **149.1209** (145.4855) | **85.0054** (85.0054) | **19.6331** (23.6721) |
| **Gross Sell Volume (SOL)** | **13.6598** (12.8356) | **3.3053** (3.4822) | **0.0000** (0.0000) | **12.2685** (16.5851) |

---

### Microstructure Features at Age 60s

| Metric | Group a: Net-Positive ($N = 3$)<br>Median (Mean) | Group b: Graduated ($N = 4$)<br>Combined Stream Median (Mean) | Group b: Graduated ($N = 4$)<br>Bonding Curve Alone | Group c: Net-Negative ($N = 84$)<br>Median (Mean) |
| :--- | :---: | :---: | :---: | :---: |
| **Total Trades (Count)** | **245.0** (353.0) | **378.0** (381.3) | **7.0** (8.0) | **56.5** (123.0) |
| **Non-Creator Buyers (Count)** | **170.0** (161.0) | **129.5** (131.5) | **6.0** (7.0) | **18.0** (51.5) |
| **Top Buyer Fraction** | **0.0846** (0.0879) | **0.3896** (0.3666) | **0.4407** (0.3833) | **0.2790** (0.4013) |
| **Creator Net SOL** | **-2.1924** (-1.2151) | **-0.6443** (-1.1391) | **+0.0494** (+0.0519) | **-0.3848** (-0.9511) |
| **Prior-Buyer Sell SOL** | **26.9624** (25.2074) | **7.6332** (6.4353) | **0.0000** (0.0000) | **9.7453** (15.5540) |
| **Gross Buy Volume (SOL)** | **51.9940** (51.1273) | **152.8784** (150.4449) | **85.0054** (85.0054) | **20.2838** (27.0325) |
| **Gross Sell Volume (SOL)** | **33.0358** (33.4636) | **7.6332** (6.4353) | **0.0000** (0.0000) | **19.7245** (22.8827) |

---

### Empirical Stratum Comparisons:

1. **Volume & Breadth Disparity**:
   - **Graduated Launches (Group b)**: Display overwhelming buying force. Across both curve and AMM, they register over **$145\text{ to } 150\text{ SOL}$ of gross buy volume** within 60s, driven by an initial instantaneous completion burst ($85.01\text{ SOL}$ in slot 0) followed by heavy secondary AMM demand.
   - **Net-Positive Launches (Group a)**: Require substantial broad-based participation to overcome friction. Median trade count reaches **118 at 30s** and **245 at 60s** (vs 52 and 56.5 in net-negative tokens), with **85 non-creator buyers** at 30s and **170 at 60s** (vs 17 and 18 in net-negative tokens).
   - **Net-Negative Launches (Group c)**: Suffer from immediate activity decay. Median trade count stalls at **56.5 trades by 60s**, gross buy volume remains low ($20.28\text{ SOL}$), and sell volume ($19.72\text{ SOL}$) immediately matches or exceeds buy volume.
2. **Top-Buyer Concentration**:
   - Net-positive tokens (Group a) exhibit low buyer concentration: top-buyer fraction falls from **$0.125$ at 30s** to **$0.085$ at 60s**, reflecting genuine decentralized buying interest.
   - Net-negative tokens (Group c) show high concentration: median top buyer fraction is **$0.282$ at 30s** (mean $0.414$), indicating that 1 or 2 wallets drive most of the early buying and subsequently dump.
3. **The Trap of Prior-Buyer Selling**:
   - In net-positive launches, prior-buyer selling is high in absolute terms ($12.49\text{ SOL}$ at 30s, $26.96\text{ SOL}$ at 60s) but is absorbed by incoming buying volume.
   - In net-negative launches, prior-buyer selling ($9.75\text{ SOL}$ median) overwhelms incoming demand, causing rapid price collapse.

---

## 4. Empirical Microstructure Analysis & The Timing Paradox

### 1. The Anatomy of Graduation: Instantaneous Slot 0 Completion
In our analysis of all 4 tokens that graduated to AMM pools across the 203 launches:
- `batch-100-01` Ord 7: 7 curve trades, all in slot 465708901 (age 0s), virtual SOL $\to 115\text{ SOL}$, real tokens $\to 0$.
- `batch-100-01` Ord 18: 7 curve trades, all in slot 465709410 (age 0s), virtual SOL $\to 115\text{ SOL}$, real tokens $\to 0$.
- `batch-100-01` Ord 137: 7 curve trades, all in slot 465712540 (age 0s), virtual SOL $\to 115\text{ SOL}$, real tokens $\to 0$.
- `batch-100-02` Ord 106: 11 curve trades, all in slot 465742201 (age 0s), virtual SOL $\to 115\text{ SOL}$, real tokens $\to 0$.

All 4 graduations were orchestrated by coordinated transaction bundles within the exact creation slot. None of them spent time "graduating slowly" over 30 to 60 seconds of on-curve trading.

### 2. The Adverse Selection Mechanism for $30\text{s}$ / $60\text{s}$ Curve Entries
Tokens that remain on the bonding curve at 30s or 60s are tokens that **failed to graduate in the opening burst**. Once the initial block passes:
1. **The $6.88\%$ Baseline Friction Hurdle**: To break even on a $0.05\text{ SOL}$ position, the token must appreciate by at least $+688\text{ bps}$ ($246\text{ bps}$ curve fees + $29\text{ bps}$ price impact + $413\text{ bps}$ MEV tip/priority fees).
2. **Sniper Liquidity Extraction**: The early snipers who bought in the first 5 seconds begin selling off their positions (prior-buyer selling), driving prices down.
3. **Severe Asymmetry**: Only $1.15\%\text{ to } 4.85\%$ of launches overcome this hurdle. Over $95\%$ of curve entries at 30s/60s lose money.

### 3. Filter Falsification: Group a Microstructure Thresholds Are Not a Positive-EV Separator
A naive interpretation of Group a's microstructure medians might hypothesize that filtering for these characteristics—specifically:
- Non-creator buyers: $\ge 80$
- Top-buyer fraction: $\le 0.15$ ($15\%$)
- Gross buy volume: $\ge 30.0\text{ SOL}$

would isolate winning launches. We evaluated this filter across the entire active Track 2 cohort ($N = 87$) at both decision checkpoints:

* **At Age 30s (Selected $N = 12$ Launches)**:
  - **11 of 12 ($91.67\%$) lose money** at $30+60\text{s}$. Only Ordinal 100 achieves a temporary gain ($+495.04\text{ bps}$).
  - **12 of 12 ($100.0\%$) lose money** at $30+180\text{s}$. Ordinal 100 collapses from $+495.04\text{ bps}$ to **$-7,760.14\text{ bps}$**.
* **At Age 60s (Selected $N = 19$ Launches)**:
  - **18 of 19 ($94.74\%$) lose money** at $60+60\text{s}$. Only Ordinal 42 achieves a slight gain ($+155.24\text{ bps}$).
  - **19 of 19 ($100.0\%$) lose money** at $60+180\text{s}$. Ordinal 42 drops from $+155.24\text{ bps}$ to **$-802.95\text{ bps}$**.

This proves empirically that broad buyer participation and high volume are **necessary conditions for upward price movement, but they are NOT sufficient positive-EV separators**. High-volume curve environments attract intense sniper and creator liquidity extraction that overpowers secondary buyers within 60 to 180 seconds.

### 4. Post-Graduation PumpSwap AMM Net-Return Evaluation (Backlog BL-06)

Because 100% of graduated tokens ($N = 4$) completed their bonding curve in slot 0 (age 0s) and traded exclusively on PumpSwap AMM thereafter, we evaluated hypothetical realistic net returns on $0.05\text{ SOL}$ positions (accounting for constant-product AMM vault impact, standard PumpSwap $120\text{ bps}$ swap fees, and $2.11\text{M}$ lamports round-trip Jito tip/priority fee) across all 4 continuous AMM pools up to each token's `mint` page-cap ceiling:
- `batch-100-01` Ord 7: `7C8Up3xn...` (pool `DaC6...`, ceiling `51s`, 423 verified swaps)
- `batch-100-01` Ord 18: `XeZDzWwB...` (pool `Cfwa...`, ceiling `84s`, 365 verified swaps)
- `batch-100-01` Ord 137: `HD3YicTJ...` (pool `HuNZ...`, ceiling `67s`, 786 verified swaps)
- `batch-100-02` Ord 106: `3RWWrY7F...` (pool `4oGk...`, ceiling `193s`, 616 verified swaps)

Any horizon extending past a pool's page-cap ceiling fails closed as `unavailable` (`reason = 'horizon_exceeds_page_cap'`).

#### Empirical AMM Trajectory & Net Return Table

| Launch | Horizon / Checkpoint | Duration | Status | Gross Marginal Price Return | Realistic Net Return ($0.05\text{ SOL}$) | Net PnL (SOL) | Ruling & Dynamics |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **B1 Ord 7** | `age = 5s -> 30s` | 25s | `supported` | $-384.89\text{ bps}$ | **$-1,002.18\text{ bps}$** | $-0.005117$ | Immediate post-migration selloff |
| (cap: 51s) | `age = 15s -> 45s` | 30s | `supported` | $+254.10\text{ bps}$ | **$-390.78\text{ bps}$** | $-0.001995$ | Gain insufficient to clear friction |
| | `age = 30s -> 50s` | 20s | `supported` | $+170.01\text{ bps}$ | **$-471.24\text{ bps}$** | $-0.002406$ | Gain insufficient to clear friction |
| | `age = 30s -> 60s+` | $\ge 30\text{s}$ | `unavailable` | `None` | `None` | `None` | Page cap ceiling hit at 51s |
| **B1 Ord 18** | `age = 5s -> 30s` | 25s | `supported` | $+70.24\text{ bps}$ | **$-566.51\text{ bps}$** | $-0.002892$ | Drag eliminates modest gain |
| (cap: 84s) | `age = 15s -> 45s` | 30s | `supported` | $+263.12\text{ bps}$ | **$-381.92\text{ bps}$** | $-0.001950$ | Friction exceeds price appreciation |
| | `age = 30s -> 50s` | 20s | `supported` | $+210.27\text{ bps}$ | **$-432.45\text{ bps}$** | $-0.002208$ | Friction exceeds price appreciation |
| | `age = 30s -> 60s` | 30s | `supported` | $+328.72\text{ bps}$ | **$-319.08\text{ bps}$** | $-0.001629$ | Friction exceeds price appreciation |
| | `age = 30s -> 84s` | 54s | `supported` | $+518.80\text{ bps}$ | **$-137.16\text{ bps}$** | $-0.000700$ | $+5.19\%$ gross gain still net-negative |
| | `age = 30s -> 90s+` | $\ge 60\text{s}$ | `unavailable` | `None` | `None` | `None` | Page cap ceiling hit at 84s |
| **B1 Ord 137** | `age = 5s -> 30s` | 25s | `supported` | $-320.61\text{ bps}$ | **$-940.74\text{ bps}$** | $-0.004803$ | Post-migration distribution selloff |
| (cap: 67s) | `age = 15s -> 45s` | 30s | `supported` | $-182.23\text{ bps}$ | **$-808.28\text{ bps}$** | $-0.004127$ | Continuous secondary dump |
| | `age = 30s -> 50s` | 20s | `supported` | $+150.69\text{ bps}$ | **$-489.80\text{ bps}$** | $-0.002501$ | Friction exceeds price appreciation |
| | `age = 30s -> 60s` | 30s | `supported` | $+291.41\text{ bps}$ | **$-355.12\text{ bps}$** | $-0.001813$ | Friction exceeds price appreciation |
| | `age = 30s -> 84s+` | $\ge 54\text{s}$ | `unavailable` | `None` | `None` | `None` | Page cap ceiling hit at 67s |
| **B2 Ord 106** | `age = 5s -> 30s` | 25s | `supported` | $+929.68\text{ bps}$ | **$+254.62\text{ bps}$** | $+0.001300$ | Early secondary momentum |
| (cap: 193s) | `age = 15s -> 45s` | 30s | `supported` | $+407.20\text{ bps}$ | **$-245.28\text{ bps}$** | $-0.001252$ | Distribution dip flips net return negative |
| | `age = 30s -> 50s` | 20s | `supported` | $-191.18\text{ bps}$ | **$-817.59\text{ bps}$** | $-0.004174$ | Severe secondary dump ($-8.18\%$) |
| | `age = 30s -> 60s` | 30s | `supported` | $+327.75\text{ bps}$ | **$-320.96\text{ bps}$** | $-0.001639$ | Rebound insufficient to clear friction |
| | `age = 30s -> 84s` | 54s | `supported` | $+1,047.48\text{ bps}$ | **$+367.82\text{ bps}$** | $+0.001878$ | Secondary run clears friction |
| | `age = 30s -> 90s` | 60s | `supported` | $+1,088.59\text{ bps}$ | **$+407.17\text{ bps}$** | $+0.002079$ | Secondary run clears friction |
| | `age = 60s -> 120s` | 60s | `supported` | $+938.69\text{ bps}$ | **$+263.89\text{ bps}$** | $+0.001347$ | Secondary run clears friction |
| | `age = 30s -> 180s` | 150s | `supported` | $+1,228.99\text{ bps}$ | **$+541.57\text{ bps}$** | $+0.002765$ | Sustained run up to cap ceiling |
| | `age = 30s -> 193s` | 163s | `supported` | $+966.43\text{ bps}$ | **$+290.32\text{ bps}$** | $+0.001482$ | Terminal pre-cap checkpoint |
| | `age = 30s -> 240s+` | $\ge 210\text{s}$ | `unavailable` | `None` | `None` | `None` | Page cap ceiling hit at 193s |

#### Key Findings from AMM Evaluation:
1. **100% Loss Rate at Core Intermediate Checkpoints**:
   - At `15s -> 45s`, **4 of 4 pools (100.0%) produce net losses** after friction.
   - At `30s -> 50s`, **4 of 4 pools (100.0%) produce net losses** after friction.
   - At `30s -> 60s`, **3 of 3 verified pools (100.0%) produce net losses** after friction (1 pool unavailable due to page cap).
2. **Sniper Liquidity Extraction Overwhelms Migrated Pools**:
   - Across the 3 Batch 1 graduated tokens (Ords 7, 18, 137), **100% of verified post-graduation checkpoints produce net losses**. The gross price gains are either negative or insufficient ($<600\text{ bps}$) to cover the round-trip AMM swap fee ($120\text{ bps} \times 2 = 240\text{ bps}$), price impact, and $2.11\text{M}$ lamports ($413\text{ bps}$) fixed transaction friction.
   - In B1 Ord 18, even a strong gross price increase of $+518.80\text{ bps}$ ($+5.19\%$) at age 84s fails to break even, resulting in a net return of **$-137.16\text{ bps}$**.
3. **Severe Distribution Dip Even in Secondary Winners**:
   - In Batch 2 Ord 106 (the only token that rallied past 84s), early post-migration trading suffered severe distribution selloffs: the net return plummeted to **$-817.59\text{ bps}$ ($-8.18\%$)** at `30s -> 50s` and **$-320.96\text{ bps}$** at `30s -> 60s`. A trader entering at 30s would have suffered an immediate drawdown before any hypothetical recovery.
4. **Conclusion on Secondary AMM Viability**:
   - Migrating to an AMM pool does not create an immediate buying edge for outside participants. Rather, the newly seeded AMM pool provides instant exit liquidity for the coordinated slot-0 curve accumulators who captured the graduation bundle. Post-graduation AMM trading exhibits the exact same adverse-selection dynamics as bonding curve trading.

---

## 5. Go / No-Go Recommendation for `batch-100-04` ($50,300$ Credits)

### Formal Recommendation: **STRICT NO-GO**

```
========================================================================================
                          BATCH-100-04 DECISION MATRIX
========================================================================================
  Target Proposed Budget:         50,300 Helius RPC Credits
  Launches Evaluated:             N = 190 Outcome-Verified (203 Historical)
  Track 1 Win Rate (30+60s):      4.85% (5 of 103)
  Track 2 Win Rate (30+60s):      2.30% (2 of 87)
  Persistent-Flow Win Rate:       0.00% (0 of 16)
  Falsifiable Positive-EV Found:  FALSE (0 robust edges identified)
  --------------------------------------------------------------------------------------
  FINAL DECISION:                 STRICT NO-GO (DO NOT ALLOCATE CREDITS)
========================================================================================
```

### Objective Justification:

1. **No Falsifiable Positive-EV Hypothesis Exists**:
   - An allocation of $50,300$ credits can only be justified if there is a specific, falsifiable hypothesis that a certain feature combination yields positive expected value (net of friction).
   - Across $N = 190$ outcome-verified launches across Batches 1, 2, and 3, **every tested curve entry strategy is severely negative-EV**:
     * Naive 30s entry: $-7.01\%\text{ to } -7.33\%$ median net return.
     * Naive 60s entry: $-6.86\%\text{ to } -6.89\%$ median net return.
     * Opening persistent flow ($N = 16$): $-17.53\%$ net return at $+60\text{s}$, $-62.86\%$ at $+180\text{s}$, with $0.00\%$ win rate.
     * High-breadth / high-volume filtered entries: $91.67\%\text{ to } 94.74\%$ losses at $+60\text{s}$, and $100.0\%$ losses at $+180\text{s}$.
2. **Additional Data Collection Will Not Change Physical Market Friction**:
   - The $\ge 688\text{ bps}$ ($6.88\%$) friction floor is an immutable property of Solana transaction priority fees, Jito block inclusion tips, and Pump v3 bonding curve fee structures.
   - Collecting 100 more launches in `batch-100-04` will not alter this arithmetic; it will merely spend $50,300$ credits to collect more instances of $-7\%$ median losses.
3. **The Core Question Has Been Conclusively Answered**:
   - The original research goal was to determine whether automated, post-launch bonding curve trading at $30\text{s}$ or $60\text{s}$ is economically viable after execution friction.
   - The answer is **conclusively NO**. The structural combination of the $6.88\%$ friction hurdle, rapid sniper exits, and instantaneous age-0 graduation creates an insurmountable barrier for post-launch curve traders.

---

## 6. Traceability & Offline Reproducibility

The complete diagnostic is fully implemented and tested offline:
- Diagnostic Engine: [`suite/microstructure_diagnostic.py`](file:///Users/charafeddine/.gemini/antigravity/scratch/solana-token-research/suite/microstructure_diagnostic.py)
- CLI Audit Tool: [`scripts/audit_net_positive_and_graduated.py`](file:///Users/charafeddine/.gemini/antigravity/scratch/solana-token-research/scripts/audit_net_positive_and_graduated.py)
- Unit Tests: [`tests/test_microstructure_diagnostic.py`](file:///Users/charafeddine/.gemini/antigravity/scratch/solana-token-research/tests/test_microstructure_diagnostic.py) (8 passing unit tests, $13.56\text{s}$)
- Full Test Suite: 166 passing tests across the repository.
- Total Credits Consumed in `BL-05` & `BL-06`: **0 Helius Credits** (17,348 cumulative).
