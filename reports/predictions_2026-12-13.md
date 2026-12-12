# Predictions for 2026-12-13 (US date), model v2

Generated 2026-12-12 23:24 local. Injury report: 2026-12-12 10:15:00 ET. Model v2 tuned 2026-12-08T12:35:42 on 2024-25, 2025-26 (reports/backtest_v2.md). Q1 = market moneyline when posted; Q10 (and Q6 without a line) = current-season base rate; Q8/Q9 = mean(model, standard props) when props exist. Games that had tipped were not re-priced.

- Q8 base rate the model uses: 53.7% (current-season, shrunk); actual 2026-27 Yes rate 52.8% over 354 games; last season 56.9% (1225).

## LeBot (bot entry: honest v2, submit as-is)

| game | Q1 | Q2 | Q3 | Q4 | Q5 | Q6 | Q7 | Q8 | Q9 | Q10 |
|---|---|---|---|---|---|---|---|---|---|---|
| BOS @ BKN | 26 | 32 | 26 | 64 | 53 | 30 | 44 | 43 | 68 | 51 |
| DET @ IND | 41 | 48 | 51 | 61 | 23 | 30 | 49 | 30 | 56 | 51 |
| HOU @ CHI | 25 | 43 | 75 | 43 | 64 | 30 | 60 | 35 | 49 | 51 |
| LAC @ SAS | 87 | 37 | 36 | 33 | 18 | 30 | 48 | 47 | 55 | 51 |
| NOP @ SAC | 42 | 48 | 20 | 59 | 52 | 30 | 59 | 51 | 57 | 51 |
| TOR @ OKC | 55 | 40 | 51 | 53 | 30 | 30 | 49 | 57 | 54 | 51 |

## Ina (hand entry: bold-selective)

1.4x further from 50 in log-odds (clipped 3-97) on Q1/Q3/Q4/Q5/Q7; LeBot on Q2/Q8/Q9; current-season base rate on Q6/Q10. (The old hedged entry is in the CSV only.)

| game | Q1 | Q2 | Q3 | Q4 | Q5 | Q6 | Q7 | Q8 | Q9 | Q10 |
|---|---|---|---|---|---|---|---|---|---|---|
| BOS @ BKN | 18 | 32 | 19 | 69 | 55 | 30 | 41 | 43 | 68 | 51 |
| DET @ IND | 38 | 48 | 51 | 65 | 16 | 30 | 48 | 30 | 56 | 51 |
| HOU @ CHI | 18 | 43 | 82 | 40 | 69 | 30 | 64 | 35 | 49 | 51 |
| LAC @ SAS | 94 | 37 | 31 | 27 | 11 | 30 | 48 | 47 | 55 | 51 |
| NOP @ SAC | 38 | 48 | 13 | 62 | 53 | 30 | 62 | 51 | 57 | 51 |
| TOR @ OKC | 57 | 40 | 51 | 54 | 24 | 30 | 49 | 57 | 54 | 51 |

## Re-run before tip?

No key player is still Questionable or Doubtful.

## BOS @ BKN, tip 2026-12-13T20:00:00Z (Mon 04:00 Manila), priced 23:24

Market: no line. model = v2 before the Q8/Q9 props blend; mkt_props = standard props via NB/Poisson (used for Q8/Q9; Q10 shown only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 26 | 18 | 25.7 | interim | 25.7 | 52.1 |  |  |
| Q2 | Will 2+ players record a double-double? | 32 | 32 | 32.1 | stack | 31.3 | 47.9 |  |  |
| Q3 | Will the home bench outscore the away bench? | 26 | 19 | 26.2 | stack | 27.3 | 49.6 |  |  |
| Q4 | Will the home team commit more turnovers? | 64 | 69 | 63.7 | interim | 63.7 | 46.6 |  |  |
| Q5 | Will the home team commit more team fouls? | 53 | 55 | 53.5 | interim | 53.5 | 45.1 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 30 | 30 | 29.5 | base_season | 26.9 | 29.5 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 44 | 41 | 43.6 | interim_total | 43.9 | 54.2 |  |  |
| Q8 | Will any player score 30+? | 43 | 43 | 42.6 | stack | 44.7 | 53.7 |  |  |
| Q9 | Will any player make 5+ threes? | 68 | 68 | 67.6 | interim | 67.6 | 59.8 |  |  |
| Q10 | Will any player on the losing team score 25+? | 51 | 51 | 51.4 | base_season | 33.4 | 51.4 |  |  |

## TOR @ OKC, tip 2026-12-13T20:30:00Z (Mon 04:30 Manila), priced 23:24

Market: no line. model = v2 before the Q8/Q9 props blend; mkt_props = standard props via NB/Poisson (used for Q8/Q9; Q10 shown only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 55 | 57 | 55.2 | interim | 55.2 | 52.1 |  |  |
| Q2 | Will 2+ players record a double-double? | 40 | 40 | 40.1 | stack | 41.4 | 47.9 |  |  |
| Q3 | Will the home bench outscore the away bench? | 51 | 51 | 50.7 | stack | 48.6 | 49.6 |  |  |
| Q4 | Will the home team commit more turnovers? | 53 | 54 | 52.7 | interim | 52.7 | 46.6 |  |  |
| Q5 | Will the home team commit more team fouls? | 30 | 24 | 30.2 | interim | 30.2 | 45.1 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 30 | 30 | 29.5 | base_season | 35.2 | 29.5 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 49 | 49 | 49.3 | interim_total | 50.0 | 54.2 |  |  |
| Q8 | Will any player score 30+? | 57 | 57 | 57.0 | stack | 56.5 | 53.7 |  |  |
| Q9 | Will any player make 5+ threes? | 54 | 54 | 53.8 | interim | 53.8 | 59.8 |  |  |
| Q10 | Will any player on the losing team score 25+? | 51 | 51 | 51.4 | base_season | 59.0 | 51.4 |  |  |

## DET @ IND, tip 2026-12-13T22:00:00Z (Mon 06:00 Manila), priced 23:24

Market: no line. model = v2 before the Q8/Q9 props blend; mkt_props = standard props via NB/Poisson (used for Q8/Q9; Q10 shown only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 41 | 38 | 41.1 | interim | 41.1 | 52.1 |  |  |
| Q2 | Will 2+ players record a double-double? | 48 | 48 | 48.5 | stack | 57.2 | 47.9 |  |  |
| Q3 | Will the home bench outscore the away bench? | 51 | 51 | 50.7 | stack | 51.0 | 49.6 |  |  |
| Q4 | Will the home team commit more turnovers? | 61 | 65 | 60.9 | interim | 60.9 | 46.6 |  |  |
| Q5 | Will the home team commit more team fouls? | 23 | 16 | 23.3 | interim | 23.3 | 45.1 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 30 | 30 | 29.5 | base_season | 31.4 | 29.5 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 49 | 48 | 48.8 | interim_total | 51.1 | 54.2 |  |  |
| Q8 | Will any player score 30+? | 30 | 30 | 29.9 | stack | 48.7 | 53.7 |  |  |
| Q9 | Will any player make 5+ threes? | 56 | 56 | 55.7 | interim | 55.7 | 59.8 |  |  |
| Q10 | Will any player on the losing team score 25+? | 51 | 51 | 51.4 | base_season | 35.9 | 51.4 |  |  |

## HOU @ CHI, tip 2026-12-13T23:00:00Z (Mon 07:00 Manila), priced 23:24

Market: no line. model = v2 before the Q8/Q9 props blend; mkt_props = standard props via NB/Poisson (used for Q8/Q9; Q10 shown only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 25 | 18 | 25.2 | interim | 25.2 | 52.1 |  |  |
| Q2 | Will 2+ players record a double-double? | 43 | 43 | 42.5 | stack | 43.9 | 47.9 |  |  |
| Q3 | Will the home bench outscore the away bench? | 75 | 82 | 74.8 | stack | 74.4 | 49.6 |  |  |
| Q4 | Will the home team commit more turnovers? | 43 | 40 | 42.5 | interim | 42.5 | 46.6 |  |  |
| Q5 | Will the home team commit more team fouls? | 64 | 69 | 64.0 | interim | 64.0 | 45.1 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 30 | 30 | 29.5 | base_season | 25.6 | 29.5 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 60 | 64 | 60.1 | interim_total | 58.9 | 54.2 |  |  |
| Q8 | Will any player score 30+? | 35 | 35 | 35.3 | stack | 41.2 | 53.7 |  |  |
| Q9 | Will any player make 5+ threes? | 49 | 49 | 48.7 | interim | 48.7 | 59.8 |  |  |
| Q10 | Will any player on the losing team score 25+? | 51 | 51 | 51.4 | base_season | 37.1 | 51.4 |  |  |

## LAC @ SAS, tip 2026-12-14T00:00:00Z (Mon 08:00 Manila), priced 23:24

Market: no line. model = v2 before the Q8/Q9 props blend; mkt_props = standard props via NB/Poisson (used for Q8/Q9; Q10 shown only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 87 | 94 | 87.2 | interim | 87.2 | 52.1 |  |  |
| Q2 | Will 2+ players record a double-double? | 37 | 37 | 36.7 | stack | 38.8 | 47.9 |  |  |
| Q3 | Will the home bench outscore the away bench? | 36 | 31 | 36.4 | stack | 34.4 | 49.6 |  |  |
| Q4 | Will the home team commit more turnovers? | 33 | 27 | 33.2 | interim | 33.2 | 46.6 |  |  |
| Q5 | Will the home team commit more team fouls? | 18 | 11 | 18.5 | interim | 18.5 | 45.1 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 30 | 30 | 29.5 | base_season | 23.8 | 29.5 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 48 | 48 | 48.2 | interim_total | 48.4 | 54.2 |  |  |
| Q8 | Will any player score 30+? | 47 | 47 | 47.0 | stack | 52.6 | 53.7 |  |  |
| Q9 | Will any player make 5+ threes? | 55 | 55 | 55.1 | interim | 55.1 | 59.8 |  |  |
| Q10 | Will any player on the losing team score 25+? | 51 | 51 | 51.4 | base_season | 46.3 | 51.4 |  |  |

## NOP @ SAC, tip 2026-12-14T02:00:00Z (Mon 10:00 Manila), priced 23:24

Market: no line. model = v2 before the Q8/Q9 props blend; mkt_props = standard props via NB/Poisson (used for Q8/Q9; Q10 shown only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 42 | 38 | 41.7 | interim | 41.7 | 52.1 |  |  |
| Q2 | Will 2+ players record a double-double? | 48 | 48 | 47.7 | stack | 54.0 | 47.9 |  |  |
| Q3 | Will the home bench outscore the away bench? | 20 | 13 | 20.3 | stack | 19.5 | 49.6 |  |  |
| Q4 | Will the home team commit more turnovers? | 59 | 62 | 58.7 | interim | 58.7 | 46.6 |  |  |
| Q5 | Will the home team commit more team fouls? | 52 | 53 | 52.1 | interim | 52.1 | 45.1 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 30 | 30 | 29.5 | base_season | 31.3 | 29.5 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 59 | 62 | 58.6 | interim_total | 57.8 | 54.2 |  |  |
| Q8 | Will any player score 30+? | 51 | 51 | 50.6 | stack | 59.0 | 53.7 |  |  |
| Q9 | Will any player make 5+ threes? | 57 | 57 | 56.9 | interim | 56.9 | 59.8 |  |  |
| Q10 | Will any player on the losing team score 25+? | 51 | 51 | 51.4 | base_season | 55.8 | 51.4 |  |  |
