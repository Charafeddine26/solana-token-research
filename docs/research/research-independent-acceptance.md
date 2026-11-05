# Independent offline acceptance

The new pipeline was exercised in temporary SQLite databases. Provider responses, timing, transport interruptions and process failures were simulated. The Pump transaction bodies came from saved fixtures or the frozen pilot database. No provider was contacted.

| Scenario | Evidence and result |
|---|---|
| Discovery to contract audit | Replayed saved PUMP10 opening transactions through discovery, finalized creation, a multi-page curve history, vault and mint histories, feature/outcome materialization and indexed contract lookup. The candidate prefix retained the first mint and recorded the out-of-cap mint separately. |
| Recovery and accounting | Forced an interruption after the verification operation had been reserved, reopened the queue, injected a 429 and then reopened again after the first history page. The original reservation remained in the ledger. The continuation was requested once. Repeated runs made no additional requests and did not duplicate contracts. |
| Timeout and insufficient evidence | Two synthetic timeout responses consumed the fixed two-attempt bound. The launch remained visible as partial with no numeric outcomes. Restart made no further request. |
| Zero operation allowance | Verified that the transport function was never invoked. The budget halt persisted across reopen with zero operations and credits reserved. |
| Transport and disk interruption | Forced a socket disconnect between captured frames and verified the open and close times of the recorded gap. Forced SQLite to reject a frame at its page cap and verified that the raw frame, receipt time and bytes were not credited as captured. |
| Registration and supervision | Attempted to reregister a batch with larger limits. The original limits and deadline survived re-entry. A fake supervisor terminated after launching its first restart. Re-entry used the final reserved restart, and another invocation was blocked before spawning. An expired deadline also blocked re-entry. |
| Quiet archived launch | Baby Vance had an opening buy and no subsequent observed activity in the tested window. All three synthetic history scopes terminated, the second 30-second bin had verified zero buys, and four marginal curve changes were verified flat in replay. |
| Migration and partial history | Saved pumponomics evidence showed migration at age zero. The mint scope reached its four-page cap. The launch remained partial and all four outcomes carried a migration status without numeric price changes. |
| Unsupported market | A saved Pump creation for mint `FuGkqw1562ZGbzyWcFej3b56JkEZaFmweK4NThur6t4b` proved an SPL quote. The job finished as unsupported after one synthetic verification request and made no history attempt. |
| Unknown contract acquisition | Wrong token or missing confirmation rejected queueing. Repeated authorized admission used one persistent job and zero requests before worker start. Offline worker replay completed using 6 fixture operations and 42 estimated credits. The HTML status matched the ledger. Existing complete modern research evidence avoided an unnecessary job. |
| Decision display and comparables | Independently reproduced the old string-version crash for startup-censored, unavailable and late decisions. After the fix, all six tested v1 display states, legacy nested features and unknown records rendered. An observed comparison excluded late decision commits, late outcome publication and mismatched definitions. |
| Cooldown and inter-segment verification grace | Injected a 70-second 429 cooldown on a single candidate during verification in a two-segment batch with `wait_for_due=True`. The worker waited through the verification grace and cooldown, completed the target assignment, and did not open the second discovery segment. Relocated `knowledge.sqlite` reopened cleanly while non-index path overrides were rejected. |
| Relocated archive deduplication and discovery-hint audit reuse | Imported identical discovery evidence from two different resolved source paths without duplicating index rows, and verified that queueing an audit for a discovered contract reused its saved `(signature, curve)` hint. |
| Configurable pagination and durable continuation | Exercised pagination beyond former 4-page cap (`page_cap=6`), next_cursor persistence on capped scopes, idempotent continuation via `continue_history` without duplicate RPC calls, cursor cycle/repeat detection, regressed slot order rejection, and strict budget preflight halts. |
| Benign read-only external curve reference vs mutating barrier | Exercised Sealevel runtime non-writable check and lamport invariance in `classify()`. Benign read-only external references preserve reserve trajectory, while writable external references, curve ATA targets, or balance modifications strictly halt with transition barriers. Documented fee sweeps invariant on virtual reserves vs execution eligibility. |

## Gate 2 operational checkout audit (finalized-checkout-01)

An independent read-only audit of `work/token-research-suite/research/finalized-checkout-01/pipeline.sqlite` verified:
- **Detailed-history attempts**: Exactly 6 attempted (Ordinals 2, 6, 9, 10, 11, 12).
- **Verified behavior coverage**: Exactly 3 launches met behavior requirements (Ordinals 6, 9, 11). Ordinals 2, 10, 12 were False.
- **Verified outcome coverage**: Exactly 3 launches met marginal curve outcome requirements (Ordinals 6, 9, 11). Ordinals 2, 10, 12 were False.
- **Budget and storage**: 84 operations (ceiling 342), 516 estimated credits (ceiling 1,632), 0 restarts.
- **Determination**: Registered coverage acceptance requirement ($\ge 4$ complete) was **UNMET (3/4)**. Preserved as immutable historical baseline. See [checkout addendum](research-checkout-addendum.md).

## Gate 2 operational checkout audit (operational-checkout-02)

An independent read-only audit of `work/token-research-suite/research/operational-checkout-02/pipeline.sqlite` verified:
- **Detailed-history attempts**: Exactly 6 attempted (Ordinals 1, 2, 6, 8, 9, 16).
- **Verified behavior coverage**: Exactly **6 launches** met behavior requirements at both checkpoints (age 30 and age 60) — exceeding threshold of $\ge 4$.
- **Verified outcome coverage**: Exactly **4 launches** met marginal curve outcome requirements across all four horizons (+60s and +180s) — meeting threshold of $\ge 4$ (Ordinals 6, 8, 9, 16).
- **Budget and storage**: Exactly 79 operations consumed (ceiling 486), 457 estimated credits reserved (ceiling 3,072), 0 supervisor restarts, 0 errors.
- **Storage**: `discovery-01.sqlite` 172 KB (ceiling 32 MB), `pipeline.sqlite` 14.39 MB (ceiling 200 MB), `knowledge.sqlite` expanded by 1.93 MB to 10.66 MB (ceiling 64 MB growth).
- **Missingness and partial cases**: 2 launches remained partial due to on-chain barriers: Ordinal 1 (`fee_instruction` at age 88s) and Ordinal 2 (`unsupported_curve_account_reference` with mutating external reference at age 66s). All scopes reached terminal; no scopes were page-capped.
- **Determination**: All registered Gate 2 operational acceptance criteria are **FULLY MET**. Gate 2 is formally **PASSED**.

The production evidence index was queried read-only. It held 107 distinct addresses across the two archived cohorts, including 103 enrolled launches. All 107 archived audit views rendered. The frozen pilot retained 95 complete and five partial cases, with 78 numerical price outcomes at age 120 + 60 and 74 at age 120 + 180. The earlier integrated run audit reproduced the frozen hashes, phase ledger, receipt ordering and the fact that all six scheduled checkpoints followed stream closure.

Independent tests live in `tests/test_research_independent_audit.py`, `tests/test_research_independent_discovery.py`, `tests/test_research_independent_pipeline.py`, `tests/test_research_pagination.py` and `tests/test_decode.py` (92 tests total across suite). From the suite directory, run the installed interpreter with `-m unittest discover -s tests -v`. The optional archived-byte replay is `work/research_independent_saved_history.py` in this chat workspace and uses the suite on `PYTHONPATH`.

These checks exercise the software and its handling of missing evidence. Live provider semantics, actual credit billing, unattended recovery after real outages, outcomes for a new research cohort and predictive or executable performance still require separate evidence.
