# Predictions for 2026-12-08 (US date), model v2

Generated 2026-12-08 13:30 local. Injury report: 2026-12-08 00:30:00 ET. Model v2 tuned 2026-12-08T12:35:42 on 2024-25, 2025-26 (reports/backtest_v2.md). Q1 = market moneyline when posted; Q10 (and Q6 without a line) = current-season base rate. base_rate column and the hedge anchor = current-season rate.

## Bot entry (calibrated: submit as-is)

| game | Q1 | Q2 | Q3 | Q4 | Q5 | Q6 | Q7 | Q8 | Q9 | Q10 |
|---|---|---|---|---|---|---|---|---|---|---|
| BOS @ ATL | 35 | 53 | 36 | 37 | 49 | 31 | 40 | 42 | 66 | 52 |
| SAS @ MEM | 25 | 44 | 82 | 55 | 72 | 26 | 43 | 43 | 60 | 52 |

## Hand entry (hedged: keeps 50% of the bot's distance from the base rate)

| game | Q1 | Q2 | Q3 | Q4 | Q5 | Q6 | Q7 | Q8 | Q9 | Q10 |
|---|---|---|---|---|---|---|---|---|---|---|
| BOS @ ATL | 44 | 50 | 43 | 42 | 46 | 30 | 47 | 48 | 62 | 52 |
| SAS @ MEM | 39 | 46 | 66 | 50 | 58 | 28 | 49 | 48 | 60 | 52 |

## Re-run before tip?

Still open: run `predict --late` closer to tip (re-pulls the report and the lines).

| game | team | player | status | ppg | mpg |
|---|---|---|---|---|---|
| SAS @ MEM | MEM | Ty Jerome | Questionable | 21.9 | 29.2 |
| SAS @ MEM | MEM | Cedric Coward | Questionable | 15.6 | 28.9 |
| SAS @ MEM | MEM | Jerami Grant | Questionable | 10.6 | 22.3 |

## BOS @ ATL, tip 2026-12-09T00:00:00Z

Market: home ML 35.1%, home spread +5.5, total 216.5. mkt_props = standard props via NB/Poisson (shown, not used: no history to calibrate it yet); alt_check = alternate lines.

| question | question_text | probability | hedged | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 35 | 44 | market | 49.0 | 52.5 |  |  |
| Q2 | Will 2+ players record a double-double? | 53 | 50 | stack | 46.2 | 47.9 |  |  |
| Q3 | Will the home bench outscore the away bench? | 36 | 43 | stack | 47.8 | 50.0 |  |  |
| Q4 | Will the home team commit more turnovers? | 37 | 42 | interim | 37.3 | 46.1 |  |  |
| Q5 | Will the home team commit more team fouls? | 49 | 46 | interim | 48.7 | 44.0 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 31 | 30 | mkt | 32.0 | 29.0 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 40 | 47 | interim_total | 51.8 | 54.5 |  |  |
| Q8 | Will any player score 30+? | 42 | 48 | stack | 39.6 | 53.8 | 52.5 |  |
| Q9 | Will any player make 5+ threes? | 66 | 62 | interim | 65.6 | 59.4 | 68.7 |  |
| Q10 | Will any player on the losing team score 25+? | 52 | 52 | base_season | 40.8 | 52.3 | 57.8 |  |

## SAS @ MEM, tip 2026-12-09T02:30:00Z

Market: home ML 25.2%, home spread +8.0, total 219.5. mkt_props = standard props via NB/Poisson (shown, not used: no history to calibrate it yet); alt_check = alternate lines.

| question | question_text | probability | hedged | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 25 | 39 | market | 48.2 | 52.5 |  |  |
| Q2 | Will 2+ players record a double-double? | 44 | 46 | stack | 44.8 | 47.9 |  |  |
| Q3 | Will the home bench outscore the away bench? | 82 | 66 | stack | 81.2 | 50.0 |  |  |
| Q4 | Will the home team commit more turnovers? | 55 | 50 | interim | 54.8 | 46.1 |  |  |
| Q5 | Will the home team commit more team fouls? | 72 | 58 | interim | 72.1 | 44.0 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 26 | 28 | mkt | 33.6 | 29.0 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 43 | 49 | interim_total | 52.4 | 54.5 |  |  |
| Q8 | Will any player score 30+? | 43 | 48 | stack | 49.3 | 53.8 | 62.7 |  |
| Q9 | Will any player make 5+ threes? | 60 | 60 | interim | 59.9 | 59.4 | 40.8 |  |
| Q10 | Will any player on the losing team score 25+? | 52 | 52 | base_season | 48.2 | 52.3 | 46.7 |  |
