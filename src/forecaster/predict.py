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


def predict_games(con, upcoming: pd.DataFrame, use_model: pd.Series) -> pd.DataFrame:
    """Long table: one row per (game, question) with the final integer probability and its parts."""
    from forecaster.features.build import features_for_matchups

    game_date = pd.Timestamp(upcoming["game_date"].min())
    train = interim.load_training(con)
    train = train[train["game_date"] < game_date]  # explicit: the model only sees games before the slate
    model = interim.InterimModel.fit(train)
    feats = features_for_matchups(con, upcoming).set_index("game_id")
    probs = model.predict(feats)
    bases = model.base_rates()

    rows = []
    for _, g in upcoming.iterrows():
        f = feats.loc[g["game_id"]]
        enough_history = f["h_gp"] >= interim.MIN_GP and f["a_gp"] >= interim.MIN_GP
        for q in interim.QS:
            p_model = float(probs.loc[g["game_id"], q])
            use = bool(use_model.get(q, False)) and enough_history
            rows.append({
                "game_id": g["game_id"], "game": f"{g['away_tricode']} @ {g['home_tricode']}",
                "tip_utc": g["tip_utc"], "status": g["status"], "neutral": g["neutral"],
                "question": q.upper(), "question_text": QUESTION_TEXT[q],
                "probability": int(interim.to_submission(p_model if use else bases[q])),
                "model_prob": round(p_model, 4), "base_rate": round(bases[q], 4),
                "source": "model" if use else "base rate",
            })
    return pd.DataFrame(rows)


def render_md(pred: pd.DataFrame, game_date: str, backtest: dict) -> str:
    lines = [f"# Predictions for {game_date} (US date), interim model", "",
             f"Generated {dt.datetime.now():%Y-%m-%d %H:%M} local. Team-level features only: no injuries, "
             "no lineups, no market. **source = base rate** means the walk-forward check found no edge for "
             "that question, so the historical rate is submitted. See reports/interim_backtest.md.", ""]
    wide = pred.pivot(index="game", columns="question", values="probability")[[q.upper() for q in interim.QS]]
    lines += ["## Summary (integers to submit)", "", md_table(wide, fmt="{:.0f}"), ""]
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
        t = g.set_index("question")[["question_text", "probability", "model_prob", "base_rate", "source"]]
        t["model_prob"] = (100 * t["model_prob"]).round(1)
        t["base_rate"] = (100 * t["base_rate"]).round(1)
        lines += [md_table(t, fmt="{:.1f}"), ""]
    return "\n".join(lines)


def run(con, game_date: str, out_dir: Path | None = None) -> tuple[Path, pd.DataFrame] | None:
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
    pred = predict_games(con, upcoming, bt["use_model"])

    out_dir = out_dir or ROOT / "reports"
    out_dir.mkdir(parents=True, exist_ok=True)
    pred.to_csv(out_dir / f"predictions_{game_date}.csv", index=False)
    md = out_dir / f"predictions_{game_date}.md"
    md.write_text(render_md(pred, game_date, bt), encoding="utf-8")
    return md, pred
