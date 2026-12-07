NBA Forecaster — project brief
Goal

Produce calibrated probabilities (1–99) for 10 fixed yes/no questions asked about every NBA game in The Forecasters Challenge (SportsPredict). Scoring is RBP = (crowd mean Brier − my Brier) × 100 × match multiplier. Brier is a proper scoring rule: the model must output honest, calibrated probabilities. Never shade or hedge outputs.

The 10 questions (settlement rules are exact — label data to match them)

# Question Settlement rule

Q1 Will the home team win? Final score incl. overtime
Q2 Will 2+ players record a double-double? 10+ in two of PTS, REB, AST, STL, BLK. Both teams count
Q3 Will the home bench outscore the away bench? Points by non-starters. Tie = No
Q4 Will the home team commit more turnovers? Team TOV in box score. Tie = No
Q5 Will the home team commit more team fouls? Personal fouls (PF), technicals excluded. Tie = No
Q6 Will both teams lead at some point in the 4th quarter? Play-by-play running score, start to end of Q4. Tie is not a lead. OT excluded
Q7 Will both teams score 25+ in the 1st quarter? Each team's Q1 score
Q8 Will any player score 30+? Box score PTS, both teams
Q9 Will any player make 5+ threes? Box score FG3M, both teams
Q10 Will any player on the losing team score 25+? Box score PTS, losing team (incl. OT result)

Grading notes from the official rules:

Overtime counts for every question except Q6 (4th quarter only) and Q7 (1st quarter only). So the model needs an OT probability: OT adds minutes, which raises Q2/Q8/Q9/Q10 chances.
For Q3/Q4/Q5 a tie is No, so an evenly matched question is BELOW 50%. Always model the tie probability explicitly.
Grades use the final box score 24h after the game. Void games are not scored.
Points per question = 100 × (crowd mean Brier, incl. mine − my Brier). An unanswered question scores 0.
Stack
Python 3.11+, virtualenv in .venv/
Data: nba_api (stats + live endpoints), nbainjuries (official injury reports), The Odds API (optional, key in .env as ODDS_API_KEY)
Storage: DuckDB at data/nba.duckdb
Libs: pandas, numpy, scipy, scikit-learn, duckdb, pytest, streamlit (UI only, Phase 10)
Schedule: fetched automatically from nba_api (today's/upcoming games). No manual game entry needed.
Layout
src/forecaster/
ingest/ # pull + cache raw data (box scores, pbp, injuries, odds)
labels/ # compute Q1–Q10 outcomes per historical game
features/ # team/player features, rest, injuries, referees
models/ # player projections, game simulator, market priors
evaluate/ # backtests, Brier, reliability curves
cli.py # entry point
app/ # Streamlit UI (calls src/forecaster only, no model logic)
tests/
data/raw/ # cached API responses — DO NOT READ unless asked
data/ # duckdb file
reports/ # generated outputs (md/csv/png)
Rules for working in this repo
Do not open or read files in data/raw/ or large CSVs unless I ask. Query DuckDB with small LIMITed queries instead.
stats.nba.com throttles: always cache responses to disk, sleep ~0.6–1s between calls, retry with backoff, and make every ingest job resumable/idempotent.
Never leak future information into features (features for a game use only data available before tip-off). Backtests are walk-forward by date.
Every model outputs probabilities clipped to [0.01, 0.99] and rounded to integers 1–99 for submission.
Keep functions small and tested. Add a pytest for every label function in labels/ using a hand-checked real game.
Secrets live in .env (gitignored). Never print keys.
When a settlement rule is ambiguous, implement the most literal reading and leave a # AMBIGUITY: comment.
Do one phase from PLAN.md at a time. Summarize what changed at the end; don't paste whole files back.
