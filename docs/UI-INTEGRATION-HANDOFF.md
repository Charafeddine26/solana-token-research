# Operator dashboard integration

The branch `ui/operator-dashboard` extends the existing Python dashboard. It was developed in `/Users/charafeddine/.gemini/antigravity/scratch/solana-token-research-ui` from `4983654`. The live checkout, its server, the collection workers, registrations and shared databases were outside the development and test environment. There is no schema migration, frontend build or new runtime dependency.

## Offline preview

From the branch checkout, with the Python environment installed as in [OWNER-GUIDE.md](OWNER-GUIDE.md):

```sh
.venv/bin/python -m scripts.operator_preview walkthrough --port 8878
```

Open [the preview on port 8878](http://127.0.0.1:8878/) and press Control-C in its Terminal when done. If the port is occupied, select another unused local port. Every invocation creates a temporary workspace, ignores any inherited runtime path, starts no worker and disables all dashboard POST routes. The banner identifies the fixed fixture time. Batch data are synthetic. Coin audit and Results can use the bundled pilot reports. The scenarios are `walkthrough`, `empty`, `running`, `stopped`, `budget`, `partial`, `queued`, `stale`, `locked`, `interrupted`, `expired`, `rate-limited` and `connection-gap`.

Suggested walkthrough:

1. Open **Walkthrough and practice controls** from the preview banner. Check Home for activity, saved evidence age, local deadline, reserved credits and the seven separate population counts.
2. In the `walkthrough` or `partial` preview, open Collection and follow **Find affected launches**. Open the example coin from the walkthrough and compare price outcomes with hypothetical execution.
3. In the `empty` preview, submit `So11111111111111111111111111111111111111112` in Coin audit to see a separate acquisition proposal. Use the same address in `queued` to see the saved job and zero reservations.
4. Compare `interrupted` and `expired` in Collection, then read the recovery and backup sections of Start here. Check Experimental signals for the saved historical examples and view-only control state.

## Changed files and interfaces

| Files | Change |
| --- | --- |
| `suite/dashboard.py`, `suite/__main__.py`, `web/style.css` | Shared navigation, keyboard and responsive behavior, Home route, loopback view-only mode, dashboard-only launch option and same-origin stop form. Original evidence routes remain available at their existing URLs, including `/research`. |
| `suite/operator_status.py`, `suite/operator_dashboard.py` | Read saved batch state, reservations, evidence timestamps, per-launch coverage flags and local advisory locks. Render Home, Collection and Start here. |
| `suite/operator_results.py` | Render the versioned frozen pilot exports, with search, filters and drill-down. Displays archived counts and converts units for presentation. |
| `suite/knowledge_dashboard.py`, `suite/knowledge.py` | Keep the saved contract lookup and comparison definitions. Clarify acquisition, coverage and outcomes. A frozen-pilot drill-down can index bundled pilot records in memory without external receipt files. |
| `suite/indicator_dashboard.py` | Separate experimental signals from population collection. Render bundled historical examples on a fresh checkout and expose existing controls only when applicable. |
| `scripts/operator_preview.py`, `scripts/Open-Solana-Research.command`, `tests/test_operator_dashboard.py` | Disposable scenarios, view-only Finder launcher, and an HTTP acceptance test that writes only a fixture stop marker. |
| `docs/OWNER-GUIDE.md` | Standalone operator, recovery, backup and handoff instructions. |

The dashboard keeps the existing named batch status JSON, saved audit lookup, audit queue, and indicator start and stop. Existing audit queue token and origin checks, indicator duplicate-start guard, and collector locking and budgets remain in their existing implementations. Browser batch stop uses a same-origin, token-checked, named confirmation. It requires the batch supervisor and shared workspace locks to be held at preflight, then delegates to `suite.research_run stop <batch>`. A direct worker cannot be identified from the shared lock, so its stop stays with the same named Terminal command. Duplicate stop requests are harmless because the backend records one stop marker. All write routes reject requests on a view-only server.

## Missing backend contracts

The browser displays persisted state and labels gaps in that state. Its 120-second freshness threshold describes the age of saved activity, independent of the worker. A lock and recent evidence cannot establish the health of the connection. A start marker and deadline cannot identify the final cause of exit, end time, original execution mode or remaining work by themselves. Per-database queries read committed evidence. The existing databases and markers have no shared snapshot boundary, so observations taken during concurrent changes can differ.

| Capability | Required backward-compatible input |
| --- | --- |
| Authoritative current activity and recoverability | An optional versioned supervisor receipt or status endpoint with exact batch and worker/run identity, phase, heartbeat, start/end and terminal reason, original run mode, last successful evidence time, next retry, resume eligibility and reasons. Include stop acknowledgement and observed reconnect/restart events separately from tested support. Older registrations keep their current unknown states. |
| Browser start and resume | See [proposed UI and backend contract](UI-BATCH-CONTROLS-DESIGN.md) for approval evidence, immutable preflight, confirmation, atomic ownership and durable receipts. Population batch start and resume still use the authorized Terminal workflow. |
| Published non-pilot results | A cohort-specific, versioned backend export with cohort membership, observation interval and decision-time availability basis, coverage and missingness by checkpoint, comparison definitions and groups, counts and distributions, counterexample IDs and per-launch evidence links. A batch registration or pipeline count cannot replace this report. Collection can browse saved per-launch pipeline flags before publication. |
| Active one-off audit worker | A durable job-to-worker receipt with an update time and terminal outcome. The queue stores the requested address and allocation, and an explicitly authorized separate worker runs it. The dashboard displays the saved job state. |
| Historical execution | Versioned historical deployment, fee, permission, custody and usable reserve evidence at both simulated legs. The UI only renders backend-supported outputs. |

The collection coordinator should review the existing route and state assumptions, the browser stop handoff, and any proposed backend contract before integrating. Batch definitions and fingerprinted collector modules are unchanged. No new live control was tested against the active workspace.

## Verification

All 93 Python tests passed. The new isolated HTTP stop test checks read-only gating, origin, token, consent, a shared lock without the named supervisor, repeat stop and the saved marker. Existing tests exercise the audit queue and indicator control guards with local fixtures. The indicator tests require the original non-secret `pilot_state_reconstruction.py` under the selected runtime folder. For this verification only that source input was copied into a disposable test runtime. No original database or key was copied.

Rendered Chromium checks covered the twelve fixture scenarios, unknown and known contract lookups, queued status, search, filters, drill-down, keyboard form submission and skip navigation, and widths of 320, 390 and 1,440 pixels. A fresh independent reviewer completed ordinary owner tasks using the interface and guide. Review fixes included empty-indicator handling and bundled examples, readable scrollable tables, focus on the main content, plain-language partial-history reasons, and direct links from collection warnings to affected launches. A batch-to-audit drill-down preserves the source batch and identifies when the displayed evidence comes from a different cohort. Screenshots accompany the delivery. The provider, live collection, live recovery and actual start/resume against the live runtime were outside visual acceptance.

The walkthrough follow-up re-ran all 93 Python tests. Chromium verified the fixed fixture time across refresh, the linked coverage and execution examples, the view-only stop guidance, keyboard lookup at phone width and separate stopped and expired fixtures. The browser made no external requests in that check.

## Integration and rollback

1. Keep the branch isolated until collection has ended **and its final audit is complete**. Verify the collection state in the original Terminal, check the final audit and confirm the workspace lock is free.
2. Review this branch against the then-current main branch. Confirm no batch definitions changed and repeat offline preview and tests from a separate workspace. Coordinate any new backend contract independently.
3. Integrate the reviewed UI changes in the normal repository workflow. Run the view-only launcher first, with the intended runtime path explicitly set. Check a known batch, its budget, a saved audit and the pilot results. Choose a single controls-enabled dashboard only when needed and after confirming the operator workflow. A view-only launch does not start a worker.
4. If the dashboard regresses, close its local server and use the prior dashboard checkout or revert only the UI commits. The prior dashboard can still open the same original runtime data. If a named stop was requested, retain the stop marker and handle resume under the original registration. Keep all raw state, deadlines, budgets and ledgers intact during rollback.

There is no data migration or rollback step for a view-only preview.

## Integrated local dashboard

The owner URL is [port 8876](http://127.0.0.1:8876/). Start the merged checkout with the original runtime, read-only, using `scripts/Open-Solana-Research.command`. The separate practice server labels its synthetic data and keeps its own temporary workspace. The [operator reconciliation](research/batch-100-01-operator-reconciliation.md) records the corrected coverage, inactivity window, timeline and proposed pending allocation limits.

Integration acceptance passed 95 Python tests. The UI agent and independent reviewer verified the desktop and mobile owner workflow against the completed runtime. The registration, timing markers, discovery journal, pipeline and knowledge index matched their pre-integration SHA-256 values.

For local rollback, identify and stop only the read-only dashboard server. To preview the previous owner UI, use a separate checkout at `7fb3bad` and start its dashboard in read-only mode with the same runtime path. Use a free port until the prior UI has been checked, then assign port 8876 if needed. Restore the current checkout and repeat the owner walkthrough to switch back. Code rollback uses the normal Git revert process for the integration commits. Keep the original runtime path, ledgers, evidence files and any worker stop marker in place.
