# Track 3 Specification: Prospective Live Decision-Time & Execution Evidence

## Executive Summary & Non-Scoring Guarantee

This document defines the technical specification and evidence standards for **Track 3 (Prospective Live Decision-Time Data)**. 

> [!IMPORTANT]
> **Live Scoring and Automated Trading Remain Strictly Prohibited.**  
> Neither the Track 1 standard-Pump retrospective benchmark ($N = 103$) nor the Track 2 piecewise recovered cohort ($N = 84$) validate a live buying score or automated trade rule. Retrospective finalized chain data cannot establish execution viability. No live spending or trading is authorized.

---

## 1. The Retrospective vs. Prospective Reality Gap

Retrospective datasets (Tracks 1 and 2) suffer from fundamental structural divergences that prevent direct application to real-time execution:

| Dimension | Retrospective Finalized History (Tracks 1 & 2) | Prospective Live Execution Reality (Track 3) |
|---|---|---|
| **Timestamp Provenance** | Block timestamps ($t_{{\text{block}}}$) assigned by block producers; slot integer indices | Client receipt clock ($t_{{\text{recv}}}$); network transit latency ($t_{{\text{transit}}}$); slot jitter |
| **Receipt Completeness** | Post-hoc pagination fetches all confirmed transactions in block order | Unconfirmed mempool / WebSocket streams drop frames, disconnect, or experience variable queuing |
| **Observation Lag** | Evaluated minutes or hours after launch | Decision must be evaluated in milliseconds ($< 500\text{ ms}$) |
| **Pricing Basis** | Theoretical marginal curve price ($P = \frac{{S_{{\text{virtual}}}}}{T_{{\text{virtual}}}}$) | Achievable execution price subject to pool liquidity, slippage, and price impact |
| **Transaction Ingress** | Assumes guaranteed inclusion at zero marginal cost | Requires compute budget priority fees and Jito tip auction bribes to guarantee slot placement |
| **Adverse Selection / MEV** | Unmodeled; trades appear cleanly sorted in finalized blocks | Public curve orders face sandwiching, front-running, and block-reorganization risks |

---

## 2. Minimum Live Receipt Requirements

Before any prospective evaluation or shadow-mode scoring may be authorized, the collector must record the following immutable receipt evidence in an append-only journal (`live_receipts.sqlite`):

### 2.1 Transport Frame Receipts
1. **Raw Frame Ingress**:
   - Exact client wall clock timestamp ($t_{{\text{recv}}}$, nanosecond precision from monotonic clock).
   - Raw, unparsed transport payload bytes (preserving JSON string ordering and formatting).
   - Monotonic sequence identifier assigned at socket read.
2. **Connection Health Metadata**:
   - WebSocket ping-pong round-trip latency measured every 15 seconds.
   - Reconnection event ledger recording exact disconnect timestamp, reconnect duration, dropped frame counter, and sequence gaps.
   - Status code and transport error classification.

### 2.2 Decision-Time Snapshot Isolation
- **Cutoff Guarantee**: A decision record for token $M$ at target age $t_{{\text{decision}}}$ must freeze all state received up to $t_{{\text{recv}}} \le t_{{\text{cutoff}}}$.
- **Lookahead Prevention**: Any frame arriving at $t_{{\text{recv}}} > t_{{\text{cutoff}}}$ is strictly quarantined and excluded from decision-time feature computation.
- **Clock Synchronization**: Provider block times ($t_{{\text{block}}}$) must be calibrated against monotonic client arrival times to prevent clock drift contamination.

---

## 3. Decision-to-Execution Timing & Latency Profiling

Track 3 models the multi-stage latency pipeline required to transition from decision to confirmed on-chain state:

```
[ WebSocket Frame Recv ] -> (t_parse) -> [ Feature Engine ] -> (t_eval) -> [ Decision Formed ]
                                                                                   |
                                                                             (t_sign + t_rpc)
                                                                                   v
[ On-Chain Block Inclusion ] <- (t_consensus) <- [ Block Producer / Jito Auction ]
```

### Required Latency Measurements:
1. **Engine Ingress Latency**: $\Delta t_{{\text{engine}}} = t_{{\text{decision\_ready}}} - t_{{\text{frame\_recv}}}$
   - Target ceiling: $\le 15\text{ ms}$.
2. **Transaction Construction & Signing**: $\Delta t_{{\text{sign}}}$
   - Target ceiling: $\le 5\text{ ms}$.
3. **RPC Ingestion & Relay Latency**: $\Delta t_{{\text{relay}}}$
   - Measured delay from client submission to block engine acknowledgement.
4. **Block Inclusion Horizon**: $\Delta t_{{\text{slot}}} = t_{{\text{block\_finalized}}} - t_{{\text{decision}}}$
   - Typically 1 to 2 slots ($400\text{ ms}$ to $800\text{ ms}$).
   - All outcome evaluations must account for the state changes that occur during this $\Delta t_{{\text{slot}}}$ window.

---

## 4. Execution Friction & Market Microstructure Modeling

Prospective evaluation cannot evaluate raw price differences; it must evaluate **achievable net returns** after accounting for:

### 4.1 Priority Fees & Tip Auction Bribes
- Solana transactions during launch congestion require:
  - Base signature fee ($5,000\text{ lamports} = 0.000005\text{ SOL}$).
  - Compute budget priority fees (e.g. $100,000\text{ micro-lamports/CU} \approx 0.002\text{ SOL}$).
  - Jito tip auction bribe (minimum $0.001\text{ to } 0.01\text{ SOL}$) to guarantee inclusion at the top of the block.
- Total fixed friction per round-trip (entry + exit): $0.005\text{ to } 0.025\text{ SOL}$.
- For a small trade size of $0.05\text{ SOL}$, fixed friction represents a **$10\%\text{ to } 50\%$ hurdle rate** before any price movement.

### 4.2 Slippage, Price Impact & Pool Depth
- On bonding curves, buy transactions shift the marginal price upward:
  $$\Delta P_{{\text{impact}}} = \frac{{S_{{\text{virtual}}} + \Delta S}}{{T_{{\text{virtual}}} - \Delta T}} - \frac{{S_{{\text{virtual}}}}}{{T_{{\text{virtual}}}}}$$
- Slippage tolerance must be explicitly tested at $1.0\%, 2.5\%,\text{ and } 5.0\%$.
- Failed transactions (slippage exceeded) incur priority fees and tip bribes with zero token proceeds.

### 4.3 Sandwich & MEV Exposure
- Public transactions sent to non-Jito RPC endpoints are subject to front-running sandwich attacks by searchers.
- Track 3 must simulate searcher bundle competition and calculate net slippage under adversarial mempool conditions.

---

## 5. Pre-Conditions for Future Live Scoring Evaluation

Before any experimental scoring rule or indicator can be authorized for Track 3:
1. **Zero Provider Spending During Preparation**: All pipeline architecture, latency harnesses, and simulated execution models must be verified offline.
2. **Prospective Shadow Mode**: The system must run in read-only shadow mode, recording prospective decision timestamps and simulated order fills on live streams without executing on-chain trades.
3. **Pre-Registered Hypothesis & Budget**: Sizing, duration, credit ceilings, and statistical stopping rules must be frozen and independently audited prior to live allocation.
4. **No Automated Live Trading**: Autonomous buying, wallet funding, or private key delegation remains strictly prohibited.
