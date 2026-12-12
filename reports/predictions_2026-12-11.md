# Predictions for 2026-12-11 (US date), model v2

Generated 2026-12-12 08:31 local. Injury report: 2026-12-11 19:30:00 ET. Model v2 tuned 2026-12-08T12:35:42 on 2024-25, 2025-26 (reports/backtest_v2.md). Q1 = market moneyline when posted; Q10 (and Q6 without a line) = current-season base rate; Q8 = mean(model, standard props) when props exist. Games that had tipped were not re-priced.

- 0062600001: moneyline from a cached Odds API h2h pull (not in the free feed)
- Q8 base rate the model uses: 53.7% (current-season, shrunk); actual 2026-27 Yes rate 52.8% over 354 games; last season 56.9% (1225).

## LeBot (bot entry: honest v2, submit as-is)

| game | Q1 | Q2 | Q3 | Q4 | Q5 | Q6 | Q7 | Q8 | Q9 | Q10 |
|---|---|---|---|---|---|---|---|---|---|---|
| SAS @ BOS | 44 | 50 | 76 | 46 | 61 | 35 | 30 | 64 | 67 | 51 |

## Ina (hand entry: bold-selective)

1.4x further from 50 in log-odds (clipped 3-97) on Q1/Q3/Q4/Q5/Q7; LeBot on Q2/Q8/Q9; current-season base rate on Q6/Q10. (The old hedged entry is in the CSV only.)

| game | Q1 | Q2 | Q3 | Q4 | Q5 | Q6 | Q7 | Q8 | Q9 | Q10 |
|---|---|---|---|---|---|---|---|---|---|---|
| SAS @ BOS | 42 | 50 | 83 | 45 | 66 | 30 | 24 | 64 | 67 | 51 |

## Re-run before tip?

No key player is still Questionable or Doubtful.

## SAS @ BOS, tip 2026-12-12T01:00:00Z (Sat 09:00 Manila) (NEUTRAL SITE), priced 08:31

Market: home ML 43.9%, total 213.8. model = v2 before the Q8 props blend; mkt_props = standard props via NB/Poisson (used for Q8 only); alt_check = alternate lines.

| question | question_text | LeBot | Ina | model | method | interim | base_rate | mkt_props | alt_check |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | Will the home team win? | 44 | 42 | 43.9 | market | 48.8 | 52.1 |  |  |
| Q2 | Will 2+ players record a double-double? | 50 | 50 | 49.8 | stack | 40.6 | 47.9 |  |  |
| Q3 | Will the home bench outscore the away bench? | 76 | 83 | 75.9 | stack | 70.7 | 49.6 |  |  |
| Q4 | Will the home team commit more turnovers? | 46 | 45 | 46.2 | interim | 46.2 | 46.6 |  |  |
| Q5 | Will the home team commit more team fouls? | 61 | 66 | 61.4 | interim | 61.4 | 45.1 |  |  |
| Q6 | Will both teams lead at some point in the 4th quarter? | 35 | 30 | 35.4 | mkt | 34.6 | 29.5 |  |  |
| Q7 | Will both teams score 25+ in the 1st quarter? | 30 | 24 | 30.4 | interim_total | 42.1 | 54.2 |  |  |
| Q8 | Will any player score 30+? | 64 | 64 | 55.6 | stack+props | 53.4 | 53.7 | 72.5 |  |
| Q9 | Will any player make 5+ threes? | 67 | 67 | 66.9 | interim | 66.9 | 59.8 | 57.6 |  |
| Q10 | Will any player on the losing team score 25+? | 51 | 51 | 51.4 | base_season | 46.3 | 51.4 | 72.8 |  |
