"""Phase 4 check: simulator vs actual results on past games, next to the base rate and the interim model.

Injuries come from the official report as it stood at REPORT_HOUR ET on the game date (nbainjuries),
never from the post-game inactive list, so the check sees only what was known before tip-off.
"""

from __future__ import annotations

import datetime as dt
import logging
import time
from pathlib import Path

import numpy as np
import pandas as pd

from forecaster.config import ROOT
from forecaster.evaluate.base_rates import md_table
from forecaster.labels.questions import QUESTION_TEXT
from forecaster.models import game as gm
from forecaster.models import interim
from forecaster.models.simulator import SimParams

log = logging.getLogger(__name__)
REPORT_HOUR = 17   # 5 PM ET: before almost every tip (weekend matinees excepted, see notes in the report)


def injuries_at(game_date) -> tuple[str | None, dict[str, str] | None]:
    """{player name: status} from the official report at REPORT_HOUR ET on game_date."""
    from forecaster.ingest.injuries import latest_report

    when = dt.datetime.combine(pd.Timestamp(game_date).date(), dt.time(REPORT_HOUR, 0))
    try:
        ts, rep = latest_report(when)
    except Exception as err:
        log.warning("no injury report for %s: %s", game_date, err)
        return None, None
    if rep.empty:
        return str(ts), {}
    return str(ts), dict(zip(rep["Player Name"], rep["Current Status"]))


def pick_games(con, start: str, end: str | None, n_games: int, seed: int = 0) -> pd.DataFrame:
    g = con.execute("""SELECT f.game_id, f.game_date, f.season, f.home_team_id, f.away_team_id, f.h_gp, f.a_gp,
                              gm.home_tricode, gm.away_tricode, gm.home_pts, gm.away_pts
                       FROM features f JOIN games gm USING (game_id) JOIN labels USING (game_id)
                       WHERE f.game_date >= ? AND (? IS NULL OR f.game_date <= ?)""",
                    [start, end, end]).fetchdf()
    g = g[(g["h_gp"] >= interim.MIN_GP) & (g["a_gp"] >= interim.MIN_GP)]
    if len(g) > n_games:
        g = g.sample(n_games, random_state=seed)
    return g.sort_values(["game_date", "game_id"]).reset_index(drop=True)


def run(con, start: str = "2026-11-10", end: str | None = None, n_games: int = 150, n_sims: int = 5000,
        injuries: bool = True, prm: SimParams | None = None) -> dict:
    prm = prm or SimParams.load()
    games = pick_games(con, start, end, n_games)
    labels = con.execute("SELECT * FROM labels").fetchdf()
    labels["game_date"] = pd.to_datetime(labels["game_date"])
    first = pd.Timestamp(games["game_date"].min())

    # comparison forecasters, fitted only on games before the first game of the check
    train = interim.load_training(con)
    model = interim.InterimModel.fit(train[train["game_date"] < first])
    feats = con.execute("SELECT * FROM features WHERE game_id IN (SELECT UNNEST(?))",
                        [games["game_id"].tolist()]).fetchdf().set_index("game_id")
    p_int = model.predict(feats)
    base = model.base_rates()

    rows, reports, timings, cache = [], {}, [], {}
    for _, g in games.iterrows():
        day = str(pd.Timestamp(g["game_date"]).date())
        if injuries and day not in reports:
            reports[day] = injuries_at(day)
        rep_ts, inj = reports.get(day, (None, None))
        t0 = time.perf_counter()
        probs = gm.simulate(con, int(g["home_team_id"]), int(g["away_team_id"]), g["game_date"],
                            injuries=inj, n=n_sims, seed=0, game_id=g["game_id"], prm=prm, cache=cache)
        timings.append(time.perf_counter() - t0)
        lab = labels.set_index("game_id").loc[g["game_id"]]
        for q in interim.QS:
            if pd.isna(lab[q]):
                continue
            rows.append({"game_id": g["game_id"], "game_date": day,
                         "game": f"{g['away_tricode']} @ {g['home_tricode']}",
                         "score": f"{int(g['away_pts'])}-{int(g['home_pts'])}", "q": q, "y": int(lab[q]),
                         "p_sim": probs[q], "p_interim": float(p_int.loc[g["game_id"], q]), "p_base": base[q],
                         "report": rep_ts})
    long = pd.DataFrame(rows)
    return {"long": long, "summary": summarize(long), "timing": float(np.mean(timings)), "n_sims": n_sims,
            "start": start, "end": end or str(long["game_date"].max()), "n_games": len(games), "prm": prm}


def summarize(long: pd.DataFrame) -> pd.DataFrame:
    out = []
    for q, g in long.groupby("q", sort=False):
        b = {k: ((g[f"p_{k}"] - g["y"]) ** 2) for k in ("sim", "interim", "base")}
        gain = b["base"] - b["sim"]
        se = gain.std(ddof=1) / np.sqrt(len(g)) if len(g) > 1 else np.nan
        out.append({"q": q.upper(), "n": len(g), "actual": g["y"].mean(), "mean p_sim": g["p_sim"].mean(),
                    "Brier sim": b["sim"].mean(), "Brier interim": b["interim"].mean(),
                    "Brier base": b["base"].mean(), "sim pts/game vs base": 100 * gain.mean(),
                    "t": gain.mean() / se if se and se > 0 else np.nan,
                    "interim pts/game vs base": 100 * (b["base"] - b["interim"]).mean()})
    return pd.DataFrame(out).set_index("q")


def game_table(long: pd.DataFrame, game_id: str) -> pd.DataFrame:
    g = long[long["game_id"] == game_id].copy()
    g["question"] = g["q"].map(QUESTION_TEXT)
    g["sim"] = (100 * g["p_sim"]).round().astype(int)
    g["interim"] = (100 * g["p_interim"]).round().astype(int)
    g["base"] = (100 * g["p_base"]).round().astype(int)
    g["actual"] = g["y"].map({1: "Yes", 0: "No"})
    g["Q"] = g["q"].str.upper()
    return g.set_index("Q")[["question", "sim", "interim", "base", "actual"]]


def render(res: dict, detail_games: int = 5) -> str:
    long, s = res["long"], res["summary"]
    lines = [f"# Simulator check (Phase 4): {res['start']} to {res['end']}", "",
             f"Generated {dt.datetime.now():%Y-%m-%d %H:%M}. {res['n_games']} games (random sample, both teams "
             f"with 5+ games), {res['n_sims']:,} simulations each, {res['timing']:.2f} s per game "
             f"(at 20,000 simulations expect about {res['timing'] * 20000 / res['n_sims']:.1f} s). Injuries: "
             f"official report at {REPORT_HOUR}:00 ET on the game date. The interim model and the base rates are "
             "fitted on games before the first game of the check; the simulator's parameters on 2023-24/2024-25 only.",
             "", "pts/game = 100 x (Brier of the base rate - Brier of the forecast): positive = better than "
             "the base rate. t = paired t-statistic of the simulator's gain. Uncalibrated (calibration is Phase 6).", "",
             md_table(s, fmt="{:.3f}"), "",
             f"Sum over Q1-Q10: simulator {s['sim pts/game vs base'].sum():.2f}, interim "
             f"{s['interim pts/game vs base'].sum():.2f} pts/game.", ""]
    lines += ["## Five games in detail", ""]
    for gid in long["game_id"].drop_duplicates().tail(detail_games):
        g = long[long["game_id"] == gid].iloc[0]
        lines += [f"### {g['game']} ({g['game_date']}), final {g['score']} (away-home)", "",
                  md_table(game_table(long, gid), fmt="{:.0f}"), ""]
    lines += ["## Parameters used", "", "```", str(res["prm"]), "```", ""]
    return "\n".join(lines)


def write_report(res: dict, out_dir: Path | None = None) -> Path:
    out_dir = out_dir or ROOT / "reports"
    out_dir.mkdir(parents=True, exist_ok=True)
    res["long"].to_csv(out_dir / "sim_check.csv", index=False)
    path = out_dir / "sim_check.md"
    path.write_text(render(res), encoding="utf-8")
    return path
