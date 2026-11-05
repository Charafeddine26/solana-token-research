# Offline pilot exploration

The delivery validation remains **inconclusive** under its original criteria. The exploratory analysis covers all **100 pilot launches**, with 95 complete indexed curve windows and five partial windows. It uses saved evidence only.

## The unresolved provisional buy

The saved processed notification for `LhBgYc5bYftfPpAFGNiFoskNwFQJNPpifRAPWTDm9y7gBYMugvEU6xVqF89fripWhjErCMhnJmNhVZ3aDzhCj8r` names slot **465449970** and reports `err: null`. Re-decoding the 56 saved log lines reproduced the same buy for mint `D9kqcw4AfkQRyWhsMvhsacfBMoQcdvibUYNYS8Khpump`, with **4,610,355,322 curve lamports** and **44,078,188,485,658 raw token units**. The logs show a complete program stack and no truncation marker. The signature appeared once in the saved notifications.

The Pump event timestamp was **1793827117**, launch age 59 seconds. The finalized query selected successful curve transactions with **block time strictly below 1793827118**. The saved finalized reference for a different curve contains signature `4Zd698x7Pa9EZFLeyZDob3TerondmQ5f7ko4aBFUtJmMkPQW4Q7kw4CW3psycoPWqhETsgoPXyYxk36UskcVxXg1` in the same slot with block time **1793827118**, exactly at the excluded boundary. The target curve's last saved matching slot is 465449967 at age 59.

**Classification: likely a reference window boundary mismatch, with the exact transaction's finalized status still unknown.** No parser failure or processed transaction error appeared in the saved evidence. A terminal reference page proves exhaustion of the requested filter. It cannot establish whether this exact signature finalized, was dropped, or would appear outside that filter. The saved caches contain no exact finalized lookup for the signature. The original unresolved classification and validation outcome stay intact.

## Participation, flow and concentration

Windows are half-open 30-second bins measured from finalized creation block time. The per-mint data includes buys and sells, distinct and returning addresses, net curve lamports, leading buyer flow share, and observed-address balance snapshots. Flow uses the curve-side quote before fees. A buyer address is not a person. For the early-selling measure, the address set is fixed to non-creator buyers from seconds 0–60, and a sale in seconds 60–120 is evidence of selling rather than proof of a full exit. Transfers can change balances without a sale.

| Retrospective window | Buy events | Sell events | Median distinct buyers per launch | Median distinct sellers per launch | Launches with net positive curve flow |
|---|---:|---:|---:|---:|---:|
| 0–30 s | 1,140 | 751 | 5 | 2 | 95/95 |
| 30–60 s | 235 | 248 | 0 | 1 | 11/95 |
| 60–90 s | 172 | 153 | 0 | 0 | 19/95 |
| 90–120 s | 68 | 159 | 0 | 0 | 11/95 |

These aggregates use the 95 complete curve windows. The five partial launches remain in the per-mint export, with their observed counts and coverage labels. Thirty-two of the 95 complete windows had at least one early non-creator buyer sell during seconds 60–120. The buy-flow concentration measure includes the creator. Its median leading-address share in the first minute was **22.9%** in the 45 launches with at least five non-creator buyers and **87.0%** in the other 50.

Observed-address balance snapshots are a separate concentration measure. They use the latest saved post-transaction token-account snapshots, grouped by observed owner and excluding identified curve and pool accounts. Stale snapshots, unsampled accounts, escrows and unresolved ownership limit the denominator. At age 60, the top-five share was calculable for **77/95** complete curve cases and its median was 100%. At age 120, it was calculable for **71/95**, also with a 100% median. The median positive observed-address count was one at both cutoffs. These are shares of recorded balances and cannot stand in for a complete holder distribution.

## Receipt time versus event time

| Launch age | Creation absent at cutoff | Launches with at least one trade received | Trade events received by cutoff | Retrospective trade events by chain age | Coverage verified at cutoff |
|---|---:|---:|---:|---:|---:|
| 60 s | 48/100 | 43/100 | 43 | 2,846 | 0/100 |
| 120 s | 46/100 | 54/100 | 1,152 | 3,741 | 0/100 |

Receipt-time rows use the original collector receipt cutoff. They describe features computable from data already received, with unknown live materialization time. At age 120 **no second-minute trade events had arrived**. The live pilot therefore could not evaluate second-minute exits at the decision cutoff. Missing inputs cannot be interpreted as observed zero activity or backfilled into that decision. The primary pattern comparisons below are retrospective only.

## Verified curve-price outcomes

The retrospective decision cutoff is launch age **120 seconds**. Compare the latest verified marginal SOL curve price in **[90,120)** with the latest in **[150,180)** or **[270,300)**. Those are nominal +60 s and +180 s horizons, with endpoint ages recorded per case. Actual intervals between observations were 46–80 s and 171–205 s respectively. The ratio is virtual quote reserves divided by virtual base reserves, adjusted for decimals. To verify the path, require the final curve history to cover the window, a supported Pump event, the matching base token transfer under the swap instruction, and virtual reserve changes that reconcile with the event amounts. The calculation uses the post-trade reserve ratios. These are price changes, with no modeled fill, fees, slippage or executable return.

| Outcome status | +60 s | +180 s |
|---|---:|---:|
| Verified curve-price change | 13 | 6 |
| No recent baseline trade at age 120 | 66 | 66 |
| Baseline present, no recent horizon trade | 16 | 23 |
| Partial curve history without observed transition | 2 | 2 |
| Migration or curve transition in window | 3 | 3 |
| **All enrolled** | **100** | **100** |

SAGAS and America's Hero Dog have capped curve and mint pages. Pumponomics, Pikachu Strategy and Elon Musk migrated or reached the recorded transition at launch age 0. Their missing post-transition curve outcomes are distinct from missing trades on quiet curves. The PumpSwap prototype and its unresolved events remain separate from these price outcomes. None of these five launches were assigned a zero or losing price outcome.

## Three exploratory comparisons

The definitions were fixed for this analysis. Each row shows upward movements among verified outcomes, the median observed move, and the missing share of the complete-curve stratum. Missingness is substantial and differs between groups. Launches with observed outcomes are a selected subset. No test or score was fit.

| Pattern | Present / absent cohort sizes | +60 s present | +60 s absent | +180 s present | +180 s absent |
|---|---:|---|---|---|---|
| At least five distinct non-creator buyers in 0–60 s | 45 / 50 | 5/9 up, median +0.99%, 80.0% missing | 1/4 up, median −1.12%, 92.0% missing | 2/4 up, median −0.52%, 91.1% missing | 0/2 up, median −11.40%, 96.0% missing |
| Positive net curve flow in both first-minute bins | 11 / 84 | 4/4 up, median +10.03%, 63.6% missing | 2/9 up, median −1.47%, 89.3% missing | 2/3 up, median +1.16%, 72.7% missing | 0/3 up, median −4.50%, 96.4% missing |
| Any first-minute non-creator buyer sells in 60–120 s | 32 / 63 | 5/10 up, median −0.24%, 68.8% missing | 1/3 up, median −0.94%, 95.2% missing | 2/5 up, median −2.20%, 84.4% missing | 0/1 up, median −18.29%, 98.4% missing |

- **Participation:** PumpFundMe met the threshold and fell **38.73%** at +60 s. Strata Perps missed the threshold and rose **4.60%** at +60 s. The broader participation group also had less concentrated buying, so this comparison cannot separate the two.
- **Persistence:** The four observed +60 s gains make this a candidate for a future test. Shoggoth rose **12.57%** without persistence, and Koop met the condition but fell **2.24%** at +180 s. Seven of the 11 persistent launches have no verified +60 s outcome.
- **Early selling:** Volition Cat had an early buyer sell and still rose **32.85%** at +60 s. The verified outcome counts are too small to interpret the presence or absence of a sale as a stable directional result.

Freeze these definitions before testing any rule on future launches. Evaluate all newly enrolled launches and their missing outcomes, with predeclared no-signal, momentum, and simple participation comparisons. The pilot remains exploratory and retrospective.

[Per-mint, per-window metrics and price evidence](pilot-exploratory-metrics.json) · [Original inconclusive validation](provisional-validation-report.md) · [Repeat delivery plan](provisional-validation-repeat.md)
