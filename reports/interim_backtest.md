# Interim model: walk-forward backtest

Generated 2026-12-07 23:18. Walk-forward from 2025-12-01, refit weekly on games strictly before each week. Games where either team has played fewer than 5 games are excluded (the model falls back to the base rate there anyway). Team stats are shrunk toward the league average with k=20 pseudo-games.

**pts/game** = 100 x (base-rate Brier - model Brier): the RBP-style points the model would gain over a forecaster who always submits the historical base rate. **t** = paired t-stat of that gain (|t| >= 2 is roughly significant). **use** = the model is used only where it beats the base rate over the full window and in the current season; otherwise the prediction is the base rate.

| index | question | n | Brier model | Brier base | pts/game | t | pts/game 2026-27 | t 2026-27 | use |
|---|---|---|---|---|---|---|---|---|---|
| q1 | Will the home team win? | 1177 | 0.211 | 0.248 | 3.697 | 7.376 | 2.973 | 2.752 | model |
| q2 | Will 2+ players record a double-double? | 1177 | 0.241 | 0.252 | 1.146 | 2.780 | 0.322 | 0.454 | model |
| q3 | Will the home bench outscore the away bench? | 1177 | 0.236 | 0.250 | 1.421 | 4.686 | 2.547 | 3.765 | model |
| q4 | Will the home team commit more turnovers? | 1177 | 0.228 | 0.248 | 2.005 | 4.696 | 1.738 | 2.225 | model |
| q5 | Will the home team commit more team fouls? | 1177 | 0.228 | 0.245 | 1.695 | 4.411 | 1.298 | 1.932 | model |
| q6 | Will both teams lead at some point in the 4th quarter? | 1177 | 0.206 | 0.207 | 0.076 | 0.501 | -0.123 | -0.481 | base rate |
| q7 | Will both teams score 25+ in the 1st quarter? | 1177 | 0.236 | 0.240 | 0.348 | 1.475 | 0.649 | 1.591 | model |
| q8 | Will any player score 30+? | 1177 | 0.245 | 0.250 | 0.578 | 1.807 | 0.262 | 0.539 | model |
| q9 | Will any player make 5+ threes? | 1177 | 0.231 | 0.237 | 0.545 | 1.913 | 0.260 | 0.811 | model |
| q10 | Will any player on the losing team score 25+? | 1177 | 0.244 | 0.253 | 0.865 | 2.532 | -1.119 | -1.992 | base rate |

## Reliability (full window, model quintiles)

**Q1** Will the home team win?

| index | n | mean_pred | actual |
|---|---|---|---|
| 0.08-0.38 | 236 | 0.268 | 0.271 |
| 0.38-0.51 | 235 | 0.443 | 0.430 |
| 0.51-0.64 | 235 | 0.574 | 0.557 |
| 0.64-0.76 | 235 | 0.691 | 0.655 |
| 0.76-0.97 | 236 | 0.835 | 0.818 |

**Q2** Will 2+ players record a double-double?

| index | n | mean_pred | actual |
|---|---|---|---|
| 0.13-0.35 | 236 | 0.283 | 0.360 |
| 0.35-0.43 | 235 | 0.391 | 0.370 |
| 0.43-0.50 | 235 | 0.468 | 0.502 |
| 0.50-0.59 | 235 | 0.545 | 0.528 |
| 0.59-0.87 | 236 | 0.674 | 0.614 |

**Q3** Will the home bench outscore the away bench?

| index | n | mean_pred | actual |
|---|---|---|---|
| 0.21-0.41 | 236 | 0.349 | 0.360 |
| 0.41-0.48 | 235 | 0.442 | 0.421 |
| 0.48-0.54 | 235 | 0.506 | 0.498 |
| 0.54-0.60 | 235 | 0.567 | 0.604 |
| 0.60-0.80 | 236 | 0.658 | 0.674 |

**Q4** Will the home team commit more turnovers?

| index | n | mean_pred | actual |
|---|---|---|---|
| 0.06-0.30 | 236 | 0.235 | 0.275 |
| 0.30-0.41 | 235 | 0.359 | 0.353 |
| 0.41-0.50 | 235 | 0.449 | 0.455 |
| 0.50-0.60 | 235 | 0.547 | 0.506 |
| 0.60-0.91 | 236 | 0.686 | 0.682 |

**Q5** Will the home team commit more team fouls?

| index | n | mean_pred | actual |
|---|---|---|---|
| 0.08-0.32 | 236 | 0.258 | 0.225 |
| 0.32-0.41 | 235 | 0.366 | 0.370 |
| 0.41-0.48 | 235 | 0.442 | 0.409 |
| 0.48-0.59 | 235 | 0.530 | 0.489 |
| 0.59-0.85 | 236 | 0.662 | 0.614 |

**Q6** Will both teams lead at some point in the 4th quarter?

| index | n | mean_pred | actual |
|---|---|---|---|
| 0.11-0.27 | 236 | 0.229 | 0.229 |
| 0.27-0.31 | 235 | 0.294 | 0.306 |
| 0.31-0.34 | 235 | 0.330 | 0.289 |
| 0.34-0.38 | 235 | 0.359 | 0.311 |
| 0.38-0.46 | 236 | 0.398 | 0.318 |

**Q7** Will both teams score 25+ in the 1st quarter?

| index | n | mean_pred | actual |
|---|---|---|---|
| 0.33-0.53 | 236 | 0.482 | 0.513 |
| 0.53-0.58 | 235 | 0.561 | 0.583 |
| 0.58-0.63 | 235 | 0.606 | 0.604 |
| 0.63-0.68 | 235 | 0.652 | 0.651 |
| 0.68-0.85 | 236 | 0.718 | 0.661 |

**Q8** Will any player score 30+?

| index | n | mean_pred | actual |
|---|---|---|---|
| 0.24-0.47 | 236 | 0.409 | 0.424 |
| 0.47-0.52 | 235 | 0.495 | 0.511 |
| 0.52-0.58 | 235 | 0.552 | 0.566 |
| 0.58-0.67 | 235 | 0.623 | 0.562 |
| 0.67-0.88 | 236 | 0.737 | 0.653 |

**Q9** Will any player make 5+ threes?

| index | n | mean_pred | actual |
|---|---|---|---|
| 0.28-0.54 | 236 | 0.465 | 0.513 |
| 0.54-0.60 | 235 | 0.571 | 0.549 |
| 0.60-0.65 | 235 | 0.626 | 0.613 |
| 0.65-0.70 | 235 | 0.676 | 0.702 |
| 0.70-0.86 | 236 | 0.748 | 0.708 |

**Q10** Will any player on the losing team score 25+?

| index | n | mean_pred | actual |
|---|---|---|---|
| 0.17-0.42 | 236 | 0.356 | 0.415 |
| 0.42-0.49 | 235 | 0.456 | 0.477 |
| 0.49-0.54 | 235 | 0.512 | 0.477 |
| 0.54-0.61 | 235 | 0.575 | 0.545 |
| 0.61-0.78 | 236 | 0.678 | 0.653 |
