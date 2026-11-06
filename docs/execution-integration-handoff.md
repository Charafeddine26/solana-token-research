# Execution integration handoff

Branch `research/execution-model` starts at `ed84b74`. It adds an offline module and replay utility for standard Pump SOL v3. A coordinator can review or bring over this commit independently of the collection branch.

| Readiness dimension | Status |
|---|---|
| Mathematical prototype | Complete for the documented v3 scope. Uses exact integer amounts and fractional results. |
| Verified against saved transactions | Yes, within the observed replay scope. 2,774 matching invocations across the two cache scans and two tracked cash reconciliations. |
| Ready for integration | Ready for offline review and adapter development. The production evidence adapter and independent integration acceptance are pending. |
| Capable of supported historical round trips | The model accepts sufficient attestations and produces synthetic complete paths. The inspected archives yielded zero certified historical round trips. |

## Integration points

The [historical evidence adapter specification](execution-historical-evidence-adapter.md) defines the proof contract, cache validity and failure rules.

1. Start with a separate post-batch read-only adapter. Reuse `research_materialize.materialize`'s joined ordered curve/vault/mint evidence, including `research_transactions.position`, raw cache keys, creation anchors, coverage and barriers. Extend evidence derivation separately to retain all four reserves and associated physical balances. `curve_evidence.classify` and `reconstruct` give coverage and transition context, while `decode` and the pinned event parser retain the underlying fields.
2. Form a `Boundary` for each resolved insertion point, keyed by mint, curve, cutoff second, slot and transaction index. The adapter should verify history and boundary semantics before constructing `HistoricalState`, `HistoricalFees`, `HistoricalPermissions` and `HistoricalPath`. Resolve evidence references to raw byte digests, ordered boundaries, deployment identifiers and account provenance. Reused configuration epochs still need per-boundary validity proofs. Missing inputs stay absent.
3. Call `suite.execution_model.quote` for standalone state quotes or `round_trip` for two-leg scenarios. Use `suite.execution_observed.replay_observed_v3` for invocation checks only. A producer that serializes output should use exact numerator and denominator pairs for `Fraction` values and explicit field names for dataclasses. Keep a separate versioned execution coverage denominator and store on-time decision evidence independently for prospective use.
4. Before publishing supported records, independently validate both pre-states, deployment and fee intervals, permission evidence and actual reserve movement on a sealed cohort. Keep these results separate from the current `prospective.hypothetical` result path and marginal outcomes until that gate passes.

## Minimum incremental acquisition

| Evidence | Required boundary and join | Reuse and acquisition frequency | Candidate acquisition method |
|---|---|---|---|
| Pump Global PDA `4wTV1YmiEkRvAtNtsSGPtUrqRYQMe5SKy2uB4Jjaxnjf` and Pump Fees FeeConfig PDA `8Wf5TiAheLUqBrKXeYg2JtAFFMWtKdG2BSFgqUcPVwTt` | Base account bytes at or before the earliest insertion point plus each successful writable mutation through the last exit. Resolve Global creator-fee gate, buyback rate and recipients, and the complete SOL tiers. Use signature, slot, index and instruction order for same-slot changes. | Shared per cluster, program/deployment and half-open activation interval. Acquire a batch baseline and journal changes. Refresh or reestablish after gaps. | Separate exact-account history, filter successful writable transactions after retrieval, and replay recognized writes from a verified anchor. For a prospective pilot capture raw accounts together using finalized `getMultipleAccounts` and reconcile its context slot to the write history. A transaction mentioning the account alone gives no account bytes. |
| Pump and Pump Fees Program/ProgramData accounts and upgrade/deploy transactions | Record loader, executable hash or independently verified build identity, effective activation order/slot, and applicable runtime or feature changes. Join by program IDs from the trade and its accounts. | Shared per deployment. Capture once and refresh at each upgrade or unidentified gap. | Resolve the upgradeable ProgramData pointers from the program accounts, retain ordered loader deployment/upgrade evidence or use a trusted archived account stream. Current executable bytes establish only the sampled epoch. |
| Mint, bonding curve PDA and Token-2022 curve vault | Launch creation signature and exact mint/curve/vault roles. At minimum obtain one full early account or creation anchor, prove the real and virtual reserve values, verify raw vault and physical SOL/deposits/liabilities, then replay every relevant write through both legs. Target cutoff ages for registered 30/60 checkpoints are 35, 65, 95, 125, 215 and 245 s. | Per launch. Deduplicate between horizons and across mint, curve and vault histories. Verify at each materially changed or insufficiently anchored boundary. | First reuse the existing finalized pages and CPI traces. For future launches, save optional raw batched account reads with commitment, owner, data bytes, lamports, receipt time and context slot. Historical gaps need archived account versions, complete replay from an earlier trusted anchor, or pre/post account-write capture. |
| Route and scenario trader accounts | Mint extensions, creator identity/config and curve flags, fee recipient eligibility, and token account compatibility. If claiming a configured wallet, verify its Token-2022 base account and volume PDA, or include their setup and rent with layout top-up if required. | Fee recipient policy is shared per Global epoch. Mint/curve data per launch. User accounts per wallet/mint when material. | Derive from raw account snapshots and validated instructions. Keep funding, wallet choice and account-creation plan as explicit scenario policy when modeling a hypothetical trader. |
| Ambiguous ordering and missed receipts | Ordered writes or full block at ambiguous slots. Prospective records need the original local decision and receipt timestamps. Failed transactions need status and network fee when used to study execution attempts. | Only at ambiguous or missing boundaries. No live attempt telemetry is required for arithmetic-only scenarios. | Targeted archived `getBlock` with full transaction metadata, `getTransaction` by known signature, or existing journals. Incomplete timelines remain unavailable. |

**Estimated incremental provider cost.** An offline pass over saved artifacts costs zero requests. For a future 100-launch instrumentation pilot, use a planning example of one shared snapshot request plus two 100-result history pages for each of four shared accounts (Global, FeeConfig and two ProgramData accounts). This is 9 requests and about 81 credits before paging depth or retries. Two to six separate account reads per launch at one standard RPC credit add 200–600 requests and credits, for about **209–609 requests and 281–681 credits**. Aligning and batching snapshots may reduce this. Add approximately one credit per targeted archival transaction or block lookup. Deep shared histories can exceed the example sharply, especially if read-only references dominate. Enforce separate ceilings, verify current billing against the plan and measure actual page volumes. Historical account-version feeds or validator replay and storage are outside this estimate. Standard account RPC reads return the state of their context slot, so they cannot buy a missing historical pre-state. [Helius credit schedule](https://www.helius.dev/docs/billing/credits), [Solana account read API](https://solana.com/docs/rpc/http/getmultipleaccounts), [Solana deployment reference](https://solana.com/docs/core/programs/program-deployment)

The smallest useful follow-up is a shared epoch journal and one or two launch anchors with complete saved history, collected under a separate budget. Keep the account evidence in a sidecar keyed by chain, address and ordered write, with raw byte provenance. Consume the existing creation hints and completed cache pages after the active batch. This keeps the current research registration, cohort selection and collectors independent of the prototype.

## Files and commands

- `suite/execution_model.py` contains the gated quote and fixed-path round-trip calculator.
- `suite/execution_observed.py` checks saved v3 invocations separately.
- `scripts/audit_execution_replay.py` audits tracked fixtures and explicit read-only archive paths.
- `tests/test_execution_model.py` contains synthetic cases and saved-fixture replay checks.
- `docs/execution-evidence-gap.md`, `docs/execution-model-spec.md`, `docs/execution-validation.md` and this handoff record the evidence and integration plan.

Run from the execution worktree. Use its own venv or an installed interpreter. For the full suite, set `SOLANA_RESEARCH_WORK` to a private scratch root and copy only the existing `pilot_state_reconstruction.py` helper into its `token-research-suite/` subdirectory. The indicator registration test hashes that file. Set `ARCHIVE_STATE` explicitly to the verified source archive path for the optional database replay.

```sh
python -m unittest discover -s tests -p test_execution_model.py -v
python -m unittest discover -s tests -v
python -m scripts.audit_execution_replay
python -m scripts.audit_execution_replay \
  --database "$ARCHIVE_STATE/pilot.sqlite" \
  --database "$ARCHIVE_STATE/research/operational-checkout-02/pipeline.sqlite"
```
