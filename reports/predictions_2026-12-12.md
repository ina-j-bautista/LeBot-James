# Predictions for 2026-12-12 (US date), model v2

Generated 2026-12-12 23:22 local. Injury report: 2026-12-12 10:15:00 ET. Model v2 tuned 2026-12-08T12:35:42 on 2024-25, 2025-26 (reports/backtest_v2.md). Q1 = market moneyline when posted; Q10 (and Q6 without a line) = current-season base rate; Q8/Q9 = mean(model, standard props) when props exist. Games that had tipped were not re-priced.

- Q8 base rate the model uses: 53.7% (current-season, shrunk); actual 2026-27 Yes rate 52.8% over 354 games; last season 56.9% (1225).

## LeBot (bot entry: honest v2, submit as-is)

| game | Q1 | Q2 | Q3 | Q4 | Q5 | Q6 | Q7 | Q8 | Q9 | Q10 |
|---|---|---|---|---|---|---|---|---|---|---|
| ATL @ POR | 52 | 65 | 52 | 65 | 32 | 38 | 52 | 52 | 59 | 51 |
| CHA @ WAS | 50 | 61 | 41 | 38 | 47 | 38 | 33 | 46 | 59 | 51 |
| DEN @ UTA | 34 | 49 | 62 | 69 | 57 | 31 | 61 | 57 | 52 | 51 |
| GSW @ CLE | 57 | 28 | 34 | 45 | 53 | 36 | 55 | 51 | 69 | 51 |
| MIL @ MEM | 75 | 47 | 76 | 33 | 48 | 29 | 47 | 33 | 56 | 51 |
| MIN @ PHX | 46 | 30 | 45 | 43 | 57 | 37 | 38 | 50 | 48 | 51 |
| NYK @ MIA | 55 | 71 | 59 | 33 | 20 | 36 | 48 | 63 | 60 | 51 |
| ORL @ PHI | 58 | 41 | 43 | 29 | 33 | 35 | 31 | 49 | 55 | 51 |

## Ina (hand entry: bold-selective)

1.4x further from 50 in log-odds (clipped 3-97) on Q1/Q3/Q4/Q5/Q7; LeBot on Q2/Q8/Q9; current-season base rate on Q6/Q10. (The old hedged entry is in the CSV only.)

| game | Q1 | Q2 | Q3 | Q4 | Q5 | Q6 | Q7 | Q8 | Q9 | Q10 |
|---|---|---|---|---|---|---|---|---|---|---|
| ATL @ POR | 52 | 65 | 52 | 70 | 26 | 30 | 53 | 52 | 59 | 51 |
| CHA @ WAS | 49 | 61 | 37 | 34 | 45 | 30 | 27 | 46 | 59 | 51 |
| DEN @ UTA | 29 | 49 | 66 | 75 | 60 | 30 | 65 | 57 | 52 | 51 |
| GSW @ CLE | 60 | 28 | 28 | 43 | 54 | 30 | 58 | 51 | 69 | 51 |
| MIL @ MEM | 82 | 47 | 83 | 27 | 47 | 30 | 46 | 33 | 56 | 51 |
| MIN @ PHX | 45 | 30 | 43 | 41 | 59 | 30 | 34 | 50 | 48 | 51 |
| NYK @ MIA | 57 | 71 | 63 | 27 | 13 | 30 | 47 | 63 | 60 | 51 |
| ORL @ PHI | 61 | 41 | 41 | 22 | 27 | 30 | 25 | 49 | 55 | 51 |

## Re-run before tip?

Still open: run `predict --late` closer to tip (re-pulls the report and the lines).

| game | team | player | status | ppg | mpg |
|---|---|---|---|---|---|
| ATL @ POR | POR | Damian Lillard | Doubtful | 20.9 | 29.9 |
| DEN @ UTA | UTA | Svi Mykhailiuk | Questionable | 7.2 | 20.1 |
| DEN @ UTA | UTA | Jusuf Nurkić | Questionable | 7.2 | 20.4 |
| GSW @ CLE | CLE | Meleek Thomas | Questionable | 12.3 | 22.9 |
| GSW @ CLE | GSW | De'Anthony Melton | Questionable | 9.6 | 23.2 |
| GSW @ CLE | GSW | Draymond Green | Questionable | 4.1 | 25.7 |
| NYK @ MIA | NYK | OG Anunoby | Questionable | 16.2 | 34.1 |
| NYK @ MIA | MIA | Pelle Larsson | Doubtful | 10.9 | 27.8 |

## MIL @ MEM, tip 2026-12-12T22:00:00Z (Sun 06:00 Manila), priced 23:22

Market: home ML 74.8%, home spread -8.2, total 226.5. model = v2 before the Q8/Q9 props blend; mkt_props = standard props via NB/Poisson (used for Q8/Q9; Q10 shown only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 75 | 82 | 74.8 | market | 83.9 | 52.1 |  |  |
| Q2 | Will 2+ players record a double-double? | 47 | 47 | 47.0 | stack | 45.7 | 47.9 |  |  |
| Q3 | Will the home bench outscore the away bench? | 76 | 83 | 75.6 | stack | 73.7 | 49.6 |  |  |
| Q4 | Will the home team commit more turnovers? | 33 | 27 | 33.0 | interim | 33.0 | 46.6 |  |  |
| Q5 | Will the home team commit more team fouls? | 48 | 47 | 47.7 | interim | 47.7 | 45.1 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 29 | 30 | 28.7 | mkt | 24.1 | 29.5 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 47 | 46 | 46.9 | interim_total | 46.4 | 54.2 |  |  |
| Q8 | Will any player score 30+? | 33 | 33 | 34.0 | stack+props | 37.0 | 53.7 | 32.7 |  |
| Q9 | Will any player make 5+ threes? | 56 | 56 | 67.0 | interim+props | 67.0 | 59.8 | 45.6 |  |
| Q10 | Will any player on the losing team score 25+? | 51 | 51 | 51.4 | base_season | 33.6 | 51.4 | 41.7 |  |

## CHA @ WAS, tip 2026-12-13T00:00:00Z (Sun 08:00 Manila), priced 23:22

Market: home ML 49.6%, home spread +0.2, total 217.0. model = v2 before the Q8/Q9 props blend; mkt_props = standard props via NB/Poisson (used for Q8/Q9; Q10 shown only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 50 | 49 | 49.6 | market | 60.4 | 52.1 |  |  |
| Q2 | Will 2+ players record a double-double? | 61 | 61 | 60.6 | stack | 59.2 | 47.9 |  |  |
| Q3 | Will the home bench outscore the away bench? | 41 | 37 | 41.0 | stack | 35.4 | 49.6 |  |  |
| Q4 | Will the home team commit more turnovers? | 38 | 34 | 38.0 | interim | 38.0 | 46.6 |  |  |
| Q5 | Will the home team commit more team fouls? | 47 | 45 | 46.6 | interim | 46.6 | 45.1 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 38 | 30 | 38.3 | mkt | 34.7 | 29.5 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 33 | 27 | 32.9 | interim_total | 40.7 | 54.2 |  |  |
| Q8 | Will any player score 30+? | 46 | 46 | 39.6 | stack+props | 49.2 | 53.7 | 52.5 |  |
| Q9 | Will any player make 5+ threes? | 59 | 59 | 61.8 | interim+props | 61.8 | 59.8 | 56.4 |  |
| Q10 | Will any player on the losing team score 25+? | 51 | 51 | 51.4 | base_season | 55.6 | 51.4 | 61.3 |  |

## ORL @ PHI, tip 2026-12-13T00:30:00Z (Sun 08:30 Manila), priced 23:22

Market: home ML 57.7%, home spread -2.5, total 213.5. model = v2 before the Q8/Q9 props blend; mkt_props = standard props via NB/Poisson (used for Q8/Q9; Q10 shown only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 58 | 61 | 57.6 | market | 58.2 | 52.1 |  |  |
| Q2 | Will 2+ players record a double-double? | 41 | 41 | 41.2 | stack | 45.2 | 47.9 |  |  |
| Q3 | Will the home bench outscore the away bench? | 43 | 41 | 43.2 | stack | 39.6 | 49.6 |  |  |
| Q4 | Will the home team commit more turnovers? | 29 | 22 | 29.0 | interim | 29.0 | 46.6 |  |  |
| Q5 | Will the home team commit more team fouls? | 33 | 27 | 33.2 | interim | 33.2 | 45.1 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 35 | 30 | 35.3 | mkt | 34.2 | 29.5 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 31 | 25 | 31.3 | interim_total | 43.0 | 54.2 |  |  |
| Q8 | Will any player score 30+? | 49 | 49 | 44.3 | stack+props | 50.2 | 53.7 | 53.8 |  |
| Q9 | Will any player make 5+ threes? | 55 | 55 | 61.3 | interim+props | 61.3 | 59.8 | 48.9 |  |
| Q10 | Will any player on the losing team score 25+? | 51 | 51 | 51.4 | base_season | 50.3 | 51.4 | 61.9 |  |

## GSW @ CLE, tip 2026-12-13T01:00:00Z (Sun 09:00 Manila), priced 23:22

Market: home ML 56.9%, home spread -2.2, total 233.0. model = v2 before the Q8/Q9 props blend; mkt_props = standard props via NB/Poisson (used for Q8/Q9; Q10 shown only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 57 | 60 | 56.9 | market | 48.0 | 52.1 |  |  |
| Q2 | Will 2+ players record a double-double? | 28 | 28 | 28.2 | stack | 28.5 | 47.9 |  |  |
| Q3 | Will the home bench outscore the away bench? | 34 | 28 | 34.0 | stack | 30.6 | 49.6 |  |  |
| Q4 | Will the home team commit more turnovers? | 45 | 43 | 44.7 | interim | 44.7 | 46.6 |  |  |
| Q5 | Will the home team commit more team fouls? | 53 | 54 | 52.9 | interim | 52.9 | 45.1 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 36 | 30 | 35.6 | mkt | 33.4 | 29.5 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 55 | 58 | 55.4 | interim_total | 49.2 | 54.2 |  |  |
| Q8 | Will any player score 30+? | 51 | 51 | 45.0 | stack+props | 50.1 | 53.7 | 56.7 |  |
| Q9 | Will any player make 5+ threes? | 69 | 69 | 69.8 | interim+props | 69.8 | 59.8 | 68.7 |  |
| Q10 | Will any player on the losing team score 25+? | 51 | 51 | 51.4 | base_season | 51.1 | 51.4 | 65.1 |  |

## NYK @ MIA, tip 2026-12-13T01:30:00Z (Sun 09:30 Manila), priced 23:22

Market: home ML 54.9%, home spread -2.2, total 223.5. model = v2 before the Q8/Q9 props blend; mkt_props = standard props via NB/Poisson (used for Q8/Q9; Q10 shown only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 55 | 57 | 54.9 | market | 58.2 | 52.1 |  |  |
| Q2 | Will 2+ players record a double-double? | 71 | 71 | 70.7 | stack | 67.1 | 47.9 |  |  |
| Q3 | Will the home bench outscore the away bench? | 59 | 63 | 59.3 | stack | 52.4 | 49.6 |  |  |
| Q4 | Will the home team commit more turnovers? | 33 | 27 | 33.0 | interim | 33.0 | 46.6 |  |  |
| Q5 | Will the home team commit more team fouls? | 20 | 13 | 20.1 | interim | 20.1 | 45.1 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 36 | 30 | 36.4 | mkt | 34.8 | 29.5 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 48 | 47 | 47.5 | interim_total | 53.0 | 54.2 |  |  |
| Q8 | Will any player score 30+? | 63 | 63 | 58.0 | stack+props | 54.6 | 53.7 | 68.3 |  |
| Q9 | Will any player make 5+ threes? | 60 | 60 | 64.3 | interim+props | 64.3 | 59.8 | 55.6 |  |
| Q10 | Will any player on the losing team score 25+? | 51 | 51 | 51.4 | base_season | 58.0 | 51.4 | 75.9 |  |

## MIN @ PHX, tip 2026-12-13T02:00:00Z (Sun 10:00 Manila), priced 23:22

Market: home ML 46.5%, home spread +1.2, total 216.0. model = v2 before the Q8/Q9 props blend; mkt_props = standard props via NB/Poisson (used for Q8/Q9; Q10 shown only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 46 | 45 | 46.5 | market | 31.4 | 52.1 |  |  |
| Q2 | Will 2+ players record a double-double? | 30 | 30 | 30.0 | stack | 28.2 | 47.9 |  |  |
| Q3 | Will the home bench outscore the away bench? | 45 | 43 | 44.8 | stack | 51.1 | 49.6 |  |  |
| Q4 | Will the home team commit more turnovers? | 43 | 41 | 43.2 | interim | 43.2 | 46.6 |  |  |
| Q5 | Will the home team commit more team fouls? | 57 | 59 | 56.6 | interim | 56.6 | 45.1 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 37 | 30 | 36.7 | mkt | 28.1 | 29.5 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 38 | 34 | 38.2 | interim_total | 49.7 | 54.2 |  |  |
| Q8 | Will any player score 30+? | 50 | 50 | 53.1 | stack+props | 55.4 | 53.7 | 47.6 |  |
| Q9 | Will any player make 5+ threes? | 48 | 48 | 54.4 | interim+props | 54.4 | 59.8 | 41.5 |  |
| Q10 | Will any player on the losing team score 25+? | 51 | 51 | 51.4 | base_season | 48.6 | 51.4 | 53.5 |  |

## DEN @ UTA, tip 2026-12-13T02:30:00Z (Sun 10:30 Manila), priced 23:22

Market: home ML 34.4%, home spread +4.8, total 235.5. model = v2 before the Q8/Q9 props blend; mkt_props = standard props via NB/Poisson (used for Q8/Q9; Q10 shown only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 34 | 29 | 34.4 | market | 53.0 | 52.1 |  |  |
| Q2 | Will 2+ players record a double-double? | 49 | 49 | 49.5 | stack | 49.9 | 47.9 |  |  |
| Q3 | Will the home bench outscore the away bench? | 62 | 66 | 61.6 | stack | 64.6 | 49.6 |  |  |
| Q4 | Will the home team commit more turnovers? | 69 | 75 | 68.6 | interim | 68.6 | 46.6 |  |  |
| Q5 | Will the home team commit more team fouls? | 57 | 60 | 57.1 | interim | 57.1 | 45.1 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 31 | 30 | 30.7 | mkt | 33.4 | 29.5 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 61 | 65 | 60.6 | interim_total | 52.4 | 54.2 |  |  |
| Q8 | Will any player score 30+? | 57 | 57 | 50.4 | stack+props | 50.3 | 53.7 | 62.9 |  |
| Q9 | Will any player make 5+ threes? | 52 | 52 | 54.1 | interim+props | 54.1 | 59.8 | 49.8 |  |
| Q10 | Will any player on the losing team score 25+? | 51 | 51 | 51.4 | base_season | 50.1 | 51.4 | 49.3 |  |

## ATL @ POR, tip 2026-12-13T03:00:00Z (Sun 11:00 Manila), priced 23:22

Market: home ML 51.7%, home spread -1.8, total 226.0. model = v2 before the Q8/Q9 props blend; mkt_props = standard props via NB/Poisson (used for Q8/Q9; Q10 shown only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 52 | 52 | 51.7 | market | 54.9 | 52.1 |  |  |
| Q2 | Will 2+ players record a double-double? | 65 | 65 | 65.0 | stack | 54.4 | 47.9 |  |  |
| Q3 | Will the home bench outscore the away bench? | 52 | 52 | 51.7 | stack | 47.2 | 49.6 |  |  |
| Q4 | Will the home team commit more turnovers? | 65 | 70 | 64.9 | interim | 64.9 | 46.6 |  |  |
| Q5 | Will the home team commit more team fouls? | 32 | 26 | 31.9 | interim | 31.9 | 45.1 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 38 | 30 | 37.8 | mkt | 33.9 | 29.5 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 52 | 53 | 51.9 | interim_total | 54.6 | 54.2 |  |  |
| Q8 | Will any player score 30+? | 52 | 52 | 50.3 | stack+props | 46.1 | 53.7 | 53.9 |  |
| Q9 | Will any player make 5+ threes? | 59 | 59 | 63.0 | interim+props | 63.0 | 59.8 | 54.1 |  |
| Q10 | Will any player on the losing team score 25+? | 51 | 51 | 51.4 | base_season | 54.0 | 51.4 | 64.8 |  |
