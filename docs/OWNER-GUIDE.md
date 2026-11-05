# Owner guide · Solana Launch Research

This tool saves evidence about new Solana token launches. You can review what happened in the opening minutes, see how the curve price changed afterward, and look up one token by its contract address. The dashboard and the research collection worker are separate programs. Opening the dashboard or looking up saved evidence uses the files on your Mac.

The bounded collector works for the supported Pump SOL launch format. The supervised six-launch checkout met its registered coverage requirements. All six attempts supported the behavior checkpoints and four supported all four price comparisons. There were no live interruptions in that checkout, so it did not demonstrate recovery from sleep, a network loss or a crash. Recovery behavior has been tested offline. The frozen pilot is exploratory. The experimental rule has no established predictive usefulness, and executable historical returns, full holder balances, wallet relationships and social context remain unproven or unavailable.

## Open the dashboard

Use the [owner dashboard](http://127.0.0.1:8876/) for the actual saved workspace. The installed dashboard is view only. Home identifies completed records, shows the local ledger estimate separately from provider billing, and displays unknown worker health and exit cause when the worker has no saved receipt.

To learn the interface while collection is active, use the [separate practice preview](http://127.0.0.1:8878/) when it is running. If it is closed, open a Terminal in the UI worktree and run:

```sh
.venv/bin/python -m scripts.operator_preview walkthrough --port 8878
```

Look for the **Practice workspace** banner. The batch values are synthetic and frozen at the displayed time. The preview uses a disposable folder and accepts no collection actions. Select **Walkthrough and practice controls** to see the stop confirmation, a potentially resumable example, and an expired one. The preview can also open real historical evidence from the pilot bundled with the repository. The cohort label tells you which evidence you are reading.

If a dashboard is already running, use its existing local address. The older dashboard normally uses [port 8767](http://127.0.0.1:8767/). Use the following setup from a Terminal opened in the folder containing `HANDOFF.md`, or give it to the developer setting up a new Mac. Python and the repository must already be installed. The original setup was tested with Python 3.14.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Open `scripts/Open-Solana-Research.command` in Finder. It opens [port 8876](http://127.0.0.1:8876/) in your browser after the local server starts. The shortcut is view only and closes after eight hours. Close its Terminal window or press Control-C to close the dashboard. It does not stop a collector that was started separately.

The shortcut uses this checkout's `work` folder unless `SOLANA_RESEARCH_WORK` names a different folder in the Terminal environment. Use the same runtime folder as the collector whose evidence you want to see. For a moved workspace, have the developer set that path explicitly. If port 8876 is busy, open the already running dashboard or use a different local port. To open the dashboard on another port in view-only mode:

```sh
.venv/bin/python -m suite serve --port 8877 --seconds 28800 --read-only --open-browser
```

An installed operator dashboard can also run with the standard `serve` command and no `--read-only` flag. This exposes the existing experiment and audit queue controls and the named supervised batch stop on that local port. Use one designated operator dashboard. During a live collection, follow the coordinator's instructions for its Terminal, log and runtime folder.

## A normal day

1. Open **Home**. Check the batch name, record status and **Last saved evidence**. The **Recorded timing** table shows which timestamps define each interval. The deadline appears in the Mac's local time and UTC. The worker can stop sooner at an operation, credit, storage or restart limit, or after a stop request.
2. Read **Estimated credits reserved / registered ceiling** as the amount set aside out of the saved maximum for this batch. Failed or interrupted requests may reserve credits. Billing is separate. Select **Compare coverage counts** to see discoveries, eligibility checks, attempts and usable outcomes. A discovered coin can go unchecked, and a started history can end before its outcome can be verified.
3. Open **Results** for the actual completed batch. Compare 100 attempted histories with 75 behavior-covered, 78 with all four outcomes, 72 with both and zero execution-supported. In the first 60-second curve window, 41 were verified inactive, 34 had verified trades and 25 had unknown activity. Search for **Catecoin** to inspect a partial history. Use **Open the separate frozen pilot** for the earlier study.
4. Use **Coin audit** for a specific address. Use **Experimental signals** to inspect the separately registered research rule and see which inputs were available on time. Keep retrospective findings separate from what the system could observe live.

## Look up a coin

Copy the exact Solana contract address, also called the mint. Paste it into **Coin audit** and choose **Look up saved evidence**. An indexed coin shows the saved identity, observation timestamps where available, behavior by time window, coverage gaps, and comparable cases when any qualify. Open the comparison details to see similar contracts and the source evidence link for the full record.

For practice, look up America’s Hero Dog using `1Ygqaw6WD3DLtF6AKHDT6z2JqLEXANYdubTtiZ7pump`. Its frozen-pilot history hit a page limit. Both saved price comparisons are **Unavailable**. Select **Jump to hypothetical execution** and look for a separate **Unavailable** in the execution and modeled net return columns. A different coin can have a verified price change and still lack the historical inputs needed for an execution estimate.

An unknown address may have no saved evidence. An indexed coin can have some behavior but missing price outcomes. The acquisition proposal is separate from the lookup. If the acquisition is available and you approve its exact limits, **Queue evidence audit** saves a job for that address. The queued state persists across dashboard restarts. A separately authorized worker uses the allocation, and the saved job state does not establish that the worker is currently running. The current audit cap is 270 estimated credits, 36 provider operations, and 96 MB for the audit database. The worker runs up to six minutes per invocation.

For a specific authorized audit, the operator can inspect, start or stop that saved job from the same checkout and runtime folder. Replace `CONTRACT_ADDRESS` with the complete address.

```sh
.venv/bin/python -m suite.audit_jobs status CONTRACT_ADDRESS
.venv/bin/python -m suite.audit_jobs run CONTRACT_ADDRESS --authorize-provider
.venv/bin/python -m suite.audit_jobs stop CONTRACT_ADDRESS
```

Run only the line for the action you intend. Only the authorized worker line can contact the provider.

## Collection, budgets and recovery

The Collection page distinguishes a **proposal** from a saved registration. Ask the coordinator to identify the exact registration and to verify the collector code matches it. Each batch fixes the candidate limit, attempt target, page limit, counted operations, estimated credit reservations, database storage, deadline and supervised restart count. Failed and interrupted provider attempts can still reserve credits. Check your provider account for billed credits.

To inspect a registered batch without contacting the provider, replace `BATCH_ID` with the identifier from Collection. Use the checkout and runtime folder that hold that batch.

```sh
.venv/bin/python -m suite.research_run status BATCH_ID
```

For a first start or resume, verify the batch ID, recorded usage, remaining scope, maximum allocation, original mode and free collector lock before approving anything. The status output contains the immutable registration and saved ledger. A first start sets the deadline. A supervised resume carries forward the original deadline, reservations and remaining restart allowance. Keep the saved storage and retry limits. A new batch requires a separate registration and approval.

After the owner approves that exact action, the designated operator runs the existing supervised command in the original workspace. For normal full collection:

```sh
caffeinate -i .venv/bin/python -m suite.research_run supervise BATCH_ID --authorize-provider
```

This command can spend provider credits. The normal command may open discovery. If the original approved mode was to process saved material only, use the documented `--drain-only` option for the same mode. Keep the Terminal window open and save its output to a local dated log if the project does not already record one.

To see the steps without operating a batch, open **Walkthrough and practice controls** in the preview. During authorized operation, follow **Stop and resume guidance** from Home. Use **Request stop** for the exact supervised batch when the control is shown. A saved stop request is not proof the worker stopped. Wait for the workspace lock to clear and check the final log. If the dashboard is view only or the worker was launched directly, the authorized operator uses the named stop command from the same checkout and runtime folder.

```sh
.venv/bin/python -m suite.research_run stop BATCH_ID
```

The worker checks the stop request at safe points. The request preserves existing reservations and may leave partial histories. Closing the browser has no effect on the worker. In the supervisor's own Terminal, Control-C also requests a stop. Keep the Mac awake and online during collection. Plug it in and leave the lid open. `caffeinate -i` holds off idle sleep while the command runs, but it cannot protect against all sleep events, shutdowns or network interruptions.

If data is stale, refresh and check the original Terminal output. A quiet feed and a stalled connection can leave similar saved evidence. An interrupted batch may resume if its original deadline, definition hashes, locks, remaining work and allocation allow it. Have the coordinator inspect the log before resuming. A deadline that has passed, a recorded budget halt or mismatching definitions needs review, even when some results look complete. The batch backend does not record a definitive supervisor outcome for every exit.

## Recognize incomplete research

- **Partial history** means some time windows cannot be established. A page limit can truncate a busy launch, and a migration or unrecognized state change can block later price reconstruction.
- **Unavailable** means the evidence does not support the value. A verified zero price change is a separate result.
- **Buying addresses** count observed addresses. They can share an owner and cannot establish the number of independent people.
- **Price change** is a difference between two reconstructed marginal prices. It does not establish fills, fees or achievable profit.
- **Detailed histories attempted** counts work begun. Read the behavior and price coverage figures to see how much can be used.

## Find your data, logs and backups

The source and reports are in the private GitHub repository. The original data lives outside Git. On the original Mac, the live source checkout is `/Users/charafeddine/.gemini/antigravity/scratch/solana-token-research`. Its runtime folder is normally `work` inside that checkout. **Technical details and evidence** on Collection shows the specific batch folder.

| Where to look, relative to your runtime folder | What it holds |
| --- | --- |
| `token-research-suite/research/BATCH_ID/` | The registration, deadline, stop and restart records, discovery SQLite segments and pipeline ledger. |
| `token-research-suite/research/contract-audits/` | Separately queued audit jobs and their ledgers. |
| `token-research-suite/knowledge.sqlite` | Saved index for coin audits and historical comparisons. |
| `token-research-suite/indicator/` | Experiment registrations, decisions, receipts and budgets. |
| `token-research-suite/pilot.sqlite` and other archived databases | Older raw evidence, replay and original reservations. |
| `prospective-20261105-01/` | The earlier prospective experiment when its local archive is present. |
| Original worker Terminal or separately saved local log | Process output and exit messages. A worker can have no saved text log if the operator did not capture it. |
| `helius.env` | A private provider key. Keep it separate from evidence copies, with file permissions `0600`. |

For a complete backup, stop all collectors cleanly and confirm no collector lock is held. Copy the runtime data directories to a dated private backup on another disk. Preserve whole batch folders, ledgers, original journals and SQLite sidecar files together. Keep credentials separately in a secure location. Keep the old copy until a view-only dashboard pointed at the backup opens known audits, reports the expected batch status and shows the same reservations. Never reset a budget to make a moved batch run.

On a new Mac, clone the private repository at the matching commit, set up Python, copy the runtime folders, set `SOLANA_RESEARCH_WORK` to their parent folder and check the view-only dashboard first. The frozen pilot exports ship with the code and can be browsed without the original archive. A developer can rebuild the broader derived index with `.venv/bin/python -m suite.knowledge sync --archive docs/research` in an isolated restore workspace. Rebuilding the index cannot recover original bytes or receipt times absent from the backup.

Give a new developer the repository commit, this guide, [HANDOFF.md](../HANDOFF.md), the [acceptance matrix](research/research-acceptance-matrix.md), the applicable [batch protocol](research/research-batch-100-descriptive-protocol.md), the matching runtime backup, and the original allocation and log for any unfinished batch. Arrange separate, secure access to credentials only if future authorized provider work needs it.

## Glossary

| Term | Meaning |
| --- | --- |
| Contract address or mint | The unique identifier of a Solana token. |
| Cohort | A fixed group of launches studied together. |
| Eligibility | Whether saved creation evidence matches the supported launch format. |
| Coverage | Which conclusions the saved evidence supports for a specific window. |
| History scope | An address whose transactions are checked, such as the curve, curve token account or mint. |
| Page limit | A cap on the amount of history the worker can fetch for one address. |
| Marginal curve price | The reserve-based price at a point in time, before the costs and effects of a hypothetical trade. |
| Retrospective | Rebuilt afterward from evidence. A live result can use only information available by its cutoff. |
| Reservation | Credits set aside before a request. The provider's billing is separate. |
| Lock | A local guard that prevents supported workers from sharing the same collection workspace concurrently. |
| Stop request | A saved instruction for a specific worker to finish at a safe point. |
