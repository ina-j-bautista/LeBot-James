"""Backtest of the q10_game shadow (simulator P(losing team's top scorer has 25+)) vs the Q10 base rate.

q10_game: the Q10 share from sim_backtest. Each game was simulated with data from before its date and the
official injury report at 17:00 ET. Simulator parameters were fitted on 2023-24/2024-25 only, so 2025-26 and
2026-27 are out of sample.
Base rate: what we submit live. Current-season Yes rate over games before the date, shrunk toward last season
(v2.season_base), recomputed for every date.

Both are scored as submitted (integers 1-99). Difference = base-rate Brier - q10_game Brier, paired per game:
positive = q10_game is better.
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import numpy as np
import pandas as pd

from forecaster.config import ROOT
from forecaster.evaluate.base_rates import md_table
from forecaster.models import interim, v2

SEASONS = ("2025-26", "2026-27")
BUCKETS = ["<40", "40-55", "55-70", ">70"]
Z90, Z95 = 1.645, 1.960


def base_rates(labels: pd.DataFrame, games: pd.DataFrame) -> pd.Series:
    """season_base of Q10 for each game, from labels strictly before its date."""
    gd = pd.to_datetime(labels["game_date"])
    by_day = {(d, s): v2.season_base(labels[gd < d], s, "q10")
              for d, s in games[["game_date", "season"]].drop_duplicates().itertuples(index=False)}
    return pd.Series([by_day[k] for k in zip(games["game_date"], games["season"])], index=games.index)


def load_rows(con) -> pd.DataFrame:
    """One row per simulated game: y, p_game, p_base (both as submitted, 0-1)."""
    from forecaster.evaluate.backtest import params_hash
    from forecaster.models.simulator import SimParams

    labels = con.execute("SELECT game_id, game_date, season, q10 FROM labels WHERE q10 IS NOT NULL").fetchdf()
    labels["game_date"] = pd.to_datetime(labels["game_date"])
    sims = con.execute("SELECT game_id, p_sim FROM sim_backtest WHERE q = 'q10' AND params = ?",
                       [params_hash(SimParams.load())]).fetchdf()
    d = labels[labels["season"].isin(SEASONS)].merge(sims, on="game_id").sort_values(["game_date", "game_id"])
    d["p_base"] = interim.to_submission(base_rates(labels, d).to_numpy()) / 100
    d["p_game"] = interim.to_submission(d["p_sim"].to_numpy()) / 100
    return d.rename(columns={"q10": "y"}).reset_index(drop=True)


def summarize(d: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for name, g in [*d.groupby("season"), ("both", d)]:
        b_base, b_game = (g["p_base"] - g["y"]) ** 2, (g["p_game"] - g["y"]) ** 2
        diff = b_base - b_game
        se = float(diff.std(ddof=1) / np.sqrt(len(g)))
        rows.append({"season": name, "games": len(g), "yes rate": g["y"].mean(), "mean base": g["p_base"].mean(),
                     "mean q10_game": g["p_game"].mean(), "Brier base": b_base.mean(), "Brier q10_game": b_game.mean(),
                     "diff": diff.mean(), "90% lo": diff.mean() - Z90 * se, "90% hi": diff.mean() + Z90 * se,
                     "95% lo": diff.mean() - Z95 * se, "95% hi": diff.mean() + Z95 * se})
    return pd.DataFrame(rows)


def bucket_of(pct: float) -> str:
    """AMBIGUITY: the buckets share their edges; 40 and 55 go up, 70 stays in 55-70 (">70" is literal)."""
    return "<40" if pct < 40 else "40-55" if pct < 55 else "55-70" if pct <= 70 else ">70"


def calibration(d: pd.DataFrame) -> pd.DataFrame:
    b = (100 * d["p_game"]).round().map(bucket_of)
    rows = []
    for name in BUCKETS:
        g, n = d[b == name], int((b == name).sum())
        y = g["y"].mean() if n else np.nan
        rows.append({"q10_game bucket": name, "games": n, "mean forecast %": 100 * g["p_game"].mean(),
                     "actual yes %": 100 * y, "+/- (95%)": 100 * Z95 * np.sqrt(y * (1 - y) / n) if n else np.nan,
                     "mean base %": 100 * g["p_base"].mean(),
                     "diff": ((g["p_base"] - g["y"]) ** 2 - (g["p_game"] - g["y"]) ** 2).mean()})
    return pd.DataFrame(rows)


def render(d: pd.DataFrame, summary: pd.DataFrame, cal: pd.DataFrame) -> str:
    return "\n".join([
        "# Backtest: q10_game (shadow) vs the Q10 base rate", "",
        f"Generated {dt.datetime.now():%Y-%m-%d %H:%M}. {len(d)} games, {d['game_date'].min().date()} to "
        f"{d['game_date'].max().date()}; both teams had 5+ games played.", "",
        "q10_game = share of simulated games in which the losing team's top scorer has 25+ (points and result drawn "
        "together). Only data from before each game and the 17:00 ET injury report; simulator parameters fitted on "
        "2023-24/2024-25. Base rate = the current-season rate we submit, recomputed for each date.", "",
        "diff = Brier base - Brier q10_game, paired per game: **positive = q10_game better**. x100 = contest points "
        "per game.", "", "## Brier score", "", md_table(summary, fmt="{:.4f}", index=False), "",
        "## Calibration of q10_game", "", md_table(cal, fmt="{:.3f}", index=False), "",
        "Promotion needs a backtest win AND a lead over 100+ live forecasts (`review`).", ""])


def run(con, out_dir: Path | None = None) -> dict:
    d = load_rows(con)
    summary, cal = summarize(d), calibration(d)
    path = (out_dir or ROOT / "reports") / "backtest_q10_game.md"
    path.write_text(render(d, summary, cal), encoding="utf-8")
    return {"rows": d, "summary": summary, "calibration": cal, "path": path}
