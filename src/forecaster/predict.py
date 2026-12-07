"""Interim daily predictions: schedule -> team features -> interim model -> reports/predictions_<date>.*"""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import pandas as pd

from forecaster.config import ROOT
from forecaster.evaluate.base_rates import md_table
from forecaster.labels.questions import QUESTION_TEXT
from forecaster.models import interim

US_EASTERN = dt.timezone(dt.timedelta(hours=-5))  # NBA lists games by US Eastern date (EST in season)


def default_date() -> str:
    return dt.datetime.now(US_EASTERN).date().isoformat()


def hedge(p, base, keep: float):
    """Move a forecast toward the base rate, keeping `keep` of its deviation (1 = unchanged)."""
    return base + keep * (p - base)


def predict_games(con, upcoming: pd.DataFrame, use_model: pd.Series, hedge_keep: float | None = None,
                  flags: pd.DataFrame | None = None) -> pd.DataFrame:
    """Long table: one row per (game, question) with the final integer probability and its parts."""
    from forecaster.features.build import features_for_matchups

    game_date = pd.Timestamp(upcoming["game_date"].min())
    train = interim.load_training(con)
    train = train[train["game_date"] < game_date]  # explicit: the model only sees games before the slate
    model = interim.InterimModel.fit(train)
    feats = features_for_matchups(con, upcoming).set_index("game_id")
    probs = model.predict(feats)
    bases = model.base_rates()

    flagged_qs = {}
    if flags is not None:
        for game, f in flags.groupby("game"):
            flagged_qs[game] = set(" ".join(f["questions"]).split())

    rows = []
    for _, g in upcoming.iterrows():
        game = f"{g['away_tricode']} @ {g['home_tricode']}"
        f = feats.loc[g["game_id"]]
        enough_history = f["h_gp"] >= interim.MIN_GP and f["a_gp"] >= interim.MIN_GP
        for q in interim.QS:
            p_model = float(probs.loc[g["game_id"], q])
            use = bool(use_model.get(q, False)) and enough_history
            p_final = p_model if use else bases[q]
            row = {
                "game_id": g["game_id"], "game": game,
                "tip_utc": g["tip_utc"], "status": g["status"], "neutral": g["neutral"],
                "question": q.upper(), "question_text": QUESTION_TEXT[q],
                "probability": int(interim.to_submission(p_final)),
                "model_prob": round(p_model, 4), "base_rate": round(bases[q], 4),
                "source": "model" if use else "base rate",
                "injury_risk": q.upper() in flagged_qs.get(game, set()),
            }
            if hedge_keep is not None:
                row["hedged"] = int(interim.to_submission(hedge(p_final, bases[q], hedge_keep)))
            rows.append(row)
    return pd.DataFrame(rows)


def hedge_cost(wf: pd.DataFrame, use_model: pd.Series, keep: float) -> pd.DataFrame:
    """Backtest pts/game vs the base rate for the bot forecast and the hedged forecast, per question."""
    g = wf[wf["eligible"]].copy()
    g["p_bot"] = [pm if use_model.get(q, False) else pb for q, pm, pb in zip(g["q"], g["p_model"], g["p_base"])]
    g["p_hedged"] = hedge(g["p_bot"], g["p_base"], keep)
    base_b = (g["p_base"] - g["y"]) ** 2
    out = pd.DataFrame({
        "bot": 100 * (base_b - (g["p_bot"] - g["y"]) ** 2).groupby(g["q"]).mean(),
        "hedged": 100 * (base_b - (g["p_hedged"] - g["y"]) ** 2).groupby(g["q"]).mean(),
    })
    out.index = out.index.str.upper()
    return out.reindex([q.upper() for q in interim.QS]).dropna(how="all")


def _entry_table(pred: pd.DataFrame, col: str) -> pd.DataFrame:
    return pred.pivot(index="game", columns="question", values=col)[[q.upper() for q in interim.QS]]


def render_md(pred: pd.DataFrame, game_date: str, backtest: dict, flags: pd.DataFrame | None = None,
              report_ts=None, hedge_keep: float | None = None) -> str:
    lines = [f"# Predictions for {game_date} (US date), interim model", "",
             f"Generated {dt.datetime.now():%Y-%m-%d %H:%M} local. Team-level features only: no injuries, "
             "no lineups, no market. **source = base rate** means the walk-forward check found no edge for "
             "that question, so the historical rate is submitted. See reports/interim_backtest.md.", ""]
    lines += ["## Bot entry (model, calibrated: submit as-is)", "",
              md_table(_entry_table(pred, "probability"), fmt="{:.0f}"), ""]
    if hedge_keep is not None:
        cost = hedge_cost(backtest["wf"], backtest["use_model"], hedge_keep)
        lines += [f"## Hand entry (hedged: keeps {hedge_keep:.0%} of the bot's distance from the base rate)", "",
                  md_table(_entry_table(pred, "hedged"), fmt="{:.0f}"), "",
                  f"Backtest cost of hedging: {cost['bot'].sum():.2f} -> {cost['hedged'].sum():.2f} pts/game "
                  "summed over Q1-Q10 (vs a base-rate forecaster). The bot column is the better expected score.", ""]
    lines += ["## Injury flags", ""]
    if flags is None:
        lines += ["Injury report unavailable: check it by hand before submitting.", ""]
    elif flags.empty:
        lines += [f"Report {report_ts} ET: no flagged players for these games.", ""]
    else:
        lines += [f"Report {report_ts} ET. **new absence** = a regular who may sit (team stats include him; "
                  "if he sits they overstate his team). **possible return** = a significant player who has "
                  "been out (team stats exclude him; if he plays they understate his team). Players already out "
                  "long-term are not listed: the stats reflect that. The model does NOT adjust for any of this. "
                  "If the flagged outcome happens (the regular sits, or the absentee returns), consider skipping "
                  "the listed questions for that game. Cells marked * below.", "",
                  md_table(flags.drop(columns=["reason"]), fmt="{:.1f}", index=False), ""]
    full = backtest["full"]
    edge = pd.DataFrame({
        "question": [QUESTION_TEXT[q] for q in interim.QS],
        "source": backtest["use_model"].map({True: "model", False: "base rate"}).values,
        "backtest pts/game": full["pts_per_game"].values,
        f"pts/game {backtest['season']}": backtest["current"]["pts_per_game"].values,
    }, index=[q.upper() for q in interim.QS])
    lines += ["## Which questions use the model", "", md_table(edge, fmt="{:.2f}"), ""]
    for game, g in pred.groupby("game", sort=False):
        first = g.iloc[0]
        note = []
        if first["status"] != "scheduled":
            note.append(f"status: {first['status']}")
        if first["neutral"]:
            note.append("NEUTRAL SITE: home edge in the model does not apply")
        lines += [f"## {game}, tip {first['tip_utc']}" + (f" ({'; '.join(note)})" if note else ""), ""]
        keep_cols = ["question_text", "probability"] + (["hedged"] if "hedged" in g else []) + [
            "model_prob", "base_rate", "source", "injury_risk"]
        t = g.set_index("question")[keep_cols].copy()
        t["injury_risk"] = t["injury_risk"].map({True: "*", False: ""})
        t["model_prob"] = (100 * t["model_prob"]).round(1)
        t["base_rate"] = (100 * t["base_rate"]).round(1)
        lines += [md_table(t, fmt="{:.1f}"), ""]
    return "\n".join(lines)


def fetch_flags(con, upcoming: pd.DataFrame):
    """(report timestamp, flags) or (None, None) if the report can't be fetched."""
    import logging

    from forecaster.ingest.injuries import injury_flags, latest_report

    try:
        ts, report = latest_report()
        return ts, injury_flags(con, report, upcoming, upcoming["season"].iloc[0])
    except Exception as err:
        logging.getLogger(__name__).warning("injury report unavailable: %s", err)
        return None, None


def run(con, game_date: str, out_dir: Path | None = None, hedge_keep: float | None = None,
        injuries: bool = True) -> tuple[Path, pd.DataFrame, pd.DataFrame | None] | None:
    from forecaster.evaluate import interim_backtest
    from forecaster.features.build import build_features_table
    from forecaster.ingest.schedule import games_on
    from forecaster.labels.build import build_labels

    build_labels(con)            # pick up any newly ingested games
    build_features_table(con)
    upcoming = games_on(game_date)
    if upcoming.empty:
        return None
    bt = interim_backtest.run(con)
    interim_backtest.write_report(bt, out_dir)
    report_ts, flags = fetch_flags(con, upcoming) if injuries else (None, None)
    pred = predict_games(con, upcoming, bt["use_model"], hedge_keep, flags)

    out_dir = out_dir or ROOT / "reports"
    out_dir.mkdir(parents=True, exist_ok=True)
    pred.to_csv(out_dir / f"predictions_{game_date}.csv", index=False)
    md = out_dir / f"predictions_{game_date}.md"
    md.write_text(render_md(pred, game_date, bt, flags, report_ts, hedge_keep), encoding="utf-8")
    return md, pred, flags
