# Backtest: q10_game (shadow) vs the Q10 base rate

Generated 2026-12-19 23:06. 1465 games, 2025-10-31 to 2026-12-17; both teams had 5+ games played.

q10_game = share of simulated games in which the losing team's top scorer has 25+ (points and result drawn together). Only data from before each game and the 17:00 ET injury report; simulator parameters fitted on 2023-24/2024-25. Base rate = the current-season rate we submit, recomputed for each date.

diff = Brier base - Brier q10_game, paired per game: **positive = q10_game better**. x100 = contest points per game.

## Brier score

| season | games | yes rate | mean base | mean q10_game | Brier base | Brier q10_game | diff | 90% lo | 90% hi | 95% lo | 95% hi |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2025-26 | 1146 | 0.5271 | 0.5793 | 0.6127 | 0.2506 | 0.2506 | 0.0000 | -0.0047 | 0.0047 | -0.0056 | 0.0056 |
| 2026-27 | 319 | 0.5266 | 0.5053 | 0.5734 | 0.2505 | 0.2542 | -0.0037 | -0.0132 | 0.0058 | -0.0150 | 0.0076 |
| both | 1465 | 0.5270 | 0.5632 | 0.6041 | 0.2506 | 0.2514 | -0.0008 | -0.0050 | 0.0034 | -0.0058 | 0.0042 |

## Calibration of q10_game

| q10_game bucket | games | mean forecast % | actual yes % | +/- (95%) | mean base % | diff |
|---|---|---|---|---|---|---|
| <40 | 13 | 34.615 | 23.077 | 22.903 | 55.538 | 0.101 |
| 40-55 | 365 | 49.625 | 44.932 | 5.103 | 55.126 | 0.010 |
| 55-70 | 902 | 62.039 | 54.213 | 3.251 | 56.518 | -0.003 |
| >70 | 185 | 75.573 | 62.703 | 6.969 | 57.735 | -0.020 |

Promotion needs a backtest win AND a lead over 100+ live forecasts (`review`).
