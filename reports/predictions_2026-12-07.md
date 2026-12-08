# Predictions for 2026-12-07 (US date), interim model

Generated 2026-12-08 07:34 local. Team-level features only: no injuries, no lineups, no market. **source = base rate** means the walk-forward check found no edge for that question, so the historical rate is submitted. See reports/interim_backtest.md.

## Bot entry (model, calibrated: submit as-is)

| game | Q1 | Q2 | Q3 | Q4 | Q5 | Q6 | Q7 | Q8 | Q9 | Q10 |
|---|---|---|---|---|---|---|---|---|---|---|
| BKN @ CHI | 71 | 35 | 76 | 38 | 37 | 31 | 58 | 47 | 60 | 54 |
| CHA @ TOR | 73 | 39 | 53 | 17 | 52 | 31 | 40 | 50 | 61 | 54 |
| GSW @ NOP | 54 | 35 | 51 | 41 | 41 | 31 | 53 | 43 | 61 | 54 |
| MIA @ IND | 43 | 73 | 68 | 46 | 43 | 31 | 66 | 50 | 64 | 54 |

## Hand entry (hedged: keeps 50% of the bot's distance from the base rate)

| game | Q1 | Q2 | Q3 | Q4 | Q5 | Q6 | Q7 | Q8 | Q9 | Q10 |
|---|---|---|---|---|---|---|---|---|---|---|
| BKN @ CHI | 63 | 43 | 63 | 42 | 40 | 31 | 59 | 51 | 61 | 54 |
| CHA @ TOR | 64 | 45 | 52 | 31 | 48 | 31 | 50 | 53 | 61 | 54 |
| GSW @ NOP | 55 | 43 | 51 | 43 | 42 | 31 | 56 | 50 | 61 | 54 |
| MIA @ IND | 49 | 62 | 59 | 46 | 43 | 31 | 63 | 53 | 63 | 54 |

Backtest cost of hedging: 11.42 -> 9.49 pts/game summed over Q1-Q10 (vs a base-rate forecaster). The bot column is the better expected score.

## Injury flags

Report 2026-12-07 18:30:00 ET. **new absence** = a regular who may sit (team stats include him; if he sits they overstate his team). **possible return** = a significant player who has been out (team stats exclude him; if he plays they understate his team). Players already out long-term are not listed: the stats reflect that. The model does NOT adjust for any of this. If the flagged outcome happens (the regular sits, or the absentee returns), consider skipping the listed questions for that game. Cells marked * below.

| game | team | player | status | flag | ppg | mpg | gp | gp_last10 | last_played | questions |
|---|---|---|---|---|---|---|---|---|---|---|
| BKN @ CHI | CHI | Josh Giddey | Questionable | new absence | 10.3 | 28.5 | 20 | 9 | 2026-12-03 | Q1 Q2 |
| CHA @ TOR | CHA | Coby White | Questionable | new absence | 17.4 | 23.6 | 13 | 10 | 2026-12-02 | Q1 |
| GSW @ NOP | GSW | Stephen Curry | Questionable | possible return | 27.8 | 26.3 | 10 | 1 | 2026-11-11 | Q1 Q8 Q10 Q9 |
| MIA @ IND | MIA | Giannis Antetokounmpo | Out | new absence | 28.4 | 32.4 | 20 | 9 | 2026-12-03 | Q1 Q2 Q8 Q10 |
| MIA @ IND | IND | Quenton Jackson | Out | new absence | 9.2 | 21.3 | 20 | 9 | 2026-12-02 | Q1 Q3 |

## Which questions use the model

| index | question | source | backtest pts/game | pts/game 2026-27 |
|---|---|---|---|---|
| Q1 | Will the home team win? | model | 3.70 | 3.01 |
| Q2 | Will 2+ players record a double-double? | model | 1.19 | 0.54 |
| Q3 | Will the home bench outscore the away bench? | model | 1.41 | 2.49 |
| Q4 | Will the home team commit more turnovers? | model | 1.98 | 1.64 |
| Q5 | Will the home team commit more team fouls? | model | 1.69 | 1.29 |
| Q6 | Will both teams lead at some point in the 4th quarter? | base rate | 0.07 | -0.16 |
| Q7 | Will both teams score 25+ in the 1st quarter? | model | 0.34 | 0.62 |
| Q8 | Will any player score 30+? | model | 0.54 | 0.11 |
| Q9 | Will any player make 5+ threes? | model | 0.55 | 0.29 |
| Q10 | Will any player on the losing team score 25+? | base rate | 0.82 | -1.27 |

## MIA @ IND, tip 2026-12-08T00:00:00Z

| question | question_text | probability | hedged | model_prob | base_rate | source | injury_risk |
|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 43 | 49 | 42.9 | 55.1 | model | * |
| Q2 | Will 2+ players record a double-double? | 73 | 62 | 73.1 | 50.3 | model | * |
| Q3 | Will the home bench outscore the away bench? | 68 | 59 | 67.6 | 50.9 | model | * |
| Q4 | Will the home team commit more turnovers? | 46 | 46 | 46.4 | 45.1 | model |  |
| Q5 | Will the home team commit more team fouls? | 43 | 43 | 42.7 | 43.4 | model |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 31 | 31 | 33.7 | 30.5 | base rate |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 66 | 63 | 66.3 | 59.3 | model |  |
| Q8 | Will any player score 30+? | 50 | 53 | 50.1 | 56.3 | model | * |
| Q9 | Will any player make 5+ threes? | 64 | 63 | 64.0 | 61.4 | model |  |
| Q10 | Will any player on the losing team score 25+? | 54 | 54 | 49.6 | 54.1 | base rate | * |

## CHA @ TOR, tip 2026-12-08T00:30:00Z

| question | question_text | probability | hedged | model_prob | base_rate | source | injury_risk |
|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 73 | 64 | 72.7 | 55.1 | model | * |
| Q2 | Will 2+ players record a double-double? | 39 | 45 | 39.1 | 50.3 | model |  |
| Q3 | Will the home bench outscore the away bench? | 53 | 52 | 53.3 | 50.9 | model |  |
| Q4 | Will the home team commit more turnovers? | 17 | 31 | 16.8 | 45.1 | model |  |
| Q5 | Will the home team commit more team fouls? | 52 | 48 | 52.0 | 43.4 | model |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 31 | 31 | 31.4 | 30.5 | base rate |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 40 | 50 | 40.3 | 59.3 | model |  |
| Q8 | Will any player score 30+? | 50 | 53 | 49.5 | 56.3 | model |  |
| Q9 | Will any player make 5+ threes? | 61 | 61 | 61.0 | 61.4 | model |  |
| Q10 | Will any player on the losing team score 25+? | 54 | 54 | 50.1 | 54.1 | base rate |  |

## BKN @ CHI, tip 2026-12-08T01:00:00Z

| question | question_text | probability | hedged | model_prob | base_rate | source | injury_risk |
|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 71 | 63 | 70.8 | 55.1 | model | * |
| Q2 | Will 2+ players record a double-double? | 35 | 43 | 34.9 | 50.3 | model | * |
| Q3 | Will the home bench outscore the away bench? | 76 | 63 | 75.8 | 50.9 | model |  |
| Q4 | Will the home team commit more turnovers? | 38 | 42 | 38.2 | 45.1 | model |  |
| Q5 | Will the home team commit more team fouls? | 37 | 40 | 36.6 | 43.4 | model |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 31 | 31 | 35.1 | 30.5 | base rate |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 58 | 59 | 58.0 | 59.3 | model |  |
| Q8 | Will any player score 30+? | 47 | 51 | 46.6 | 56.3 | model |  |
| Q9 | Will any player make 5+ threes? | 60 | 61 | 60.1 | 61.4 | model |  |
| Q10 | Will any player on the losing team score 25+? | 54 | 54 | 47.3 | 54.1 | base rate |  |

## GSW @ NOP, tip 2026-12-08T01:00:00Z

| question | question_text | probability | hedged | model_prob | base_rate | source | injury_risk |
|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 54 | 55 | 54.3 | 55.1 | model | * |
| Q2 | Will 2+ players record a double-double? | 35 | 43 | 34.8 | 50.3 | model |  |
| Q3 | Will the home bench outscore the away bench? | 51 | 51 | 50.9 | 50.9 | model |  |
| Q4 | Will the home team commit more turnovers? | 41 | 43 | 40.8 | 45.1 | model |  |
| Q5 | Will the home team commit more team fouls? | 41 | 42 | 41.5 | 43.4 | model |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 31 | 31 | 33.3 | 30.5 | base rate |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 53 | 56 | 52.7 | 59.3 | model |  |
| Q8 | Will any player score 30+? | 43 | 50 | 43.3 | 56.3 | model | * |
| Q9 | Will any player make 5+ threes? | 61 | 61 | 61.2 | 61.4 | model | * |
| Q10 | Will any player on the losing team score 25+? | 54 | 54 | 43.1 | 54.1 | base rate | * |
