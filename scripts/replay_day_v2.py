"""Blind replay of every game on DATE with model v2: no market data (Q1 -> interim), no Odds API calls.

Usage (on a THROWAWAY COPY of the DB: it force-loads games inside the 24 h box-score correction window):
    cp data/nba.duckdb <scratch>/replay.duckdb
    .venv/Scripts/python.exe scripts/replay_day_v2.py <scratch>/replay.duckdb . [results.csv]
Edit DATE below. Old-model numbers come from reports/predictions_<DATE>.csv (must exist).
With a settled-results CSV (Phase 8 format), every forecast is also scored against the REAL crowd:
crowd_brier = my_brier + rbp / (100 x multiplier) per market (evaluate.crowd), pts = 100 x (crowd_brier - Brier).
Writes reports/replay_v2_<DATE>.md and <scratch>/replay_day.csv.
"""
import datetime as dt, logging, sys, warnings
from pathlib import Path
warnings.filterwarnings("ignore"); logging.basicConfig(level=logging.WARNING)
import pandas as pd
pd.set_option("display.width", 220)
from forecaster.ingest.db import connect
from forecaster.ingest.games import ingest_season
from forecaster.labels.build import build_labels
from forecaster.features.build import build_features_table, features_for_matchups
from forecaster.ingest.schedule import games_on
from forecaster.ingest.injuries import latest_report
from forecaster.evaluate.replay import report_time
from forecaster.evaluate.base_rates import md_table
from forecaster.models import v2
from forecaster.models.asof import check_before
from forecaster import predict_v2

DATE, ROOT = "2026-12-07", Path(sys.argv[2])
con = connect(Path(sys.argv[1]))                     # throwaway DB copy
ingest_season(con, "2026-27", today=dt.date(2026, 12, 9))
build_labels(con); build_features_table(con)
cfg, _ = v2.load_config()
up = games_on(DATE)
old = pd.read_csv(ROOT / "reports" / f"predictions_{DATE}.csv", dtype={"game_id": str})
out = []
for _, g in up.iterrows():
    one = up[up["game_id"] == g["game_id"]].reset_index(drop=True)
    ts, rep = latest_report(report_time(g["tip_utc"]))
    inj = dict(zip(rep["Player Name"], rep["Current Status"]))
    check_before(predict_v2.training_data(con, DATE), "game_date", DATE, "training rows")
    check_before(features_for_matchups(con, one), ["h_last_date", "a_last_date"], DATE, "team features")
    pred = predict_v2.predict_games(con, one, {}, inj, cfg, hedge_keep=0.5, n_sims=20000)   # {} = no market
    lab = con.execute("SELECT * FROM labels WHERE game_id = ?", [g["game_id"]]).fetchdf().iloc[0]
    fin = con.execute("SELECT home_pts, away_pts FROM games WHERE game_id = ?", [g["game_id"]]).fetchone()
    o = old[old["game_id"] == g["game_id"]].set_index("question")
    for r in pred.itertuples():
        q = r.question.lower()
        out.append({"game": r.game, "final": f"{g['away_tricode']} {fin[1]} - {fin[0]} {g['home_tricode']}",
                    "report": str(ts), "Q": r.question, "y": int(lab[q]), "method": r.method,
                    "new_bot": r.probability, "new_hedged": r.hedged,
                    "old_bot": int(o.loc[r.question, "probability"]), "old_hedged": int(o.loc[r.question, "hedged"]),
                    "base_season": round(100 * r.base_rate)})
t = pd.DataFrame(out)
ENTRIES = ["new_bot", "new_hedged", "old_bot", "old_hedged"]
crowd_note = "Real-crowd scoring: no results CSV given."
if len(sys.argv) > 3:
    from forecaster.evaluate.crowd import normalize
    res = normalize(pd.read_csv(sys.argv[3]))
    res = res[res["date"].astype(str) == DATE][["game", "question", "my_prob", "result", "crowd", "crowd_brier"]]
    t = t.merge(res.rename(columns={"question": "Q"}), on=["game", "Q"], how="left")
    if t["crowd_brier"].isna().any():
        raise SystemExit(f"{t['crowd_brier'].isna().sum()} forecasts have no settled market in the CSV")
    bad = t[t["result"] != t["y"]]
    if len(bad):        # score the crowd columns on what the contest settled (that is what earns points)
        print("contest result disagrees with our label (contest result used for crowd scoring):")
        print(bad[["game", "Q", "y", "result"]].to_string(index=False))
    t["submitted"] = (100 * t["my_prob"]).round().astype(int)
    t["crowd_mean"] = (100 * t["crowd"]).round().astype(int)
    ENTRIES.append("submitted")
    for c in ENTRIES:
        t[f"crowd_{c}"] = 100 * (t["crowd_brier"] - (t[c] / 100 - t["result"]) ** 2)
    mism = "; ".join(f"{r.game} {r.Q}: our label {'Yes' if r.y else 'No'}, contest {'Yes' if r.result else 'No'}"
                     for r in bad.itertuples()) or "none"
    crowd_note = ("Real crowd: from the settled-results CSV, crowd_brier = my Brier + RBP / (100 x multiplier) per "
                  "market (the crowd's AVERAGE Brier), scored on the CONTEST's result. submitted = what LeBot actually "
                  "entered (crowd_submitted reproduces its real RBP). Contest result vs our label mismatches: "
                  f"{mism}. Base-rate columns (pts_*) use our labels.")
for c in ("new_bot", "new_hedged", "old_bot", "old_hedged"):
    t[f"pts_{c}"] = 100 * ((t["base_season"] / 100 - t["y"]) ** 2 - (t[c] / 100 - t["y"]) ** 2)
    t[f"pts50_{c}"] = 100 * ((0.5 - t["y"]) ** 2 - (t[c] / 100 - t["y"]) ** 2)
t.to_csv(Path(sys.argv[1]).with_name("replay_day.csv"), index=False)
pc = [c for c in t if c.startswith("pts_")]
cc = [c for c in t if c.startswith("crowd_") and c not in ("crowd_brier", "crowd_mean")]
per_game = t.groupby("game", sort=False)[cc + pc].sum()
per_q = t.groupby("Q", sort=False)[cc + pc].sum()
print(per_game.round(1)); print(per_q.round(1)); print(t[cc + pc].sum().round(2))
print(t[[c for c in t if c.startswith("pts50_")]].sum().round(1))
lines = [f"# Blind replay of {DATE} with model v2 (4 games, 40 forecasts)", "",
         f"Generated {dt.datetime.now():%Y-%m-%d %H:%M}. Data strictly before {DATE} (hard guard); official injury "
         "report ~1 h before each tip.", "",
         "**No market data**: no pre-game line was ever pulled for these games and the replay spends no Odds API "
         "credits, so Q1 falls back to the interim model, Q6 to the current-season base rate and Q7 uses the "
         "team-scoring total proxy. This UNDERSTATES the live model on Q1 (the market was its largest tested gain).", "",
         "old = what the previous model (calibrated simulator) produced that morning. crowd_* = points vs the REAL "
         "crowd; pts_* = points vs a crowd at the current-season base rate. Points = 100 x (crowd Brier - my Brier), "
         "summed over the forecasts.", "", crowd_note, "",
         "## Totals", "", md_table(t[cc + pc].sum().to_frame("total").T, fmt="{:.2f}", index=False), "",
         "## Per game", "", md_table(per_game, fmt="{:.1f}"), "", "## Per question", "", md_table(per_q, fmt="{:.1f}"), ""]
for game, g in t.groupby("game", sort=False):
    lines += [f"## {game} (final {g['final'].iloc[0]}; injury report {g['report'].iloc[0]} ET)", "",
              md_table(g[[c for c in ["Q", "y", "method", "new_bot", "new_hedged", "old_bot", "old_hedged", "submitted",
                                      "crowd_mean", "base_season", "crowd_new_bot", "crowd_new_hedged", "crowd_submitted",
                                      "pts_new_bot"] if c in g]], fmt="{:.1f}", index=False), ""]
(ROOT / "reports" / f"replay_v2_{DATE}.md").write_text("\n".join(lines), encoding="utf-8")
print("wrote", ROOT / "reports" / f"replay_v2_{DATE}.md")
