# TODO — handoff notes

Read this together with CLAUDE.md and PLAN.md at the start of a session.

## Ina bold rules (2026-12-19, user)

- Ina: 1.4x log-odds on Q3, 1.2x on Q4 (clip 3-97); Q6 = base rate; Q1/Q2/Q5/Q7/Q8/Q9/Q10 = LeBot. No push on any question when the game has a Questionable/Doubtful key player (20+ min or 12+ ppg), or when there is no injury report. Logged as `no_push`; `injuries.open_key_players` applies the rule (wider than the "re-run before tip" list).
- LeBot Q2/Q3 slope check (scripts/slope_q2_q3.py -> reports/slope_q2_q3.md): best factor ~1 on both, no out-of-sample gain. LeBot unchanged. The same report shows 1.4x on Q2 losing in both seasons, so the user dropped the Q2 push the same day.

## q10_game shadow (2026-12-19, user)

- New shadow `q10_game` = simulator P(losing team's top scorer has 25+), logged every game from 2026-12-19, never submitted. LeBot and Ina Q10 stay at the current-season base rate. No backfill for earlier slates.
- Backtest (`backtest-q10` -> reports/backtest_q10_game.md; run `backtest` first to simulate new games): 1,465 games, Brier 0.2514 vs 0.2506 for the base rate, diff -0.0008 (95% CI -0.0058 to +0.0042). **Not a win**, so `backtest_agrees=False`, and `needs_backtest=True` blocks promotion whatever the live result.
- It runs high: mean 60% vs 53% actual. Diagnostic only, chosen after seeing the result: a walk-forward intercept shift gave +0.0071 in 2025-26 but -0.0061 in 2026-27.

## Q5 changes (2026-12-17, user)

- Ina Q5 = LeBot Q5: the 1.4x push is off for Q5 (still on Q1/Q3/Q4/Q7). On 54 settled Q5 forecasts the push cost 44.8 points vs no push.
- New shadow `q5_shift` = LeBot Q5 +0.5 in log-odds, logged every game, never submitted. The box scores do not back it yet: see the Yes rates from `labels.q5`.

## HANDOFF (2026-12-15, ~00:15 Manila) — Phase 8 import + Phase 12 review

- `import-results data/external/lebot_results_all_2026-12-14.csv --replace`: 340 LeBot rows (34 games, US 2026-12-07 to 12-13), RBP total 310.21. The export has tip_utc + full team names; crowd.normalize maps them to the US (ET) date and "AWY @ HOM". Only the LeBot entry is exported, so Ina is scored from the generated `ina` column.
- `review --date 2026-12-14 --backfill` -> reports/review_2026-12-14.md/.csv. Sources: the run snapshot that reproduces the submission (12-12 is runs/231606, not the predictions file, which is the later Q9-blend re-run). 12-07 is pre-v2: only q10_roll60 backfills there. Ina on 12-08 is recomputed (no ina column then). q9_hybrid backfilled for 12-12/12-13 only (threes props logged) into reports/shadow_backfill/.
- Result: no shadow near the 100-forecast threshold, nothing promoted, no submitted method changed. Q8 −50.8 = 12-07 v1 model (−32.9) + 12-08 pre-blend (−23.1) + 12-13 (−36.6); the current 50% blend is +13.1 over its 30 forecasts. On 12-13 props were BELOW the model on 5/6 games, so q8_w70 would have lost more (−52.1 vs −36.6); model-only would have lost only −3.4. LeBot Q8 runs ~7 pts low vs the outcome (49 avg vs 56% yes): watch it.
- Run `review --backfill` weekly after each import (backfill only fills slates without a cached file).

## HANDOFF (2026-12-08, ~13:45 Manila) — read first

- **Live now** (no shadow week). Tonight = US 2026-12-08: BOS @ ATL (8:00 AM Manila), SAS @ MEM (10:30 AM Manila). Table already given to the user from `predict --date 2026-12-08 --hedge` (13:30 run). Next step: `predict --date 2026-12-08 --late` ~1 h before each tip (free; MEM has Jerome/Coward/Grant Questionable). Don't re-run the main predict just for that (it re-pulls paid odds older than 6 h: ~5 credits).
- **Odds API:** 9 of 500 credits used this month. Replays must never spend credits (pass no market data).
- **Replay of US 2026-12-07** (4 games, no market, Q1 -> interim): new LeBot +10.9, hedged +18.6, old LeBot +8.8, old hedged +16.3 (vs current-season base crowd). reports/replay_v2_2026-12-07.md, script scripts/replay_day_v2.py.
- **Waiting on the user:** the settled-results CSV path (Phase 8 import + real-crowd scoring of the replay). Not found in the repo or in Downloads. The Forecasters Challenge connector's `list_results` is an alternative: ask before using it.
- **Daily ingest note:** `ingest` skips the last day on purpose (box-score corrections), so yesterday's games load the day after.
- **Next work:** Phase 8 import; Q3 injury-adjusted bench; Q4/Q5 referee foul rates (need a source for the ~9 am ET crew assignments) + rest/b2b; props log table + calibrator after ~3 weeks; budget (~462/month vs the 450 guard).

## Q9 decision (2026-12-13, user)

- LeBot Q9 is **model-only** again (`BLEND_QS = {"Q8"}` in predict_v2.py). The 2026-12-12 mean(model, threes props) blend is off: the props union covers only players with a threes line, and on the Dec 13 slate it ran 9–30 pts below the model on 5 of 6 games.
- The Q9 props estimate is still logged in `mkt_props`. Bring back a props-based Q9 only as the **hybrid** (simulator P(5+) for players without a line), and only after it passes the Phase 12 shadow test (promotion rule in reports/review_<date>.md).

## Q7 diagnosis (2026-12-12) — revisit after ~150 logged market totals

- Dec 10 slate Q7 lost −44.7 (13 games). Not stale form (only the 2 Dec 8 games were missing; none of those teams played) and not the proxy (all 13 used the real market total). The market total (avg 224.0 vs proxy 227.4) lowered Q7 ~3.7 pts on average, and it was the better totals estimate (actual 224.3; MAE 12.7 vs proxy 13.9). The loss is mostly Q1 variance on 3 games.
- Backtested, none adopted: proxy instead of market (15 logged games, Brier diff +0.004, 90% CI ±0.04: noise), market/proxy blends, Q7 without the total, shrink toward base rate (worse every season), structural bivariate-normal Q1 model (+0.46 vs current +0.62 pts/game walk-forward 2024-27).
- **Open question:** how much weight the market total should get vs the proxy in `exp_total` (Q7 logistic was fitted on the proxy only; market deviations run ~2x the proxy's training sd, so the linear extrapolation is untested). `market_lines` logs every pre-tip total. **When ~150 labeled games have a logged total (~early Jan 2027):** fit exp_total = proxy + λ(mkt − proxy) (or refit Q7 on the market total directly) and re-run the proxy-vs-market Brier test before changing anything.

## Model v2 (2026-12-08, late) — market-informed, now the `predict` default

- `closing-lines` loads Mendeley into `closing_lines` (3,435/3,447 matched; moneyline only, ends 2026-03-13). Live pulls go to `market_lines` (training data for later).
- `backtest-v2` tunes on 2024-25/2025-26 -> reports/backtest_v2.md + models/final_v2.json. `backtest-v2 --holdout` scored 2026-27 ONCE (reports/holdout_2026-27.md); a repeat needs --force. Don't re-tune off the holdout.
- Chosen: Q1 market (fallback interim), Q2/Q3/Q8 simulator stack, Q4/Q5/Q9/Q10 interim, Q6 logistic on p and |p-.5|, Q7 interim + total. Then every output goes through a frozen Platt slope layer.
- 2024-25 sims were added to sim_backtest (needed for the stack to compete under the two-season rule). The sim params were fitted on 2023-24/2024-25, so 2024-25 sims are partly in-sample.
- `predict --late` (no credits, diff >= 3 pts), `--bold`, `--alt-check`. Props (standard lines -> NB/Poisson) are shown and logged but NOT used: no history to calibrate them.
- Decisions (user, 2026-12-08): slope layer OFF; Q10 = current-season base rate; Q6 without a line = current-season base rate (`backtest_v2.OVERRIDES`, kept on re-tune). Current-season rate = this season shrunk toward last with 100 pseudo-games; also the hedge anchor and the report's base_rate column.
- Tested and NOT adopted: 90-day intercept recalibration (lost to raw on 9/10 questions in 2025-26). The models already track the drift (Q2 stack 48.9% pred vs 48.6% actual in 2025-26); in 2026-27 Q8/Q10 run LOW, not high.
- Props: phi from each player's last 20 games with 28+ min. Main runs re-pull paid odds cached > 6 h ago (so run ~2 h before tip); --late never spends. Fit a props calibrator after ~3 weeks of logged pulls (needs a props log table: today only market_lines is logged, props live in reports/runs CSVs).
- Going live now (user decision): the first live week replaces the shadow week; review in Phase 8 next Tuesday. Daily: `predict` ~2 h before first tip, `predict --late` ~60 min before each tip.
- Next model work: Q3 injury-adjusted bench, Q4/Q5 referee foul rates + rest/b2b (refs are announced ~9 am ET game day: need a source). No spread-into-simulator.
- Budget ~462 credits/month at 7.2 games/day, above the 450 guard.

## Status (2026-12-08, evening) — see "Next" at the bottom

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

## Next (as of 2026-12-08, evening)

Phases 1–4, 6, 7, 9, 10 are done. Phases 5 and 8 have code but are blocked on inputs:

1. **Phase 5 (reworked 2026-12-08 for the FREE tier, see below):** user still has to create `.env` with `ODDS_API_KEY` for the props half. Then `market --date <date>` on a live slate, check the Coverage table (which books return alternate lines), and the Mendeley Q1 backtest to decide the market blend weight.

## Phase 5: market priors, free-tier plan (2026-12-08)

- **Plan: Odds API free tier only (500 credits/month, no historical). Never assume a paid plan.**
- Game lines come from nba_api's live Odds endpoint (`odds.nba_live_lines`): free, no key, keyed by NBA game id. It has moneyline ("2way") and spread from 2–3 books (FanDuel, Caliente, Mozzartbet) and **no totals**. It lists today's plus some upcoming games. The Odds API main endpoint (`game_lines`) is a fallback only.
- Props: `player_points_alternate`, `player_threes_alternate` only (~2 credits/game). No double-double or quarter markets, so the market gives Q1, Q8, Q9, Q10 and Q2/Q7 stay None.
- De-vig: milestone (alternate) lines get a flat 5% removal (`market.ONE_SIDED_MARGIN`), even when an Under is priced (`# AMBIGUITY:`).
- Budget guard: every Odds API response's headers go to `data/odds_usage.json` (usage + call log). A credit-costing call is refused **before** any request once usage + its estimated cost would pass 450. The free `/events` call is always allowed and refreshes the reading.
- First live run (Q1 only, no key yet), 2026-12-08: market vs calibrated model: BOS @ ATL 35 vs 48, SAS @ MEM 25 vs 46 (MEM had 3 Questionable rotation players). These are big gaps, so the market probably carries a lot of Q1 information the model lacks. Measure it before blending.
- De-vig rule (changed later the same day): two-sided when a book prices both Over and Under on the line; flat 5% only for Over-only lines (`# AMBIGUITY:`).
- **Q1 vs closing market: `market-q1` -> reports/market_q1.md** (Mendeley CSV in data/external/, ends 2026-03-13; 883 games overlap, 508 with the calibrated stack). Market beats the stack by ~1.3 pts/game (Brier .197 vs .211). A walk-forward blend roughly equals the market alone (6.65 vs 6.83 pts/game on 300 games); the full-sample fit gives the stack ~0 weight once the market is known.
- Compression: the raw simulator is squeezed toward 50 (std logit .62 vs market .96; calibration slope 1.43 ± .14; logit-on-market slope .58). The calibrated stack is milder (slope 1.14 ± .14, not significant; logit-on-market slope .76). Proposed fix: feed the free market spread into the simulator as the pre-game margin mean, and use the de-vigged moneyline for Q1 when a line exists.
- **Props live check (2026-12-08, 2 games, 4 credits, 496 left):** events use full team names (both matched). Player names are "First Last" in `outcome.description`; all 32 matched our roster names, including apostrophes and hyphens. **Every alternate line is Over-only** (5 books: betmgm, betonlineag, betrivers, draftkings, fanduel; zero Unders), so the flat 5% path is used every time. Ladders run 0.5–49.5 points and 0.5–8.5 threes, so 29.5/24.5/4.5 always exist.
- Market vs uncalibrated sim: Q8 65/70 vs 52/54, Q9 83/64 vs 68/56, Q10 68/58 vs 52/52, all above base rates (53/59/~52). Likely inflated: milestone-over vig is probably above 5%, and the independence union adds to it. Treat market Q8–Q10 as uncalibrated until enough logged pulls exist to fit a calibrator.
- **Progress review (2026-12-08):** interim alone on every question would score ~14.5 pts/game vs 14.6 for the chosen mix. The simulator clearly adds only on Q3 (+0.55) and Q8 (+0.46). The raw sim loses to the base rate on Q2/Q9/Q10. The user is planning model changes after this review: ask what they are before starting.
- Budget: about 7.2 games/day × 2 credits ≈ 435/month, right at the 450 guard, so there's no room for a second pull per game or for extra markets.
2. **Phase 8:** get settled results (CSV export, or try the Forecasters Challenge connector's `list_results` — ask the user first), run `import-results`, compare our Brier with the real crowd's per question.
3. **Phase 11 shadow week:** daily `predict`, then compare against settled results; no new code expected.
4. **Maintenance:** re-run `backtest` every week or two; watch Q10 (base-rate fallback, borderline) and Q6 (no method wins both seasons).

- **Optional for Phase 2:** add a second hand-checked real game to tests/test_labels.py, ideally an OT game with an away win.
