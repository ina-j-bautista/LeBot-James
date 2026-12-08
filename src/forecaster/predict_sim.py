"""Phase 7 daily run: schedule + latest injury report -> simulator -> per-question calibration
-> reports/predictions_<date>.md/.csv.

Each question uses the method Phase 6 chose (models/calibration.json): a calibrated simulator, a
stack of simulator + interim model, the interim model, the raw simulator or the base rate. The
simulator itself adjusts for every listed player's status (Out / Doubtful / Questionable /
Probable), so injuries are in the numbers; key players still Questionable or Doubtful are flagged
so the run can be repeated closer to tip-off.
"""

from __future__ import annotations

import datetime as dt
import logging
from pathlib import Path

import pandas as pd

from forecaster.config import ROOT
from forecaster.evaluate.base_rates import md_table
from forecaster.labels.questions import QUESTION_TEXT
from forecaster.models import calibrate, interim

log = logging.getLogger(__name__)
QS = interim.QS
UNSETTLED = {"Questionable", "Doubtful"}


def final_prob(method, p_sim: float, p_interim: float, p_base: float) -> float:
    """Apply one question's chosen method. `method` is a Calibrator or one of base/interim/sim."""
    if isinstance(method, calibrate.Calibrator):
        row = pd.DataFrame({"p_sim": [p_sim], "p_interim": [p_interim]})
        return float(method.predict(row)[0])
    return {"base": p_base, "interim": p_interim, "sim": p_sim}[method]


def method_name(method) -> str:
    return method.method if isinstance(method, calibrate.Calibrator) else method


def hedge(p: float, base: float, keep: float) -> float:
    return base + keep * (p - base)


def unsettled_players(flags: pd.DataFrame | None) -> pd.DataFrame:
    """Flagged key players whose status is still open (Questionable/Doubtful): re-run closer to tip."""
    if flags is None or flags.empty:
        return pd.DataFrame(columns=["game", "team", "player", "status", "ppg", "mpg"])
    f = flags[flags["status"].isin(UNSETTLED)]
    return f[["game", "team", "player", "status", "ppg", "mpg"]]


def predict_games(con, upcoming: pd.DataFrame, injuries: dict[str, str] | None,
                  calib: dict, hedge_keep: float | None = None, n_sims: int = 20000) -> pd.DataFrame:
    from forecaster.features.build import features_for_matchups
    from forecaster.models.game import simulate

    game_date = pd.Timestamp(upcoming["game_date"].min())
    train = interim.load_training(con)
    model = interim.InterimModel.fit(train[train["game_date"] < game_date])
    feats = features_for_matchups(con, upcoming).set_index("game_id")
    p_int, bases = model.predict(feats), model.base_rates()

    rows, cache = [], {}
    for _, g in upcoming.iterrows():
        sim = simulate(con, int(g["home_team_id"]), int(g["away_team_id"]), game_date, injuries=injuries,
                       n=n_sims, seed=0, cache=cache)
        game = f"{g['away_tricode']} @ {g['home_tricode']}"
        for q in QS:
            m = calib.get(q, "base")
            p = final_prob(m, sim[q], float(p_int.loc[g["game_id"], q]), bases[q])
            row = {"game_id": g["game_id"], "game": game, "tip_utc": g["tip_utc"], "status": g["status"],
                   "neutral": g["neutral"], "question": q.upper(), "question_text": QUESTION_TEXT[q],
                   "probability": int(interim.to_submission(p)), "method": method_name(m),
                   "sim_raw": round(sim[q], 4), "interim": round(float(p_int.loc[g["game_id"], q]), 4),
                   "base_rate": round(bases[q], 4)}
            if hedge_keep is not None:
                row["hedged"] = int(interim.to_submission(hedge(p, bases[q], hedge_keep)))
            rows.append(row)
    return pd.DataFrame(rows)


def _entry(pred: pd.DataFrame, col: str) -> pd.DataFrame:
    return pred.pivot(index="game", columns="question", values=col)[[q.upper() for q in QS]]


def render_md(pred: pd.DataFrame, game_date: str, report_ts, unsettled: pd.DataFrame | None,
              hedge_keep: float | None) -> str:
    methods = pred.drop_duplicates("question").set_index("question")[["question_text", "method"]]
    lines = [f"# Predictions for {game_date} (US date), calibrated simulator", "",
             f"Generated {dt.datetime.now():%Y-%m-%d %H:%M} local. Injury report: "
             f"{report_ts if report_ts else 'UNAVAILABLE (check injuries by hand)'} ET. The simulator adjusts for "
             "every listed player's status. Per-question method chosen by the Phase 6 walk-forward backtest "
             "(reports/backtest.md).", "",
             "## Bot entry (calibrated: submit as-is)", "", md_table(_entry(pred, "probability"), fmt="{:.0f}"), ""]
    if hedge_keep is not None:
        lines += [f"## Hand entry (hedged: keeps {hedge_keep:.0%} of the bot's distance from the base rate)", "",
                  md_table(_entry(pred, "hedged"), fmt="{:.0f}"), ""]
    lines += ["## Re-run before tip?", ""]
    if unsettled is None:
        lines += ["Injury report unavailable.", ""]
    elif unsettled.empty:
        lines += ["No key player is still Questionable or Doubtful: these numbers should hold.", ""]
    else:
        lines += ["These key players' status is still open. The simulator uses a play probability for them "
                  "(Questionable ~55%, Doubtful ~15%); re-run once their status is final.", "",
                  md_table(unsettled, fmt="{:.1f}", index=False), ""]
    lines += ["## Method per question", "", md_table(methods, fmt="{}"), ""]
    for game, g in pred.groupby("game", sort=False):
        first = g.iloc[0]
        note = " (NEUTRAL SITE: home advantage in the simulator does not apply)" if first["neutral"] else ""
        if first["status"] != "scheduled":
            note += f" (status: {first['status']})"
        t = g.set_index("question")[["question_text", "probability"] + (["hedged"] if "hedged" in g else [])
                                    + ["method", "sim_raw", "interim", "base_rate"]].copy()
        for c in ("sim_raw", "interim", "base_rate"):
            t[c] = (100 * t[c]).round(1)
        lines += [f"## {game}, tip {first['tip_utc']}{note}", "", md_table(t, fmt="{:.1f}"), ""]
    return "\n".join(lines)


def run(con, game_date: str, hedge_keep: float | None = None, use_injuries: bool = True,
        n_sims: int = 20000, out_dir: Path | None = None):
    from forecaster.features.build import build_features_table
    from forecaster.ingest.injuries import injury_flags, latest_report
    from forecaster.ingest.schedule import games_on
    from forecaster.labels.build import build_labels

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
    calib = calibrate.load() if calibrate.CALIB_PATH.exists() else {q: "sim" for q in QS}
    pred = predict_games(con, upcoming, injuries, calib, hedge_keep, n_sims)
    unsettled = unsettled_players(flags) if use_injuries and report_ts else None

    out_dir = out_dir or ROOT / "reports"
    out_dir.mkdir(parents=True, exist_ok=True)
    pred.to_csv(out_dir / f"predictions_{game_date}.csv", index=False)
    if unsettled is not None:
        unsettled.to_csv(out_dir / f"unsettled_{game_date}.csv", index=False)
    md = out_dir / f"predictions_{game_date}.md"
    md.write_text(render_md(pred, game_date, report_ts, unsettled, hedge_keep), encoding="utf-8")
    return md, pred, unsettled
