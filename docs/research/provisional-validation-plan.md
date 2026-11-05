# Validation plan for 24 enrolled launches

**Enrollment target is 24 consecutive eligible Pump SOL curve launches.** The separate minimum evaluation sample is **120 distinct finalized post-warm-up trade transactions across at least 12 active launches**. An active launch contributes at least one in-window finalized reference trade. The 12-launch requirement sets the minimum diversity of the evaluation sample. It does not reduce the 24-launch enrollment target or the population used for availability reporting.

The current ledger remains at **9,742 of 10,000 estimated credits reserved**, with **258** available. This plan requires separate authorization and a separate allocation before any live collection.

## Enrollment and stopping

- Admit the first 24 consecutive eligible launches in discovery order using the existing finalized creation checks. A valid creation hint can start a provisional subscription immediately while verification is pending. Preserve hints, acknowledgements, verification receipts, exclusions and indeterminate candidates. Record the discovery cutoff if a guard prevents reaching 24. Eligibility and coverage are independent of how much the token traded.
- Use one standard Helius `logsSubscribe` connection plus the free discovery feed. Cap verification at 72 requests and pending provisional subscriptions at 12. Close ineligible subscriptions and retire selected subscriptions after their opening observation window and a short delivery tail. Stop enrollment if the next candidate would exceed the pending cap. End capture once the selected windows finish, after **20 minutes**, or at **20 MB observed uncompressed input**, whichever comes first.
- Stop capture on disconnect, provider rejection, journal persistence failure or exhaustion of its reservation. Use a bounded receive buffer and record bytes in flight at shutdown. Skip recoverable malformed messages with diagnostics and flag affected feature windows. One connection with no reconnect and one attempt per HTTP request keep this experiment bounded. Reconciliation may continue after capture within its separate reservation.

## Health, eligibility and coverage

Record these independently for each cutoff.

| Dimension | Evidence |
|---|---|
| Transport health | Connection lifecycle and WebSocket ping/pong on the shared connection, independent of any token's trades. Record recent traffic separately when heartbeat evidence is absent. |
| Subscription health | Request, acknowledgement and end or rejection for the connection that owns the subscription. A disconnect invalidates that acknowledgement for subsequent frames. Any future reconnection needs a fresh acknowledgement. |
| Token activity | Observed trade receipts, an observed quiet interval, or unknown activity. Zero trades with healthy transport and an active subscription remain a usable quiet observation. Buffered trades after a disconnect do not restore coverage. |
| Verified coverage | Finalized creation identity and terminal reference history are separate checks with their own receipt times. Mark partial, capped and missing history explicitly. A healthy socket cannot certify finalized coverage. |

Compute availability twice using the same frame schedule and provisional receipts. The **provisional eligibility** policy starts from a qualifying creation hint. The **finalized eligibility** policy additionally waits for the actual finalized creation receipt. Require active subscription evidence and a healthy transport interval for the primary live availability measure. Show traffic-only evidence separately when pongs were unavailable. Neither policy inserts historical trades into a past frame. Keep any later verification rejection or correction as a new record and preserve the prior as-of view.

Use a **five-second acknowledgement warm-up** and **ten-second maximum transport telemetry age** as the preregistered baseline, with five-second feature frames. These are experimental measurement settings. Before collection, register sensitivity comparisons for warm-up of 0, 5 and 10 seconds and telemetry age of 5, 10 and 20 seconds. Report how availability and sample size change. Keep the baseline fixed after seeing results. Token silence alone does not trigger the telemetry-age gate.

## Denominators and evaluation

- **Availability uses every enrolled launch and every planned frame.** Report the actual enrollment count against 24, per-policy first eligible and first available times, unavailable frames by reason, and launches with zero available frames. Keep quiet, missing-acknowledgement, early-stop and incomplete cases. Treat time to availability as censored when no frame becomes available. Report zero observations only where the telemetry supports that interpretation. Show planned and observed counts together.
- **Reference sufficiency uses the distinct 120-trade and 12-active-launch thresholds.** Use terminal finalized successful curve histories, check creation anchors and transaction ordering, and cap each launch at eight pages. Deduplicate by mint and transaction signature. Define the post-warm-up reference window before inspecting delivery, ending at launch age 60 seconds. Health or creation eligibility gates do not shrink this reference denominator. If either minimum is unmet, report an inconclusive result. Capped or missing references remain visible as indeterminate cases rather than assumed zeros.
- Report whole-opening recall, startup and warm-up omissions, and post-warm-up operational recall including finalized events missed during known collection gaps. Report recall conditional on healthy coverage as a secondary diagnostic with its denominator. Show per-launch results and launch-clustered uncertainty when the sample supports it. Preserve original receipt times and append promotions, corrections, retractions where justified and finalized-only events separately. Use the recorded timestamp precision to isolate boundary ambiguities.
- Record delivery median and p95, receipt-to-journal timing, truncation, byte cost and corrections. Baseline targets are at least 95% post-warm-up operational event recall, p95 receipt delay at most five seconds and zero unaccounted false positives after reconciliation. Report availability alongside these targets so success on a restricted subset cannot hide failures to produce features. The prior three-launch capture supplied only four post-warm-up comparison events and remains inconclusive.

## Separate estimated reservation

| Phase | Cap | Estimated credits |
|---|---|---:|
| Streaming | One connection and 20 MB observed, with headroom above the published estimate of about 401 credits | 450 |
| Eligibility verification | 72 finalized creation checks at one credit | 72 |
| Finalized comparison | 24 launches × up to eight pages × 10 credits | 1,920 |
| **Separate allocation required before starting** | **Up to 409 counted provider operations**, including subscription controls | **2,442** |

A local byte limit controls observed intake. Provider billing may include in-flight data. Keep streaming and finalized comparison reserves separate in preflight and at shutdown. The current pilot ledger stays frozen at its existing ceiling. [Helius WebSocket metering](https://www.helius.dev/docs/rpc/websocket) · [Helius credit costs](https://www.helius.dev/docs/billing/credits)
