# Holdout 2026-27 (frozen model v2, reported once)

Generated 2026-12-08 12:35. Games 2026-10-30 to 2026-12-06 (both teams 5+ games). Choices and calibration frozen from the tuning seasons; the per-question models are refit weekly on earlier games, as production does daily.

**No market line exists for these games** (the Mendeley file ends 2026-03-13), so this scores the fallback path only: Q1 interim instead of the market, no p in Q2/Q3/Q6/Q8/Q10. The market-informed-crowd benchmark can't be computed here.

| Q | n | yes rate | method | with market | pts vs base (raw) | pts vs base (final) |
|---|---|---|---|---|---|---|
| Q1 | 257 | 0.525 | interim | 0 | 3.082 | 3.118 |
| Q2 | 257 | 0.475 | stack | 0 | 1.559 | 1.554 |
| Q3 | 257 | 0.514 | stack | 0 | 3.056 | 2.942 |
| Q4 | 257 | 0.467 | interim | 0 | 1.637 | 1.619 |
| Q5 | 257 | 0.447 | interim | 0 | 1.239 | 1.239 |
| Q6 | 257 | 0.288 | interim | 0 | -0.073 | -0.032 |
| Q7 | 257 | 0.510 | interim_total | 0 | 0.348 | 0.354 |
| Q8 | 257 | 0.545 | stack | 0 | 1.103 | 0.794 |
| Q9 | 257 | 0.607 | interim | 0 | 0.279 | 0.267 |
| Q10 | 257 | 0.537 | interim | 0 | -0.885 | -1.157 |

Sum over Q1-Q10: **10.70 pts/game vs the base-rate crowd** (before the slope layer: 11.35).

## Calibration slope (fallback path)

| Q | method | slope before | se before | slope after | se after |
|---|---|---|---|---|---|
| Q1 | interim | 0.935 | 0.176 | 0.982 | 0.185 |
| Q2 | stack | 0.866 | 0.278 | 1.007 | 0.323 |
| Q3 | stack | 1.404 | 0.258 | 1.550 | 0.285 |
| Q4 | interim | 1.036 | 0.259 | 0.965 | 0.241 |
| Q5 | interim | 0.961 | 0.273 | 1.038 | 0.295 |
| Q6 | interim | 0.220 | 0.930 | 0.277 | 1.172 |
| Q7 | interim_total | 0.620 | 0.513 | 0.749 | 0.620 |
| Q8 | stack | 1.288 | 0.381 | 1.416 | 0.418 |
| Q9 | interim | 0.975 | 0.576 | 1.128 | 0.666 |
| Q10 | interim | -0.811 | 0.552 | -0.754 | 0.513 |
