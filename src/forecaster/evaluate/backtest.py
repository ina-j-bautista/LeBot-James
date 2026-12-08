"""Phase 6: walk-forward backtest of the simulator, per-question calibration, reports/backtest.md.

1. run_sims(): simulate every eligible game in the window with data from before its date and the
   official injury report at 17:00 ET that day. Results go to the sim_backtest table, keyed by a
   hash of the simulator parameters, so the job resumes where it stopped.
2. evaluate(): join the interim model's walk-forward predictions (refit weekly) and the base rate,
   fit every calibrator walk-forward (models/calibrate.py), score, and choose one method per question.
3. finalize(): refit the chosen calibrators on all backtest rows -> models/calibration.json.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import logging
import time
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pandas as pd

from forecaster.config import ROOT
from forecaster.evaluate.base_rates import md_table
from forecaster.evaluate.sim_check import injuries_at
from forecaster.labels.questions import QUESTION_TEXT
from forecaster.models import calibrate, interim
from forecaster.models import game as gm
from forecaster.models.simulator import SimParams

log = logging.getLogger(__name__)

START, END = "2025-11-05", None      # 2025-26 from early November (teams need 5+ games) to the latest game
N_SIMS = 4000

TABLE_SQL = """
CREATE TABLE IF NOT EXISTS sim_backtest (
    game_id VARCHAR, q VARCHAR, game_date DATE, season VARCHAR, p_sim DOUBLE,
    n_sims INTEGER, report VARCHAR, params VARCHAR, PRIMARY KEY (game_id, q, params)
)"""


def params_hash(prm: SimParams) -> str:
    return hashlib.sha1(json.dumps(asdict(prm), sort_keys=True).encode()).hexdigest()[:10]


def eligible_games(con, start: str, end: str | None) -> pd.DataFrame:
    g = con.execute("""SELECT f.game_id, f.game_date, f.season, f.home_team_id, f.away_team_id, f.h_gp, f.a_gp
                       FROM features f JOIN labels USING (game_id)
                       WHERE f.game_date >= ? AND (? IS NULL OR f.game_date <= ?)
                       ORDER BY f.game_date, f.game_id""", [start, end, end]).fetchdf()
    return g[(g["h_gp"] >= interim.MIN_GP) & (g["a_gp"] >= interim.MIN_GP)].reset_index(drop=True)


def run_sims(con, start: str = START, end: str | None = END, n_sims: int = N_SIMS,
             prm: SimParams | None = None) -> int:
    """Simulate games not yet in sim_backtest for these parameters. Returns games simulated."""
    prm = prm or SimParams.load()
    ph = params_hash(prm)
    con.execute(TABLE_SQL)
    done = {r[0] for r in con.execute("SELECT DISTINCT game_id FROM sim_backtest WHERE params = ?", [ph]).fetchall()}
    todo = eligible_games(con, start, end)
    todo = todo[~todo["game_id"].isin(done)]
    log.info("backtest: %d games to simulate (%d already done, params %s)", len(todo), len(done), ph)
    cache, reports, t0 = {}, {}, time.perf_counter()
    for i, g in enumerate(todo.itertuples(index=False), 1):
        day = str(pd.Timestamp(g.game_date).date())
        if day not in reports:
            reports[day] = injuries_at(day)
        rep_ts, inj = reports[day]
        probs = gm.simulate(con, int(g.home_team_id), int(g.away_team_id), g.game_date, injuries=inj,
                            n=n_sims, seed=0, game_id=g.game_id, prm=prm, cache=cache)
        con.executemany("INSERT OR REPLACE INTO sim_backtest VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                        [[g.game_id, q, g.game_date, g.season, p, n_sims, rep_ts, ph] for q, p in probs.items()])
        if i % 50 == 0:
            rate = (time.perf_counter() - t0) / i
            log.info("backtest: %d/%d games, %.2f s/game, ~%.0f min left", i, len(todo), rate,
                     rate * (len(todo) - i) / 60)
    return len(todo)


def load_rows(con, prm: SimParams, start: str = START) -> pd.DataFrame:
    """Long table (game, q) with y, p_sim, p_interim, p_base, season."""
    sims = con.execute("SELECT game_id, q, p_sim FROM sim_backtest WHERE params = ?", [params_hash(prm)]).fetchdf()
    wf = interim.walk_forward(interim.load_training(con), start)
    wf = wf[wf["eligible"]].rename(columns={"p_model": "p_interim"})
    d = wf.merge(sims, on=["game_id", "q"], how="inner")
    return d[["game_id", "game_date", "season", "q", "y", "p_sim", "p_interim", "p_base"]]


def evaluate(rows: pd.DataFrame) -> dict:
    """Walk-forward calibration per question; summary table and choices."""
    per_q, summary, choices = {}, [], {}
    seasons = sorted(rows["season"].unique())
    for q in interim.QS:
        d = calibrate.walk_forward(rows[rows["q"] == q])
        scored = d.dropna(subset=[f"p_{m}" for m in calibrate.FITTED])
        per_q[q] = scored
        choice = calibrate.choose(scored, seasons)
        choices[q] = choice
        b = {m: calibrate.brier(scored[f"p_{m}"], scored["y"]) for m in calibrate.CANDIDATES}
        row = {"Q": q.upper(), "n": len(scored), "yes rate": scored["y"].mean()}
        row.update({f"Brier {m}": v for m, v in b.items()})
        row["BSS chosen"] = 1 - b[choice] / b["base"]
        row["pts/game chosen"] = 100 * (b["base"] - b[choice])
        row["chosen"] = choice
        for s in seasons:
            g = scored[scored["season"] == s]
            row[f"pts/game {s}"] = 100 * (calibrate.brier(g["p_base"], g["y"]) - calibrate.brier(g[f"p_{choice}"], g["y"]))
        summary.append(row)
    return {"per_q": per_q, "summary": pd.DataFrame(summary).set_index("Q"), "choices": choices,
            "seasons": seasons}


def finalize(rows: pd.DataFrame, choices: dict[str, str]) -> dict:
    """Refit the chosen calibrators on every backtest row and save them."""
    final = {}
    for q, m in choices.items():
        final[q] = calibrate.Calibrator.fit(m, rows[rows["q"] == q]) if m in calibrate.FITTED else m
    calibrate.save(final)
    return final


def reliability(scored: pd.DataFrame, col: str, bins: int = 10) -> pd.DataFrame:
    edges = np.linspace(0, 1, bins + 1)
    cut = pd.cut(scored[col], edges, include_lowest=True)
    t = scored.groupby(cut, observed=True).agg(n=("y", "size"), mean_pred=(col, "mean"), actual=("y", "mean"))
    return t[t["n"] > 0]


def render(ev: dict, start: str, png: str | None) -> str:
    s = ev["summary"]
    lines = [f"# Backtest and calibration (Phase 6), from {start}", "",
             f"Generated {dt.datetime.now():%Y-%m-%d %H:%M}. Walk-forward: the simulator uses only data from before each "
             "game's date and the official injury report at 17:00 ET that day; its parameters were fitted on "
             "2023-24/2024-25 only. Calibrators refit every "
             f"{calibrate.BLOCK_DAYS} days on earlier predictions only (first {calibrate.MIN_FIT} games are warm-up, "
             "so n is smaller than the number of games simulated). Interim model refit weekly.", "",
             "**chosen** = best walk-forward Brier among methods that beat the base rate in every season; otherwise "
             "the base rate. pts/game = 100 x (Brier base - Brier chosen), the contest's points per game against a "
             "crowd that submits base rates.", "",
             md_table(s, fmt="{:.4f}"), "",
             f"Sum of pts/game over Q1-Q10 (chosen methods): {s['pts/game chosen'].sum():.2f}.", ""]
    if png:
        lines += ["## Reliability (chosen method)", "", f"![reliability]({png})", ""]
    lines += ["## Reliability tables", ""]
    for q in interim.QS:
        col = f"p_{ev['choices'][q]}"
        lines += [f"### {q.upper()}: {QUESTION_TEXT[q]} ({ev['choices'][q]})", "",
                  md_table(reliability(ev["per_q"][q], col).reset_index(drop=True), fmt="{:.3f}", index=False), ""]
    return "\n".join(lines)


def write_report(ev: dict, start: str, out_dir: Path | None = None) -> Path:
    from forecaster.evaluate.plots import reliability_grid

    out_dir = out_dir or ROOT / "reports"
    out_dir.mkdir(parents=True, exist_ok=True)
    png = reliability_grid(ev, out_dir / "reliability.png")
    path = out_dir / "backtest.md"
    path.write_text(render(ev, start, png.name if png else None), encoding="utf-8")
    pd.concat([d.assign(q=q) for q, d in ev["per_q"].items()]).to_csv(out_dir / "backtest.csv", index=False)
    return path
