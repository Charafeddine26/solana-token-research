# Solana Launch Research — Owner Quick-Start Cheatsheet

Welcome to the **Solana Launch Research Owner Dashboard**. Everything you need to inspect all **203 saved token launches**, check the **5 Microstructure Red Flags**, and view **realistic `0.05 SOL` profit/loss simulations** runs locally on your Mac using **0 Helius credits**.

---

## 1. How to Start the Dashboard (2 Ways)

### Option A: Double-Click in Finder (Easiest)
1. Open the project folder in **Finder**.
2. Double-click **`start-dashboard.command`**.
3. Your browser will automatically open the dashboard at `http://127.0.0.1:8767/`.
4. When you are finished, press **`Ctrl+C`** in the Terminal window (or simply close the window) to stop the server.

### Option B: 1-Line Terminal Command
Paste this single line into Terminal from the project folder:
```zsh
export SOLANA_RESEARCH_WORK="$PWD/work" && .venv/bin/python -m suite serve --port 8767 --seconds 14400 --open-browser
```

---

## 2. What Each Page Does

| Page | URL | What You Can Do There | Cost |
| :--- | :--- | :--- | :--- |
| **Home** | `/` | **What We Discovered & Quick Actions**: One-click cards to jump to the Coin Inspector, Signal Falsification Summary, or Batch Results, plus live collector status. | **0 Credits** |
| **Coin Trap & Profit Inspector** | `/contract-audit` | **Executive Verdict & 5-Red-Flag Scorecard**: Click any preset example coin or browse all 203 saved coins in 1 click—no need to copy-paste 44-character addresses. Shows plain-English verdicts, 30s/60s red flags, and exact `0.05 SOL` net returns in `%` and `SOL`. | **0 Credits** (for all saved coins) |
| **Why 30s/60s Buy Signals Fail** | `/indicator` | **Gate 3 / Gate 4 Empirical Falsification Banner**: Explains why `91.7%–100%` of "hot" 30s/60s coins lose money after fees and sniper dumps, and why `paper_entry_candidate` had a `0.00%` net win rate. | **0 Credits** (start button disabled) |
| **Batch Summary** | `/results?view=cumulative` | **All 3 Research Batches**: Inspect coverage, outcomes, and credit ledger totals across `batch-100-01` (100 coins), `batch-100-02` (86 coins), and `batch-100-03` (17 coins). | **0 Credits** |

---

## 3. What the 5 Red Flags Mean in Plain English

When you inspect a coin on `/contract-audit`, the **Executive Verdict & 5-Red-Flag Scorecard** checks five trap mechanics at **30 seconds** and **60 seconds** after launch:

1. **Failed Slot-0 Graduation (Lingering on Bonding Curve)**
   - *Plain English*: In our dataset, **100% of coins that graduated to PumpSwap AMM (4 out of 4) completed their entire bonding curve in Slot 0 (0 seconds)** via an ~85 SOL bundle. If a coin is still sitting on the bonding curve at 30s or 60s, it failed the opening graduation burst and is likely an adverse-selection remnant.
2. **Creator Selling / Outflow (`creator_net_sol < 0`)**
   - *Plain English*: The token creator is net-selling tokens and pulling SOL out of the curve rather than supporting the launch.
3. **Prior-Buyer Selling / Sniper Distribution (`prior_buyer_sell_sol > 0`)**
   - *Plain English*: Early snipers who bought in the opening seconds are already cashing out into new buyers arriving at 30s–60s (using new buyers as exit liquidity).
4. **Buyer Concentration (`top_buyer_fraction > 25%`)**
   - *Plain English*: A single wallet (or dominant sniper) controls more than 25% of all buy volume, creating extreme dump risk if that wallet sells.
5. **Inactivity / Stalling Momentum (`total_trades <= 5` or `buy_volume < 1.0 SOL`)**
   - *Plain English*: Trading activity has stalled out. Because a realistic `0.05 SOL` round-trip trade requires **+6.88% (`~688 bps`)** just to break even on curve fees, price impact, and Jito tips, a stalled coin results in an automatic ~6.8% loss.

---

## 4. How to Inspect a Live / Brand-New Coin

> **Timing Tip:** For a complete **30s & 60s Red-Flag Scorecard** and **+60s / +180s outcome check**, wait until the coin is **at least 1–4 minutes old** before running a live audit.

You have **3 easy ways** to audit a brand-new Solana token that is not yet in the 203 saved launches (uses up to **270 Helius credits** / 36–38 RPC calls):

### Way 1: 1-Click Inside the Web Browser (Easiest)
1. Open **`http://127.0.0.1:8767/contract-audit`** and paste the new coin's mint address into the search box.
2. Scroll to the **Request missing evidence / Run Live Audit Now** box.
3. Check the confirmation boxes (`"I authorize spending up to 270 Helius credits (38 RPC operations) to fetch this single contract now"`) and click **"Run live audit now"**.
4. The page will automatically refresh every 3 seconds until the audit completes and renders the **Executive Verdict & 5-Red-Flag Scorecard**!

### Way 2: Double-Click `inspect-live-coin.command` in Finder
1. Double-click **`inspect-live-coin.command`** in the project folder.
2. Paste the Solana token mint address when prompted:
   `Paste the Solana token mint address to audit (uses up to 270 Helius credits): `
3. It will automatically queue the coin, fetch its history, and open `http://127.0.0.1:8767/contract-audit?mint=<MINT>` in your browser.

### Way 3: Copy-Paste the Pre-Filled Terminal Command
When you look up an unknown mint on `/contract-audit`, the page displays the exact pre-filled command ready to copy-paste:
```zsh
export SOLANA_RESEARCH_WORK="$PWD/work" && .venv/bin/python -m suite.audit_jobs run <MINT> --authorize-provider
```

---

## 5. What Is 100% Free (`0` Credits) vs. What Spends Helius Credits

| Action | Helius Credits Used | Status |
| :--- | :--- | :--- |
| Starting the dashboard (`start-dashboard.command`) | **0 Credits** | Safe — 100% Local |
| Clicking any preset coin or browsing all 203 saved coins on `/contract-audit` | **0 Credits** | Safe — 100% Local |
| Viewing `/`, `/results`, `/research-batches`, `/indicator`, or `/start-here` | **0 Credits** | Safe — 100% Local |
| Starting a live `/indicator` experiment | **0 Credits** | **Permanently Disabled** (Gate 3 NO-GO Closure) |
| Queuing & running a separate worker for an **unknown** brand-new mint address not in the local database | **Up to 62 Credits** (only if you check the box, queue it, AND manually run the separate CLI worker) | Requires explicit confirmation + separate CLI worker |
