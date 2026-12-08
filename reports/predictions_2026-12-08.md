# Predictions for 2026-12-08 (US date), calibrated simulator

Generated 2026-12-08 09:59 local. Injury report: 2026-12-07 20:45:00 ET. The simulator adjusts for every listed player's status. Per-question method chosen by the Phase 6 walk-forward backtest (reports/backtest.md).

## Bot entry (calibrated: submit as-is)

| game | Q1 | Q2 | Q3 | Q4 | Q5 | Q6 | Q7 | Q8 | Q9 | Q10 |
|---|---|---|---|---|---|---|---|---|---|---|
| BOS @ ATL | 48 | 54 | 35 | 37 | 49 | 30 | 50 | 42 | 66 | 56 |
| SAS @ MEM | 46 | 43 | 83 | 55 | 72 | 30 | 52 | 44 | 60 | 56 |

## Hand entry (hedged: keeps 50% of the bot's distance from the base rate)

| game | Q1 | Q2 | Q3 | Q4 | Q5 | Q6 | Q7 | Q8 | Q9 | Q10 |
|---|---|---|---|---|---|---|---|---|---|---|
| BOS @ ATL | 51 | 55 | 43 | 41 | 46 | 30 | 54 | 50 | 63 | 56 |
| SAS @ MEM | 50 | 49 | 67 | 50 | 58 | 30 | 55 | 51 | 60 | 56 |

## Re-run before tip?

These key players' status is still open. The simulator uses a play probability for them (Questionable ~55%, Doubtful ~15%); re-run once their status is final.

| game | team | player | status | ppg | mpg |
|---|---|---|---|---|---|
| SAS @ MEM | MEM | Ty Jerome | Questionable | 21.9 | 29.2 |
| SAS @ MEM | MEM | Cedric Coward | Questionable | 15.6 | 28.9 |
| SAS @ MEM | MEM | Jerami Grant | Questionable | 10.6 | 22.3 |

## Method per question

| question | question_text | method |
|---|---|---|
| Q1 | Will the home team win? | stack |
| Q2 | Will 2+ players record a double-double? | stack |
| Q3 | Will the home bench outscore the away bench? | stack |
| Q4 | Will the home team commit more turnovers? | interim |
| Q5 | Will the home team commit more team fouls? | interim |
| Q6 | Will both teams lead at some point in the 4th quarter? | base |
| Q7 | Will both teams score 25+ in the 1st quarter? | stack |
| Q8 | Will any player score 30+? | stack |
| Q9 | Will any player make 5+ threes? | interim |
| Q10 | Will any player on the losing team score 25+? | base |

## BOS @ ATL, tip 2026-12-09T00:00:00Z

| question | question_text | probability | hedged | method | sim_raw | interim | base_rate |
|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 48 | 51 | stack | 49.8 | 49.0 | 54.5 |
| Q2 | Will 2+ players record a double-double? | 54 | 55 | stack | 73.1 | 46.2 | 55.0 |
| Q3 | Will the home bench outscore the away bench? | 35 | 43 | stack | 18.4 | 47.8 | 50.7 |
| Q4 | Will the home team commit more turnovers? | 37 | 41 | interim | 41.8 | 37.3 | 45.1 |
| Q5 | Will the home team commit more team fouls? | 49 | 46 | interim | 52.6 | 48.7 | 44.3 |
| Q6 | Will both teams lead at some point in the 4th quarter? | 30 | 30 | base | 31.9 | 32.0 | 30.0 |
| Q7 | Will both teams score 25+ in the 1st quarter? | 50 | 54 | stack | 47.6 | 51.8 | 57.1 |
| Q8 | Will any player score 30+? | 42 | 50 | stack | 57.0 | 39.6 | 58.8 |
| Q9 | Will any player make 5+ threes? | 66 | 63 | interim | 71.9 | 65.6 | 60.6 |
| Q10 | Will any player on the losing team score 25+? | 56 | 56 | base | 57.4 | 40.8 | 55.8 |

## SAS @ MEM, tip 2026-12-09T02:30:00Z

| question | question_text | probability | hedged | method | sim_raw | interim | base_rate |
|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 46 | 50 | stack | 48.7 | 48.2 | 54.5 |
| Q2 | Will 2+ players record a double-double? | 43 | 49 | stack | 58.2 | 44.8 | 55.0 |
| Q3 | Will the home bench outscore the away bench? | 83 | 67 | stack | 86.1 | 81.2 | 50.7 |
| Q4 | Will the home team commit more turnovers? | 55 | 50 | interim | 57.6 | 54.8 | 45.1 |
| Q5 | Will the home team commit more team fouls? | 72 | 58 | interim | 64.5 | 72.1 | 44.3 |
| Q6 | Will both teams lead at some point in the 4th quarter? | 30 | 30 | base | 32.4 | 33.6 | 30.0 |
| Q7 | Will both teams score 25+ in the 1st quarter? | 52 | 55 | stack | 52.9 | 52.4 | 57.1 |
| Q8 | Will any player score 30+? | 44 | 51 | stack | 52.9 | 49.3 | 58.8 |
| Q9 | Will any player make 5+ threes? | 60 | 60 | interim | 54.8 | 59.9 | 60.6 |
| Q10 | Will any player on the losing team score 25+? | 56 | 56 | base | 49.3 | 48.2 | 55.8 |
