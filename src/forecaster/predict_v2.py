"""Daily predictions with model v2 (models/final_v2.json from `backtest-v2`).

predict:        schedule + free lines (moneyline/spread) + daily total + props + injury report
                -> v2 models -> calibration slope -> reports/predictions_<date>.md/.csv
predict --late: re-pulls the injury report and the free lines (paid data only from today's cache:
                no credits), re-runs, and reports only forecasts that moved by LATE_MIN_CHANGE+
                points since the last run (reports/late_<date>_<HHMM>.md).

Every run is also saved under reports/runs/<date>/<HHMMSS>.csv (the --late baseline), and the live
lines are logged to market_lines so future fits can use them.
"""

from __future__ import annotations

import datetime as dt
import logging
from pathlib import Path

import numpy as np
import pandas as pd

from forecaster.config import ROOT
from forecaster.evaluate.base_rates import md_table
from forecaster.labels.questions import QUESTION_TEXT
from forecaster.models import interim, v2

log = logging.getLogger(__name__)
QS = interim.QS
LATE_MIN_CHANGE = 3
PROP_QS = {"q8", "q9", "q10"}


def runs_dir(game_date: str, out_dir: Path | None = None) -> Path:
    return (out_dir or ROOT / "reports") / "runs" / game_date


def last_run(game_date: str, out_dir: Path | None = None) -> pd.DataFrame | None:
    d = runs_dir(game_date, out_dir)
    files = sorted(d.glob("*.csv")) if d.exists() else []
    return pd.read_csv(files[-1], dtype={"game_id": str}) if files else None


def late_changes(prev: pd.DataFrame | None, cur: pd.DataFrame, min_change: int = LATE_MIN_CHANGE) -> pd.DataFrame:
    """Rows of `cur` whose probability moved by min_change+ points vs `prev` (new games count as changed)."""
    cols = ["game", "question", "question_text", "before", "now", "change", "method"]
    if prev is None:
        return cur.assign(before=np.nan, now=cur["probability"], change=np.nan)[cols]
    m = cur.merge(prev[["game_id", "question", "probability"]].rename(columns={"probability": "before"}),
                  on=["game_id", "question"], how="left")
    m["now"] = m["probability"]
    m["change"] = m["now"] - m["before"]
    return m[m["before"].isna() | (m["change"].abs() >= min_change)][cols]


def training_data(con, game_date) -> pd.DataFrame:
    """Labeled games strictly before the slate, with closing lines and our logged pre-tip lines."""
    d = v2.load_data(con, include_live=True)
    return d[d["game_date"] < pd.Timestamp(game_date)]


def sim_probs(con, upcoming: pd.DataFrame, injuries, n_sims: int) -> pd.DataFrame:
    from forecaster.models.game import simulate

    rows, cache = [], {}
    for _, g in upcoming.iterrows():
        p = simulate(con, int(g["home_team_id"]), int(g["away_team_id"]), g["game_date"], injuries=injuries,
                     n=n_sims, seed=0, game_id=g["game_id"], cache=cache)   # real id: same-day games never leak
        rows.append({"game_id": g["game_id"], **{f"p_sim_{q}": p[q] for q in QS}})
    return pd.DataFrame(rows)


def predict_games(con, upcoming: pd.DataFrame, snap: dict[str, dict], injuries, cfg, hedge_keep=None,
                  n_sims: int = 20000) -> pd.DataFrame:
    from forecaster.features.build import features_for_matchups
    from forecaster.market_live import as_columns

    game_date = pd.Timestamp(upcoming["game_date"].min())
    prod = v2.Production.fit(training_data(con, game_date), cfg, str(upcoming["season"].iloc[0]))
    feats = features_for_matchups(con, upcoming)
    feats = v2.attach_market(feats, as_columns(snap))
    if any(c.uses_sim() for c in cfg.values()):
        feats = feats.merge(sim_probs(con, upcoming, injuries, n_sims), on="game_id", how="left")
    long = prod.predict(feats)

    info = upcoming.set_index("game_id")
    rows = []
    for r in long.itertuples(index=False):
        g, m = info.loc[r.game_id], snap.get(r.game_id, {})
        q = r.q
        row = {"game_id": r.game_id, "game": f"{g['away_tricode']} @ {g['home_tricode']}", "tip_utc": g["tip_utc"],
               "status": g["status"], "neutral": g["neutral"], "question": q.upper(),
               "question_text": QUESTION_TEXT[q], "probability": int(interim.to_submission(r.p)),
               "bold": int(v2.to_bold_int(r.p)), "method": r.method,
               "interim": round(float(r.p_interim), 4) if not np.isnan(r.p_interim) else None,
               "base_rate": round(r.p_base, 4),
               "mkt_p_home": m.get("p_home"), "mkt_spread": m.get("home_spread"), "mkt_total": m.get("total"),
               "mkt_props": round(m[f"props_{q}"], 4) if q in PROP_QS and m.get(f"props_{q}") is not None else None,
               "alt_check": round(m[f"alt_{q}"], 4) if q in PROP_QS and m.get(f"alt_{q}") is not None else None}
        if hedge_keep is not None:
            row["hedged"] = int(interim.to_submission(r.p_base + hedge_keep * (r.p - r.p_base)))
        rows.append(row)
    return pd.DataFrame(rows)


def _entry(pred: pd.DataFrame, col: str) -> pd.DataFrame:
    return pred.pivot(index="game", columns="question", values=col)[[q.upper() for q in QS]]


def render_md(pred, game_date, report_ts, unsettled, hedge_keep, notes, meta, show_bold: bool = False) -> str:
    lines = [f"# Predictions for {game_date} (US date), model v2", "",
             f"Generated {dt.datetime.now():%Y-%m-%d %H:%M} local. Injury report: "
             f"{report_ts if report_ts else 'UNAVAILABLE (check injuries by hand)'} ET. Model v2 tuned "
             f"{meta.get('tuned_at', '?')} on {', '.join(meta.get('tune_seasons', []))} (reports/backtest_v2.md). "
             "Q1 = market moneyline when posted; Q10 (and Q6 without a line) = current-season base rate. "
             "base_rate column and the hedge anchor = current-season rate.", ""]
    lines += [f"- {n}" for n in notes] + ([""] if notes else [])
    lines += ["## Bot entry (calibrated: submit as-is)", "", md_table(_entry(pred, "probability"), fmt="{:.0f}"), ""]
    if show_bold:
        lines += ["## Bold (1.4x further from 50 in log-odds, clipped 3-97; NOT the main output)", "",
                  md_table(_entry(pred, "bold"), fmt="{:.0f}"), ""]
    if hedge_keep is not None:
        lines += [f"## Hand entry (hedged: keeps {hedge_keep:.0%} of the bot's distance from the base rate)", "",
                  md_table(_entry(pred, "hedged"), fmt="{:.0f}"), ""]
    lines += ["## Re-run before tip?", ""]
    if unsettled is None:
        lines += ["Injury report unavailable.", ""]
    elif unsettled.empty:
        lines += ["No key player is still Questionable or Doubtful.", ""]
    else:
        lines += ["Still open: run `predict --late` closer to tip (re-pulls the report and the lines).", "",
                  md_table(unsettled, fmt="{:.1f}", index=False), ""]
    for game, g in pred.groupby("game", sort=False):
        first = g.iloc[0]
        mk = []
        if pd.notna(first["mkt_p_home"]):
            mk.append(f"home ML {100 * first['mkt_p_home']:.1f}%")
        if pd.notna(first["mkt_spread"]):
            mk.append(f"home spread {first['mkt_spread']:+.1f}")
        if pd.notna(first["mkt_total"]):
            mk.append(f"total {first['mkt_total']:.1f}")
        note = " (NEUTRAL SITE)" if first["neutral"] else ""
        cols = ["question_text", "probability"] + (["bold"] if show_bold else []) + (
            ["hedged"] if "hedged" in g else []) + [
            "method", "interim", "base_rate", "mkt_props", "alt_check"]
        t = g.set_index("question")[cols].copy()
        for c in ("interim", "base_rate", "mkt_props", "alt_check"):
            t[c] = (100 * pd.to_numeric(t[c], errors="coerce")).round(1)
        lines += [f"## {game}, tip {first['tip_utc']}{note}", "",
                  f"Market: {', '.join(mk) if mk else 'no line'}. mkt_props = standard props via NB/Poisson "
                  "(shown, not used: no history to calibrate it yet); alt_check = alternate lines.", "",
                  md_table(t, fmt="{:.1f}"), ""]
    return "\n".join(lines)


def render_late(changes: pd.DataFrame, game_date: str, report_ts, notes) -> str:
    lines = [f"# Late update for {game_date}: forecasts that moved {LATE_MIN_CHANGE}+ points", "",
             f"Generated {dt.datetime.now():%Y-%m-%d %H:%M} local. Injury report {report_ts or 'UNAVAILABLE'} ET; "
             "free lines re-pulled; total/props from today's cache (no credits).", ""]
    lines += [f"- {n}" for n in notes] + ([""] if notes else [])
    if changes.empty:
        lines += ["Nothing moved by 3+ points: keep what you submitted.", ""]
    else:
        lines += [md_table(changes, fmt="{:.0f}", index=False), ""]
    return "\n".join(lines)


def run(con, game_date: str, hedge_keep: float | None = None, use_injuries: bool = True, late: bool = False,
        alt_check: bool = False, show_bold: bool = False, n_sims: int = 20000,
        out_dir: Path | None = None) -> dict | None:
    from forecaster import market_live
    from forecaster.features.build import build_features_table
    from forecaster.ingest import lines
    from forecaster.ingest.injuries import injury_flags, latest_report
    from forecaster.ingest.schedule import games_on
    from forecaster.labels.build import build_labels
    from forecaster.predict_sim import unsettled_players

    cfg, meta = v2.load_config()
    build_labels(con)
    build_features_table(con)
    upcoming = games_on(game_date)
    if upcoming.empty:
        return None
    report_ts, injuries, flags = None, None, None
    if use_injuries:
        try:
            report_ts, report = latest_report()
            injuries = dict(zip(report["Player Name"], report["Current Status"])) if len(report) else {}
            flags = injury_flags(con, report, upcoming, upcoming["season"].iloc[0])
        except Exception as err:
            log.warning("injury report unavailable: %s", err)
    snap, notes = market_live.snapshot(con, game_date, upcoming, cached_only=late, alt_check=alt_check)
    lines.log_pull(con, market_live.log_rows(snap, upcoming))
    pred = predict_games(con, upcoming, snap, injuries, cfg, hedge_keep, n_sims)
    unsettled = unsettled_players(flags) if use_injuries and report_ts else None

    out_dir = out_dir or ROOT / "reports"
    out_dir.mkdir(parents=True, exist_ok=True)
    prev = last_run(game_date, out_dir) if late else None
    rd = runs_dir(game_date, out_dir)
    rd.mkdir(parents=True, exist_ok=True)
    stamp = dt.datetime.now().strftime("%H%M%S")
    pred.to_csv(rd / f"{stamp}.csv", index=False)
    pred.to_csv(out_dir / f"predictions_{game_date}.csv", index=False)
    if unsettled is not None:
        unsettled.to_csv(out_dir / f"unsettled_{game_date}.csv", index=False)
    md = out_dir / f"predictions_{game_date}.md"
    md.write_text(render_md(pred, game_date, report_ts, unsettled, hedge_keep, notes, meta, show_bold), encoding="utf-8")
    res = {"md": md, "pred": pred, "unsettled": unsettled, "notes": notes}
    if late:
        ch = late_changes(prev, pred)
        late_md = out_dir / f"late_{game_date}_{stamp[:4]}.md"
        late_md.write_text(render_late(ch, game_date, report_ts, notes), encoding="utf-8")
        res.update({"changes": ch, "late_md": late_md, "had_previous": prev is not None})
    return res
