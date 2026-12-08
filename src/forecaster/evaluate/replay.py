"""Phase 9: blind replay ("time machine"). Predict past games exactly as the morning-of pipeline would have.

Per game, the model sees only what was knowable before tip-off:
  - team features, player rates and league priors from games strictly before the game date
    (the simulator raises LeakageError otherwise: models/asof.py);
  - the interim model and the calibrator refit on games before the date only;
  - the official injury report as it stood ~1 hour before tip (never the post-game inactive list).
The per-question METHOD comes from models/calibration.json, which was chosen on the whole backtest:
that choice (not the fitted numbers) is the one piece of hindsight left, noted in the report.

The range summary uses the Phase 6 walk-forward predictions (reports/backtest.csv), built under
the same rules, so hundreds of games don't need re-simulating.
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import numpy as np
import pandas as pd

from forecaster.config import ROOT
from forecaster.evaluate.base_rates import md_table
from forecaster.labels.questions import QUESTION_TEXT
from forecaster.models import calibrate, interim
from forecaster.models.asof import check_before

QS = interim.QS
US_EASTERN = dt.timezone(dt.timedelta(hours=-5))
HOURS_BEFORE_TIP = 1


def report_time(tip_utc: str) -> dt.datetime:
    """Injury report timestamp to use: ~1 h before tip, US Eastern (naive)."""
    tip = dt.datetime.fromisoformat(tip_utc.replace("Z", "+00:00")).astimezone(US_EASTERN)
    return (tip - dt.timedelta(hours=HOURS_BEFORE_TIP)).replace(tzinfo=None)


def asof_calibrators(con, as_of, prm) -> dict:
    """Refit each question's chosen calibrator on backtest rows strictly before `as_of`."""
    from forecaster.evaluate.backtest import load_rows

    chosen = calibrate.load() if calibrate.CALIB_PATH.exists() else {q: "sim" for q in QS}
    rows = load_rows(con, prm)
    rows = rows[pd.to_datetime(rows["game_date"]) < pd.Timestamp(as_of)]
    check_before(rows, "game_date", as_of, "calibration rows")
    out = {}
    for q in QS:
        m = chosen[q].method if isinstance(chosen[q], calibrate.Calibrator) else chosen[q]
        r = rows[rows["q"] == q]
        if m in calibrate.FITTED and len(r) >= calibrate.MIN_FIT:
            out[q] = calibrate.Calibrator.fit(m, r)
        else:
            out[q] = m if m not in calibrate.FITTED else "sim"   # too little history: raw simulator
    return out


def outcome_facts(con, game_id: str) -> dict[str, str]:
    """Short box-score facts per question, to explain a miss."""
    g = con.execute("""SELECT home_tricode, away_tricode, home_pts, away_pts, n_ot FROM games WHERE game_id = ?""",
                    [game_id]).fetchone()
    tb = con.execute("""SELECT is_home, bench_pts, tov, pf, q1_pts FROM team_box WHERE game_id = ?""",
                     [game_id]).fetchdf().set_index("is_home")
    pb = con.execute("""SELECT team_id, player_name, pts, fg3m, reb, ast, stl, blk FROM player_box
                        WHERE game_id = ? AND NOT dnp""", [game_id]).fetchdf()
    q4 = con.execute("SELECT home_start, away_start FROM quarter_states WHERE game_id = ? AND period = 4",
                     [game_id]).fetchone()
    lab = con.execute("SELECT n_double_doubles FROM labels WHERE game_id = ?", [game_id]).fetchone()
    home, away, hp, ap, n_ot = g
    winner_home = hp > ap
    top = pb.sort_values("pts", ascending=False).iloc[0]
    top3 = pb.sort_values("fg3m", ascending=False).iloc[0]
    teams = con.execute("SELECT home_team_id, away_team_id FROM games WHERE game_id = ?", [game_id]).fetchone()
    loser_id = teams[1] if winner_home else teams[0]
    lt = pb[pb["team_id"] == loser_id].sort_values("pts", ascending=False).iloc[0]
    ot = f" ({n_ot} OT)" if n_ot else ""
    return {
        "q1": f"final {away} {ap} - {home} {hp}{ot}",
        "q2": f"{lab[0] if lab else '?'} double-doubles",
        "q3": f"bench {home} {tb.loc[True, 'bench_pts']} vs {away} {tb.loc[False, 'bench_pts']}",
        "q4": f"TOV {home} {tb.loc[True, 'tov']} vs {away} {tb.loc[False, 'tov']}",
        "q5": f"PF {home} {tb.loc[True, 'pf']} vs {away} {tb.loc[False, 'pf']}",
        "q6": f"Q4 started {away} {q4[1]} - {home} {q4[0]}" if q4 else "no pbp",
        "q7": f"Q1 {away} {tb.loc[False, 'q1_pts']} - {home} {tb.loc[True, 'q1_pts']}",
        "q8": f"top scorer {top['player_name']} {top['pts']}",
        "q9": f"most threes {top3['player_name']} {top3['fg3m']}",
        "q10": f"losing team's top scorer {lt['player_name']} {lt['pts']}",
    }


def score_rows(df: pd.DataFrame) -> pd.DataFrame:
    """Add Brier of my forecast and of two naive crowds (50% and base rate), and estimated points."""
    df = df.copy()
    df["brier_me"] = (df["p"] - df["y"]) ** 2
    df["brier_50"] = (0.5 - df["y"]) ** 2
    df["brier_base"] = (df["p_base"] - df["y"]) ** 2
    df["pts_vs_50"] = 100 * (df["brier_50"] - df["brier_me"])
    df["pts_vs_base"] = 100 * (df["brier_base"] - df["brier_me"])
    return df


def replay_games(con, games: pd.DataFrame, n_sims: int = 20000) -> pd.DataFrame:
    """games: game_id, game_date, home_team_id, away_team_id, tip_utc. One row per (game, question)."""
    from forecaster.ingest.injuries import latest_report
    from forecaster.models.game import simulate
    from forecaster.models.simulator import SimParams
    from forecaster.predict_sim import final_prob, method_name

    prm = SimParams.load()
    labels = con.execute("SELECT * FROM labels").fetchdf().set_index("game_id")
    out = []
    for date, day in games.groupby("game_date"):
        as_of = pd.Timestamp(date)
        train = interim.load_training(con)
        train = train[train["game_date"] < as_of]
        check_before(train, "game_date", as_of, "interim training")
        model = interim.InterimModel.fit(train)
        feats = con.execute("SELECT * FROM features WHERE game_id IN (SELECT UNNEST(?))",
                            [day["game_id"].tolist()]).fetchdf().set_index("game_id")
        check_before(feats, ["h_last_date", "a_last_date"], as_of, "interim features")
        p_int, bases = model.predict(feats), model.base_rates()
        calib = asof_calibrators(con, as_of, prm)
        cache = {}
        for g in day.itertuples(index=False):
            ts, rep = latest_report(report_time(g.tip_utc))
            inj = dict(zip(rep["Player Name"], rep["Current Status"])) if len(rep) else {}
            sim = simulate(con, int(g.home_team_id), int(g.away_team_id), as_of, injuries=inj, n=n_sims, seed=0,
                           game_id=g.game_id, prm=prm, cache=cache)
            facts = outcome_facts(con, g.game_id)
            for q in QS:
                y = labels.loc[g.game_id, q]
                if pd.isna(y):
                    continue
                p = final_prob(calib[q], sim[q], float(p_int.loc[g.game_id, q]), bases[q])
                out.append({"game_id": g.game_id, "game_date": str(as_of.date()), "game": g.game, "q": q,
                            "p": float(np.clip(p, 0.01, 0.99)), "y": int(y), "p_base": bases[q],
                            "method": method_name(calib[q]), "report": str(ts), "fact": facts[q]})
    return score_rows(pd.DataFrame(out))


def games_for(con, game_id: str | None = None, date: str | None = None) -> pd.DataFrame:
    from forecaster.ingest.schedule import games_on

    if game_id:
        date = str(con.execute("SELECT game_date FROM games WHERE game_id = ?", [game_id]).fetchone()[0])
    sb = games_on(date)
    played = set(r[0] for r in con.execute("SELECT game_id FROM labels WHERE game_date = ?", [date]).fetchall())
    sb = sb[sb["game_id"].isin(played)]
    if game_id:
        sb = sb[sb["game_id"] == game_id]
    sb["game"] = sb["away_tricode"] + " @ " + sb["home_tricode"]
    return sb


def render_games(res: pd.DataFrame, label: str) -> str:
    lines = [f"# Blind replay: {label}", "",
             f"Generated {dt.datetime.now():%Y-%m-%d %H:%M}. Data strictly before each game date (hard guard), "
             f"injury report ~{HOURS_BEFORE_TIP} h before tip, interim model and calibrators refit on earlier games "
             "only. The per-question method was chosen on the full Phase 6 backtest (the one piece of hindsight).",
             "", "est. points = 100 x (naive crowd Brier - my Brier).", ""]
    for gid, g in res.groupby("game_id", sort=False):
        t = g.assign(Q=g["q"].str.upper(), question=g["q"].map(QUESTION_TEXT), mine=(100 * g["p"]).round(),
                     actual=g["y"].map({1: "Yes", 0: "No"})).set_index("Q")
        lines += [f"## {g['game'].iloc[0]} ({g['game_date'].iloc[0]}), injury report {g['report'].iloc[0]}", "",
                  md_table(t[["question", "mine", "actual", "brier_me", "brier_50", "brier_base", "pts_vs_50",
                              "pts_vs_base", "fact"]], fmt="{:.2f}"), "",
                  f"Game total: {g['pts_vs_50'].sum():+.1f} pts vs the 50% crowd, "
                  f"{g['pts_vs_base'].sum():+.1f} vs the base-rate crowd.", ""]
    return "\n".join(lines)


def summary_from_backtest(con, start: str, end: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Per-question totals and the 5 biggest misses over a date range, from reports/backtest.csv."""
    bt = pd.read_csv(ROOT / "reports" / "backtest.csv", dtype={"game_id": str})
    bt["game_id"] = bt["game_id"].str.zfill(10)   # in case a spreadsheet stripped the leading zeros
    chosen = calibrate.load()
    bt["method"] = bt["q"].map(lambda q: chosen[q].method if isinstance(chosen[q], calibrate.Calibrator) else chosen[q])
    bt["p"] = [r[f"p_{m}"] for m, (_, r) in zip(bt["method"], bt.iterrows())]
    bt = bt[(bt["game_date"] >= start) & (bt["game_date"] <= end)]
    res = score_rows(bt.assign(p=bt["p"].clip(0.01, 0.99)))
    per_q = res.groupby("q").agg(n=("y", "size"), method=("method", "first"), pts_vs_50=("pts_vs_50", "sum"),
                                 pts_vs_base=("pts_vs_base", "sum"), per_game_vs_base=("pts_vs_base", "mean"))
    per_q = per_q.reindex(QS)
    misses = res.sort_values("brier_me", ascending=False).head(5).copy()
    games = con.execute("SELECT game_id, away_tricode || ' @ ' || home_tricode AS game FROM games").fetchdf()
    misses = misses.merge(games, on="game_id", how="left")
    misses["fact"] = [outcome_facts(con, g)[q] for g, q in zip(misses["game_id"], misses["q"])]
    return per_q, misses


def render_summary(per_q: pd.DataFrame, misses: pd.DataFrame, start: str, end: str) -> str:
    best, worst = per_q["pts_vs_base"].idxmax(), per_q["pts_vs_base"].idxmin()
    m = misses.assign(Q=misses["q"].str.upper(), mine=(100 * misses["p"]).round(),
                      actual=misses["y"].map({1: "Yes", 0: "No"}),
                      why=[_why(r) for r in misses.itertuples(index=False)])
    return "\n".join([
        f"# Blind replay summary {start} to {end}", "",
        f"Generated {dt.datetime.now():%Y-%m-%d %H:%M} from the Phase 6 walk-forward predictions (same as-of rules; "
        "injury report at 17:00 ET on the game date).", "",
        md_table(per_q.rename(index=str.upper), fmt="{:.2f}"), "",
        f"Total: {per_q['pts_vs_base'].sum():+.1f} pts vs the base-rate crowd, {per_q['pts_vs_50'].sum():+.1f} vs the "
        f"50% crowd. Best question {best.upper()}, worst {worst.upper()}.", "",
        "## Five biggest misses", "",
        md_table(m[["game_date", "game", "Q", "mine", "actual", "brier_me", "fact", "why"]], fmt="{:.2f}", index=False),
        ""])


def _why(r) -> str:
    """One-line reading of a miss."""
    wrong = r.p if r.y == 0 else 1 - r.p          # probability the model put on what didn't happen
    side = "Yes" if r.p > 0.5 else "No"
    kind = "confident call that missed" if wrong > 0.75 else "lean that missed"
    return f"{kind}: {100 * max(r.p, 1 - r.p):.0f}% on {side}, but {r.fact}"


def write(text: str, name: str) -> Path:
    path = ROOT / "reports" / name
    path.write_text(text, encoding="utf-8")
    return path
