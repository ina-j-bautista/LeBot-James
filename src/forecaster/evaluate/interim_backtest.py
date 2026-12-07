"""Walk-forward check of the interim model vs the base rate; decides per question whether to use it."""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import pandas as pd

from forecaster.config import ROOT
from forecaster.evaluate.base_rates import md_table
from forecaster.labels.questions import QUESTION_TEXT
from forecaster.models import interim

BACKTEST_START = "2025-12-01"  # leaves Oct-Nov 2025 (+ early 2024-25) as the first training set


def use_model_rule(full: pd.DataFrame, current: pd.DataFrame) -> pd.Series:
    """Use the model for a question only if it beats the base rate over the whole window AND this season."""
    return (full["pts_per_game"] > 0) & (current["pts_per_game"] > 0)


def run(con, start: str = BACKTEST_START) -> dict:
    data = interim.load_training(con)
    wf = interim.walk_forward(data, start)
    season = data["season"].max()
    full = interim.score(wf)
    cur = interim.score(wf[wf["season"] == season])
    return {"wf": wf, "full": full, "current": cur, "season": season,
            "use_model": use_model_rule(full, cur), "start": start}


def render(res: dict) -> str:
    full, cur, use = res["full"], res["current"], res["use_model"]
    summary = pd.DataFrame({
        "question": [QUESTION_TEXT[q] for q in interim.QS],
        "n": full["n"].astype(int),
        "Brier model": full["brier_model"], "Brier base": full["brier_base"],
        "pts/game": full["pts_per_game"], "t": full["t"],
        f"pts/game {res['season']}": cur["pts_per_game"], f"t {res['season']}": cur["t"],
        "use": use.map({True: "model", False: "base rate"}),
    }, index=interim.QS)
    lines = [
        "# Interim model: walk-forward backtest",
        "",
        f"Generated {dt.datetime.now():%Y-%m-%d %H:%M}. Walk-forward from {res['start']}, refit weekly on games "
        f"strictly before each week. Games where either team has played fewer than {interim.MIN_GP} games "
        f"are excluded (the model falls back to the base rate there anyway). Team stats are shrunk toward "
        f"the league average with k={interim.SHRINK_K} pseudo-games.",
        "",
        "**pts/game** = 100 x (base-rate Brier - model Brier): the RBP-style points the model would gain over "
        "a forecaster who always submits the historical base rate. **t** = paired t-stat of that gain "
        "(|t| >= 2 is roughly significant). **use** = the model is used only where it beats the base rate "
        "over the full window and in the current season; otherwise the prediction is the base rate.",
        "",
        md_table(summary, fmt="{:.3f}"),
        "",
        "## Reliability (full window, model quintiles)",
        "",
    ]
    for q in interim.QS:
        rel = interim.reliability(res["wf"], q)
        rel.index = [f"{iv.left:.2f}-{iv.right:.2f}" for iv in rel.index]
        lines += [f"**{q.upper()}** {QUESTION_TEXT[q]}", "", md_table(rel, fmt="{:.3f}"), ""]
    return "\n".join(lines)


def write_report(res: dict, out_dir: Path | None = None) -> Path:
    out_dir = out_dir or ROOT / "reports"
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "interim_backtest.md"
    path.write_text(render(res), encoding="utf-8")
    table = res["full"].join(res["current"].add_suffix("_current")[["pts_per_game_current", "t_current"]])
    table.assign(use_model=res["use_model"]).to_csv(out_dir / "interim_backtest.csv")
    return path
