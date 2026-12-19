"""Command-line entry point: `python -m forecaster <command>`."""

from __future__ import annotations

import argparse
import sys
import logging

from forecaster import __version__


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="forecaster",
        description="NBA Forecaster: calibrated Q1-Q10 probabilities for The Forecasters Challenge.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", metavar="<command>")

    from forecaster.ingest.games import TABLE_GROUPS

    ing = sub.add_parser("ingest", help="load historical regular-season games into DuckDB")
    ing.add_argument("--season", nargs="+", required=True, help="e.g. 2026-27 (several allowed, loaded in order)")
    ing.add_argument("--tables", nargs="+", choices=TABLE_GROUPS, default=list(TABLE_GROUPS),
                     help="table groups to load (default: all)")
    ing.add_argument("--limit", type=int, help="only the first N games of each season")

    val = sub.add_parser("validate", help="run consistency checks and show row counts")
    val.add_argument("--season", help="restrict checks to one season")

    sub.add_parser("labels", help="build the labels table (Q1-Q10 outcomes) for all loaded games")

    sub.add_parser("features", help="build the features table (pre-game team features) for all loaded games")

    pr = sub.add_parser("predict", help="interim-model predictions for a date's games -> reports/predictions_<date>.*")
    pr.add_argument("--date", help="US game date YYYY-MM-DD (default: today, US Eastern)")
    pr.add_argument("--hedge", type=float, nargs="?", const=0.5, metavar="KEEP",
                    help="also write a hedged entry keeping KEEP of the bot's distance from the base rate "
                         "(default 0.5 when given without a value)")
    pr.add_argument("--game", nargs="+", metavar="GAME",
                    help="v2: only these games (game id or a team tricode); other games' rows are kept")
    pr.add_argument("--props-game", metavar="TRICODE",
                    help="v2: print the per-player points props table for this game (default: first game)")
    pr.add_argument("--no-injuries", action="store_true", help="skip the official injury report")
    pr.add_argument("--model", choices=["v2", "sim", "interim"],
                    help="v2 = market-informed model (default once models/final_v2.json exists), "
                         "sim = Phase 6 calibrated simulator, interim = Phase 3 model")
    pr.add_argument("--late", action="store_true",
                    help="v2: re-pull injuries + free lines (no Odds API credits) and list only forecasts that "
                         "moved 3+ points since the last run")
    pr.add_argument("--bold", action="store_true",
                    help="v2: also show a bold column (1.4x further from 50 in log-odds, clipped 3-97)")
    pr.add_argument("--alt-check", action="store_true",
                    help="v2: also pull alternate prop lines as a cross-check (+~2 credits per game)")
    pr.add_argument("--sims", type=int, default=20000, help="simulations per game (sim model)")

    sub.add_parser("backtest-interim", help="walk-forward check of the interim model -> reports/interim_backtest.md")

    fs = sub.add_parser("fit-sim", help="fit the simulator's parameters on older seasons -> models/sim_params.json")
    fs.add_argument("--seasons", nargs="+", default=["2023-24", "2024-25"])
    fs.add_argument("--games", type=int, default=250, help="games sampled for the player-level fit")

    sc = sub.add_parser("sim-check", help="simulator vs actual results on past games -> reports/sim_check.md")
    sc.add_argument("--start", default="2026-11-10")
    sc.add_argument("--end")
    sc.add_argument("--games", type=int, default=150)
    sc.add_argument("--sims", type=int, default=5000)

    bt = sub.add_parser("backtest", help="walk-forward simulator backtest + calibration -> reports/backtest.md")
    bt.add_argument("--start", default="2025-11-05")
    bt.add_argument("--end")
    bt.add_argument("--sims", type=int, default=4000)
    bt.add_argument("--skip-sims", action="store_true", help="only re-evaluate stored simulations")

    b2 = sub.add_parser("backtest-v2", help="tune model v2 on 2024-25/2025-26 -> reports/backtest_v2.md, "
                                            "models/final_v2.json")
    b2.add_argument("--holdout", action="store_true", help="score the frozen model on 2026-27 (once)")
    b2.add_argument("--force", action="store_true", help="with --holdout: allow a repeat")

    sub.add_parser("backtest-q10", help="q10_game shadow vs the Q10 base rate on stored simulations -> "
                   "reports/backtest_q10_game.md (run `backtest` first to simulate new games)")
    sub.add_parser("closing-lines", help="load the Mendeley closing moneylines into DuckDB (closing_lines)")

    rv = sub.add_parser("review", help="Phase 12: score live + shadow columns vs the real crowd -> reports/review_<date>.md")
    rv.add_argument("--date", help="review date YYYY-MM-DD (default: today); uses results up to this date")
    rv.add_argument("--backfill", action="store_true",
                    help="re-create q9_hybrid for past slates with logged threes props (re-runs the simulator)")
    ir = sub.add_parser("import-results", help="load settled contest results -> reports/crowd_analysis.md")
    ir.add_argument("path", help="CSV: date, game, question, my probability, crowd value, result, rbp, multiplier "
                                 "(or the contest export: tip_utc, home, away, question_number, ...)")
    ir.add_argument("--replace", action="store_true",
                    help="delete the stored rows of the file's entries first (a full export superseding older ones)")

    rp = sub.add_parser("replay", help="blind replay of past games -> reports/replay_*.md")
    g = rp.add_mutually_exclusive_group(required=True)
    g.add_argument("--game-id")
    g.add_argument("--date", help="every game that day")
    g.add_argument("--summary", nargs=2, metavar=("START", "END"),
                   help="per-question totals and biggest misses from the Phase 6 walk-forward predictions")
    rp.add_argument("--sims", type=int, default=20000)

    mk = sub.add_parser("market", help="market-implied probabilities vs the simulator (needs ODDS_API_KEY)")
    mk.add_argument("--date", help="US game date YYYY-MM-DD (default: today, US Eastern)")
    sub.add_parser("market-q1", help="Q1 model vs the Mendeley closing market: Brier, spread, calibration slope, blend")

    sm = sub.add_parser("simulate", help="simulate one matchup and print Q1-Q10")
    sm.add_argument("--home", required=True, help="tricode or team id")
    sm.add_argument("--away", required=True)
    sm.add_argument("--date", required=True, help="US game date YYYY-MM-DD")
    sm.add_argument("--out", nargs="*", default=[], metavar="PLAYER", help="players ruled out")
    sm.add_argument("--sims", type=int, default=20000)

    br = sub.add_parser("base-rates", help="write reports/base_rates.md (builds labels first)")
    br.add_argument("--team-season", help="season for the team rankings (default: current)")
    return parser


def _report(con, season: str | None) -> int:
    from forecaster.ingest.validate import KNOWN_ISSUES, completeness, row_counts, run_checks

    print("\nRow counts:")
    for t, n in row_counts(con).items():
        print(f"  {t:<15} {n:>10,}")
    print("\nCompleteness by season:")
    print(completeness(con).to_string(index=False))
    print("\nValidation:")
    failures = 0
    for name, rows in run_checks(con, season).items():
        status = "ok" if not rows else f"FAIL ({len(rows)})"
        print(f"  {name:<26} {status}")
        for r in rows[:5]:
            print(f"      {r}")
        failures += len(rows)
    print("\nKnown NBA data issues (excluded from checks):")
    for gid, why in KNOWN_ISSUES.items():
        print(f"  {gid}: {why}")
    return 1 if failures else 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help()
        return 0

    for stream in (sys.stdout, sys.stderr):     # Windows consoles default to cp1252 (Nurkić crashed it)
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S")
    from forecaster.ingest.db import connect

    con = connect()
    if args.command == "ingest":
        from forecaster.ingest.games import ingest_season

        for season in args.season:
            res = ingest_season(con, season, args.tables, args.limit)
            print(f"{season}: {res.scheduled} games, {res.loaded} loaded, {res.skipped} already loaded, "
                  f"{len(res.failed)} failed")
            for gid, err in res.failed.items():
                print(f"  FAILED {gid}: {err}")
        return _report(con, args.season[0] if len(args.season) == 1 else None)
    if args.command == "validate":
        return _report(con, args.season)
    if args.command == "features":
        from forecaster.features.build import build_features_table

        print(f"features: {build_features_table(con):,} games, leakage check passed")
        return 0
    if args.command == "predict":
        from forecaster.predict import default_date, run

        game_date = args.date or default_date()
        from forecaster.models.calibrate import CALIB_PATH

        from forecaster.models.v2 import V2_PATH

        model = args.model or ("v2" if V2_PATH.exists() else "sim" if CALIB_PATH.exists() else "interim")
        if model == "v2":
            from forecaster import predict_v2

            res = predict_v2.run(con, game_date, args.hedge, not args.no_injuries, args.late, args.alt_check,
                                 args.bold, args.sims, games=args.game)
            if res is None:
                print(f"no regular-season games on {game_date}")
                return 0
            pred, qcols = res["pred"], [f"Q{i}" for i in range(1, 11)]
            for n in res["notes"]:
                print(f"note: {n}")
            if args.late:
                ch = res["changes"]
                if not res["had_previous"]:
                    print("no earlier run today: every forecast listed")
                print(f"MOVED {predict_v2.LATE_MIN_CHANGE}+ POINTS (LeBot and Ina)" if len(ch) else "nothing moved 3+ points")
                if len(ch):
                    print(ch.to_string(index=False))
                if "late_md" in res:
                    print(f"\nwrote {res['late_md']} (full table: {res['md']})")
                return 0
            if pred.empty:
                print("no predictions")
                return 0
            print("LEBOT (bot entry, model v2, Q8 = mean(model, props), Q9 = model)")
            print(pred.pivot(index="game", columns="question", values="probability")[qcols].to_string())
            print("\nINA (hand entry, bold-selective)")
            print(pred.pivot(index="game", columns="question", values="ina")[qcols].to_string())
            if args.bold:
                print("\nBOLD ON EVERY QUESTION (not an entry)")
                print(pred.pivot(index="game", columns="question", values="bold")[qcols].to_string())
            q8 = res.get("q8_check")
            if q8:
                print(f"\nQ8 base rate used {100 * q8['base_used']:.1f}% | actual 2026-27 {100 * q8['cur_rate']:.1f}% "
                      f"({q8['cur_n']} games) | last season {100 * q8['prev_rate']:.1f}%")
            det = res.get("props_detail")
            if det is not None and len(det):
                pick = det["game"].iloc[0]
                if args.props_game:
                    hit = det[det["game"].str.contains(args.props_game.upper())]
                    pick = hit["game"].iloc[0] if len(hit) else pick
                t = det[det["game"] == pick].drop(columns="game").copy()
                for c in ("p_over_devig", "p30"):
                    t[c] = (100 * t[c]).round(1)
                print(f"\nPOINTS PROPS, {pick} (line = median over books; mu/median = fitted NB; p30 = P(30+) in %)")
                print(t.round(2).to_string(index=False))
                t3 = res.get("threes_detail")
                t3 = t3[t3["game"] == pick].drop(columns="game").copy() if t3 is not None else None
                if t3 is not None and len(t3):
                    for c in ("p_over_devig", "p5"):
                        t3[c] = (100 * t3[c]).round(1)
                    print(f"\nTHREES PROPS, {pick} (line = median over books; lam3 = fitted Poisson mean; p5 = P(5+) in %)")
                    print(t3.round(2).to_string(index=False))
            un = res["unsettled"]
            if un is None and res["repriced"]:
                print("\nINJURY REPORT UNAVAILABLE: check it by hand")
            elif un is not None and len(un):
                print("\nSTILL QUESTIONABLE/DOUBTFUL (run predict --late closer to tip)")
                print(un.to_string(index=False))
            print(f"\nwrote {res['md']} (+ .csv)")
            return 0
        if model == "sim":
            from forecaster import predict_sim

            out = predict_sim.run(con, game_date, args.hedge, not args.no_injuries, args.sims)
            if out is None:
                print(f"no regular-season games on {game_date}")
                return 0
            md, pred, unsettled = out
            qcols = [f"Q{i}" for i in range(1, 11)]
            print("BOT ENTRY (calibrated simulator)")
            print(pred.pivot(index="game", columns="question", values="probability")[qcols].to_string())
            if args.hedge is not None:
                print(f"\nHAND ENTRY (hedged, keep={args.hedge})")
                print(pred.pivot(index="game", columns="question", values="hedged")[qcols].to_string())
            if unsettled is None:
                print("\nINJURY REPORT UNAVAILABLE: check it by hand")
            elif len(unsettled):
                print("\nSTILL QUESTIONABLE/DOUBTFUL (re-run closer to tip)")
                print(unsettled.to_string(index=False))
            print(f"\nwrote {md} (+ .csv)")
            return 0
        out = run(con, game_date, hedge_keep=args.hedge, injuries=not args.no_injuries)
        if out is None:
            print(f"no regular-season games on {game_date}")
            return 0
        md, pred, flags = out
        qcols = [f"Q{i}" for i in range(1, 11)]
        print("BOT ENTRY")
        print(pred.pivot(index="game", columns="question", values="probability")[qcols].to_string())
        if args.hedge is not None:
            print(f"\nHAND ENTRY (hedged, keep={args.hedge})")
            print(pred.pivot(index="game", columns="question", values="hedged")[qcols].to_string())
        if flags is None:
            print("\nINJURY REPORT UNAVAILABLE: check it by hand")
        elif len(flags):
            print("\nINJURY FLAGS (model does not adjust for these)")
            print(flags.drop(columns=["reason", "last_played"]).to_string(index=False))
        print(f"\nwrote {md} (+ .csv)")
        return 0
    if args.command == "backtest-interim":
        from forecaster.evaluate import interim_backtest

        res = interim_backtest.run(con)
        print(res["full"][["pts_per_game", "t"]].join(res["current"][["pts_per_game", "t"]], rsuffix="_cur")
              .assign(use_model=res["use_model"]).round(2).to_string())
        print(f"wrote {interim_backtest.write_report(res)}")
        return 0
    if args.command == "fit-sim":
        from forecaster.models import fit_sim

        prm, diag = fit_sim.fit(con, tuple(args.seasons), args.games)
        prm.save()
        print(prm)
        print(f"game level: {diag['game']}")
        print(f"impact: {diag['impact']}")
        print(f"player level: {diag['player']}")
        return 0
    if args.command == "sim-check":
        from forecaster.evaluate import sim_check

        res = sim_check.run(con, args.start, args.end, args.games, args.sims)
        print(res["summary"].round(3).to_string())
        print(f"wrote {sim_check.write_report(res)}")
        return 0
    if args.command == "backtest":
        from forecaster.evaluate import backtest
        from forecaster.models.simulator import SimParams

        prm = SimParams.load()
        if not args.skip_sims:
            backtest.run_sims(con, args.start, args.end, args.sims, prm)
        rows = backtest.load_rows(con, prm, args.start)
        ev = backtest.evaluate(rows)
        backtest.finalize(rows, ev["choices"])
        print(ev["summary"].round(4).to_string())
        print(f"wrote {backtest.write_report(ev, args.start)}")
        return 0
    if args.command == "backtest-q10":
        from forecaster.evaluate import q10_backtest

        res = q10_backtest.run(con)
        print(res["summary"].round(4).to_string(index=False))
        print(res["calibration"].round(4).to_string(index=False))
        print(f"wrote {res['path']}")
        return 0
    if args.command == "closing-lines":
        from forecaster.ingest.lines import load_closing

        r = load_closing(con)
        print(f"Mendeley rows in our date range: {r['csv_rows_in_range']}, matched: {r['matched']} "
              f"({r['matched'] / max(r['csv_rows_in_range'], 1):.1%}); file ends {r['csv_end']}")
        print(r["per_season"].to_string())
        return 0
    if args.command == "backtest-v2":
        from forecaster.evaluate import backtest_v2 as b2

        if args.holdout:
            try:
                res = b2.run_holdout(con, args.force)
            except b2.HoldoutAlreadyReported as err:
                print(err)
                return 1
            print(res["main"].round(3).to_string())
            print(res["slopes"].round(3).to_string())
            print(f"wrote {b2.write(b2.render_holdout(res), f'holdout_{b2.HOLDOUT_SEASON}.md')}")
            return 0
        res = b2.run_tuning(con)
        print(res["main"].round(3).to_string())
        print(res["slopes"].round(3).to_string())
        print(f"wrote {b2.write(b2.render_tuning(res), 'backtest_v2.md')} and models/final_v2.json")
        return 0
    if args.command == "review":
        from forecaster.evaluate import review

        print(f"wrote {review.run(con, args.date, backfill=args.backfill)}")
        return 0
    if args.command == "import-results":
        from forecaster.evaluate import crowd

        n = crowd.import_results(con, args.path, replace=args.replace)
        tot = con.execute("SELECT entry, count(*), round(sum(rbp), 2) FROM results GROUP BY entry").fetchall()
        print(f"imported {n} rows; stored per entry (rows, rbp total): {tot}")
        print(f"wrote {crowd.write_report(con)}")
        return 0
    if args.command == "replay":
        from forecaster.evaluate import replay

        if args.summary:
            start, end = args.summary
            per_q, misses = replay.summary_from_backtest(con, start, end)
            print(per_q.round(2).to_string())
            print(f"wrote {replay.write(replay.render_summary(per_q, misses, start, end), f'replay_summary_{start}_{end}.md')}")
            return 0
        games = replay.games_for(con, args.game_id, args.date)
        if games.empty:
            print("no played, labeled games found")
            return 1
        res = replay.replay_games(con, games, args.sims)
        label = args.game_id or args.date
        print(res.groupby("q")[["pts_vs_50", "pts_vs_base"]].sum().round(2).to_string())
        print(f"wrote {replay.write(replay.render_games(res, label), f'replay_{label}.md')}")
        return 0
    if args.command == "market-q1":
        from forecaster.evaluate.market_q1 import run as mq1_run

        path, _ = mq1_run(con)
        print(path.read_text(encoding="utf-8"))
        return 0
    if args.command == "market":
        from forecaster.ingest.odds import BudgetExhausted, MissingKey
        from forecaster.market_report import run as market_run
        from forecaster.predict import default_date

        try:
            path, df = market_run(con, args.date or default_date())
        except (MissingKey, BudgetExhausted) as err:
            print(err)
            return 1
        print(df.to_string(index=False))
        print(f"wrote {path}")
        return 0
    if args.command == "simulate":
        import time

        from forecaster.models.game import simulate

        t = time.perf_counter()
        probs = simulate(con, args.home, args.away, args.date, injuries={p: "Out" for p in args.out}, n=args.sims)
        for q, p in probs.items():
            print(f"{q.upper():>4} {round(100 * min(max(p, 0.01), 0.99)):>3}")
        print(f"({time.perf_counter() - t:.1f} s)")
        return 0
    if args.command in ("labels", "base-rates"):
        from forecaster.labels.build import build_labels

        print(f"labels: {build_labels(con):,} games labeled")
    if args.command == "base-rates":
        from forecaster.evaluate.base_rates import write_report
        from forecaster.ingest.games import current_season

        print(f"wrote {write_report(con, args.team_season or current_season())}")
    return 0
