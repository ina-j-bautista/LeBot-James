# Predictions for 2026-12-13 (US date), model v2

Generated 2026-12-13 23:11 local. Injury report: 2026-12-13 10:00:00 ET. Model v2 tuned 2026-12-08T12:35:42 on 2024-25, 2025-26 (reports/backtest_v2.md). Q1 = market moneyline when posted; Q10 (and Q6 without a line) = current-season base rate; Q8 = mean(model, standard props) when props exist; Q9 = model alone. Games that had tipped were not re-priced.

- Q8 base rate the model uses: 53.7% (current-season, shrunk); actual 2026-27 Yes rate 52.8% over 354 games; last season 56.9% (1225).

## LeBot (bot entry: honest v2, submit as-is)

| game | Q1 | Q2 | Q3 | Q4 | Q5 | Q6 | Q7 | Q8 | Q9 | Q10 |
|---|---|---|---|---|---|---|---|---|---|---|
| BOS @ BKN | 26 | 41 | 30 | 64 | 53 | 27 | 31 | 49 | 68 | 51 |
| DET @ IND | 52 | 53 | 58 | 61 | 23 | 38 | 41 | 28 | 56 | 51 |
| HOU @ CHI | 22 | 44 | 74 | 43 | 64 | 25 | 56 | 32 | 49 | 51 |
| LAC @ SAS | 71 | 42 | 26 | 33 | 18 | 30 | 42 | 51 | 55 | 51 |
| NOP @ SAC | 39 | 48 | 18 | 59 | 52 | 33 | 61 | 49 | 57 | 51 |
| TOR @ OKC | 63 | 46 | 47 | 53 | 30 | 33 | 44 | 69 | 54 | 51 |

## Ina (hand entry: bold-selective)

1.4x further from 50 in log-odds (clipped 3-97) on Q1/Q3/Q4/Q5/Q7; LeBot on Q2/Q8/Q9; current-season base rate on Q6/Q10. (The old hedged entry is in the CSV only.)

| game | Q1 | Q2 | Q3 | Q4 | Q5 | Q6 | Q7 | Q8 | Q9 | Q10 |
|---|---|---|---|---|---|---|---|---|---|---|
| BOS @ BKN | 19 | 41 | 24 | 69 | 55 | 30 | 24 | 49 | 68 | 51 |
| DET @ IND | 53 | 53 | 61 | 65 | 16 | 30 | 37 | 28 | 56 | 51 |
| HOU @ CHI | 14 | 44 | 81 | 40 | 69 | 30 | 58 | 32 | 49 | 51 |
| LAC @ SAS | 78 | 42 | 18 | 27 | 11 | 30 | 39 | 51 | 55 | 51 |
| NOP @ SAC | 34 | 48 | 11 | 62 | 53 | 30 | 65 | 49 | 57 | 51 |
| TOR @ OKC | 68 | 46 | 46 | 54 | 24 | 30 | 41 | 69 | 54 | 51 |

## Re-run before tip?

Still open: run `predict --late` closer to tip (re-pulls the report and the lines).

| game | team | player | status | ppg | mpg |
|---|---|---|---|---|---|
| BOS @ BKN | BOS | Paul George | Questionable | 18.6 | 30.5 |
| BOS @ BKN | BOS | Neemias Queta | Questionable | 10.5 | 23.6 |
| DET @ IND | IND | Tyrese Haliburton | Questionable | 20.9 | 27.8 |
| LAC @ SAS | SAS | Victor Wembanyama | Questionable | 31.6 | 31.4 |
| LAC @ SAS | SAS | Dylan Harper | Questionable | 18.9 | 30.0 |
| NOP @ SAC | SAC | Keegan Murray | Questionable | 11.4 | 31.8 |
| TOR @ OKC | TOR | Collin Murray-Boyles | Questionable | 10.0 | 23.4 |

## BOS @ BKN, tip 2026-12-13T20:00:00Z (Mon 04:00 Manila), priced 23:11

Market: home ML 26.3%, home spread +8.5, total 212.0. model = v2 before the Q8 props blend; mkt_props = standard props via NB/Poisson (used for Q8; Q9/Q10 shown only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 26 | 19 | 26.3 | market | 25.7 | 52.1 |  |  |
| Q2 | Will 2+ players record a double-double? | 41 | 41 | 40.8 | stack | 31.3 | 47.9 |  |  |
| Q3 | Will the home bench outscore the away bench? | 30 | 24 | 30.5 | stack | 27.3 | 49.6 |  |  |
| Q4 | Will the home team commit more turnovers? | 64 | 69 | 63.7 | interim | 63.7 | 46.6 |  |  |
| Q5 | Will the home team commit more team fouls? | 53 | 55 | 53.5 | interim | 53.5 | 45.1 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 27 | 30 | 27.0 | mkt | 26.9 | 29.5 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 31 | 24 | 30.8 | interim_total | 43.9 | 54.2 |  |  |
| Q8 | Will any player score 30+? | 49 | 49 | 56.2 | stack+props | 44.7 | 53.7 | 41.2 |  |
| Q9 | Will any player make 5+ threes? | 68 | 68 | 67.6 | interim | 67.6 | 59.8 | 37.3 |  |
| Q10 | Will any player on the losing team score 25+? | 51 | 51 | 51.4 | base_season | 33.4 | 51.4 | 36.0 |  |

## TOR @ OKC, tip 2026-12-13T20:30:00Z (Mon 04:30 Manila), priced 23:11

Market: home ML 62.9%, home spread -4.2, total 221.5. model = v2 before the Q8 props blend; mkt_props = standard props via NB/Poisson (used for Q8; Q9/Q10 shown only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 63 | 68 | 62.9 | market | 55.2 | 52.1 |  |  |
| Q2 | Will 2+ players record a double-double? | 46 | 46 | 46.1 | stack | 41.4 | 47.9 |  |  |
| Q3 | Will the home bench outscore the away bench? | 47 | 46 | 47.0 | stack | 48.6 | 49.6 |  |  |
| Q4 | Will the home team commit more turnovers? | 53 | 54 | 52.7 | interim | 52.7 | 46.6 |  |  |
| Q5 | Will the home team commit more team fouls? | 30 | 24 | 30.2 | interim | 30.2 | 45.1 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 33 | 30 | 33.2 | mkt | 35.2 | 29.5 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 44 | 41 | 43.7 | interim_total | 50.0 | 54.2 |  |  |
| Q8 | Will any player score 30+? | 69 | 69 | 62.6 | stack+props | 56.5 | 53.7 | 74.6 |  |
| Q9 | Will any player make 5+ threes? | 54 | 54 | 53.8 | interim | 53.8 | 59.8 | 39.6 |  |
| Q10 | Will any player on the losing team score 25+? | 51 | 51 | 51.4 | base_season | 59.0 | 51.4 | 65.7 |  |

## DET @ IND, tip 2026-12-13T22:00:00Z (Mon 06:00 Manila), priced 23:11

Market: home ML 52.2%, home spread -1.0, total 218.0. model = v2 before the Q8 props blend; mkt_props = standard props via NB/Poisson (used for Q8; Q9/Q10 shown only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 52 | 53 | 52.2 | market | 41.1 | 52.1 |  |  |
| Q2 | Will 2+ players record a double-double? | 53 | 53 | 53.2 | stack | 57.2 | 47.9 |  |  |
| Q3 | Will the home bench outscore the away bench? | 58 | 61 | 57.9 | stack | 51.0 | 49.6 |  |  |
| Q4 | Will the home team commit more turnovers? | 61 | 65 | 60.9 | interim | 60.9 | 46.6 |  |  |
| Q5 | Will the home team commit more team fouls? | 23 | 16 | 23.3 | interim | 23.3 | 45.1 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 38 | 30 | 37.6 | mkt | 31.4 | 29.5 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 41 | 37 | 40.8 | interim_total | 51.1 | 54.2 |  |  |
| Q8 | Will any player score 30+? | 28 | 28 | 37.0 | stack+props | 48.7 | 53.7 | 18.0 |  |
| Q9 | Will any player make 5+ threes? | 56 | 56 | 55.7 | interim | 55.7 | 59.8 | 57.4 |  |
| Q10 | Will any player on the losing team score 25+? | 51 | 51 | 51.4 | base_season | 35.9 | 51.4 | 31.2 |  |

## HOU @ CHI, tip 2026-12-13T23:00:00Z (Mon 07:00 Manila), priced 23:11

Market: home ML 21.5%, home spread +10.0, total 226.5. model = v2 before the Q8 props blend; mkt_props = standard props via NB/Poisson (used for Q8; Q9/Q10 shown only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 22 | 14 | 21.5 | market | 25.2 | 52.1 |  |  |
| Q2 | Will 2+ players record a double-double? | 44 | 44 | 43.8 | stack | 43.9 | 47.9 |  |  |
| Q3 | Will the home bench outscore the away bench? | 74 | 81 | 74.0 | stack | 74.4 | 49.6 |  |  |
| Q4 | Will the home team commit more turnovers? | 43 | 40 | 42.5 | interim | 42.5 | 46.6 |  |  |
| Q5 | Will the home team commit more team fouls? | 64 | 69 | 64.0 | interim | 64.0 | 45.1 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 25 | 30 | 24.9 | mkt | 25.6 | 29.5 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 56 | 58 | 56.0 | interim_total | 58.9 | 54.2 |  |  |
| Q8 | Will any player score 30+? | 32 | 32 | 35.9 | stack+props | 41.2 | 53.7 | 29.0 |  |
| Q9 | Will any player make 5+ threes? | 49 | 49 | 48.7 | interim | 48.7 | 59.8 | 41.5 |  |
| Q10 | Will any player on the losing team score 25+? | 51 | 51 | 51.4 | base_season | 37.1 | 51.4 | 25.1 |  |

## LAC @ SAS, tip 2026-12-14T00:00:00Z (Mon 08:00 Manila), priced 23:11

Market: home ML 71.0%, home spread -6.5, total 221.0. model = v2 before the Q8 props blend; mkt_props = standard props via NB/Poisson (used for Q8; Q9/Q10 shown only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 71 | 78 | 71.0 | market | 87.2 | 52.1 |  |  |
| Q2 | Will 2+ players record a double-double? | 42 | 42 | 41.9 | stack | 38.8 | 47.9 |  |  |
| Q3 | Will the home bench outscore the away bench? | 26 | 18 | 25.6 | stack | 34.4 | 49.6 |  |  |
| Q4 | Will the home team commit more turnovers? | 33 | 27 | 33.2 | interim | 33.2 | 46.6 |  |  |
| Q5 | Will the home team commit more team fouls? | 18 | 11 | 18.5 | interim | 18.5 | 45.1 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 30 | 30 | 30.1 | mkt | 23.8 | 29.5 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 42 | 39 | 42.1 | interim_total | 48.4 | 54.2 |  |  |
| Q8 | Will any player score 30+? | 51 | 51 | 63.3 | stack+props | 52.6 | 53.7 | 38.3 |  |
| Q9 | Will any player make 5+ threes? | 55 | 55 | 55.1 | interim | 55.1 | 59.8 | 46.1 |  |
| Q10 | Will any player on the losing team score 25+? | 51 | 51 | 51.4 | base_season | 46.3 | 51.4 | 45.2 |  |

## NOP @ SAC, tip 2026-12-14T02:00:00Z (Mon 10:00 Manila), priced 23:11

Market: home ML 38.6%, home spread +4.0, total 231.5. model = v2 before the Q8 props blend; mkt_props = standard props via NB/Poisson (used for Q8; Q9/Q10 shown only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 39 | 34 | 38.6 | market | 41.7 | 52.1 |  |  |
| Q2 | Will 2+ players record a double-double? | 48 | 48 | 48.0 | stack | 54.0 | 47.9 |  |  |
| Q3 | Will the home bench outscore the away bench? | 18 | 11 | 18.4 | stack | 19.5 | 49.6 |  |  |
| Q4 | Will the home team commit more turnovers? | 59 | 62 | 58.7 | interim | 58.7 | 46.6 |  |  |
| Q5 | Will the home team commit more team fouls? | 52 | 53 | 52.1 | interim | 52.1 | 45.1 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 33 | 30 | 32.7 | mkt | 31.3 | 29.5 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 61 | 65 | 60.6 | interim_total | 57.8 | 54.2 |  |  |
| Q8 | Will any player score 30+? | 49 | 49 | 51.9 | stack+props | 59.0 | 53.7 | 46.9 |  |
| Q9 | Will any player make 5+ threes? | 57 | 57 | 56.9 | interim | 56.9 | 59.8 | 32.1 |  |
| Q10 | Will any player on the losing team score 25+? | 51 | 51 | 51.4 | base_season | 55.8 | 51.4 | 59.0 |  |
