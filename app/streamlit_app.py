"""Local UI: streamlit run app/streamlit_app.py

Plain built-in widgets only. Every number comes from functions in src/forecaster; no model logic here.
The database is opened read-only, except for the moment "Refresh data" writes new predictions.
"""

from __future__ import annotations

import datetime as dt

import pandas as pd
import streamlit as st

from forecaster.config import ROOT, db_path
from forecaster.labels.questions import QUESTION_TEXT

REPORTS = ROOT / "reports"
QCOLS = [f"Q{i}" for i in range(1, 11)]
MANILA = dt.timezone(dt.timedelta(hours=8))


def read_con():
    import duckdb

    return duckdb.connect(str(db_path()), read_only=True)


def manila_tip(tip_utc: str) -> str:
    t = dt.datetime.fromisoformat(tip_utc.replace("Z", "+00:00")).astimezone(MANILA)
    return t.strftime("%a %d %b, %I:%M %p")


def today_page():
    from forecaster.predict import default_date

    st.header("Today")
    us_date = st.date_input("US game date (the games tipping next, Manila morning)",
                            dt.date.fromisoformat(default_date()))
    day = us_date.isoformat()
    hedge = st.checkbox("Also make the hedged hand entry", value=True)
    if st.button("Refresh data", help="Pulls new games, the latest injury report and schedule, then re-runs "
                                      "the calibrated simulator (about 20 s per game)"):
        from forecaster import predict_sim, predict_v2
        from forecaster.ingest.db import connect
        from forecaster.ingest.games import current_season, ingest_season
        from forecaster.models.v2 import V2_PATH

        with st.spinner("Loading new games, injury report and simulations..."):
            con = connect()
            try:
                ingest_season(con, current_season())
                if V2_PATH.exists():          # model v2 (market-informed), same as the CLI default
                    out = predict_v2.run(con, day, 0.5 if hedge else None)
                else:
                    out = predict_sim.run(con, day, 0.5 if hedge else None)
            finally:
                con.close()
        if out is None:
            st.info(f"No regular-season games on {day}.")
            return

    path = REPORTS / f"predictions_{day}.csv"
    if not path.exists():
        st.info("No predictions for this date yet. Press Refresh data.")
        return
    pred = pd.read_csv(path)
    st.caption(f"From {path.name}, written {dt.datetime.fromtimestamp(path.stat().st_mtime):%Y-%m-%d %H:%M}.")
    unsettled_path = REPORTS / f"unsettled_{day}.csv"
    unsettled = pd.read_csv(unsettled_path) if unsettled_path.exists() else pd.DataFrame(columns=["game"])

    for game, g in pred.groupby("game", sort=False):
        warn = unsettled[unsettled["game"] == game]
        label = f"{game}, tip {manila_tip(g['tip_utc'].iloc[0])} Manila" + ("  ⚠ re-run before tip" if len(warn) else "")
        with st.expander(label, expanded=True):
            if len(warn):
                st.warning("Still open: " + ", ".join(f"{r.player} ({r.team}, {r.status})" for r in warn.itertuples()))
            cols = ["question", "question_text", "probability"] + (["hedged"] if "hedged" in g else []) + [
                "method", "sim_raw", "interim", "base_rate", "mkt_props", "alt_check"]
            if "market" in g:
                cols.append("market")
            st.dataframe(g[[c for c in cols if c in g]], hide_index=True, width="stretch")

    st.subheader("Copy as table")
    for col, title in (("probability", "Bot entry"), ("hedged", "Hand entry"), ("bold", "Bold (not the main output)")):
        if col in pred:
            wide = pred.pivot(index="game", columns="question", values=col)[QCOLS]
            text = "| game | " + " | ".join(QCOLS) + " |\n|---|" + "---|" * 10 + "\n" + "\n".join(
                f"| {game} | " + " | ".join(str(int(v)) for v in row) + " |" for game, row in wide.iterrows())
            st.text(title)
            st.code(text, language="markdown")


def replay_page():
    from forecaster.evaluate import replay

    st.header("Replay")
    st.caption("Predict a past day blind: data from before the date only, injury report ~1 h before tip.")
    day = st.date_input("Game date", dt.date.today() - dt.timedelta(days=2))
    sims = st.select_slider("Simulations per game", [2000, 5000, 20000], value=5000)
    if not st.button("Run replay"):
        return
    con = read_con()
    try:
        games = replay.games_for(con, None, day.isoformat())
        if games.empty:
            st.info("No played, labeled games that day.")
            return
        with st.spinner(f"Replaying {len(games)} games..."):
            res = replay.replay_games(con, games, sims)
    finally:
        con.close()
    for gid, g in res.groupby("game_id", sort=False):
        t = g.assign(Q=g["q"].str.upper(), question=g["q"].map(QUESTION_TEXT), mine=(100 * g["p"]).round().astype(int),
                     actual=g["y"].map({1: "Yes", 0: "No"}))
        t = t[["Q", "question", "mine", "actual", "pts_vs_base", "pts_vs_50", "fact"]]
        st.subheader(f"{g['game'].iloc[0]}: {g['pts_vs_base'].sum():+.1f} pts vs base-rate crowd")
        st.dataframe(t.style.map(lambda v: f"color: {'green' if v > 0 else 'red'}", subset=["pts_vs_base"])
                     .format({"pts_vs_base": "{:+.1f}", "pts_vs_50": "{:+.1f}"}),
                     hide_index=True, width="stretch")


def performance_page():
    from forecaster.models import calibrate

    st.header("Performance")
    path = REPORTS / "backtest.csv"
    if not path.exists() or not calibrate.CALIB_PATH.exists():
        st.info("Run `python -m forecaster backtest` first.")
        return
    bt = pd.read_csv(path, parse_dates=["game_date"])
    chosen = calibrate.load()
    bt["method"] = bt["q"].map(lambda q: chosen[q].method if isinstance(chosen[q], calibrate.Calibrator) else chosen[q])
    bt["p"] = [r[f"p_{m}"] for m, (_, r) in zip(bt["method"], bt.iterrows())]
    bt["brier"] = (bt["p"] - bt["y"]) ** 2
    q = st.selectbox("Question", [f"q{i}" for i in range(1, 11)], format_func=lambda x: f"{x.upper()}: {QUESTION_TEXT[x]}")
    g = bt[bt["q"] == q]
    st.caption(f"Method: {g['method'].iloc[0]} (walk-forward backtest)")
    monthly = g.groupby(g["game_date"].dt.to_period("M").dt.to_timestamp()).agg(
        model=("brier", "mean"), base_rate=("p_base", lambda s: ((s - g.loc[s.index, "y"]) ** 2).mean()))
    st.subheader("Brier by month (lower is better)")
    st.line_chart(monthly)
    st.subheader("Reliability")
    from forecaster.evaluate.backtest import reliability
    rel = reliability(g, "p").reset_index(drop=True)
    st.scatter_chart(rel, x="mean_pred", y="actual", size="n")
    st.dataframe(rel, hide_index=True)

    st.subheader("Real results vs the crowd")
    con = read_con()
    try:
        has = con.execute("SELECT COUNT(*) FROM information_schema.tables WHERE table_name = 'results'").fetchone()[0]
        res = con.execute("SELECT * FROM results WHERE result IS NOT NULL").fetchdf() if has else pd.DataFrame()
    finally:
        con.close()
    if res.empty:
        st.info("No settled results yet: `python -m forecaster import-results <file.csv>`.")
    else:
        from forecaster.evaluate.crowd import analyze
        st.dataframe(analyze(res), hide_index=True, width="stretch")


st.set_page_config(page_title="LeBot James", layout="wide")
page = st.sidebar.radio("Page", ["Today", "Replay", "Performance"])
{"Today": today_page, "Replay": replay_page, "Performance": performance_page}[page]()
