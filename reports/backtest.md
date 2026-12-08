# Backtest and calibration (Phase 6), from 2025-11-05

Generated 2026-12-08 09:57. Walk-forward: the simulator uses only data from before each game's date and the official injury report at 17:00 ET that day; its parameters were fitted on 2023-24/2024-25 only. Calibrators refit every 14 days on earlier predictions only (first 300 games are warm-up, so n is smaller than the number of games simulated). Interim model refit weekly.

**chosen** = best walk-forward Brier among methods that beat the base rate in every season; otherwise the base rate. pts/game = 100 x (Brier base - Brier chosen), the contest's points per game against a crowd that submits base rates.

| Q | n | yes rate | Brier base | Brier interim | Brier sim | Brier sim_platt | Brier sim_iso | Brier stack | BSS chosen | pts/game chosen | chosen | pts/game 2025-26 | pts/game 2026-27 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Q1 | 998 | 0.5481 | 0.2478 | 0.2016 | 0.2061 | 0.2018 | 0.2018 | 0.2012 | 0.1877 | 4.6506 | stack | 5.1814 | 3.1200 |
| Q2 | 998 | 0.4679 | 0.2584 | 0.2408 | 0.2630 | 0.2427 | 0.2491 | 0.2392 | 0.0740 | 1.9113 | stack | 2.0142 | 1.6146 |
| Q3 | 998 | 0.5080 | 0.2500 | 0.2351 | 0.2407 | 0.2346 | 0.2341 | 0.2296 | 0.0815 | 2.0370 | stack | 1.7253 | 2.9360 |
| Q4 | 998 | 0.4569 | 0.2483 | 0.2277 | 0.2298 | 0.2306 | 0.2326 | 0.2298 | 0.0826 | 2.0518 | interim | 2.1964 | 1.6350 |
| Q5 | 998 | 0.4128 | 0.2437 | 0.2256 | 0.2278 | 0.2274 | 0.2315 | 0.2282 | 0.0741 | 1.8066 | interim | 2.0039 | 1.2379 |
| Q6 | 998 | 0.2826 | 0.2033 | 0.2022 | 0.2021 | 0.2041 | 0.2071 | 0.2042 | 0.0000 | 0.0000 | base | 0.0000 | 0.0000 |
| Q7 | 998 | 0.5822 | 0.2435 | 0.2391 | 0.2397 | 0.2399 | 0.2424 | 0.2391 | 0.0181 | 0.4412 | stack | 0.4793 | 0.3315 |
| Q8 | 998 | 0.5251 | 0.2552 | 0.2477 | 0.2505 | 0.2446 | 0.2478 | 0.2431 | 0.0474 | 1.2109 | stack | 1.3149 | 0.9109 |
| Q9 | 998 | 0.6142 | 0.2371 | 0.2318 | 0.2380 | 0.2350 | 0.2398 | 0.2327 | 0.0222 | 0.5266 | interim | 0.6112 | 0.2827 |
| Q10 | 998 | 0.5020 | 0.2546 | 0.2454 | 0.2555 | 0.2487 | 0.2488 | 0.2449 | 0.0000 | 0.0000 | base | 0.0000 | 0.0000 |

Sum of pts/game over Q1-Q10 (chosen methods): 14.64.

## Reliability (chosen method)

![reliability](reliability.png)

## Reliability tables

### Q1: Will the home team win? (stack)

| n | mean_pred | actual |
|---|---|---|
| 3 | 0.071 | 0.000 |
| 39 | 0.160 | 0.103 |
| 74 | 0.254 | 0.203 |
| 121 | 0.353 | 0.273 |
| 171 | 0.453 | 0.485 |
| 170 | 0.551 | 0.576 |
| 171 | 0.649 | 0.637 |
| 142 | 0.743 | 0.810 |
| 97 | 0.846 | 0.835 |
| 10 | 0.922 | 0.900 |

### Q2: Will 2+ players record a double-double? (stack)

| n | mean_pred | actual |
|---|---|---|
| 20 | 0.170 | 0.300 |
| 100 | 0.257 | 0.290 |
| 223 | 0.354 | 0.372 |
| 276 | 0.454 | 0.475 |
| 225 | 0.549 | 0.560 |
| 116 | 0.640 | 0.612 |
| 34 | 0.735 | 0.529 |
| 3 | 0.810 | 0.667 |
| 1 | 0.920 | 1.000 |

### Q3: Will the home bench outscore the away bench? (stack)

| n | mean_pred | actual |
|---|---|---|
| 6 | 0.163 | 0.333 |
| 54 | 0.262 | 0.259 |
| 143 | 0.355 | 0.413 |
| 283 | 0.448 | 0.385 |
| 279 | 0.549 | 0.563 |
| 167 | 0.641 | 0.659 |
| 57 | 0.736 | 0.825 |
| 9 | 0.824 | 1.000 |

### Q4: Will the home team commit more turnovers? (interim)

| n | mean_pred | actual |
|---|---|---|
| 17 | 0.161 | 0.235 |
| 138 | 0.258 | 0.232 |
| 219 | 0.354 | 0.356 |
| 255 | 0.448 | 0.467 |
| 201 | 0.547 | 0.557 |
| 130 | 0.643 | 0.615 |
| 34 | 0.739 | 0.794 |
| 4 | 0.832 | 1.000 |

### Q5: Will the home team commit more team fouls? (interim)

| n | mean_pred | actual |
|---|---|---|
| 2 | 0.097 | 0.000 |
| 16 | 0.168 | 0.188 |
| 121 | 0.262 | 0.190 |
| 244 | 0.352 | 0.332 |
| 276 | 0.449 | 0.417 |
| 184 | 0.544 | 0.495 |
| 123 | 0.644 | 0.626 |
| 30 | 0.738 | 0.700 |
| 2 | 0.823 | 0.500 |

### Q6: Will both teams lead at some point in the 4th quarter? (base)

| n | mean_pred | actual |
|---|---|---|
| 176 | 0.299 | 0.324 |
| 822 | 0.307 | 0.274 |

### Q7: Will both teams score 25+ in the 1st quarter? (stack)

| n | mean_pred | actual |
|---|---|---|
| 5 | 0.363 | 0.600 |
| 114 | 0.468 | 0.404 |
| 388 | 0.555 | 0.582 |
| 375 | 0.647 | 0.600 |
| 115 | 0.730 | 0.696 |
| 1 | 0.820 | 1.000 |

### Q8: Will any player score 30+? (stack)

| n | mean_pred | actual |
|---|---|---|
| 2 | 0.191 | 0.500 |
| 23 | 0.266 | 0.348 |
| 114 | 0.362 | 0.404 |
| 272 | 0.454 | 0.445 |
| 293 | 0.547 | 0.563 |
| 183 | 0.645 | 0.563 |
| 91 | 0.743 | 0.703 |
| 18 | 0.833 | 0.778 |
| 2 | 0.948 | 1.000 |

### Q9: Will any player make 5+ threes? (interim)

| n | mean_pred | actual |
|---|---|---|
| 10 | 0.380 | 0.700 |
| 68 | 0.468 | 0.353 |
| 306 | 0.556 | 0.575 |
| 433 | 0.648 | 0.635 |
| 181 | 0.732 | 0.724 |

### Q10: Will any player on the losing team score 25+? (base)

| n | mean_pred | actual |
|---|---|---|
| 998 | 0.569 | 0.502 |
