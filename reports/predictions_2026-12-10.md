# Predictions for 2026-12-10 (US date), model v2

Generated 2026-12-11 07:44 local. Injury report: 2026-12-10 18:30:00 ET. Model v2 tuned 2026-12-08T12:35:42 on 2024-25, 2025-26 (reports/backtest_v2.md). Q1 = market moneyline when posted; Q10 (and Q6 without a line) = current-season base rate; Q8 = mean(model, standard props) when props exist. Games that had tipped were not re-priced.

- Q8 base rate the model uses: 53.8% (current-season, shrunk); actual 2026-27 Yes rate 52.8% over 335 games; last season 56.9% (1225).

## LeBot (bot entry: honest v2, submit as-is)

| game | Q1 | Q2 | Q3 | Q4 | Q5 | Q6 | Q7 | Q8 | Q9 | Q10 |
|---|---|---|---|---|---|---|---|---|---|---|
| CHI @ ORL | 73 | 38 | 30 | 46 | 45 | 29 | 43 | 40 | 61 | 52 |
| CLE @ MIA | 53 | 62 | 54 | 34 | 22 | 37 | 67 | 61 | 67 | 52 |
| DEN @ GSW | 49 | 44 | 74 | 52 | 55 | 38 | 58 | 55 | 63 | 52 |
| DET @ PHI | 63 | 51 | 42 | 55 | 38 | 33 | 33 | 45 | 55 | 52 |
| HOU @ LAC | 23 | 32 | 60 | 44 | 70 | 26 | 39 | 35 | 43 | 52 |
| IND @ WAS | 37 | 71 | 28 | 55 | 66 | 32 | 63 | 45 | 56 | 52 |
| MIN @ SAC | 23 | 46 | 38 | 60 | 60 | 26 | 42 | 49 | 56 | 52 |
| NOP @ BKN | 50 | 40 | 32 | 56 | 57 | 38 | 56 | 47 | 52 | 52 |
| NYK @ CHA | 37 | 45 | 55 | 54 | 34 | 32 | 21 | 53 | 67 | 52 |
| OKC @ PHX | 41 | 29 | 48 | 51 | 52 | 34 | 46 | 68 | 58 | 52 |
| POR @ DAL | 52 | 45 | 54 | 32 | 57 | 38 | 50 | 58 | 63 | 52 |
| TOR @ MIL | 31 | 51 | 56 | 74 | 48 | 29 | 49 | 47 | 62 | 52 |
| UTA @ LAL | 67 | 45 | 43 | 21 | 36 | 31 | 45 | 54 | 67 | 52 |

## Ina (hand entry: bold-selective)

1.4x further from 50 in log-odds (clipped 3-97) on Q1/Q3/Q4/Q5/Q7; LeBot on Q2/Q8/Q9; current-season base rate on Q6/Q10. (The old hedged entry is in the CSV only.)

| game | Q1 | Q2 | Q3 | Q4 | Q5 | Q6 | Q7 | Q8 | Q9 | Q10 |
|---|---|---|---|---|---|---|---|---|---|---|
| CHI @ ORL | 81 | 38 | 24 | 45 | 43 | 29 | 40 | 40 | 61 | 52 |
| CLE @ MIA | 54 | 62 | 55 | 29 | 15 | 29 | 73 | 61 | 67 | 52 |
| DEN @ GSW | 49 | 44 | 81 | 53 | 57 | 29 | 61 | 55 | 63 | 52 |
| DET @ PHI | 67 | 51 | 39 | 57 | 34 | 29 | 27 | 45 | 55 | 52 |
| HOU @ LAC | 16 | 32 | 64 | 41 | 76 | 29 | 35 | 35 | 43 | 52 |
| IND @ WAS | 33 | 71 | 22 | 56 | 71 | 29 | 67 | 45 | 56 | 52 |
| MIN @ SAC | 16 | 46 | 33 | 64 | 64 | 29 | 38 | 49 | 56 | 52 |
| NOP @ BKN | 50 | 40 | 26 | 59 | 60 | 29 | 59 | 47 | 52 | 52 |
| NYK @ CHA | 33 | 45 | 57 | 55 | 28 | 29 | 14 | 53 | 67 | 52 |
| OKC @ PHX | 38 | 29 | 48 | 51 | 53 | 29 | 44 | 68 | 58 | 52 |
| POR @ DAL | 52 | 45 | 55 | 25 | 59 | 29 | 50 | 58 | 63 | 52 |
| TOR @ MIL | 24 | 51 | 58 | 81 | 47 | 29 | 49 | 47 | 62 | 52 |
| UTA @ LAL | 74 | 45 | 40 | 14 | 30 | 29 | 44 | 54 | 67 | 52 |

## Re-run before tip?

Still open: run `predict --late` closer to tip (re-pulls the report and the lines).

| game | team | player | status | ppg | mpg |
|---|---|---|---|---|---|
| CLE @ MIA | CLE | Meleek Thomas | Doubtful | 12.3 | 22.9 |
| POR @ DAL | DAL | P.J. Washington | Questionable | 13.9 | 30.8 |
| TOR @ MIL | TOR | RJ Barrett | Questionable | 20.9 | 34.1 |
| UTA @ LAL | UTA | Lauri Markkanen | Questionable | 18.0 | 30.9 |

## CHI @ ORL, tip 2026-12-11T00:00:00Z (Fri 08:00 Manila), priced 07:44

Market: home ML 73.4%, home spread -8.5, total 221.5. model = v2 before the Q8 props blend; mkt_props = standard props via NB/Poisson (used for Q8 only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 73 | 81 | 73.4 | market | 63.2 | 52.5 |  |  |
| Q2 | Will 2+ players record a double-double? | 38 | 38 | 37.7 | stack | 38.9 | 47.9 |  |  |
| Q3 | Will the home bench outscore the away bench? | 30 | 24 | 30.1 | stack | 30.0 | 50.0 |  |  |
| Q4 | Will the home team commit more turnovers? | 46 | 45 | 46.2 | interim | 46.2 | 46.1 |  |  |
| Q5 | Will the home team commit more team fouls? | 45 | 43 | 44.8 | interim | 44.8 | 44.0 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 29 | 29 | 29.1 | mkt | 32.7 | 29.0 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 43 | 40 | 42.7 | interim_total | 49.1 | 54.5 |  |  |
| Q8 | Will any player score 30+? | 40 | 40 | 40.1 | stack+props | 53.2 | 53.8 | 39.2 |  |
| Q9 | Will any player make 5+ threes? | 61 | 61 | 61.3 | interim | 61.3 | 59.4 | 53.5 |  |
| Q10 | Will any player on the losing team score 25+? | 52 | 52 | 52.3 | base_season | 47.7 | 52.3 | 26.1 |  |

## DET @ PHI, tip 2026-12-11T00:00:00Z (Fri 08:00 Manila), priced 07:44

Market: home ML 62.7%, home spread -4.5, total 214.0. model = v2 before the Q8 props blend; mkt_props = standard props via NB/Poisson (used for Q8 only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 63 | 67 | 62.7 | market | 47.7 | 52.5 |  |  |
| Q2 | Will 2+ players record a double-double? | 51 | 51 | 50.8 | stack | 52.4 | 47.9 |  |  |
| Q3 | Will the home bench outscore the away bench? | 42 | 39 | 41.8 | stack | 27.8 | 50.0 |  |  |
| Q4 | Will the home team commit more turnovers? | 55 | 57 | 55.4 | interim | 55.4 | 46.1 |  |  |
| Q5 | Will the home team commit more team fouls? | 38 | 34 | 38.2 | interim | 38.2 | 44.0 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 33 | 29 | 33.3 | mkt | 33.7 | 29.0 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 33 | 27 | 33.2 | interim_total | 47.0 | 54.5 |  |  |
| Q8 | Will any player score 30+? | 45 | 45 | 49.6 | stack+props | 51.8 | 53.8 | 40.5 |  |
| Q9 | Will any player make 5+ threes? | 55 | 55 | 55.4 | interim | 55.4 | 59.4 | 51.9 |  |
| Q10 | Will any player on the losing team score 25+? | 52 | 52 | 52.3 | base_season | 51.9 | 52.3 | 42.7 |  |

## IND @ WAS, tip 2026-12-11T00:00:00Z (Fri 08:00 Manila), priced 07:44

Market: home ML 37.4%, home spread +5.5, total 234.5. model = v2 before the Q8 props blend; mkt_props = standard props via NB/Poisson (used for Q8 only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 37 | 33 | 37.4 | market | 46.8 | 52.5 |  |  |
| Q2 | Will 2+ players record a double-double? | 71 | 71 | 70.7 | stack | 71.2 | 47.9 |  |  |
| Q3 | Will the home bench outscore the away bench? | 28 | 22 | 28.4 | stack | 23.9 | 50.0 |  |  |
| Q4 | Will the home team commit more turnovers? | 55 | 56 | 54.5 | interim | 54.5 | 46.1 |  |  |
| Q5 | Will the home team commit more team fouls? | 66 | 71 | 65.8 | interim | 65.8 | 44.0 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 32 | 29 | 32.1 | mkt | 32.6 | 29.0 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 63 | 67 | 62.7 | interim_total | 56.8 | 54.5 |  |  |
| Q8 | Will any player score 30+? | 45 | 45 | 40.0 | stack+props | 46.8 | 53.8 | 50.5 |  |
| Q9 | Will any player make 5+ threes? | 56 | 56 | 55.9 | interim | 55.9 | 59.4 | 39.7 |  |
| Q10 | Will any player on the losing team score 25+? | 52 | 52 | 52.3 | base_season | 45.3 | 52.3 | 62.1 |  |

## NYK @ CHA, tip 2026-12-11T00:00:00Z (Fri 08:00 Manila), priced 07:44

Market: home ML 37.2%, home spread +4.5, total 208.0. model = v2 before the Q8 props blend; mkt_props = standard props via NB/Poisson (used for Q8 only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 37 | 33 | 37.2 | market | 35.1 | 52.5 |  |  |
| Q2 | Will 2+ players record a double-double? | 45 | 45 | 44.9 | stack | 45.3 | 47.9 |  |  |
| Q3 | Will the home bench outscore the away bench? | 55 | 57 | 55.1 | stack | 51.8 | 50.0 |  |  |
| Q4 | Will the home team commit more turnovers? | 54 | 55 | 53.8 | interim | 53.8 | 46.1 |  |  |
| Q5 | Will the home team commit more team fouls? | 34 | 28 | 33.8 | interim | 33.8 | 44.0 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 32 | 29 | 32.0 | mkt | 29.2 | 29.0 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 21 | 14 | 21.4 | interim_total | 35.9 | 54.5 |  |  |
| Q8 | Will any player score 30+? | 53 | 53 | 48.6 | stack+props | 51.1 | 53.8 | 57.3 |  |
| Q9 | Will any player make 5+ threes? | 67 | 67 | 66.7 | interim | 66.7 | 59.4 | 55.9 |  |
| Q10 | Will any player on the losing team score 25+? | 52 | 52 | 52.3 | base_season | 49.6 | 52.3 | 60.2 |  |

## CLE @ MIA, tip 2026-12-11T00:30:00Z (Fri 08:30 Manila), priced 07:44

Market: home ML 52.9%, home spread -1.5, total 235.5. model = v2 before the Q8 props blend; mkt_props = standard props via NB/Poisson (used for Q8 only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 53 | 54 | 52.9 | market | 65.4 | 52.5 |  |  |
| Q2 | Will 2+ players record a double-double? | 62 | 62 | 61.8 | stack | 57.9 | 47.9 |  |  |
| Q3 | Will the home bench outscore the away bench? | 54 | 55 | 53.5 | stack | 54.6 | 50.0 |  |  |
| Q4 | Will the home team commit more turnovers? | 34 | 29 | 34.3 | interim | 34.3 | 46.1 |  |  |
| Q5 | Will the home team commit more team fouls? | 22 | 15 | 22.1 | interim | 22.1 | 44.0 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 37 | 29 | 37.3 | mkt | 33.5 | 29.0 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 67 | 73 | 67.1 | interim_total | 61.8 | 54.5 |  |  |
| Q8 | Will any player score 30+? | 61 | 61 | 55.6 | stack+props | 59.0 | 53.8 | 67.3 |  |
| Q9 | Will any player make 5+ threes? | 67 | 67 | 66.6 | interim | 66.6 | 59.4 | 54.1 |  |
| Q10 | Will any player on the losing team score 25+? | 52 | 52 | 52.3 | base_season | 63.6 | 52.3 | 73.3 |  |

## NOP @ BKN, tip 2026-12-11T00:30:00Z (Fri 08:30 Manila), priced 07:44

Market: home ML 49.9%, home spread +0.5, total 228.5. model = v2 before the Q8 props blend; mkt_props = standard props via NB/Poisson (used for Q8 only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 50 | 50 | 49.9 | market | 49.6 | 52.5 |  |  |
| Q2 | Will 2+ players record a double-double? | 40 | 40 | 40.2 | stack | 39.9 | 47.9 |  |  |
| Q3 | Will the home bench outscore the away bench? | 32 | 26 | 32.0 | stack | 32.8 | 50.0 |  |  |
| Q4 | Will the home team commit more turnovers? | 56 | 59 | 56.4 | interim | 56.4 | 46.1 |  |  |
| Q5 | Will the home team commit more team fouls? | 57 | 60 | 57.0 | interim | 57.0 | 44.0 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 38 | 29 | 38.5 | mkt | 34.8 | 29.0 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 56 | 59 | 56.4 | interim_total | 57.1 | 54.5 |  |  |
| Q8 | Will any player score 30+? | 47 | 47 | 48.4 | stack+props | 44.5 | 53.8 | 46.4 |  |
| Q9 | Will any player make 5+ threes? | 52 | 52 | 52.0 | interim | 52.0 | 59.4 | 53.1 |  |
| Q10 | Will any player on the losing team score 25+? | 52 | 52 | 52.3 | base_season | 48.7 | 52.3 | 48.3 |  |

## POR @ DAL, tip 2026-12-11T01:00:00Z (Fri 09:00 Manila), priced 07:44

Market: home ML 51.6%, home spread -1.5, total 226.5. model = v2 before the Q8 props blend; mkt_props = standard props via NB/Poisson (used for Q8 only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 52 | 52 | 51.6 | market | 40.5 | 52.5 |  |  |
| Q2 | Will 2+ players record a double-double? | 45 | 45 | 45.5 | stack | 37.5 | 47.9 |  |  |
| Q3 | Will the home bench outscore the away bench? | 54 | 55 | 53.7 | stack | 45.1 | 50.0 |  |  |
| Q4 | Will the home team commit more turnovers? | 32 | 25 | 31.6 | interim | 31.6 | 46.1 |  |  |
| Q5 | Will the home team commit more team fouls? | 57 | 59 | 56.7 | interim | 56.7 | 44.0 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 38 | 29 | 37.9 | mkt | 31.2 | 29.0 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 50 | 50 | 50.0 | interim_total | 50.4 | 54.5 |  |  |
| Q8 | Will any player score 30+? | 58 | 58 | 53.7 | stack+props | 51.5 | 53.8 | 62.5 |  |
| Q9 | Will any player make 5+ threes? | 63 | 63 | 62.9 | interim | 62.9 | 59.4 | 44.6 |  |
| Q10 | Will any player on the losing team score 25+? | 52 | 52 | 52.3 | base_season | 50.5 | 52.3 | 69.6 |  |

## TOR @ MIL, tip 2026-12-11T01:00:00Z (Fri 09:00 Manila), priced 07:44

Market: home ML 30.6%, home spread +6.5, total 228.5. model = v2 before the Q8 props blend; mkt_props = standard props via NB/Poisson (used for Q8 only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 31 | 24 | 30.6 | market | 36.4 | 52.5 |  |  |
| Q2 | Will 2+ players record a double-double? | 51 | 51 | 51.3 | stack | 50.7 | 47.9 |  |  |
| Q3 | Will the home bench outscore the away bench? | 56 | 58 | 55.7 | stack | 57.6 | 50.0 |  |  |
| Q4 | Will the home team commit more turnovers? | 74 | 81 | 74.0 | interim | 74.0 | 46.1 |  |  |
| Q5 | Will the home team commit more team fouls? | 48 | 47 | 48.0 | interim | 48.0 | 44.0 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 29 | 29 | 28.9 | mkt | 28.7 | 29.0 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 49 | 49 | 49.4 | interim_total | 46.6 | 54.5 |  |  |
| Q8 | Will any player score 30+? | 47 | 47 | 40.2 | stack+props | 41.9 | 53.8 | 53.7 |  |
| Q9 | Will any player make 5+ threes? | 62 | 62 | 61.8 | interim | 61.8 | 59.4 | 40.6 |  |
| Q10 | Will any player on the losing team score 25+? | 52 | 52 | 52.3 | base_season | 45.3 | 52.3 | 48.5 |  |

## OKC @ PHX, tip 2026-12-11T02:00:00Z (Fri 10:00 Manila), priced 07:44

Market: home ML 41.3%, home spread +3.5, total 222.5. model = v2 before the Q8 props blend; mkt_props = standard props via NB/Poisson (used for Q8 only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 41 | 38 | 41.3 | market | 52.0 | 52.5 |  |  |
| Q2 | Will 2+ players record a double-double? | 29 | 29 | 28.8 | stack | 32.3 | 47.9 |  |  |
| Q3 | Will the home bench outscore the away bench? | 48 | 48 | 48.4 | stack | 52.4 | 50.0 |  |  |
| Q4 | Will the home team commit more turnovers? | 51 | 51 | 51.0 | interim | 51.0 | 46.1 |  |  |
| Q5 | Will the home team commit more team fouls? | 52 | 53 | 52.2 | interim | 52.2 | 44.0 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 34 | 29 | 34.0 | mkt | 33.4 | 29.0 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 46 | 44 | 45.8 | interim_total | 51.9 | 54.5 |  |  |
| Q8 | Will any player score 30+? | 68 | 68 | 64.2 | stack+props | 63.6 | 53.8 | 71.0 |  |
| Q9 | Will any player make 5+ threes? | 58 | 58 | 57.6 | interim | 57.6 | 59.4 | 44.3 |  |
| Q10 | Will any player on the losing team score 25+? | 52 | 52 | 52.3 | base_season | 59.0 | 52.3 | 65.9 |  |

## DEN @ GSW, tip 2026-12-11T03:00:00Z (Fri 11:00 Manila), priced 07:44

Market: home ML 49.0%, home spread +1.5, total 233.5. model = v2 before the Q8 props blend; mkt_props = standard props via NB/Poisson (used for Q8 only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 49 | 49 | 49.0 | market | 49.3 | 52.5 |  |  |
| Q2 | Will 2+ players record a double-double? | 44 | 44 | 44.2 | stack | 43.2 | 47.9 |  |  |
| Q3 | Will the home bench outscore the away bench? | 74 | 81 | 73.8 | stack | 71.9 | 50.0 |  |  |
| Q4 | Will the home team commit more turnovers? | 52 | 53 | 52.0 | interim | 52.0 | 46.1 |  |  |
| Q5 | Will the home team commit more team fouls? | 55 | 57 | 55.3 | interim | 55.3 | 44.0 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 38 | 29 | 38.0 | mkt | 35.7 | 29.0 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 58 | 61 | 57.6 | interim_total | 49.9 | 54.5 |  |  |
| Q8 | Will any player score 30+? | 55 | 55 | 44.9 | stack+props | 48.7 | 53.8 | 65.2 |  |
| Q9 | Will any player make 5+ threes? | 63 | 63 | 63.2 | interim | 63.2 | 59.4 | 62.8 |  |
| Q10 | Will any player on the losing team score 25+? | 52 | 52 | 52.3 | base_season | 51.0 | 52.3 | 56.0 |  |

## MIN @ SAC, tip 2026-12-11T03:00:00Z (Fri 11:00 Manila), priced 07:44

Market: home ML 23.1%, home spread +9.5, total 216.5. model = v2 before the Q8 props blend; mkt_props = standard props via NB/Poisson (used for Q8 only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 23 | 16 | 23.2 | market | 13.4 | 52.5 |  |  |
| Q2 | Will 2+ players record a double-double? | 46 | 46 | 45.6 | stack | 41.2 | 47.9 |  |  |
| Q3 | Will the home bench outscore the away bench? | 38 | 33 | 38.0 | stack | 31.8 | 50.0 |  |  |
| Q4 | Will the home team commit more turnovers? | 60 | 64 | 60.0 | interim | 60.0 | 46.1 |  |  |
| Q5 | Will the home team commit more team fouls? | 60 | 64 | 60.3 | interim | 60.3 | 44.0 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 26 | 29 | 25.6 | mkt | 21.8 | 29.0 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 42 | 38 | 41.7 | interim_total | 54.5 | 54.5 |  |  |
| Q8 | Will any player score 30+? | 49 | 49 | 55.6 | stack+props | 62.7 | 53.8 | 41.8 |  |
| Q9 | Will any player make 5+ threes? | 56 | 56 | 56.1 | interim | 56.1 | 59.4 | 40.5 |  |
| Q10 | Will any player on the losing team score 25+? | 52 | 52 | 52.3 | base_season | 46.5 | 52.3 | 52.7 |  |

## UTA @ LAL, tip 2026-12-11T03:00:00Z (Fri 11:00 Manila), priced 07:44

Market: home ML 67.5%, home spread -6.5, total 222.5. model = v2 before the Q8 props blend; mkt_props = standard props via NB/Poisson (used for Q8 only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 67 | 74 | 67.5 | market | 73.9 | 52.5 |  |  |
| Q2 | Will 2+ players record a double-double? | 45 | 45 | 45.3 | stack | 50.0 | 47.9 |  |  |
| Q3 | Will the home bench outscore the away bench? | 43 | 40 | 43.0 | stack | 37.2 | 50.0 |  |  |
| Q4 | Will the home team commit more turnovers? | 21 | 14 | 21.3 | interim | 21.3 | 46.1 |  |  |
| Q5 | Will the home team commit more team fouls? | 36 | 30 | 35.6 | interim | 35.6 | 44.0 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 31 | 29 | 31.4 | mkt | 27.4 | 29.0 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 45 | 44 | 45.4 | interim_total | 51.9 | 54.5 |  |  |
| Q8 | Will any player score 30+? | 54 | 54 | 50.3 | stack+props | 57.0 | 53.8 | 57.6 |  |
| Q9 | Will any player make 5+ threes? | 67 | 67 | 67.1 | interim | 67.1 | 59.4 | 44.6 |  |
| Q10 | Will any player on the losing team score 25+? | 52 | 52 | 52.3 | base_season | 53.2 | 52.3 | 50.4 |  |

## HOU @ LAC, tip 2026-12-11T03:30:00Z (Fri 11:30 Manila), priced 07:44

Market: home ML 23.4%, home spread +8.5, total 220.0. model = v2 before the Q8 props blend; mkt_props = standard props via NB/Poisson (used for Q8 only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 23 | 16 | 23.4 | market | 21.6 | 52.5 |  |  |
| Q2 | Will 2+ players record a double-double? | 32 | 32 | 31.7 | stack | 36.0 | 47.9 |  |  |
| Q3 | Will the home bench outscore the away bench? | 60 | 64 | 60.2 | stack | 58.9 | 50.0 |  |  |
| Q4 | Will the home team commit more turnovers? | 44 | 41 | 43.8 | interim | 43.8 | 46.1 |  |  |
| Q5 | Will the home team commit more team fouls? | 70 | 76 | 69.6 | interim | 69.6 | 44.0 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 26 | 29 | 25.7 | mkt | 26.2 | 29.0 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 39 | 35 | 39.1 | interim_total | 45.8 | 54.5 |  |  |
| Q8 | Will any player score 30+? | 35 | 35 | 32.1 | stack+props | 36.6 | 53.8 | 38.4 |  |
| Q9 | Will any player make 5+ threes? | 43 | 43 | 43.1 | interim | 43.1 | 59.4 | 38.0 |  |
| Q10 | Will any player on the losing team score 25+? | 52 | 52 | 52.3 | base_season | 41.2 | 52.3 | 46.6 |  |
