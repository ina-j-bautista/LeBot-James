# Backtest v2: market-informed models + calibration slope

Generated 2026-12-08 12:35. Tuning seasons 2024-25, 2025-26 (2023-24 = warm-up); 2026-27 is a frozen holdout, reported separately (reports/holdout_2026-27.md). Walk-forward: every model refit weekly on games before the block; the calibration layer refit every 14 days on earlier predictions only (first 300 rows are warm-up).

Market = Mendeley CLOSING no-vig moneyline (we submit ~1 h before tip, so live lines are slightly weaker). No historical spread, total or props exist: the total in Q6/Q7 is a team-scoring proxy here; in live runs the market total replaces it. Rows below: games with a closing line where every candidate had a prediction. For Q2/Q3/Q7/Q8 that includes the simulator stack (sims from 2024-11-05, then 300 rows of stack warm-up), so their n is smaller and the column sums mix two windows.

pts = 100 x (Brier of the benchmark - my Brier) per game. **mkt crowd** = Q1 at the closing market, everything else at the base rate (closer to the real crowd than the base-rate crowd).

## Per question (primary path, rows with a market line)

| Q | n | yes rate | primary | pts vs base (raw) | pts vs base (final) | pts vs mkt crowd (final) | final vs base 2024-25 | final vs base 2025-26 |
|---|---|---|---|---|---|---|---|---|
| Q1 | 2053 | 0.546 | market | 4.753 | 4.711 | -0.042 | 4.920 | 4.450 |
| Q2 | 1315 | 0.532 | stack | 1.768 | 1.650 | 1.650 | 1.019 | 1.959 |
| Q3 | 1315 | 0.504 | stack | 1.859 | 1.846 | 1.846 | 2.604 | 1.475 |
| Q4 | 2053 | 0.446 | interim | 2.256 | 2.245 | 2.245 | 2.243 | 2.248 |
| Q5 | 2053 | 0.447 | interim | 1.542 | 1.512 | 1.512 | 1.086 | 2.046 |
| Q6 | 2053 | 0.307 | mkt | 0.291 | 0.208 | 0.208 | 0.133 | 0.301 |
| Q7 | 1315 | 0.596 | interim_total | 0.905 | 0.856 | 0.856 | 0.963 | 0.803 |
| Q8 | 1315 | 0.566 | stack | 1.599 | 1.631 | 1.631 | 1.603 | 1.644 |
| Q9 | 2053 | 0.623 | interim | 0.647 | 0.641 | 0.641 | 0.678 | 0.594 |
| Q10 | 2053 | 0.558 | interim | 1.006 | 0.986 | 0.986 | 0.862 | 1.140 |

Sum over Q1-Q10: **16.29 pts/game vs the base-rate crowd**, **11.53 vs the market-informed crowd** (raw, before the slope layer: 16.63 vs base).

## Every candidate, pts/game vs base (raw, same rows)

| Q | n | interim | market | interim_p | stack | mkt | mkt_total | interim_total | interim_total_p |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | 2053 | 3.796 | 4.753 |  |  |  |  |  |  |
| Q2 | 1315 | 1.630 |  | 1.608 | 1.768 |  |  |  |  |
| Q3 | 1315 | 1.473 |  | 1.453 | 1.859 |  |  |  |  |
| Q4 | 2053 | 2.256 |  |  |  |  |  |  |  |
| Q5 | 2053 | 1.542 |  |  |  |  |  |  |  |
| Q6 | 2053 | 0.189 |  |  |  | 0.291 | 0.279 |  |  |
| Q7 | 1315 | 0.885 |  |  | 0.855 |  |  | 0.905 | 0.877 |
| Q8 | 1315 | 0.850 |  | 0.810 | 1.599 |  |  |  |  |
| Q9 | 2053 | 0.647 |  |  |  |  |  |  |  |
| Q10 | 2053 | 1.006 |  |  |  | 0.333 |  |  |  |

## Calibration slope per question (y on logit p; 1 = calibrated, > 1 = too timid, < 1 = overconfident)

before = the chosen model's raw output; after = after the walk-forward slope layer. frozen a/b = the layer fitted on all tuning rows, applied in production: logit p' = a + b logit p.

| Q | method | slope before | se before | slope after | se after | frozen a | frozen b |
|---|---|---|---|---|---|---|---|
| Q1 | market | 1.044 | 0.057 | 1.019 | 0.056 | -0.069 | 1.037 |
| Q2 | stack | 0.925 | 0.104 | 1.177 | 0.136 | 0.031 | 0.827 |
| Q3 | stack | 0.889 | 0.093 | 1.010 | 0.106 | 0.004 | 0.870 |
| Q4 | interim | 1.121 | 0.086 | 1.029 | 0.080 | -0.005 | 1.109 |
| Q5 | interim | 0.960 | 0.088 | 1.064 | 0.098 | -0.022 | 0.946 |
| Q6 | mkt | 1.500 | 0.270 | 0.863 | 0.189 | 0.278 | 1.352 |
| Q7 | interim_total | 0.868 | 0.129 | 0.927 | 0.141 | 0.029 | 0.845 |
| Q8 | stack | 1.015 | 0.115 | 0.938 | 0.110 | -0.153 | 1.034 |
| Q9 | interim | 0.897 | 0.123 | 0.991 | 0.140 | 0.036 | 0.860 |
| Q10 | interim | 1.195 | 0.133 | 1.192 | 0.135 | -0.087 | 1.088 |

## Fallback path (no market line), tuning seasons, all eligible games

| Q | n | fallback | pts vs base (final) |
|---|---|---|---|
| Q1 | 2292 | interim | 4.132 |
| Q2 | 1553 | stack | 1.847 |
| Q3 | 1553 | stack | 1.968 |
| Q4 | 2292 | interim | 2.144 |
| Q5 | 2292 | interim | 1.466 |
| Q6 | 2292 | interim | 0.088 |
| Q7 | 1553 | interim_total | 0.829 |
| Q8 | 1553 | stack | 1.375 |
| Q9 | 2292 | interim | 0.629 |
| Q10 | 2292 | interim | 1.068 |

## Reliability (final, primary path)

### Q1: Will the home team win?

| n | mean_pred | actual |
|---|---|---|
| 14 | 0.089 | 0.000 |
| 136 | 0.158 | 0.154 |
| 182 | 0.255 | 0.280 |
| 285 | 0.351 | 0.368 |
| 268 | 0.449 | 0.433 |
| 287 | 0.552 | 0.575 |
| 310 | 0.652 | 0.648 |
| 297 | 0.749 | 0.768 |
| 250 | 0.847 | 0.844 |
| 24 | 0.914 | 0.958 |

### Q2: Will 2+ players record a double-double?

| n | mean_pred | actual |
|---|---|---|
| 25 | 0.274 | 0.200 |
| 124 | 0.360 | 0.403 |
| 310 | 0.457 | 0.426 |
| 481 | 0.552 | 0.516 |
| 308 | 0.644 | 0.701 |
| 64 | 0.729 | 0.719 |
| 3 | 0.810 | 0.667 |

### Q3: Will the home bench outscore the away bench?

| n | mean_pred | actual |
|---|---|---|
| 4 | 0.164 | 0.000 |
| 73 | 0.259 | 0.247 |
| 203 | 0.358 | 0.365 |
| 321 | 0.451 | 0.436 |
| 356 | 0.548 | 0.548 |
| 252 | 0.646 | 0.583 |
| 79 | 0.737 | 0.835 |
| 27 | 0.834 | 0.852 |

### Q4: Will the home team commit more turnovers?

| n | mean_pred | actual |
|---|---|---|
| 7 | 0.081 | 0.000 |
| 79 | 0.158 | 0.190 |
| 258 | 0.256 | 0.213 |
| 487 | 0.355 | 0.355 |
| 536 | 0.449 | 0.487 |
| 394 | 0.546 | 0.546 |
| 196 | 0.644 | 0.638 |
| 73 | 0.739 | 0.685 |
| 21 | 0.834 | 0.905 |
| 2 | 0.919 | 1.000 |

### Q5: Will the home team commit more team fouls?

| n | mean_pred | actual |
|---|---|---|
| 12 | 0.162 | 0.333 |
| 161 | 0.262 | 0.248 |
| 503 | 0.355 | 0.336 |
| 630 | 0.452 | 0.429 |
| 485 | 0.544 | 0.530 |
| 228 | 0.641 | 0.654 |
| 33 | 0.728 | 0.848 |
| 1 | 0.827 | 1.000 |

### Q6: Will both teams lead at some point in the 4th quarter?

| n | mean_pred | actual |
|---|---|---|
| 44 | 0.185 | 0.205 |
| 882 | 0.260 | 0.278 |
| 1046 | 0.336 | 0.337 |
| 81 | 0.414 | 0.284 |

### Q7: Will both teams score 25+ in the 1st quarter?

| n | mean_pred | actual |
|---|---|---|
| 34 | 0.362 | 0.412 |
| 132 | 0.460 | 0.455 |
| 325 | 0.557 | 0.526 |
| 572 | 0.650 | 0.617 |
| 241 | 0.735 | 0.726 |
| 11 | 0.821 | 1.000 |

### Q8: Will any player score 30+?

| n | mean_pred | actual |
|---|---|---|
| 12 | 0.272 | 0.333 |
| 96 | 0.358 | 0.365 |
| 248 | 0.455 | 0.444 |
| 385 | 0.551 | 0.545 |
| 327 | 0.646 | 0.612 |
| 197 | 0.741 | 0.726 |
| 44 | 0.829 | 0.818 |
| 6 | 0.960 | 1.000 |

### Q9: Will any player make 5+ threes?

| n | mean_pred | actual |
|---|---|---|
| 6 | 0.372 | 0.500 |
| 111 | 0.466 | 0.396 |
| 537 | 0.559 | 0.564 |
| 1045 | 0.649 | 0.645 |
| 337 | 0.732 | 0.715 |
| 17 | 0.823 | 0.824 |

### Q10: Will any player on the losing team score 25+?

| n | mean_pred | actual |
|---|---|---|
| 3 | 0.281 | 0.000 |
| 71 | 0.365 | 0.352 |
| 338 | 0.459 | 0.429 |
| 900 | 0.554 | 0.537 |
| 657 | 0.641 | 0.667 |
| 84 | 0.720 | 0.655 |
