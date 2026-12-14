Build plan — NBA Forecaster

Run one phase per Claude Code session. Paste the prompt under each phase. Use /clear between phases. For bigger phases (4, 6), start with /plan and review the plan before letting it code.

Status: [ ] = to do, [x] = done

[x] Phase 0 — Project setup

Goal: working repo skeleton.

Read CLAUDE.md. Set up the project: create the folder layout from CLAUDE.md, a .venv, pyproject.toml with the listed libraries, .gitignore (ignore .venv/, .env, data/, reports/\*.png), an empty .env.example with ODDS_API_KEY=, and src/forecaster/cli.py with a placeholder python -m forecaster --help. Initialize git. Confirm pytest runs with one trivial passing test.

Done when: pytest passes and python -m forecaster --help works.

[x] Phase 1 — Historical data ingestion (all four seasons 2023-24 to 2026-27 loaded and validated 2026-12-08: 4,015 games)

Goal: the current season first (2026-27 to date, it matters most for rosters and form), then 2025-26, 2024-25, 2023-24 for structural base rates. Regular season only.

Read CLAUDE.md. Build ingest/ jobs using nba_api that load into DuckDB. Load 2026-27 first, then go backwards one season at a time.

games — game_id, date, season, home/away team ids, final score, number of OT periods, home/away rest days (computed from the schedule), back-to-back flags.
player_box — one row per player per game: team, starter flag (START_POSITION not blank), MIN (as decimal minutes), PTS, REB, OREB, DREB, AST, STL, BLK, TOV, PF, FGM, FGA, FG3M, FG3A, FTM, FTA, PLUS_MINUS. Include players with 0 minutes / DNP flagged as such.
team_box — team totals per game (TOV incl. team turnovers, PF, FGA, FTA, OREB) plus points per quarter and per OT period, and starter vs bench points (computed from player_box).
game_meta — from the box score summary endpoint: referee crew (names/ids), inactive players per team, attendance, lead changes, times tied.
pbp — play-by-play: period, clock (seconds remaining), event type, running home/away score. From it, derive a quarter_states table: score at the start and end of each quarter, whether each team led at any point in Q4 (tie is not a lead), max lead each team had in Q4. Cache every raw response under data/raw/, throttle requests (~0.6–1s), retry with backoff, and skip games already loaded so jobs can resume. CLI: python -m forecaster ingest --season 2026-27 [--tables ...]. Start with 20 games, check the schema and show row counts and one sample game, then load the rest. Validate: team PTS = sum of player PTS, quarter points sum to the final score, and the last pbp score matches the final.

Done when: validation checks pass for every game, row counts look right (~1,230 games per full season), and a re-run loads nothing new.

[x] Phase 1b — Historical closing lines (done 2026-12-08 as far as free data allows: Mendeley moneylines -> closing_lines, 3,435 games; no spreads/totals)

nba_api has no betting lines. Without the historical spread and total we can't learn "Q6 probability given the spread" or measure how much better than the market we are. Options, cheapest first: a public historical NBA odds dataset (CSV) that I download and drop in data/external/; The Odds API historical endpoint (paid). Prompt once I have the file:

Read CLAUDE.md. Load data/external/<file> into a closing_lines table (game_id, closing spread, total, home moneyline), matching games by date + teams. Report the match rate and list unmatched games.

[x] Phase 2 — Labels and base rates (rebuilt 2026-12-08 on all four seasons)

Goal: know the historical "yes" rate for every question before modeling anything.

Read CLAUDE.md. In labels/, write one function per question (Q1–Q10) that computes the outcome for a game from DuckDB, following the settlement rules in CLAUDE.md exactly. Store results in a labels table (game_id, q1..q10 as 0/1). Write a pytest for each label using one real game whose box score I can check by hand. Then generate reports/base_rates.md with: yes-rate per question per season, tie rates for Q3/Q4/Q5, OT rate, Q6 rate bucketed by margin at the start of Q4 (and by closing spread if Phase 1b is done), Q7 rate bucketed by closing total, Q2 broken down by how many double-doubles each game had, Q10 split by home win vs away win, home-vs-away difference in fouls and turnovers, and the correlation matrix between Q1–Q10. Also rank teams in 2026-27 by bench points, TOV, PF and Q1 points so I can see which matchups are lopsided.

Done when: all label tests pass and the base rates report exists. (Paste the report into chat with me for a sanity check.)

[~] Phase 3 — Features (team-level done 2026-12-07: `python -m forecaster features`, leakage test passes; player-level features still to do)

Goal: pre-game features with no future leakage.

Read CLAUDE.md. In features/, build a function build_features(game_id) that uses only data before that game's date: team offensive/defensive rating and pace (rolling last 10 and season-to-date), bench points per game, TOV%, opponent TOV% forced, PF per game, opponent FTA rate, Q1 points scored/allowed, rest days and back-to-back flags, home/away. Player-level: rolling minutes, per-minute PTS/REB/AST/FG3M/FG3A, double-double rate. Add a leakage test that fails if any feature uses data on or after the game date. Store in a features table.

Done when: features exist for every game and the leakage test passes.

[x] Phase 4 — Player projections + game simulator (done 2026-12-08: `fit-sim`, `simulate`, `sim-check`; reports/sim_check.md)

Goal: one Monte Carlo engine that outputs all 10 probabilities jointly.

Read CLAUDE.md. /plan first. Build:

models/players.py — for each player expected to play: projected minutes and negative-binomial distributions for PTS, REB, AST, STL, BLK, FG3M scaled by minutes, pace and opponent.
models/simulator.py — simulate N games (default 20,000) at quarter level: team quarter scores consistent with player totals, bench vs starter split, team TOV and PF counts, and a score-margin path through Q4 sampled finely enough (e.g. per possession or per 30 seconds) to evaluate Q6. Late-game intentional fouling should raise the trailing team's PF.
Each simulated game produces Q1–Q10 outcomes; probabilities are the means. Expose simulate(home, away, date, injuries=None) -> dict[q -> prob]. Run it on 5 past games and show predicted vs actual.

Done when: the simulator runs in under ~10 seconds per game and outputs look sensible against base rates.

[~] Phase 5 — Market priors (2026-12-08 late: model v2 uses the market for Q1/Q6, total in Q7, standard props shown + logged; props calibrator after ~3 weeks. Earlier: reworked 2026-12-08 for the Odds API FREE tier: Q1 lines free from nba_api live odds and checked live; props need ODDS_API_KEY in .env; Q1 blend weight from the Mendeley closing-odds CSV still to do. Details in TODO.md)

Goal: use sportsbook prices where they exist.

Read CLAUDE.md. Add ingest/odds.py using The Odds API: moneyline, spread, total, 1st-quarter totals, and player props player_points_alternate, player_threes_alternate and double-double props when available. Use the per-event endpoint for props, request only markets we use, and log credits used per call. Convert odds to no-vig probabilities. Add models/market.py that maps these to Q1, Q2, Q7, Q8, Q9 (union over players: 1 − Π(1 − p_i)). Cache everything.

Done when: for one upcoming game I can see market-implied probabilities next to simulator probabilities.

[x] Phase 6 — Backtest + calibration (done 2026-12-08: `backtest`; reports/backtest.md, models/calibration.json; market blend waits for Phase 5 data)

Goal: prove the model is calibrated and better than base rates.

Read CLAUDE.md. /plan first. Build a walk-forward backtest over 2025-26: for each game date, fit/refresh using only prior data, predict Q1–Q10, and score. Report per question: Brier score, Brier of the base-rate baseline, Brier skill score, and a reliability curve (save PNG to reports/). Fit per-question calibration (isotonic or Platt, chosen by backtest) and, where market data exists, learn a blend weight between simulator and market. Write reports/backtest.md.

Done when: every question beats or matches its base-rate baseline, and reliability curves are near the diagonal.

[x] Phase 7 — Daily run command (done 2026-12-08: `predict --date D --hedge` uses the calibrated simulator by default; `--model interim` for the old path)

Goal: one command on game day.

Read CLAUDE.md. Add python -m forecaster predict --date YYYY-MM-DD that: fetches the day's schedule, the latest official injury report, and (if a key exists) odds; runs the calibrated model for each game; and writes reports/predictions_YYYY-MM-DD.csv and .md with columns: game, question number, question text, probability (integer 1–99), model vs market breakdown. Flag games where a key player's status is Questionable so I know to re-run closer to tip-off.

Done when: one command produces a clean prediction table I can bring into chat to submit.

[~] Phase 8 — Crowd tracking and learning (code done 2026-12-08: `import-results file.csv`; needs settled results)

Goal: learn where the crowd is wrong.

Read CLAUDE.md. Add a results table and python -m forecaster import-results path.csv that loads my settled results (market question, my probability, crowd_value, result, rbp, match multiplier). Generate reports/crowd_analysis.md: average RBP per question, crowd calibration per question, and questions where the crowd is consistently over- or under-confident.

Done when: after a few weeks of results, the report shows which questions earn the most RBP.

[x] Phase 9 — Blind replay ("time machine") test (done 2026-12-08: `replay --game-id/--date`, `replay --summary START END`)

Goal: pretend it's the morning of a past game, predict it blind, then compare with what actually happened.

Read CLAUDE.md. Add an --as-of mode to the prediction pipeline: python -m forecaster replay --game-id <id> (or --date YYYY-MM-DD for every game that day). The model must see ONLY what was knowable before tip-off:

features, player rates and team stats built from games strictly before that date;
model and calibration fitted only on data before that date (refit or load a snapshot);
injuries from the official injury report as it stood ~1 hour before tip (via nbainjuries), NOT the post-game inactive list (that would leak who actually sat);
closing lines only if Phase 1b data exists (closing lines are known at tip, so that is fair). Add a hard guard: if any query touches a row dated on or after the game date, raise an error. Write a test that proves the guard works. For each game, output: question, my probability, actual result (Yes/No), my Brier, and the Brier a "naive crowd" would have scored. Use two naive crowds: always 50, and the historical base rate. Also show estimated points = 100 × (naive crowd Brier − my Brier). Save to reports/replay\_<date>.md. Then run it on every game from 2026-11-01 to yesterday and summarize: total estimated points per question, best and worst questions, and the 5 biggest misses with an explanation of why the model was wrong.

Done when: the leakage-guard test passes and the replay summary exists. Bring the summary to chat for review.

[x] Phase 10 — Rudimentary UI (Streamlit) (done 2026-12-08: `streamlit run app/streamlit_app.py`)

Goal: a simple local web page instead of the terminal.

Read CLAUDE.md. Add a Streamlit app at app/streamlit_app.py, run with streamlit run app/streamlit_app.py. Keep it plain: built-in Streamlit widgets only, no custom styling. Three pages in a sidebar:

Today — date picker (default today in Asia/Manila time), button "Refresh data" (pulls schedule, injuries, odds), then one expandable card per game showing the 10 questions with my probability (integer 1–99), a model-vs-market column when available, and a warning badge for Questionable players. A "Copy as table" button that outputs plain text I can paste into chat for submission.
Replay — pick any past date or game, run the Phase 9 blind replay, and show the prediction next to the actual result with green (beat naive crowd) / red (lost) per question, plus the game's total estimated points.
Performance — Brier per question over time (line chart), reliability curve per question, and, once Phase 8 data exists, my real RBP vs the real crowd by question. The UI only calls functions that already exist in src/forecaster/; no model logic inside the app file.

Done when: all three pages work against local data.

[~] Phase 11 — Shadow week, then go live (2026-12-08: going live directly; the first live week is the review week)

Goal: trust the model on real upcoming games before betting the leaderboard on it.

No new code. For about one week, run Today each game day, save the predictions, and compare them after the games against both actual results and the real crowd (the crowd values appear in the plugin after a market closes). Submit only on questions where the replay showed a consistent edge. Once the shadow week matches the replay's estimated edge, submit everything.

How submission works

Claude Code does not submit. Bring the Phase 7 prediction table into the Claude chat that has the Forecasters Challenge plugin connected, and submit from there after reviewing it.

[~] Phase 12 — Shadow columns + weekly review (built 2026-12-14; first review reports/review_2026-12-14.md)

Goal: test candidate method changes on live slates before submitting them.

Shadow columns (models/shadow.py) are logged next to the live entries and never submitted: q9_hybrid, q8_w30, q8_w70, q10_roll60, ina_b12, ina_b16. `review [--date D] [--backfill]` scores LeBot (submitted), Ina (generated), the current method and every shadow against the real crowd (crowd Brier = brier_score + rbp / 100 from the results export) -> reports/review_<date>.md/.csv. Each slate is matched to the logged pre-tip snapshot that reproduces the submitted LeBot values; --backfill re-creates q9_hybrid for slates with logged threes props. Promotion rule (>= 100 live forecasts, interval or backtest, no other change that week, one per question) is in evaluate/review.py. Method changes go in models/method_changes.csv.
