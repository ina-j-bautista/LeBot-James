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
