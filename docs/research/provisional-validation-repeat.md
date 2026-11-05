# Proposed repeat of the delivery validation

The original result stays **inconclusive**. Repeat the same delivery criteria on fresh launches. Enroll **24 consecutive eligible launches** and require **at least 120 distinct finalized post-warm-up trade transactions across at least 12 active launches**. Keep the five-second acknowledgement warm-up, the ten-second telemetry baseline, the existing sensitivity grid, the first-minute window, and the original targets of at least 95% operational recall, p95 receipt delay of at most five seconds, and zero unaccounted false positives. Report all planned frames and all enrolled launches, including quiet and incomplete ones.

The first run reached **20 MB at 12 enrolled launches**. Re-serializing the saved log notifications attributes about **14.8 MB of 20.0 MB (74%)** to hints later excluded by finalized eligibility, and **17.7 MB (89%)** to failed transactions across subscriptions. These are payload estimates from saved JSON. Client-side filtering after receipt does not save those bytes. This traffic mix also means there is no reliable per-launch byte allowance.

For the repeat, provision a **60 MB aggregate capture limit** before launch. Twenty MB per 12 admissions projects to 40 MB at 24, and 60 MB adds 50% planning headroom. This is a sizing estimate, not a guarantee. Keep one processed connection, the existing 20-minute limit and candidate limits. Subscribe in feed order before verification, promptly unsubscribe after a definitive eligibility rejection, and apply the same launch-age 65-second subscription expiry to every eligible launch. Preserve quiet launches through that fixed window and carry slow or difficult verifications in FIFO order. If the pending cap, time or byte cap stops enrollment, preserve that cutoff and report the shortfall. Never skip or replace a high-volume, quiet, or difficult eligible launch to reach the sample target.

Keep the original finalized comparison query for evaluation. Separately flag a processed event whose program timestamp is at a boundary and whose exact signature is absent. Budget up to eight direct finalized signature lookups for such cases, in fixed order of receipt. Use the returned block time to distinguish out-of-window events from unresolved absences. A null lookup remains unresolved. Diagnostic lookups do not expand the reference window or alter the thresholds.

| Proposed separate reserve | Estimated credits |
|---|---:|
| One processed connection and up to 60 MB observed, including headroom above the prior metering estimate of about 1,201 | 1,300 |
| Up to 72 eligibility verification requests | 72 |
| Up to 24 × 8 finalized reference pages | 1,920 |
| Up to 8 finalized signature diagnostics | 8 |
| **Total proposed ceiling, up to 417 counted provider operations** | **3,300** |

The repeat remains unrun. The approved first-run allocation and original pilot ledger are separate. [Original criteria and metering assumptions](provisional-validation-plan.md)
