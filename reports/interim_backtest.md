# Interim model: walk-forward backtest

Generated 2026-12-08 07:34. Walk-forward from 2025-12-01, refit weekly on games strictly before each week. Games where either team has played fewer than 5 games are excluded (the model falls back to the base rate there anyway). Team stats are shrunk toward the league average with k=20 pseudo-games.

**pts/game** = 100 x (base-rate Brier - model Brier): the RBP-style points the model would gain over a forecaster who always submits the historical base rate. **t** = paired t-stat of that gain (|t| >= 2 is roughly significant). **use** = the model is used only where it beats the base rate over the full window and in the current season; otherwise the prediction is the base rate.

| index | question | n | Brier model | Brier base | pts/game | t | pts/game 2026-27 | t 2026-27 | use |
|---|---|---|---|---|---|---|---|---|---|
| q1 | Will the home team win? | 1184 | 0.211 | 0.248 | 3.701 | 7.411 | 3.014 | 2.834 | model |
| q2 | Will 2+ players record a double-double? | 1184 | 0.240 | 0.252 | 1.189 | 2.897 | 0.544 | 0.777 | model |
| q3 | Will the home bench outscore the away bench? | 1184 | 0.236 | 0.250 | 1.414 | 4.685 | 2.486 | 3.748 | model |
| q4 | Will the home team commit more turnovers? | 1184 | 0.229 | 0.248 | 1.983 | 4.669 | 1.645 | 2.154 | model |
| q5 | Will the home team commit more team fouls? | 1184 | 0.228 | 0.245 | 1.692 | 4.417 | 1.294 | 1.940 | model |
| q6 | Will both teams lead at some point in the 4th quarter? | 1184 | 0.206 | 0.207 | 0.068 | 0.447 | -0.156 | -0.612 | base rate |
| q7 | Will both teams score 25+ in the 1st quarter? | 1184 | 0.237 | 0.240 | 0.344 | 1.458 | 0.621 | 1.506 | model |
| q8 | Will any player score 30+? | 1184 | 0.245 | 0.250 | 0.544 | 1.706 | 0.114 | 0.235 | model |
| q9 | Will any player make 5+ threes? | 1184 | 0.231 | 0.237 | 0.550 | 1.936 | 0.289 | 0.895 | model |
| q10 | Will any player on the losing team score 25+? | 1184 | 0.245 | 0.253 | 0.822 | 2.413 | -1.266 | -2.288 | base rate |

## Reliability (full window, model quintiles)

**Q1** Will the home team win?

| index | n | mean_pred | actual |
|---|---|---|---|
| 0.08-0.38 | 237 | 0.269 | 0.274 |
| 0.38-0.51 | 237 | 0.444 | 0.422 |
| 0.51-0.64 | 236 | 0.575 | 0.559 |
| 0.64-0.76 | 237 | 0.692 | 0.658 |
| 0.76-0.97 | 237 | 0.835 | 0.819 |

**Q2** Will 2+ players record a double-double?

| index | n | mean_pred | actual |
|---|---|---|---|
| 0.13-0.35 | 237 | 0.283 | 0.359 |
| 0.35-0.43 | 237 | 0.391 | 0.367 |
| 0.43-0.50 | 236 | 0.468 | 0.504 |
| 0.50-0.59 | 237 | 0.545 | 0.523 |
| 0.59-0.87 | 237 | 0.674 | 0.620 |

**Q3** Will the home bench outscore the away bench?

| index | n | mean_pred | actual |
|---|---|---|---|
| 0.21-0.41 | 237 | 0.349 | 0.363 |
| 0.41-0.48 | 237 | 0.442 | 0.418 |
| 0.48-0.53 | 236 | 0.506 | 0.496 |
| 0.53-0.60 | 237 | 0.566 | 0.603 |
| 0.60-0.80 | 237 | 0.658 | 0.675 |

**Q4** Will the home team commit more turnovers?

| index | n | mean_pred | actual |
|---|---|---|---|
| 0.06-0.31 | 237 | 0.235 | 0.278 |
| 0.31-0.41 | 237 | 0.359 | 0.350 |
| 0.41-0.50 | 236 | 0.449 | 0.462 |
| 0.50-0.60 | 237 | 0.547 | 0.502 |
| 0.60-0.91 | 237 | 0.686 | 0.679 |

**Q5** Will the home team commit more team fouls?

| index | n | mean_pred | actual |
|---|---|---|---|
| 0.08-0.32 | 237 | 0.257 | 0.228 |
| 0.32-0.41 | 237 | 0.365 | 0.367 |
| 0.41-0.48 | 236 | 0.442 | 0.411 |
| 0.48-0.59 | 237 | 0.529 | 0.485 |
| 0.59-0.85 | 237 | 0.662 | 0.616 |

**Q6** Will both teams lead at some point in the 4th quarter?

| index | n | mean_pred | actual |
|---|---|---|---|
| 0.11-0.27 | 237 | 0.229 | 0.232 |
| 0.27-0.31 | 237 | 0.293 | 0.304 |
| 0.31-0.34 | 236 | 0.330 | 0.288 |
| 0.34-0.37 | 237 | 0.359 | 0.312 |
| 0.37-0.46 | 237 | 0.398 | 0.316 |

**Q7** Will both teams score 25+ in the 1st quarter?

| index | n | mean_pred | actual |
|---|---|---|---|
| 0.33-0.53 | 237 | 0.481 | 0.506 |
| 0.53-0.58 | 237 | 0.560 | 0.591 |
| 0.58-0.63 | 236 | 0.605 | 0.597 |
| 0.63-0.68 | 237 | 0.652 | 0.654 |
| 0.68-0.85 | 237 | 0.717 | 0.662 |

**Q8** Will any player score 30+?

| index | n | mean_pred | actual |
|---|---|---|---|
| 0.24-0.46 | 237 | 0.409 | 0.426 |
| 0.46-0.52 | 237 | 0.495 | 0.511 |
| 0.52-0.58 | 236 | 0.552 | 0.568 |
| 0.58-0.67 | 237 | 0.623 | 0.565 |
| 0.67-0.88 | 237 | 0.736 | 0.650 |

**Q9** Will any player make 5+ threes?

| index | n | mean_pred | actual |
|---|---|---|---|
| 0.28-0.53 | 237 | 0.465 | 0.506 |
| 0.53-0.60 | 237 | 0.571 | 0.549 |
| 0.60-0.65 | 236 | 0.626 | 0.614 |
| 0.65-0.70 | 237 | 0.676 | 0.696 |
| 0.70-0.86 | 237 | 0.748 | 0.709 |

**Q10** Will any player on the losing team score 25+?

| index | n | mean_pred | actual |
|---|---|---|---|
| 0.17-0.42 | 237 | 0.357 | 0.418 |
| 0.42-0.49 | 237 | 0.456 | 0.477 |
| 0.49-0.54 | 236 | 0.512 | 0.483 |
| 0.54-0.61 | 237 | 0.575 | 0.544 |
| 0.61-0.78 | 237 | 0.677 | 0.650 |
