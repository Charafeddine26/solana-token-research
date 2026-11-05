# Execution validation

## Tracked mainnet replay

The source is `fixtures/live-v3.json` with SHA-256 `5f062a81808af9331cacaec0cf18e30f7156cd1312b1119094f7bdb6d0979b83`. Both records are dated 2026-11-04 UTC. The replay reads amounts from the saved instruction bytes and recomputes them from the reserves and fee rates. It checks the resulting amounts against the CPI events and actual Token-2022 transfers. For the buy, the opening reserves are inferred by inverting its trade event. For the sell, the buy's separately saved post-state agrees with all four implied pre-reserves. Fee rates come from each invocation's event, so this check establishes amounts conditional on reported rates. It does not independently establish the governing fee schedule.

| Item | Buy at slot 465375833, index 355, instruction 3 | Sell at slot 465375843, index 69, instruction 2 |
|---|---:|---:|
| Instruction budget or raw input | 1,220,000,000 lamports | 38,850,947,065,560 raw tokens |
| Token transfer, raw | 38,850,947,065,560 out | 38,850,947,065,560 in |
| Gross reserve delta, lamports | +1,204,938,271 | −1,204,938,270 |
| Protocol fee, lamports | 11,446,914 | 11,446,914 |
| Creator fee, lamports | 3,614,815 | 3,614,815 |
| Buyback share inside protocol, lamports | 5,723,457 | 5,723,457 |
| Trader's trade cash flow, lamports | −1,220,000,000 | +1,189,876,541 |
| Observed network fee, lamports | 3,505,000 | 755,000 |
| Seeded token account deposit, lamports | 2,039,280 | 0 |
| Other top-level System transfer, lamports | 1,100,000 | 750,000 |
| Trader's actual total lamport delta | −1,226,644,280 | +1,188,371,541 |
| Curve's actual lamport delta, including retained fees | +1,214,276,543 | −1,195,599,998 |

The buyer's System transfer into the curve was 1,220,000,000 lamports. The final curve increase was smaller by the buyback amount, which independently matches the recipient's lamport increase. The sale paid the trader after fees and separately paid buyback. With the registered 5,000-lamport single-signature base assumption, the observed network fees leave 3,500,000 and 750,000 lamports respectively. The sell also explicitly requested 80,000 CUs at 9,375,000 micro-lamports per CU, reproducing that 750,000-lamport charge. The separate top-level transfers were reconciled as cash movements with no asserted tip attribution. The deposit is a separate cash movement with no refund in these two records. [Buy transaction](https://explorer.solana.com/tx/44Fj2YB9WWviN28WxygfCUYZnJN7NX4khVAewcK2UJT8rVTK7v6vGknXHFxkQK6goduwq8QptKH4qL7Zw7v3EGYS), [sell transaction](https://explorer.solana.com/tx/2wSWVSam6VUChxnbRv7o9mAVU7MK8QSsZtyhSkpBSb4TvbaVovp2X116vVgdcSemJ5LBk4DVQdoh8Bg3fwezwWna), [Solana fee structure](https://solana.com/docs/core/fees/fee-structure)

## Local cache replay

The reproducible audit scans full cached transaction bodies in receipt/key order, takes the first full body per signature within each database, and checks only the two v3 routes. Counts are instruction invocations, so multiple invocations may share a signature. Signature-only rows are excluded. The script is an arithmetic audit of saved copies. It does not certify byte agreement across overlapping pages, scope completeness, historical cutoff states, deployment activation, or launch-level coverage. The aggregate checks use event-inferred reserves and event-reported fee rates. The independent anchor and full wallet/curve/buyback cash reconciliation above apply to the tracked pair.

| Database | Unique full bodies | Buys reproduced | Sells reproduced | Unavailable target invocations |
|---|---:|---:|---:|---|
| `pilot.sqlite` | 15,667 | 1,503 | 1,174 | 1,369 buy instructions in failed transactions plus 14 outside the observed variant gate. 54,139 signature-only page rows excluded. |
| `research/operational-checkout-02/pipeline.sqlite` | 333 | 60 | 37 | 0 in these routes |

Nine reproduced pilot buys distinguish the fee calculation order. For example, signature `5Luckm6WZb8n2jmRSHEKjtXQknzhNpdWimc37gufyK2oMXS1pmfcJ2jXsiWvC7F3yWUEVDK5CF8Rm7xqSgfcr6GN`, invocation `1.0`, budgets 354,186,338 lamports. At rates 95 and 30 bps, the initial net is 349,813,667. Independent ceilings yield 3,323,230 and 1,049,442 lamports. Correcting the budget overflow leaves 349,813,666 in gross reserve input and buys 3,428,927,450,495 raw units. Recomputing the creator fee after correction yields 1,049,441, which disagrees with the event. [Saved transaction signature](https://explorer.solana.com/tx/5Luckm6WZb8n2jmRSHEKjtXQknzhNpdWimc37gufyK2oMXS1pmfcJ2jXsiWvC7F3yWUEVDK5CF8Rm7xqSgfcr6GN)

The pilot cache held 937 address-history and 262 transaction lookups. The checkout cache held 42 address-history, 25 transaction, 6 slot and 6 block-time lookups. Neither had an account-state lookup or a history query scoped to the Pump Global or Pump Fees FeeConfig keys. Successful invocations show the charged rates and permission for the observed trader and instant. Extrapolation across a quiet cutoff or configuration write still needs evidence.

## Offline tests and remaining limits

`tests/test_execution_model.py` covers synthetic positive quotes and round trips, separate fee ceilings and pre-correction fees, real inventory and SOL limits, exact completion, fee tier boundary and configuration changes between legs, missing and inconsistent evidence, unsupported route and path transitions, ambiguous delay, entry-only support, slippage, oversized orders, and tiny positions where fees dominate. It also checks the tracked v3 pair and injects missing status, a wrong prior anchor and a synthetic failure into copies of saved input. Synthetic results establish no historical execution coverage.

The full offline suite passed 103 tests. A first run in empty scratch state exposed the existing indicator tests' dependency on the untracked `pilot_state_reconstruction.py` hash input. The full rerun used a copy of that file in scratch. No SQLite database was copied.

The work verifies arithmetic for scoped observed v3 invocations. Deployments, fee epochs, permissions and usable reserves for the proposed historical delayed paths still require an adapter and additional evidence. Historical supported hypothetical round trips demonstrated here are zero.

## Independent review and follow-up

An independent reviewer reran the original targeted suite, examined the SDK tier and quote arithmetic, reproduced the two archive scans, and recalculated all nine rounding-sensitive buys from raw instruction and System CPI evidence. Every audited v3 buy had a native trader-to-curve transfer equal to the modeled debit and instruction budget. Every reproduced v3 invocation reported a 5,000-bps buyback split.

The review found that contradictory custody values or complete fee schedules could pass when two cutoffs mapped to one transaction position. It also found that the saved replay could accept a conflicting token mint or decimal count. The 0.1.1 follow-up rejects these conflicts, requires a matching six-decimal Token-2022 transfer and matching native buy transfer, and withholds other buyback splits or unverified exact-input budget residuals. The full rerun passed 107 offline tests and reproduced the same 2,774 invocations and tracked cash checks.

The reviewer also tested the fixed historical exit assumption on a synthetic quiet market. At the reference size the fixed-state exit gave −1,399,443 lamports versus −1,244,571 using the entry-updated state at exit. This isolates the effect of the counterfactual approximation for that synthetic case. Integration still requires independently verified deployed mechanics and both-leg account evidence under the [adapter acceptance plan](execution-historical-evidence-adapter.md#acceptance-before-integration).
