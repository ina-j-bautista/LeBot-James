# TODO — handoff notes

Read this together with CLAUDE.md and PLAN.md at the start of a session.

## Status (2026-12-08, morning)

- **All four seasons loaded** (2023-24, 2024-25, 2025-26, 2026-27 to date): 4,015 games, all 9 validation checks pass. Labels, features and reports/base_rates.md rebuilt.
- To pick up new 2026-27 games: `ingest --season 2026-27` (loads only what's new). DuckDB allows one writer: don't run anything else against data/nba.duckdb while it loads.
- **Regime shift to know about:** Q2 (2+ double-doubles) is ~59% in 2023-25 but ~48% in 2025-27, and Q8 (30+ scorer) fell from 63% to 53%. League totals per game are flat; starters play ~1 min less and teams use more players. Anything fitted on old seasons must not carry their base rates into the present.

## Phase 4: simulator (done 2026-12-08)

- `models/players.py` (roster, p_play, minutes, start prob, shrunk per-minute rates; injury status overrides), `models/simulator.py` (possession-level, vectorized), `models/game.py` (`simulate(con, home, away, date, injuries)`), `models/fit_sim.py`, `evaluate/sim_check.py`.
- Commands: `fit-sim` (parameters -> models/sim_params.json, fitted on 2023-24/2024-25 only), `simulate --home IND --away MIA --date 2026-12-07 --out "Giannis Antetokounmpo"`, `sim-check` (reports/sim_check.md).
- Speed: ~2 s per game at 20,000 sims.
- Fitted structure: no extra efficiency shock needed (possession noise + matchup uncertainty already give the margin sd of 14.6); rubber band 0.0015; team TOV and PF are UNDER-dispersed (var/mean 0.97 and 0.77), modeled as binomial; injury impact 0.21 pts per unit of availability_shift (se 0.11).
- p_tie3/p_tie2 are pinned at caps (0.57/0.72): effective parameters soaking up end-game tie dynamics, not real shooting rates. Simulated OT 4.3% vs 4.8% actual.
- sim-check (150 games, 2026-27): beats the base rate on 8/10 questions, +8.4 pts/game summed (interim +9.0). Uncalibrated biases: Q2 predicted 61% vs 47% actual, Q9 65% vs 59% (player-level dispersion fitted in the high-Q2 era). Phase 6 calibrates.

## Daily workflow (from 2026-12-08)

```
.venv\Scripts\python.exe -m forecaster ingest --season 2026-27
.venv\Scripts\python.exe -m forecaster predict --date <US date> --hedge     # calibrated simulator
```
Or `streamlit run app/streamlit_app.py` -> Today -> Refresh data. Re-run within ~1 h of tip if the report lists key players as still Questionable/Doubtful. Bring reports/predictions_<date>.md to the claude.ai chat with the Forecasters Challenge plugin to submit.

Open items: Phase 5 live check (needs ODDS_API_KEY; see docs/odds_api_brief.md), Phase 8 needs settled results (`import-results`), Phase 11 shadow week. Re-run `backtest` (it only simulates new games) every week or two so calibration keeps up with 2026-27.

## Phase 6: backtest + calibration (done 2026-12-08)

- `python -m forecaster backtest` simulates every eligible game from 2025-11-05 (1,362 games, ~0.9 s each, injury report at 17:00 ET), stores raw probabilities in `sim_backtest` (resumable, keyed by a hash of the sim parameters), then fits calibrators walk-forward (14-day blocks, 300-game warm-up) and picks one method per question. `--skip-sims` re-evaluates only.
- Chosen (998 scored games): Q1/Q2/Q3/Q7/Q8 stack (simulator + interim), Q4/Q5/Q9 interim, Q6/Q10 base rate. Total ~14.7 pts/game vs a base-rate crowd.
- Q10: every method beats the base rate in 2025-26 (stack +1.7) but loses in 2026-27 (-1.2 over 257 games), so the both-seasons rule keeps the base rate. Revisit as 2026-27 grows.
- Not done: market blend weight (needs historical lines, Phase 1b/5).
- nbainjuries can hang on a download; `_with_timeout` (60 s) skips to the previous report. Fired on 4 dates in the backtest.

## Data quirks found in Phase 1 (handled in code)

- **Stale pbp scores:** some non-scoring events (instant replay, end of period) carry an older, lower score, e.g. 0022301202's replay event after Hield's buzzer-beater. `parse_pbp` ignores a lower score on a non-scoring event; made shots and free throws always update it. 17 games were re-parsed; no Q6 label changed.

- **Empty summaries:** for some games (0022500259/260/261) the NBA summary endpoint returns an all-null shell, in both V3 and V2. Fallback: quarter scores come from the pbp, and team TOV comes from the LeagueGameLog (`games.home_tov/away_tov`). `game_meta` (refs, inactives, attendance) is skipped for those games.
- **Team turnovers:** these appear only in the summary (`turnoversTotal`) and the LeagueGameLog. They are NOT in the pbp or the box-score team line, which both hold the player total only. The `team_tov_eq_gamelog` check confirms that the two sources agree.
- **Bad pbp score:** the NBA's pbp for 0022500232 has no running score after halftime. It's listed in `validate.KNOWN_ISSUES`, and its Q6 label is NULL (`pbp_reaches_regulation_score` guard).
- **Q1/Q2 boundary:** for 0022600009, a few points are credited to Q1 in the summary but Q2 in the pbp, or vice versa. Q7 uses the summary's Q1, so labels aren't affected.

## Settlement decisions (marked `# AMBIGUITY:` in code)

- **Q4:** team TOV includes team turnovers.
- **Q6:** a team ahead at the start of Q4 counts as having led in Q4. A tie is never a lead. OT is excluded.

## Phase 3 status (2026-12-07, late)

- **Team-level features done.** `python -m forecaster features` rebuilds the `features` table (1,839 games, 153 columns, about 2 s). Code: `features/team.py` (computation) and `features/build.py` (API).
- Column naming: `h_`/`a_` + metric + `_std` (season to date) or `_l10` (last 10 games, same season). Metrics: off/def/net rtg, pace, pts/opp_pts, margin, win, tov, opp_tov, tov_pct, opp_tov_pct, pf, opp_pf, pf48, opp_pf48, fta_rate, opp_fta_rate, bench_pts, opp_bench_pts, q1_pts, opp_q1_pts, fg3m/fg3a (+opp), n_dd (+opp), has30/has25/has5_3 (+opp) = share of games where the team had a 30+/25+ scorer or a player with 5+ threes, ot. Also gp, last_date, rest_days, b2b.
- Season-to-date windows reset each season, so a team's first game is NaN and its first ~5 games are noisy. The interim model should filter on gp>=5 or shrink toward league means.
- For upcoming games, `features_for_matchups(con, df)` takes game_id, game_date, season, home_team_id and away_team_id. It goes through the same code path as played games (tested). Rest days come from the full `games` schedule. It warns if a team has played games without a loaded box score.
- **Before predicting, run `ingest --season 2026-27`**: the 2026-12-06 games aren't loaded yet.
- Quick signal check (one crude feature per question, gp>=5, AUC): Q1 .73, Q2 .63, Q3 .63, Q4 .66, Q5 .64, Q6 .55, Q7 .56, Q8 .60, Q9 .58, Q10 .59.
- Still to do in Phase 3: player-level features (rolling minutes, per-minute PTS/REB/AST/FG3M/FG3A, DD rate).

## Interim model (built 2026-12-07, late)

- `models/interim.py`: one L2 logistic regression per question on matchup composites (e.g. home bench for + away bench allowed). Team stats are shrunk toward the league average with k=20 pseudo-games, chosen by a walk-forward sweep. Without shrinkage, early-season |net rating| gaps are exaggerated and Q2/Q10 come out too low.
- `python -m forecaster backtest-interim` writes reports/interim_backtest.md/.csv. It runs walk-forward from 2025-12-01, refit weekly. In points per game vs the always-base-rate forecaster (full window / 2026-27): Q1 3.7/3.0, Q2 1.2/0.3, Q3 1.4/2.6, Q4 2.0/1.7, Q5 1.7/1.3, Q6 0.1/-0.1, Q7 0.4/0.7, Q8 0.6/0.3, Q9 0.6/0.3, Q10 0.9/-1.1.
- Rule: a question uses the model only if it beats the base rate in BOTH windows. Today that means **Q6 and Q10 submit the base rate**.
- Known: Q2 and Q5 are somewhat overconfident at the extremes (reliability tables in the report). Fix in Phase 6 calibration.
- Not modeled: injuries, lineups, market lines. Check the injury report by hand: a star ruled out moves Q1/Q8/Q10 a lot.

### Morning run (Manila 2026-12-08; tips 8:00 / 8:30 / 9:00 Manila = 7:00 / 7:30 / 8:00 pm ET)

```
.venv\Scripts\python.exe -m forecaster ingest --season 2026-27              # ~1 min, loads the Dec 6 games
.venv\Scripts\python.exe -m forecaster predict --date 2026-12-07 --hedge    # ~30 s
```
`predict` rebuilds labels and features, reruns the backtest, fetches the scoreboard and the latest official injury report, and writes reports/predictions_2026-12-07.md/.csv with:
- the **bot entry**: calibrated, submit as-is
- the **hand entry**: `--hedge` keeps 50% of the bot's distance from the base rate; in the backtest that's 9.5 vs 11.4 pts/game summed
- **injury flags**: new absences / possible returns the model can't see, with the questions they affect (marked * per game)

Claude Code can't submit. Bring the .md into the claude.ai chat that has the Forecasters Challenge plugin.

## Next (agreed plan)

1. **Phase 3 (next session): team-level features first.** Build these before player-level features, with the leakage test. Player features (rolling minutes, per-minute rates, DD rate) are a second pass.
2. **Interim model (the session after):** one simple model per question on the Phase 3 team features. Walk-forward check on 2025-26/2026-27 against the base rates. Fetch the day's schedule and output 1–99 probabilities. Details below.
3. **Later:** load 2024-25/2023-24, then Phase 4 (simulator), then the full Phase 6 calibration.

- **Optional for Phase 2:** add a second hand-checked real game to tests/test_labels.py, ideally an OT game with an away win.
- **The user wants predictions for upcoming games on the morning of 2026-12-08.** Plan: a quick interim model, as described below, before the full Phases 3/4/7.
  - Start from the base rates.
  - Adjust them using the teams' 2026-27 stats before the game: bench points, TOV, PF, Q1 points for and against, and net rating for Q1/Q6/Q10.
  - Run a walk-forward check over 2026-27 to see which questions beat the plain base rate.
  - Output integers 1–99 for the day's games.
  - Submit only on the questions where the check shows an edge.
