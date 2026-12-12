# Predictions for 2026-12-08 (US date), model v2

Generated 2026-12-09 10:02 local. Injury report: 2026-12-08 21:00:00 ET. Model v2 tuned 2026-12-08T12:35:42 on 2024-25, 2025-26 (reports/backtest_v2.md). Q1 = market moneyline when posted; Q10 (and Q6 without a line) = current-season base rate. base_rate column and the hedge anchor = current-season rate.

## Bot entry (calibrated: submit as-is)

| game | Q1 | Q2 | Q3 | Q4 | Q5 | Q6 | Q7 | Q8 | Q9 | Q10 |
|---|---|---|---|---|---|---|---|---|---|---|
| BOS @ ATL | 36 | 53 | 36 | 37 | 49 | 31 | 49 | 42 | 66 | 52 |
| SAS @ MEM | 24 | 48 | 84 | 55 | 72 | 26 | 40 | 46 | 60 | 52 |

## Re-run before tip?

No key player is still Questionable or Doubtful.

## BOS @ ATL, tip 2026-12-09T00:00:00Z

Market: home ML 36.1%, home spread +5.5, total 224.5. mkt_props = standard props via NB/Poisson (shown, not used: no history to calibrate it yet); alt_check = alternate lines.

| question | question_text | probability | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 36 | market | 49.0 | 52.5 |  |  |
| Q2 | Will 2+ players record a double-double? | 53 | stack | 46.2 | 47.9 |  |  |
| Q3 | Will the home bench outscore the away bench? | 36 | stack | 47.8 | 50.0 |  |  |
| Q4 | Will the home team commit more turnovers? | 37 | interim | 37.3 | 46.1 |  |  |
| Q5 | Will the home team commit more team fouls? | 49 | interim | 48.7 | 44.0 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 31 | mkt | 32.0 | 29.0 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 49 | interim_total | 51.8 | 54.5 |  |  |
| Q8 | Will any player score 30+? | 42 | stack | 39.6 | 53.8 | 89.3 |  |
| Q9 | Will any player make 5+ threes? | 66 | interim | 65.6 | 59.4 | 97.4 |  |
| Q10 | Will any player on the losing team score 25+? | 52 | base_season | 40.8 | 52.3 | 77.1 |  |

## SAS @ MEM, tip 2026-12-09T02:30:00Z

Market: home ML 23.8%, home spread +9.5, total 217.5. mkt_props = standard props via NB/Poisson (shown, not used: no history to calibrate it yet); alt_check = alternate lines.

| question | question_text | probability | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 24 | market | 48.2 | 52.5 |  |  |
| Q2 | Will 2+ players record a double-double? | 48 | stack | 44.8 | 47.9 |  |  |
| Q3 | Will the home bench outscore the away bench? | 84 | stack | 81.2 | 50.0 |  |  |
| Q4 | Will the home team commit more turnovers? | 55 | interim | 54.8 | 46.1 |  |  |
| Q5 | Will the home team commit more team fouls? | 72 | interim | 72.1 | 44.0 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 26 | mkt | 33.6 | 29.0 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 40 | interim_total | 52.4 | 54.5 |  |  |
| Q8 | Will any player score 30+? | 46 | stack | 49.3 | 53.8 | 64.2 |  |
| Q9 | Will any player make 5+ threes? | 60 | interim | 59.9 | 59.4 | 39.4 |  |
| Q10 | Will any player on the losing team score 25+? | 52 | base_season | 48.2 | 52.3 | 44.0 |  |
