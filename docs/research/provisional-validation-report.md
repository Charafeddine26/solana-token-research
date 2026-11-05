# Provisional validation result

**Inconclusive.** Capture stopped at the 20 MB limit after enrolling **12 of 24** planned launches. All 12 had terminal finalized curve references. The comparison found **312 distinct post-warm-up trades across 10 active launches**. That met the 120-trade minimum and fell two short of the 12-active-launch minimum.

The observed run matched **324/324** post-warm-up reference events. Receipt delay was **0.667 s median** and **1.114 s at p95**. Healthy-frame recall was **248/248**, using only reference block seconds wholly contained in a healthy five-second frame. Across the full opening, **428/478 events matched**. The 50 misses include 10 definite pre-acknowledgement misses and 40 in the acknowledgement second. One provisional event in the opening window remains unresolved.

All 12 enrolled launches and 120 planned frames enter the availability denominator. The provisional eligibility policy produced **105/120 healthy feature frames across 12 launches**. The finalized creation policy produced **47/120 across 10 launches**. The frame counts include 62 quiet frames, 43 with observed trades and 15 with unknown activity. Receipt delay uses finalized block time with one-second precision.

## Availability sensitivity

| Warm-up (s) | Maximum telemetry age (s) | Planned frames | Provisional healthy | Finalized healthy |
|---:|---:|---:|---:|---:|
| 0 | 5 | 132 | 117 | 47 |
| 0 | 10 | 132 | 117 | 47 |
| 0 | 20 | 132 | 117 | 47 |
| 5 | 5 | 120 | 105 | 47 |
| 5 | 10 | 120 | 105 | 47 |
| 5 | 20 | 120 | 105 | 47 |
| 10 | 5 | 108 | 93 | 47 |
| 10 | 10 | 108 | 93 | 47 |
| 10 | 20 | 108 | 93 | 47 |

The run reserved **761 of 2,442 credits** and used **144 of 409 counted operations** in its separate ledger. The observed byte count was 20,000,379, including the final frame that crossed the cutoff by 379 bytes. The pilot ledger stayed at 9,742 reserved credits and 1,221 operations.

[Raw result and reconciliation](provisional-validation-result.json) · [Per-launch and per-frame availability](provisional-validation-result-availability.json)
