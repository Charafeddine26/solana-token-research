# Integrated prospective launch experiment

Run `prospective-20261105-01` finished on November 5, 2026 at 00:23 CET. The WebSocket stopped after 50.55 seconds when a heartbeat timed out. The cause of the missing pong is unverified. Seven candidates entered the verification queue before capture stopped. Three met the frozen criteria in feed order and four were excluded by the existing creation decoder. All three enrolled launches remained in the analysis. The collector used one connection and enrollment ended at **3 of 24**.

The isolated ledger reserved **1,509 of 5,228 estimated credits** and **37 of 617 provider operations**. The observed 2,970,616 uncompressed bytes imply about 61 stream credits at the published rate. Adding 209 reserved RPC credits gives an observed-cost estimate of **270 credits**, subject to provider metering. The 1,509 figure includes the full 1,300-credit stream reservation. Provider billing was not independently verified. The frozen 100-launch exploratory archive and its five partial cases passed the hash audit. [Helius WebSocket metering](https://www.helius.dev/docs/rpc/websocket)

## Delivery validation

**Inconclusive.** The unchanged minimum was 120 distinct finalized post-warm-up transactions across 12 active launches. The three terminal first-minute references yielded **62** such transactions across **one** active launch. The stream matched **39 of 62 events (62.9%)**, below the registered 95% recall target. Median and p95 receipt delay among the matched transactions were **0.491 and 0.992 seconds**, measured against finalized block time at one-second resolution. The p95 target was five seconds. There were no unaccounted false positives.

Across the opening references, 35 events appeared only in finalized history, including 12 whose block-time second overlapped acknowledgement. The post-warm-up operational denominator includes the 23 events the collector missed after warm-up. The stream saw 3,011 failed-transaction notifications across the seven candidate subscriptions and recorded zero truncation and decode failures. Original network receipts, decoder timestamps, persistence timestamps and feature-ready versions were recorded separately. Receipt to persistence had a median of 0.675 ms and p95 of 3.039 ms across the 85 persisted provisional events from all candidates.

## Collector availability and candidate patterns

The transport stopped before the first age-30 deadline. **Zero of six decision frames were usable on time**, under either the provisional or finalized creation policy. All six had startup censoring. One age-30 feature version was computed 3.535 seconds late when creation was verified. The socket was already closed, so that version remained unusable. The provisional launch clock used discovery receipt rounded down to the second as a proxy until finalized creation arrived. Finalized audit kept any missing opening interval censored.

| Fixed age-60 pattern | On-time present | On-time absent | Unavailable | Retrospective present / absent |
|---|---:|---:|---:|---:|
| At least five distinct non-creator buyers in [0,60) | 0 | 0 | 3 | 1 / 2 |
| Positive net curve SOL in both [0,30) and [30,60) | 0 | 0 | 3 | 0 / 3 |

The retrospective participation pass had 61 non-creator buying addresses. Its net curve flow was +14.584 SOL in the first bin and −0.420 SOL in the second, so it did not meet the persistence definition. These observations came from finalized reconstruction and were unavailable to the collector as complete on-time inputs. The cohort cannot estimate either candidate's outcome difference against the eligible baseline. Age 30 had no binary pattern registered.

## Verified marginal curve-price outcomes

All three launches had terminal curve and mint history through the requested age-246 cutoff after the finalized watermark check. All 12 planned comparisons were verified for the enrolled launches. There were no missing price outcomes, detected migrations, or unsupported barriers in these comparisons. Coverage against the original 24-launch enrollment target is 3 of 24 launches per comparison.

| Decision age | Horizon | Eligible baseline | Up / equal / down | Median | Observed range |
|---:|---:|---:|---:|---:|---:|
| 30 s | +60 s | 3 | 1 / 2 / 0 | 0.00% | 0.00% to +0.97% |
| 30 s | +180 s | 3 | 0 / 2 / 1 | 0.00% | −25.03% to 0.00% |
| 60 s | +60 s | 3 | 1 / 2 / 0 | 0.00% | 0.00% to +2.10% |
| 60 s | +180 s | 3 | 0 / 2 / 1 | 0.00% | −45.69% to 0.00% |

The same two launches had verified unchanged reserve states at all four comparisons. The third accounted for both gains and both declines. These are marginal curve-price observations. The detailed candidate table includes all unavailable strata, quartiles and missingness reasons. [Detailed results](integrated-prospective-result.json)

## Hypothetical execution

**Net returns were unavailable for all 12 planned paths.** Every path lacked an on-time feature. A quote would also have required verified historical real and virtual reserves, permissions and fee configuration at both legs. Historical fee and permission coverage remains unverified. The registered model spends 0.05 SOL including Pump buy fees, applies a five-second delay to entry and exit, quotes each leg with finite-size curve impact and the applicable integer fee rules, and applies a 5,000-lamport network fee per leg. It assumes zero priority fee or tip and a compatible token account. No trades were submitted.

[Pre-collection registration](integrated-prospective-registration.json) · [Frozen exploratory archive](pilot-exploratory-freeze.json)
