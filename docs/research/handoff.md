# Solana token research suite

The collector and replay interface are installed in the existing workspace at `/Users/charafeddine/Documents/Codex/2026-11-03/th/outputs/token-research-suite`. Open the [local dashboard](http://127.0.0.1:8767/) or the [live pilot audit](http://127.0.0.1:8767/api/audit/pilot). The dashboard runs only on loopback and stops after its session deadline.

The five-launch smoke test passed: five complete **Pump SOL curve** windows, 264 decoded trade events, and 3,241 retained failed transactions. The smoke test and setup reserved **663 estimated credits across 78 Helius requests**. The count includes exploratory early pages and restarts. Independent spot checks matched the raw SPL transfer amount on the first decoded buy and sell for each launch. All five sampled buys also matched the native transfer into the curve.

The pilot is a separate, consecutive-arrival cohort with a shared ledger. At handoff (18:17:42 CET), the pilot was running: **52/100 admitted**, **3 complete curve windows**, and **1,538/10,000 reserved estimated credits** across 287 requests, including smoke. The current collector session has a deadline of 19:39:58 CET. The [pilot snapshot](pilot-audit.json) contains the state at its `as_of` timestamp; the collector replaces it with the final audit when it stops. The [smoke audit](smoke-audit.json) is a fixed snapshot from the completed smoke run. The collector stops at the cohort target after its pending windows, at the budget or request cap, on provider auth/quota failure, or at the finite session deadline.

## Commands

```sh
cd /Users/charafeddine/Documents/Codex/2026-11-03/th/outputs/token-research-suite
source ../../work/token-research-suite/.venv/bin/activate
python -m suite status
python -m suite stop
python -m suite resume pilot --seconds 5400
python -m suite serve --port 8767 --seconds 7200
python -m suite.audit pilot
python -m unittest discover -s tests -v
```

Use `python -m suite stop` from a second terminal, or Ctrl-C in the collector's foreground terminal. Resume uses the original cohort, raw cache, and ledger. It does not start a new budget. If running again after the current session, use `--report /absolute/path.json` to save a fresh audit on exit. All 17 offline tests passed. Source, configuration, migrations, fixtures and testing instructions are in the [source ZIP](token-research-suite.zip). The ZIP excludes the database, key, and virtual environment.

## What the evidence supports

- **Scope:** finalized standard Pump `create_v2`, native SOL, six-decimal Token-2022, without Mayhem, cashback, or holder rewards. A complete label applies only to the indexed curve scope and the stated reconciliation checks. The dashboard preserves unresolved instructions and migrations. Post-migration execution and exhaustive token-account coverage remain unavailable.
- **Timing:** mean smoke feed delay was 0.93 seconds, finalized creation delay was 41.18 seconds, and final verification averaged 48.58 seconds after the ten-minute window. Availability replay uses actual receipt times. Many trades are only seen in final backfills, so this does not yet support a sub-minute decision signal.
- **PUMP10:** the creation and outside buys occupy indexes 77, 78 and 79 in slot 465303931. The two outside buys reconcile to 13.219752744 SOL including protocol and creator fees. The archived creator quote, 1.482201719 SOL, differs from the 1.484604106 SOL reconstructed from CPI evidence. The report preserves both. The exact-contract post followed the opening buys; common control, execution mechanism and overall creator profit remain unresolved. See the [reference replay](http://127.0.0.1:8767/reference/pump10).
- **Research use:** balance features describe observed addresses, and wallet labels are sourced claims. No market-cap substitute, calibrated score, or executable paper return is reported. Before ranking tokens, verify executable fills at realistic delays and compare behavior, holders, sourced wallet labels, and combinations against simple baselines on the same untouched time-split cohort.
- **Provenance:** the existing knowledge database, archived captures, and credential file were preserved. All 20 source-manifest snapshot pairs matched their listed originals by SHA-256; corrected variants were used where designated. The nine malformed rows and legacy timing/mapping problems remain exploratory source evidence. No legacy rows are used as validated features or outcome labels.

Provider assumptions were checked against [Helius history and metering](https://www.helius.dev/docs/rpc/gettransactionsforaddress), [Helius credit costs](https://www.helius.dev/docs/billing/credits), [PumpPortal discovery](https://pumpportal.fun/data-api/real-time/), and the [pinned Pump IDL](https://github.com/pump-fun/pump-public-docs/blob/639b87fb45c3adeffa6f7c4a1bf0cb85e392bf22/idl/pump.json).

[Five partial pilot cases and retrieval estimates](partial-pilot-cases.md) · [Provisional WebSocket experiment](provisional-probe-report.md)
