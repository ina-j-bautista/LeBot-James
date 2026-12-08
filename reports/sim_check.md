# Simulator check (Phase 4): 2026-11-10 to 2026-12-06

Generated 2026-12-08 09:30. 150 games (random sample, both teams with 5+ games), 5,000 simulations each, 0.50 s per game (at 20,000 simulations expect about 2.0 s). Injuries: official report at 17:00 ET on the game date. The interim model and the base rates are fitted on games before the first game of the check; the simulator's parameters on 2023-24/2024-25 only.

pts/game = 100 x (Brier of the base rate - Brier of the forecast): positive = better than the base rate. t = paired t-statistic of the simulator's gain. Uncalibrated (calibration is Phase 6).

| q | n | actual | mean p_sim | Brier sim | Brier interim | Brier base | sim pts/game vs base | t | interim pts/game vs base |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | 150 | 0.473 | 0.557 | 0.232 | 0.232 | 0.255 | 2.296 | 2.591 | 2.254 |
| Q2 | 150 | 0.467 | 0.608 | 0.258 | 0.247 | 0.256 | -0.203 | -0.199 | 0.976 |
| Q3 | 150 | 0.487 | 0.498 | 0.229 | 0.216 | 0.250 | 2.110 | 1.432 | 3.443 |
| Q4 | 150 | 0.447 | 0.466 | 0.227 | 0.226 | 0.247 | 1.973 | 2.799 | 2.137 |
| Q5 | 150 | 0.453 | 0.453 | 0.240 | 0.238 | 0.248 | 0.829 | 1.289 | 0.947 |
| Q6 | 150 | 0.327 | 0.308 | 0.220 | 0.223 | 0.221 | 0.025 | 0.163 | -0.217 |
| Q7 | 150 | 0.513 | 0.537 | 0.245 | 0.244 | 0.253 | 0.856 | 1.988 | 0.974 |
| Q8 | 150 | 0.567 | 0.594 | 0.234 | 0.246 | 0.246 | 1.196 | 1.753 | 0.033 |
| Q9 | 150 | 0.587 | 0.648 | 0.256 | 0.242 | 0.243 | -1.331 | -2.381 | 0.119 |
| Q10 | 150 | 0.600 | 0.578 | 0.235 | 0.259 | 0.242 | 0.636 | 1.053 | -1.688 |

Sum over Q1-Q10: simulator 8.39, interim 8.98 pts/game.

## Five games in detail

### ORL @ CLE (2026-12-06), final 118-105 (away-home)

| Q | question | sim | interim | base | actual |
|---|---|---|---|---|---|
| Q1 | Will the home team win? | 60 | 56 | 55 | No |
| Q2 | Will 2+ players record a double-double? | 62 | 37 | 55 | No |
| Q3 | Will the home bench outscore the away bench? | 42 | 43 | 51 | No |
| Q4 | Will the home team commit more turnovers? | 42 | 41 | 45 | Yes |
| Q5 | Will the home team commit more team fouls? | 47 | 46 | 44 | No |
| Q6 | Will both teams lead at some point in the 4th quarter? | 31 | 34 | 30 | No |
| Q7 | Will both teams score 25+ in the 1st quarter? | 53 | 47 | 57 | No |
| Q8 | Will any player score 30+? | 63 | 53 | 59 | Yes |
| Q9 | Will any player make 5+ threes? | 75 | 67 | 61 | No |
| Q10 | Will any player on the losing team score 25+? | 61 | 51 | 56 | Yes |

### WAS @ NYK (2026-12-06), final 115-112 (away-home)

| Q | question | sim | interim | base | actual |
|---|---|---|---|---|---|
| Q1 | Will the home team win? | 69 | 77 | 55 | No |
| Q2 | Will 2+ players record a double-double? | 75 | 67 | 55 | Yes |
| Q3 | Will the home bench outscore the away bench? | 50 | 62 | 51 | Yes |
| Q4 | Will the home team commit more turnovers? | 45 | 44 | 45 | Yes |
| Q5 | Will the home team commit more team fouls? | 50 | 48 | 44 | Yes |
| Q6 | Will both teams lead at some point in the 4th quarter? | 29 | 29 | 30 | No |
| Q7 | Will both teams score 25+ in the 1st quarter? | 47 | 46 | 57 | Yes |
| Q8 | Will any player score 30+? | 63 | 46 | 59 | Yes |
| Q9 | Will any player make 5+ threes? | 61 | 59 | 61 | No |
| Q10 | Will any player on the losing team score 25+? | 55 | 48 | 56 | Yes |

### LAC @ MIN (2026-12-06), final 104-105 (away-home)

| Q | question | sim | interim | base | actual |
|---|---|---|---|---|---|
| Q1 | Will the home team win? | 74 | 85 | 55 | Yes |
| Q2 | Will 2+ players record a double-double? | 53 | 26 | 55 | No |
| Q3 | Will the home bench outscore the away bench? | 41 | 46 | 51 | No |
| Q4 | Will the home team commit more turnovers? | 41 | 40 | 45 | No |
| Q5 | Will the home team commit more team fouls? | 35 | 28 | 44 | No |
| Q6 | Will both teams lead at some point in the 4th quarter? | 28 | 25 | 30 | Yes |
| Q7 | Will both teams score 25+ in the 1st quarter? | 49 | 48 | 57 | No |
| Q8 | Will any player score 30+? | 49 | 45 | 59 | Yes |
| Q9 | Will any player make 5+ threes? | 67 | 51 | 61 | No |
| Q10 | Will any player on the losing team score 25+? | 44 | 41 | 56 | Yes |

### LAL @ OKC (2026-12-06), final 117-113 (away-home)

| Q | question | sim | interim | base | actual |
|---|---|---|---|---|---|
| Q1 | Will the home team win? | 49 | 47 | 55 | No |
| Q2 | Will 2+ players record a double-double? | 52 | 43 | 55 | Yes |
| Q3 | Will the home bench outscore the away bench? | 52 | 58 | 51 | No |
| Q4 | Will the home team commit more turnovers? | 44 | 42 | 45 | Yes |
| Q5 | Will the home team commit more team fouls? | 44 | 41 | 44 | Yes |
| Q6 | Will both teams lead at some point in the 4th quarter? | 32 | 33 | 30 | Yes |
| Q7 | Will both teams score 25+ in the 1st quarter? | 54 | 56 | 57 | Yes |
| Q8 | Will any player score 30+? | 76 | 69 | 59 | No |
| Q9 | Will any player make 5+ threes? | 72 | 67 | 61 | Yes |
| Q10 | Will any player on the losing team score 25+? | 70 | 64 | 56 | No |

### SAC @ DEN (2026-12-06), final 102-115 (away-home)

| Q | question | sim | interim | base | actual |
|---|---|---|---|---|---|
| Q1 | Will the home team win? | 74 | 79 | 55 | Yes |
| Q2 | Will 2+ players record a double-double? | 73 | 61 | 55 | Yes |
| Q3 | Will the home bench outscore the away bench? | 49 | 52 | 51 | Yes |
| Q4 | Will the home team commit more turnovers? | 36 | 33 | 45 | No |
| Q5 | Will the home team commit more team fouls? | 27 | 25 | 44 | Yes |
| Q6 | Will both teams lead at some point in the 4th quarter? | 27 | 28 | 30 | No |
| Q7 | Will both teams score 25+ in the 1st quarter? | 54 | 52 | 57 | No |
| Q8 | Will any player score 30+? | 70 | 62 | 59 | Yes |
| Q9 | Will any player make 5+ threes? | 65 | 57 | 61 | Yes |
| Q10 | Will any player on the losing team score 25+? | 63 | 53 | 56 | Yes |

## Parameters used

```
SimParams(sigma_pace=0.039759404649595306, sigma_eff=0.0, rho_eff=0.0, rubber=0.0015, sigma_3=0.12, p1=0.035, hca_pts=1.9934162494277716, hca_tov=-0.052113307634476594, hca_pf=-0.09316177185757758, impact=0.21258940088600167, tov_phi=0.9693587855588244, pf_phi=0.7741521590616773, min_k=12.0, alpha_pts=1.332181891755639, alpha_3=0.4757051389975715, nb_k={'reb': 7.669252891075881, 'ast': 5.368477023753116, 'stl': 2.5, 'blk': 1.5}, blowout_start=15.0, blowout_slope=0.012, p_tie3=0.574453125, p_tie2=0.7180664062500001, foul_window=3, foul_max_deficit=8, ft_pct=0.78)
```
