# TODO — handoff notes

Read this together with CLAUDE.md and PLAN.md at the start of a session.

## Status (2026-12-07, ~23:00)

- **Phase 1 done** for 2026-27 (all games through 2 days ago) and 2025-26 (1,225 games). All 9 validation checks pass.
- **Phase 2 done.** The `labels` table has 1,839 games, `reports/base_rates.md` has been generated, and 33 tests pass.
- The download was **stopped on purpose** so we can build predictions first. 2024-25 is partial (286 games, early season only); 2023-24 isn't loaded.

## Deferred: load the older seasons (when there's time, ~1.5–2 h)

```
.venv/Scripts/python.exe -m forecaster ingest --season 2024-25 2023-24
.venv/Scripts/python.exe -m forecaster validate
.venv/Scripts/python.exe -m forecaster base-rates
```
The load resumes where it stopped. DuckDB allows one writer, so don't run anything else against data/nba.duckdb while it loads. To pick up new 2026-27 games, run `ingest --season 2026-27`; it only loads what's new.

## Data quirks found in Phase 1 (handled in code)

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
