# LeBot Q2/Q3: calibration slope (report only, LeBot unchanged)

Generated 2026-12-19 23:11. logit p' = factor x logit p; 1 = as now, > 1 bolder. Gain = Brier now - Brier with the factor, per game (x100 = contest points). Intervals resample game dates.

## 2025-26

Best factor and its in-sample gain use the whole season (optimistic). The no-peeking gain refits the factor for each date on earlier 2025-26 games only.

| Q | games | Brier now | best factor | 95% lo | 95% hi | gain at best (in-sample) | no-peeking gain | gain 95% lo | gain 95% hi | factors used |
|---|---|---|---|---|---|---|---|---|---|---|
| Q2 | 1146 | 0.2339 | 0.9800 | 0.7800 | 1.2103 | 0.0000 | -0.0005 | -0.0013 | 0.0003 | 0.91-1.59 |
| Q3 | 1146 | 0.2336 | 0.9300 | 0.7200 | 1.1600 | 0.0001 | -0.0005 | -0.0016 | 0.0008 | 0.40-0.97 |

## Check on 2026-27: the 2025-26 factor applied to the live model

| Q | games | factor | Brier now | gain | 95% lo | 95% hi |
|---|---|---|---|---|---|---|
| Q2 | 319 | 0.9800 | 0.2369 | -0.0000 | -0.0002 | 0.0002 |
| Q3 | 319 | 0.9300 | 0.2123 | -0.0012 | -0.0021 | -0.0004 |

## For reference: Ina's 1.4x push (every game, no injury exception, no 3-97 clip)

| Q | season | games | factor | Brier now | gain | 95% lo | 95% hi |
|---|---|---|---|---|---|---|---|
| Q2 | 2025-26 | 1146 | 1.4000 | 0.2339 | -0.0020 | -0.0041 | 0.0002 |
| Q2 | 2026-27 | 319 | 1.4000 | 0.2369 | -0.0014 | -0.0057 | 0.0030 |
| Q3 | 2025-26 | 1146 | 1.4000 | 0.2336 | -0.0027 | -0.0051 | -0.0004 |
| Q3 | 2026-27 | 319 | 1.4000 | 0.2123 | 0.0040 | -0.0006 | 0.0084 |
