# Predictions for 2026-12-19 (US date), model v2

Generated 2026-12-19 23:10 local. Injury report: 2026-12-19 10:00:00 ET. Model v2 tuned 2026-12-08T12:35:42 on 2024-25, 2025-26 (reports/backtest_v2.md). Q1 = market moneyline when posted; Q10 (and Q6 without a line) = current-season base rate; Q8 = mean(model, standard props) when props exist; Q9 = model alone. Games that had tipped were not re-priced.

- Q8 base rate the model uses: 53.9% (current-season, shrunk); actual 2026-27 Yes rate 53.1% over 397 games; last season 56.9% (1225).

## LeBot (bot entry: honest v2, submit as-is)

| game | Q1 | Q2 | Q3 | Q4 | Q5 | Q6 | Q7 | Q8 | Q9 | Q10 |
|---|---|---|---|---|---|---|---|---|---|---|
| CHI @ DAL | 68 | 35 | 42 | 31 | 42 | 31 | 56 | 49 | 59 | 52 |
| LAL @ DEN | 65 | 62 | 41 | 46 | 47 | 32 | 63 | 78 | 67 | 52 |
| ORL @ ATL | 63 | 53 | 43 | 27 | 32 | 33 | 41 | 40 | 68 | 52 |
| POR @ CHA | 38 | 42 | 48 | 47 | 47 | 32 | 29 | 45 | 64 | 52 |

## Ina (hand entry: bold-selective)

Further from 50 in log-odds (clipped 3-97): 1.4x on Q2/Q3, 1.2x on Q4; current-season base rate on Q6; LeBot on the rest. (The old hedged entry is in the CSV only.)

No push (Questionable/Doubtful key player, or no injury report): POR @ CHA, LAL @ DEN.

| game | Q1 | Q2 | Q3 | Q4 | Q5 | Q6 | Q7 | Q8 | Q9 | Q10 |
|---|---|---|---|---|---|---|---|---|---|---|
| CHI @ DAL | 68 | 30 | 39 | 27 | 42 | 29 | 56 | 49 | 59 | 52 |
| LAL @ DEN | 65 | 62 | 41 | 46 | 47 | 29 | 63 | 78 | 67 | 52 |
| ORL @ ATL | 63 | 54 | 40 | 23 | 32 | 29 | 41 | 40 | 68 | 52 |
| POR @ CHA | 38 | 42 | 48 | 47 | 47 | 29 | 29 | 45 | 64 | 52 |

## Q10 shadow (NOT submitted)

q10_game = share of simulated games where the losing team's top scorer has 25+. Logged to be scored by `review`.

| game | base rate (submitted) | q10_game (shadow) | difference |
|---|---|---|---|
| POR @ CHA | 52 | 50 | -2 |
| ORL @ ATL | 52 | 54 | 2 |
| CHI @ DAL | 52 | 45 | -7 |
| LAL @ DEN | 52 | 72 | 20 |

## Re-run before tip?

Still open: run `predict --late` closer to tip (re-pulls the report and the lines).

| game | team | player | status | ppg | mpg |
|---|---|---|---|---|---|
| POR @ CHA | POR | Jrue Holiday | Questionable | 13.8 | 28.0 |

## POR @ CHA, tip 2026-12-19T23:00:00Z (Sun 07:00 Manila), priced 23:10

Market: home ML 38.0%, home spread +4.5, total 212.0. model = v2 before the Q8 props blend; mkt_props = standard props via NB/Poisson (used for Q8; Q9/Q10 shown only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 38 | 38 | 38.0 | market | 33.3 | 51.8 |  |  |
| Q2 | Will 2+ players record a double-double? | 42 | 42 | 41.9 | stack | 40.6 | 48.2 |  |  |
| Q3 | Will the home bench outscore the away bench? | 48 | 48 | 47.9 | stack | 55.3 | 50.4 |  |  |
| Q4 | Will the home team commit more turnovers? | 47 | 47 | 47.3 | interim | 47.3 | 47.4 |  |  |
| Q5 | Will the home team commit more team fouls? | 47 | 47 | 47.2 | interim | 47.2 | 45.8 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 32 | 29 | 32.2 | mkt | 30.0 | 29.2 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 29 | 29 | 28.9 | interim_total | 39.0 | 53.3 |  |  |
| Q8 | Will any player score 30+? | 45 | 45 | 40.1 | stack+props | 48.0 | 53.9 | 50.6 |  |
| Q9 | Will any player make 5+ threes? | 64 | 64 | 64.3 | interim | 64.3 | 60.2 | 53.5 |  |
| Q10 | Will any player on the losing team score 25+? | 52 | 52 | 51.8 | base_season | 47.6 | 51.8 | 59.2 |  |

## ORL @ ATL, tip 2026-12-20T00:00:00Z (Sun 08:00 Manila), priced 23:10

Market: home ML 62.6%, home spread -4.5, total 215.5. model = v2 before the Q8 props blend; mkt_props = standard props via NB/Poisson (used for Q8; Q9/Q10 shown only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 63 | 63 | 62.6 | market | 64.1 | 51.8 |  |  |
| Q2 | Will 2+ players record a double-double? | 53 | 54 | 53.0 | stack | 51.0 | 48.2 |  |  |
| Q3 | Will the home bench outscore the away bench? | 43 | 40 | 43.1 | stack | 61.4 | 50.4 |  |  |
| Q4 | Will the home team commit more turnovers? | 27 | 23 | 27.0 | interim | 27.0 | 47.4 |  |  |
| Q5 | Will the home team commit more team fouls? | 32 | 32 | 31.8 | interim | 31.8 | 45.8 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 33 | 29 | 33.1 | mkt | 33.6 | 29.2 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 41 | 41 | 40.5 | interim_total | 51.2 | 53.3 |  |  |
| Q8 | Will any player score 30+? | 40 | 40 | 44.4 | stack+props | 44.8 | 53.9 | 34.9 |  |
| Q9 | Will any player make 5+ threes? | 68 | 68 | 67.6 | interim | 67.6 | 60.2 | 67.8 |  |
| Q10 | Will any player on the losing team score 25+? | 52 | 52 | 51.8 | base_season | 49.1 | 51.8 | 44.6 |  |

## CHI @ DAL, tip 2026-12-20T01:00:00Z (Sun 09:00 Manila), priced 23:10

Market: home ML 67.7%, home spread -6.0, total 227.5. model = v2 before the Q8 props blend; mkt_props = standard props via NB/Poisson (used for Q8; Q9/Q10 shown only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 68 | 68 | 67.7 | market | 71.2 | 51.8 |  |  |
| Q2 | Will 2+ players record a double-double? | 35 | 30 | 35.0 | stack | 36.4 | 48.2 |  |  |
| Q3 | Will the home bench outscore the away bench? | 42 | 39 | 41.9 | stack | 41.1 | 50.4 |  |  |
| Q4 | Will the home team commit more turnovers? | 31 | 27 | 30.8 | interim | 30.8 | 47.4 |  |  |
| Q5 | Will the home team commit more team fouls? | 42 | 42 | 42.1 | interim | 42.1 | 45.8 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 31 | 29 | 31.2 | mkt | 31.1 | 29.2 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 56 | 56 | 55.6 | interim_total | 57.4 | 53.3 |  |  |
| Q8 | Will any player score 30+? | 49 | 49 | 41.0 | stack+props | 49.7 | 53.9 | 56.5 |  |
| Q9 | Will any player make 5+ threes? | 59 | 59 | 58.5 | interim | 58.5 | 60.2 | 26.3 |  |
| Q10 | Will any player on the losing team score 25+? | 52 | 52 | 51.8 | base_season | 45.4 | 51.8 | 46.8 |  |

## LAL @ DEN, tip 2026-12-20T02:00:00Z (Sun 10:00 Manila), priced 23:10

Market: home ML 64.7%, home spread -5.5, total 233.5. model = v2 before the Q8 props blend; mkt_props = standard props via NB/Poisson (used for Q8; Q9/Q10 shown only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 65 | 65 | 64.7 | market | 44.6 | 51.8 |  |  |
| Q2 | Will 2+ players record a double-double? | 62 | 62 | 62.1 | stack | 60.5 | 48.2 |  |  |
| Q3 | Will the home bench outscore the away bench? | 41 | 41 | 40.9 | stack | 45.4 | 50.4 |  |  |
| Q4 | Will the home team commit more turnovers? | 46 | 46 | 46.4 | interim | 46.4 | 47.4 |  |  |
| Q5 | Will the home team commit more team fouls? | 47 | 47 | 46.7 | interim | 46.7 | 45.8 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 32 | 29 | 32.3 | mkt | 30.8 | 29.2 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 63 | 63 | 62.9 | interim_total | 59.3 | 53.3 |  |  |
| Q8 | Will any player score 30+? | 78 | 78 | 67.3 | stack+props | 62.4 | 53.9 | 89.4 |  |
| Q9 | Will any player make 5+ threes? | 67 | 67 | 67.1 | interim | 67.1 | 60.2 | 62.9 |  |
| Q10 | Will any player on the losing team score 25+? | 52 | 52 | 51.8 | base_season | 60.7 | 51.8 | 57.2 |  |
