# Q1 vs the closing market (Mendeley CSV)

Generated 2026-12-08 12:01. Games 2025-11-05 to 2026-03-13 with both a walk-forward model prediction and a closing line: 883 (calibrated stack available for 508). Our label vs the CSV's home_won agree on 99.9% of games.

The market is the CLOSING no-vig line; we submit ~1 h before tip, so the live market will be slightly weaker than this. calib slope = coefficient of y on logit(p): 1 = calibrated, > 1 = the probabilities are too compressed toward 50, < 1 = overconfident.

## Calibrated-stack window

| source | n | Brier | pts/game vs base | std(p) | std(logit p) | calib slope | slope se | calib intercept |
|---|---|---|---|---|---|---|---|---|
| market (closing) | 508 | 0.197 | 5.148 | 0.201 | 0.935 | 1.191 | 0.127 | -0.114 |
| model: calibrated stack | 508 | 0.211 | 3.812 | 0.175 | 0.799 | 1.140 | 0.140 | -0.066 |
| model: raw simulator | 508 | 0.212 | 3.706 | 0.146 | 0.638 | 1.462 | 0.177 | -0.127 |
| model: interim | 508 | 0.211 | 3.776 | 0.192 | 0.903 | 0.992 | 0.124 | -0.050 |
| base rate | 508 | 0.249 | 0.000 | 0.002 | 0.007 |  |  |  |

## Longer window (raw simulator and interim, from 2025-11-05)

| source | n | Brier | pts/game vs base | std(p) | std(logit p) | calib slope | slope se | calib intercept |
|---|---|---|---|---|---|---|---|---|
| market (closing) | 883 | 0.203 | 4.523 | 0.206 | 0.963 | 1.050 | 0.090 | -0.060 |
| model: raw simulator | 883 | 0.214 | 3.409 | 0.142 | 0.617 | 1.431 | 0.136 | -0.105 |
| model: interim | 883 | 0.212 | 3.663 | 0.194 | 0.913 | 0.964 | 0.092 | -0.028 |
| base rate | 883 | 0.249 | 0.000 | 0.001 | 0.006 |  |  |  |

## Model vs market spread

Slope of logit(model) on logit(market) (1 = same spread; < 1 = model squeezed toward 50):

- p_stack: slope 0.76, correlation 0.89
- p_sim: slope 0.58, correlation 0.90
- p_interim: slope 0.84, correlation 0.89

## Blend (walk-forward, refit every 14 days after 150 games)

| source | n | Brier | pts/game vs base | std(p) | std(logit p) | calib slope | slope se | calib intercept |
|---|---|---|---|---|---|---|---|---|
| market (closing) | 300 | 0.182 | 6.827 | 0.207 | 0.972 | 1.484 | 0.184 | -0.247 |
| model: calibrated stack | 300 | 0.196 | 5.401 | 0.178 | 0.809 | 1.504 | 0.205 | -0.172 |
| blend (walk-forward) | 300 | 0.183 | 6.653 | 0.208 | 0.984 | 1.452 | 0.184 | -0.175 |
| base rate | 300 | 0.250 | 0.000 | 0.002 | 0.006 |  |  |  |

Full-sample fit (descriptive): logit p = -0.11 + -0.26 (se 0.28) x logit(stack) + 1.39 (se 0.25) x logit(market).
