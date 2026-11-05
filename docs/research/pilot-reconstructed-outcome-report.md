# Pilot outcome coverage after curve state reconstruction

Using the saved pilot data, the age-120 decision now has **78 verified modeled curve-price outcomes at +60 seconds** and **74 at +180 seconds**. The original age-120 comparisons had 13 and six. The pilot remains exploratory. The original pilot files and inconclusive delivery validation are preserved.

| Outcome across all 100 launches | Age 120 to 180 (+60 s) | Age 120 to 300 (+180 s) |
|---|---:|---:|
| Verified under the original recent-trade requirement | 13 | 6 |
| Verified after reconstruction | **78** | **74** |
| Newly verified / original outcomes withdrawn | 67 / 2 | 70 / 2 |
| Verified unchanged reserve state | 49 | 34 |
| Verified changed reserve state | 29 | 40 |
| Insufficient saved history | 1 | 1 |
| Recorded migration or curve completion | 3 | 3 |
| Configuration change or another unsupported state transition | 18 | 22 |
| Executable exit unavailable, independent of price outcome | 100 | 100 |

The after categories sum to 100 at each horizon. The last row is a separate execution field. Two original price outcomes at each horizon are now withheld because fee instructions interrupt their verified state paths. Outcomes verified by both methods have identical numerical changes. All 49 and 34 newly verified unchanged outcomes had no supported swap between the decision and horizon.

## Reconstruction policy

The state being compared is the Pump curve's modeled **virtual SOL and token reserve pair**. The analysis verifies saved finalized curve and mint page filters, continuation links, transaction order and the creation anchor. A terminal scope covers the requested window. A capped scope supports only its ordered prefix, stopping before its final saved block-time second because more rows could share that timestamp. The earlier of the two scope ends limits coverage. Failed transactions are excluded from the state changes.

The reconstruction starts with the matching Pump creation reserve event. It binds each supported buy or sell to its curve-vault transfer and checks the signed reserve delta in instruction order. A verified pair can be carried through an intervening interval only if the saved scopes cover it and the state path has no barrier. An observed configuration change, fee instruction, account extension, unexplained curve or vault reference, or unsupported operation breaks the segment. A new segment can establish a fresh anchor before the decision if two subsequent supported swaps reconcile. A barrier within the decision-to-horizon interval blocks that comparison even if a new anchor is established later. Recorded migration or curve completion ends the modeled curve path.

Price is the reserve ratio at each half-open cutoff, adjusted for decimals. The export assigns zero change only when both verified reserve pairs are equal. Unavailable cases have a null price change and a reason. The indexed curve and mint histories support the modeled reserves. They do not provide an executable quote, a complete vault or holder audit, or evidence that a sale of a specified size could clear.

### The five partial pilot cases

| Launch | Saved evidence | Age-120 outcomes |
|---|---|---|
| SAGAS | Both saved prefixes extend through age 314 | Verified changed at both horizons. −15.79% at +60 s and +8.65% at +180 s |
| America's Hero Dog | Common prefix reaches age 8 | Insufficient history at both horizons |
| pumponomics | Curve completion or migration recorded at launch | Transition at both horizons |
| Pikachu Strategy | Curve completion or migration recorded at launch | Transition at both horizons |
| Elon Musk | Curve completion or migration recorded at launch | Transition at both horizons |

SAGAS keeps its partial ten-minute label. Its verified prefix outcomes enter the all-launch coverage totals. The pattern comparison below keeps the original 95 complete-window members and their original classifications.

## Same age-120 pattern comparisons

Each result is **up / unchanged / down**, with the median price change in parentheses. Verified counts are the three numbers added together. Missing counts are the stratum size minus that total. No pattern definition, membership or threshold was changed.

| Fixed pattern and stratum | Launches | +60 s before → after | +180 s before → after |
|---|---:|---|---|
| At least five non-creator buyers in the first minute · present | 45 | 5/0/4 (+0.99%) → 5/18/11 (+0.00%) | 2/0/2 (-0.52%) → 2/13/16 (-0.02%) |
| At least five non-creator buyers in the first minute · absent | 50 | 1/0/3 (-1.12%) → 4/31/8 (+0.00%) | 0/0/2 (-11.40%) → 8/22/12 (+0.00%) |
| Positive net curve SOL flow in both first-minute bins · present | 11 | 4/0/0 (+10.03%) → 4/4/3 (+0.00%) | 2/0/1 (+1.16%) → 2/3/4 (+0.00%) |
| Positive net curve SOL flow in both first-minute bins · absent | 84 | 2/0/7 (-1.47%) → 5/45/16 (+0.00%) | 0/0/3 (-4.50%) → 8/32/24 (+0.00%) |
| A first-minute non-creator buyer sells in seconds 60–120 · present | 32 | 5/0/5 (-0.24%) → 4/12/10 (+0.00%) | 2/0/3 (-2.20%) → 2/7/13 (-0.16%) |
| A first-minute non-creator buyer sells in seconds 60–120 · absent | 63 | 1/0/2 (-0.94%) → 5/37/9 (+0.00%) | 0/0/1 (-18.29%) → 8/28/15 (+0.00%) |

The persistent-flow group had four gains in four measured +60-second outcomes before reconstruction. It now has **four gains, four unchanged and three declines across all 11 launches**. Its median moves from **+10.03% to 0.00%**. The median for the group without persistence also becomes 0.00%. Broader early participation likewise has a zero median on both sides at +60 seconds after reconstruction. The expanded sample gives a different picture from the recent-trade subset and still leaves unavailable outcomes. None of these comparisons establishes a trading rule or an executable return.

## Collector availability

The table above is retrospective. The receipt-time evidence is unchanged. By age 120, 1,152 of 3,741 retrospective opening events had been received, and no second-minute events had arrived. The finalized page evidence used for state reconstruction arrived later. It supplies outcome labels, never features for the earlier decision. An absent or late signal remains absent from the as-of comparison.

## Fixed research checkpoints for the next untouched cohort

| Decision checkpoint from launch | +60 s outcome cutoff | +180 s outcome cutoff | Features defined at the decision |
|---|---:|---:|---|
| Age 30 s | Age 90 s | Age 210 s | Descriptive first-bin non-creator buying participation, net curve SOL flow and observed flow concentration in [0,30) |
| Age 60 s | Age 120 s | Age 240 s | First-minute participation and the unchanged two-bin positive-flow condition, using [0,30) and [30,60) |

These ages are research checkpoints. The age-120 early-selling definition requires seconds 60–120 and is unavailable as a feature at either earlier checkpoint. Freeze these windows, original pattern definitions and price verification rules before enrollment. Admit future launches in feed order and retain all planned decisions, including quiet, migrated and incomplete cases.

For each checkpoint, retain the original launch anchor available to the collector, subscription acknowledgement and coverage evidence, feature input receipts and actual feature availability time. Audit the decision age against finalized creation time. A provisional launch clock can be reported separately, with its timestamp uncertainty. If the necessary launch anchor or required evidence had not arrived at the cutoff, the finalized replay must not backdate the signal. Report **on time**, **late** with the delay when a supported signal subsequently became available, or **unavailable** with the reason. Count all planned decisions in the denominator. Use finalized reconstruction only on the outcome side. Report the four state statuses and executable exit availability separately.

[Reconstructed per-launch outcomes and evidence](pilot-reconstructed-outcomes.json) · [Original exploratory report](pilot-exploratory-report.md) · [Original per-launch metrics](pilot-exploratory-metrics.json)
