# Predictions for 2026-12-14 (US date), model v2

Generated 2026-12-15 00:09 local. Injury report: 2026-12-14 11:00:00 ET. Model v2 tuned 2026-12-08T12:35:42 on 2024-25, 2025-26 (reports/backtest_v2.md). Q1 = market moneyline when posted; Q10 (and Q6 without a line) = current-season base rate; Q8 = mean(model, standard props) when props exist; Q9 = model alone. Games that had tipped were not re-priced.

- Q8 base rate the model uses: 53.8% (current-season, shrunk); actual 2026-27 Yes rate 53.0% over 368 games; last season 56.9% (1225).

## LeBot (bot entry: honest v2, submit as-is)

| game | Q1 | Q2 | Q3 | Q4 | Q5 | Q6 | Q7 | Q8 | Q9 | Q10 |
|---|---|---|---|---|---|---|---|---|---|---|
| ATL @ PHX | 53 | 50 | 43 | 51 | 48 | 37 | 48 | 52 | 63 | 52 |
| BKN @ DET | 73 | 37 | 71 | 17 | 34 | 29 | 30 | 31 | 59 | 52 |
| GSW @ MEM | 48 | 28 | 73 | 44 | 60 | 37 | 42 | 37 | 67 | 52 |
| MIA @ CHI | 27 | 59 | 73 | 59 | 68 | 27 | 71 | 50 | 63 | 52 |
| MIL @ DAL | 70 | 40 | 52 | 21 | 35 | 30 | 56 | 45 | 69 | 52 |
| MIN @ UTA | 36 | 29 | 57 | 69 | 55 | 31 | 51 | 34 | 54 | 52 |
| NOP @ LAL | 70 | 52 | 40 | 38 | 37 | 30 | 56 | 60 | 64 | 52 |
| NYK @ HOU | 62 | 57 | 57 | 47 | 21 | 34 | 28 | 45 | 50 | 52 |
| PHI @ ORL | 46 | 43 | 58 | 64 | 55 | 36 | 26 | 40 | 62 | 52 |
| TOR @ CHA | 49 | 45 | 42 | 73 | 33 | 38 | 25 | 46 | 58 | 52 |
| WAS @ BOS | 76 | 61 | 80 | 32 | 35 | 28 | 28 | 43 | 64 | 52 |

## Ina (hand entry: bold-selective)

1.4x further from 50 in log-odds (clipped 3-97) on Q1/Q3/Q4/Q5/Q7; LeBot on Q2/Q8/Q9; current-season base rate on Q6/Q10. (The old hedged entry is in the CSV only.)

| game | Q1 | Q2 | Q3 | Q4 | Q5 | Q6 | Q7 | Q8 | Q9 | Q10 |
|---|---|---|---|---|---|---|---|---|---|---|
| ATL @ PHX | 54 | 50 | 41 | 52 | 47 | 30 | 48 | 52 | 63 | 52 |
| BKN @ DET | 81 | 37 | 78 | 10 | 28 | 30 | 23 | 31 | 59 | 52 |
| GSW @ MEM | 47 | 28 | 80 | 42 | 64 | 30 | 39 | 37 | 67 | 52 |
| MIA @ CHI | 20 | 59 | 80 | 62 | 74 | 30 | 78 | 50 | 63 | 52 |
| MIL @ DAL | 77 | 40 | 53 | 14 | 29 | 30 | 58 | 45 | 69 | 52 |
| MIN @ UTA | 31 | 29 | 59 | 75 | 57 | 30 | 52 | 34 | 54 | 52 |
| NOP @ LAL | 77 | 52 | 36 | 33 | 32 | 30 | 59 | 60 | 64 | 52 |
| NYK @ HOU | 66 | 57 | 60 | 46 | 13 | 30 | 21 | 45 | 50 | 52 |
| PHI @ ORL | 44 | 43 | 62 | 69 | 57 | 30 | 19 | 40 | 62 | 52 |
| TOR @ CHA | 49 | 45 | 39 | 80 | 27 | 30 | 18 | 46 | 58 | 52 |
| WAS @ BOS | 83 | 61 | 87 | 26 | 30 | 30 | 21 | 43 | 64 | 52 |

## Re-run before tip?

Still open: run `predict --late` closer to tip (re-pulls the report and the lines).

| game | team | player | status | ppg | mpg |
|---|---|---|---|---|---|
| ATL @ PHX | ATL | Luguentz Dort | Questionable | 9.8 | 24.4 |
| GSW @ MEM | GSW | Draymond Green | Questionable | 4.1 | 25.7 |
| MIA @ CHI | MIA | Pelle Larsson | Questionable | 10.9 | 27.8 |
| MIL @ DAL | DAL | Kyrie Irving | Doubtful | 20.2 | 31.3 |
| MIL @ DAL | MIL | Kyle Kuzma | Questionable | 12.7 | 27.4 |
| MIN @ UTA | MIN | LaMelo Ball | Questionable | 17.3 | 28.4 |
| MIN @ UTA | MIN | Terrence Shannon Jr | Questionable | 13.6 | 24.8 |
| NYK @ HOU | NYK | Jalen Brunson | Questionable | 25.6 | 35.0 |
| WAS @ BOS | WAS | Kyshawn George | Questionable | 17.8 | 33.9 |

## BKN @ DET, tip 2026-12-15T00:00:00Z (Tue 08:00 Manila), priced 00:09

Market: home ML 73.5%, home spread -8.0, total 212.5. model = v2 before the Q8 props blend; mkt_props = standard props via NB/Poisson (used for Q8; Q9/Q10 shown only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 73 | 81 | 73.5 | market | 73.7 | 51.8 |  |  |
| Q2 | Will 2+ players record a double-double? | 37 | 37 | 36.8 | stack | 39.0 | 47.8 |  |  |
| Q3 | Will the home bench outscore the away bench? | 71 | 78 | 71.1 | stack | 76.2 | 49.6 |  |  |
| Q4 | Will the home team commit more turnovers? | 17 | 10 | 16.7 | interim | 16.7 | 46.7 |  |  |
| Q5 | Will the home team commit more team fouls? | 34 | 28 | 33.9 | interim | 33.9 | 45.6 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 29 | 30 | 29.2 | mkt | 28.3 | 29.5 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 30 | 23 | 30.1 | interim_total | 44.4 | 53.6 |  |  |
| Q8 | Will any player score 30+? | 31 | 31 | 37.4 | stack+props | 50.5 | 53.8 | 24.0 |  |
| Q9 | Will any player make 5+ threes? | 59 | 59 | 58.9 | interim | 58.9 | 60.3 | 60.1 |  |
| Q10 | Will any player on the losing team score 25+? | 52 | 52 | 51.8 | base_season | 41.0 | 51.8 | 41.1 |  |

## PHI @ ORL, tip 2026-12-15T00:00:00Z (Tue 08:00 Manila), priced 00:09

Market: home ML 45.7%, home spread +1.5, total 210.5. model = v2 before the Q8 props blend; mkt_props = standard props via NB/Poisson (used for Q8; Q9/Q10 shown only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 46 | 44 | 45.7 | market | 58.6 | 51.8 |  |  |
| Q2 | Will 2+ players record a double-double? | 43 | 43 | 43.4 | stack | 44.0 | 47.8 |  |  |
| Q3 | Will the home bench outscore the away bench? | 58 | 62 | 58.3 | stack | 65.3 | 49.6 |  |  |
| Q4 | Will the home team commit more turnovers? | 64 | 69 | 63.7 | interim | 63.7 | 46.7 |  |  |
| Q5 | Will the home team commit more team fouls? | 55 | 57 | 55.2 | interim | 55.2 | 45.6 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 36 | 30 | 36.1 | mkt | 35.5 | 29.5 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 26 | 19 | 26.2 | interim_total | 41.5 | 53.6 |  |  |
| Q8 | Will any player score 30+? | 40 | 40 | 43.6 | stack+props | 48.3 | 53.8 | 36.7 |  |
| Q9 | Will any player make 5+ threes? | 62 | 62 | 61.7 | interim | 61.7 | 60.3 | 52.7 |  |
| Q10 | Will any player on the losing team score 25+? | 52 | 52 | 51.8 | base_season | 50.5 | 51.8 | 45.7 |  |

## TOR @ CHA, tip 2026-12-15T00:00:00Z (Tue 08:00 Manila), priced 00:09

Market: home ML 49.0%, home spread +1.5, total 211.0. model = v2 before the Q8 props blend; mkt_props = standard props via NB/Poisson (used for Q8; Q9/Q10 shown only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 49 | 49 | 49.0 | market | 41.8 | 51.8 |  |  |
| Q2 | Will 2+ players record a double-double? | 45 | 45 | 44.8 | stack | 45.5 | 47.8 |  |  |
| Q3 | Will the home bench outscore the away bench? | 42 | 39 | 42.2 | stack | 46.4 | 49.6 |  |  |
| Q4 | Will the home team commit more turnovers? | 73 | 80 | 72.9 | interim | 72.9 | 46.7 |  |  |
| Q5 | Will the home team commit more team fouls? | 33 | 27 | 32.8 | interim | 32.8 | 45.6 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 38 | 30 | 37.8 | mkt | 30.6 | 29.5 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 25 | 18 | 25.0 | interim_total | 37.8 | 53.6 |  |  |
| Q8 | Will any player score 30+? | 46 | 46 | 40.4 | stack+props | 47.6 | 53.8 | 51.8 |  |
| Q9 | Will any player make 5+ threes? | 58 | 58 | 58.1 | interim | 58.1 | 60.3 | 51.9 |  |
| Q10 | Will any player on the losing team score 25+? | 52 | 52 | 51.8 | base_season | 50.1 | 51.8 | 56.7 |  |

## WAS @ BOS, tip 2026-12-15T00:30:00Z (Tue 08:30 Manila), priced 00:09

Market: home ML 75.5%, home spread -9.5, total 214.0. model = v2 before the Q8 props blend; mkt_props = standard props via NB/Poisson (used for Q8; Q9/Q10 shown only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 76 | 83 | 75.5 | market | 77.5 | 51.8 |  |  |
| Q2 | Will 2+ players record a double-double? | 61 | 61 | 60.9 | stack | 57.7 | 47.8 |  |  |
| Q3 | Will the home bench outscore the away bench? | 80 | 87 | 79.7 | stack | 78.4 | 49.6 |  |  |
| Q4 | Will the home team commit more turnovers? | 32 | 26 | 32.4 | interim | 32.4 | 46.7 |  |  |
| Q5 | Will the home team commit more team fouls? | 35 | 30 | 35.4 | interim | 35.4 | 45.6 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 28 | 30 | 28.4 | mkt | 25.4 | 29.5 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 28 | 21 | 27.7 | interim_total | 38.7 | 53.6 |  |  |
| Q8 | Will any player score 30+? | 43 | 43 | 41.9 | stack+props | 44.1 | 53.8 | 44.9 |  |
| Q9 | Will any player make 5+ threes? | 64 | 64 | 64.1 | interim | 64.1 | 60.3 | 51.3 |  |
| Q10 | Will any player on the losing team score 25+? | 52 | 52 | 51.8 | base_season | 37.9 | 51.8 | 52.3 |  |

## GSW @ MEM, tip 2026-12-15T01:00:00Z (Tue 09:00 Manila), priced 00:09

Market: home ML 47.9%, home spread +1.5, total 223.5. model = v2 before the Q8 props blend; mkt_props = standard props via NB/Poisson (used for Q8; Q9/Q10 shown only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 48 | 47 | 47.9 | market | 70.4 | 51.8 |  |  |
| Q2 | Will 2+ players record a double-double? | 28 | 28 | 28.4 | stack | 29.2 | 47.8 |  |  |
| Q3 | Will the home bench outscore the away bench? | 73 | 80 | 72.6 | stack | 73.4 | 49.6 |  |  |
| Q4 | Will the home team commit more turnovers? | 44 | 42 | 44.0 | interim | 44.0 | 46.7 |  |  |
| Q5 | Will the home team commit more team fouls? | 60 | 64 | 60.2 | interim | 60.2 | 45.6 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 37 | 30 | 37.3 | mkt | 30.5 | 29.5 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 42 | 39 | 42.4 | interim_total | 45.6 | 53.6 |  |  |
| Q8 | Will any player score 30+? | 37 | 37 | 29.6 | stack+props | 40.3 | 53.8 | 43.4 |  |
| Q9 | Will any player make 5+ threes? | 67 | 67 | 66.7 | interim | 66.7 | 60.3 | 65.2 |  |
| Q10 | Will any player on the losing team score 25+? | 52 | 52 | 51.8 | base_season | 39.7 | 51.8 | 51.6 |  |

## MIA @ CHI, tip 2026-12-15T01:00:00Z (Tue 09:00 Manila), priced 00:09

Market: home ML 27.2%, home spread +7.5, total 234.5. model = v2 before the Q8 props blend; mkt_props = standard props via NB/Poisson (used for Q8; Q9/Q10 shown only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 27 | 20 | 27.2 | market | 30.0 | 51.8 |  |  |
| Q2 | Will 2+ players record a double-double? | 59 | 59 | 58.9 | stack | 59.6 | 47.8 |  |  |
| Q3 | Will the home bench outscore the away bench? | 73 | 80 | 72.9 | stack | 75.6 | 49.6 |  |  |
| Q4 | Will the home team commit more turnovers? | 59 | 62 | 58.8 | interim | 58.8 | 46.7 |  |  |
| Q5 | Will the home team commit more team fouls? | 68 | 74 | 68.0 | interim | 68.0 | 45.6 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 27 | 30 | 27.4 | mkt | 29.6 | 29.5 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 71 | 78 | 70.9 | interim_total | 67.8 | 53.6 |  |  |
| Q8 | Will any player score 30+? | 50 | 50 | 45.0 | stack+props | 52.3 | 53.8 | 55.1 |  |
| Q9 | Will any player make 5+ threes? | 63 | 63 | 63.4 | interim | 63.4 | 60.3 | 45.2 |  |
| Q10 | Will any player on the losing team score 25+? | 52 | 52 | 51.8 | base_season | 48.1 | 51.8 | 37.7 |  |

## MIL @ DAL, tip 2026-12-15T01:00:00Z (Tue 09:00 Manila), priced 00:09

Market: home ML 70.5%, home spread -7.5, total 231.5. model = v2 before the Q8 props blend; mkt_props = standard props via NB/Poisson (used for Q8; Q9/Q10 shown only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 70 | 77 | 70.5 | market | 79.5 | 51.8 |  |  |
| Q2 | Will 2+ players record a double-double? | 40 | 40 | 40.2 | stack | 42.6 | 47.8 |  |  |
| Q3 | Will the home bench outscore the away bench? | 52 | 53 | 52.1 | stack | 50.2 | 49.6 |  |  |
| Q4 | Will the home team commit more turnovers? | 21 | 14 | 21.5 | interim | 21.5 | 46.7 |  |  |
| Q5 | Will the home team commit more team fouls? | 35 | 29 | 34.8 | interim | 34.8 | 45.6 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 30 | 30 | 30.3 | mkt | 26.9 | 29.5 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 56 | 58 | 55.5 | interim_total | 50.5 | 53.6 |  |  |
| Q8 | Will any player score 30+? | 45 | 45 | 36.5 | stack+props | 41.4 | 53.8 | 54.3 |  |
| Q9 | Will any player make 5+ threes? | 69 | 69 | 69.2 | interim | 69.2 | 60.3 | 35.3 |  |
| Q10 | Will any player on the losing team score 25+? | 52 | 52 | 51.8 | base_season | 45.0 | 51.8 | 49.5 |  |

## NYK @ HOU, tip 2026-12-15T01:30:00Z (Tue 09:30 Manila), priced 00:09

Market: home ML 61.7%, home spread -4.0, total 212.5. model = v2 before the Q8 props blend; mkt_props = standard props via NB/Poisson (used for Q8; Q9/Q10 shown only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 62 | 66 | 61.7 | market | 64.9 | 51.8 |  |  |
| Q2 | Will 2+ players record a double-double? | 57 | 57 | 57.0 | stack | 52.9 | 47.8 |  |  |
| Q3 | Will the home bench outscore the away bench? | 57 | 60 | 57.1 | stack | 51.8 | 49.6 |  |  |
| Q4 | Will the home team commit more turnovers? | 47 | 46 | 47.0 | interim | 47.0 | 46.7 |  |  |
| Q5 | Will the home team commit more team fouls? | 21 | 13 | 20.6 | interim | 20.6 | 45.6 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 34 | 30 | 33.6 | mkt | 31.8 | 29.5 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 28 | 21 | 28.3 | interim_total | 42.2 | 53.6 |  |  |
| Q8 | Will any player score 30+? | 45 | 45 | 46.1 | stack+props | 43.0 | 53.8 | 44.1 |  |
| Q9 | Will any player make 5+ threes? | 50 | 50 | 50.0 | interim | 50.0 | 60.3 | 36.4 |  |
| Q10 | Will any player on the losing team score 25+? | 52 | 52 | 51.8 | base_season | 44.9 | 51.8 | 59.2 |  |

## ATL @ PHX, tip 2026-12-15T02:00:00Z (Tue 10:00 Manila), priced 00:09

Market: home ML 53.0%, home spread -1.5, total 223.0. model = v2 before the Q8 props blend; mkt_props = standard props via NB/Poisson (used for Q8; Q9/Q10 shown only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 53 | 54 | 53.0 | market | 40.0 | 51.8 |  |  |
| Q2 | Will 2+ players record a double-double? | 50 | 50 | 50.1 | stack | 49.6 | 47.8 |  |  |
| Q3 | Will the home bench outscore the away bench? | 43 | 41 | 43.3 | stack | 40.4 | 49.6 |  |  |
| Q4 | Will the home team commit more turnovers? | 51 | 52 | 51.5 | interim | 51.5 | 46.7 |  |  |
| Q5 | Will the home team commit more team fouls? | 48 | 47 | 47.6 | interim | 47.6 | 45.6 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 37 | 30 | 37.2 | mkt | 31.5 | 29.5 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 48 | 48 | 48.2 | interim_total | 55.0 | 53.6 |  |  |
| Q8 | Will any player score 30+? | 52 | 52 | 58.0 | stack+props | 46.9 | 53.8 | 45.4 |  |
| Q9 | Will any player make 5+ threes? | 63 | 63 | 62.5 | interim | 62.5 | 60.3 | 50.3 |  |
| Q10 | Will any player on the losing team score 25+? | 52 | 52 | 51.8 | base_season | 54.4 | 51.8 | 56.6 |  |

## MIN @ UTA, tip 2026-12-15T02:00:00Z (Tue 10:00 Manila), priced 00:09

Market: home ML 35.9%, home spread +3.8, total 225.5. model = v2 before the Q8 props blend; mkt_props = standard props via NB/Poisson (used for Q8; Q9/Q10 shown only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 36 | 31 | 35.9 | market | 25.1 | 51.8 |  |  |
| Q2 | Will 2+ players record a double-double? | 29 | 29 | 29.2 | stack | 30.9 | 47.8 |  |  |
| Q3 | Will the home bench outscore the away bench? | 57 | 59 | 56.6 | stack | 58.5 | 49.6 |  |  |
| Q4 | Will the home team commit more turnovers? | 69 | 75 | 68.5 | interim | 68.5 | 46.7 |  |  |
| Q5 | Will the home team commit more team fouls? | 55 | 57 | 55.2 | interim | 55.2 | 45.6 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 31 | 30 | 31.4 | mkt | 25.8 | 29.5 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 51 | 52 | 51.3 | interim_total | 53.9 | 53.6 |  |  |
| Q8 | Will any player score 30+? | 34 | 34 | 37.2 | stack+props | 51.8 | 53.8 | 31.1 |  |
| Q9 | Will any player make 5+ threes? | 54 | 54 | 54.1 | interim | 54.1 | 60.3 | 44.3 |  |
| Q10 | Will any player on the losing team score 25+? | 52 | 52 | 51.8 | base_season | 43.5 | 51.8 | 40.8 |  |

## NOP @ LAL, tip 2026-12-15T03:00:00Z (Tue 11:00 Manila), priced 00:09

Market: home ML 70.0%, home spread -6.8, total 228.0. model = v2 before the Q8 props blend; mkt_props = standard props via NB/Poisson (used for Q8; Q9/Q10 shown only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 70 | 77 | 70.0 | market | 81.4 | 51.8 |  |  |
| Q2 | Will 2+ players record a double-double? | 52 | 52 | 51.6 | stack | 53.5 | 47.8 |  |  |
| Q3 | Will the home bench outscore the away bench? | 40 | 36 | 39.7 | stack | 32.5 | 49.6 |  |  |
| Q4 | Will the home team commit more turnovers? | 38 | 33 | 38.0 | interim | 38.0 | 46.7 |  |  |
| Q5 | Will the home team commit more team fouls? | 37 | 32 | 36.9 | interim | 36.9 | 45.6 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 30 | 30 | 30.4 | mkt | 27.2 | 29.5 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 56 | 59 | 56.1 | interim_total | 58.3 | 53.6 |  |  |
| Q8 | Will any player score 30+? | 60 | 60 | 57.6 | stack+props | 57.7 | 53.8 | 62.7 |  |
| Q9 | Will any player make 5+ threes? | 64 | 64 | 63.8 | interim | 63.8 | 60.3 | 42.4 |  |
| Q10 | Will any player on the losing team score 25+? | 52 | 52 | 51.8 | base_season | 55.8 | 51.8 | 59.1 |  |
