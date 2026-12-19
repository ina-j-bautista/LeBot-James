"""Phase 12: score live entries and shadow columns against the real crowd -> reports/review_<date>.md.

Inputs: the results table (import-results; only the LeBot entry is exported) and the logged pre-tip
prediction snapshots: reports/predictions_<US date>.csv and reports/runs/<US date>/<HHMMSS>.csv.
Each settled market (date, game, question) gives the outcome y and the crowd's average Brier, recovered
from RBP: crowd_brier = brier_score + rbp / (100 x multiplier) (= brier + rbp / 100: every multiplier so
far is 1).

Points per forecast for any probability p: 100 x (crowd_brier - (p - y)^2), before the match multiplier.

Source per slate: the logged snapshot whose LeBot `probability` matches the submitted values most often
(ties: a timestamped run over the predictions file, then the earliest run). The predictions file can be
a later re-run (2026-12-12 was re-run with the Q9 blend after submission), so it is not always the source.

Columns scored:
  LeBot               what was submitted (results.my_prob)
  Ina                 the generated hand-entry column (`ina` in the source snapshot). Not in the export, so
                      it is scored as generated; recomputed by add_entries where the snapshot predates the
                      column (2026-12-08); missing for pre-v2 snapshots (2026-12-07)
  lebot_now, ina_now  the CURRENT method recomputed from the logged inputs (add_entries): promotion baseline
  shadows             models/shadow.SHADOWS. q8_w*, q5_shift, ina_b* from p_model / mkt_props / p_lebot, q10_roll60
                      from labels before the slate, q9_hybrid from the logged threes props plus a re-run of
                      the simulator with the injury report as of the source run (cached in
                      reports/shadow_backfill/q9_hybrid_<date>.csv by `review --backfill`)
  crowd_mean          reference only: the crowd's average probability

Promotion rule (user, 2026-12-13): flag a shadow "promote" only if, for that question,
  1. it beats the current method on >= 100 live forecasts (paired, mean difference > 0),
  2. the 90% interval of the paired difference excludes 0, or its backtest agrees (Shadow.backtest_agrees),
     (shadows with needs_backtest, i.e. q10_game, must win the backtest: user, 2026-12-19),
  3. nothing else for that question changed in the 7 days up to the review date (models/method_changes.csv).
At most one promotion per question: the best qualifying shadow.
"""

from __future__ import annotations

import datetime as dt
import logging
from pathlib import Path

import numpy as np
import pandas as pd

from forecaster.config import ROOT
from forecaster.evaluate.base_rates import md_table
from forecaster.models import shadow

log = logging.getLogger(__name__)
Z90 = 1.645
MIN_LIVE = 100
CHANGE_WINDOW_DAYS = 7
CHANGES_PATH = Path(__file__).resolve().parents[1] / "models" / "method_changes.csv"
QORDER = {f"Q{i}": i for i in range(1, 11)}
ENTRIES = ("LeBot", "Ina")
BASELINE_COL = {"probability": "lebot_now", "ina": "ina_now"}       # promotion baseline (current method)
ENTRY_COL = {"probability": "LeBot", "ina": "Ina"}                  # the entry a shadow would replace
BUCKETS = ["<25", "25-40", "40-60", "60-75", ">75"]
MANILA, ET = "Asia/Manila", "America/New_York"
BACKFILL_DIR = "shadow_backfill"


def entry_kind(name: str) -> str:
    """Contest entry name -> LeBot / Ina. AMBIGUITY: any entry not named like LeBot is the hand entry."""
    return "LeBot" if "lebot" in str(name).lower().replace(" ", "") else "Ina"


# ---------------------------------------------------------------- sources

def run_time_et(us_date, hhmmss: str) -> pd.Timestamp:
    """reports/runs/<US date>/<HHMMSS>.csv -> run time (naive US Eastern).
    AMBIGUITY: file names are Manila clock time without a date. Runs happen either the Manila evening of
    the US date (main run, ~23:00) or the next Manila morning (late runs before tip): an hour before
    15:00 is taken as the next Manila day."""
    d = pd.Timestamp(us_date)
    t = pd.Timestamp(f"{d.date()} {hhmmss[:2]}:{hhmmss[2:4]}:{hhmmss[4:6]}")
    if t.hour < 15:
        t += pd.Timedelta(days=1)
    return t.tz_localize(MANILA).tz_convert(ET).tz_localize(None)


def candidates(us_date, reports: Path) -> list[dict]:
    d = str(pd.Timestamp(us_date).date())
    out = []
    f = reports / f"predictions_{d}.csv"
    if f.exists():
        out.append({"name": f.name, "path": f, "run_et": None})
    for r in sorted((reports / "runs" / d).glob("*.csv")):
        out.append({"name": f"runs/{d}/{r.name}", "path": r, "run_et": run_time_et(d, r.stem)})
    return out


def pick_source(us_date, submitted: pd.DataFrame, reports: Path) -> dict | None:
    """The logged snapshot that best reproduces the submitted LeBot values (game, question, LeBot)."""
    best = None
    for c in candidates(us_date, reports):
        raw = pd.read_csv(c["path"], dtype={"game_id": str})
        if "probability" not in raw:
            continue
        m = submitted.merge(raw[["game", "question", "probability"]].drop_duplicates(["game", "question"]),
                            on=["game", "question"], how="left")
        c = {**c, "raw": raw, "n_equal": int((m["probability"] == m["LeBot"]).sum()), "n": len(m),
             "v2": "method" in raw}
        rank = (c["n_equal"], c["run_et"] is not None)
        if best is None or rank > (best["n_equal"], best["run_et"] is not None):
            best = c
    return best


def frame_from_source(src: dict) -> pd.DataFrame:
    """Source snapshot -> current-method entries + derived shadows, with the generated Ina column."""
    from forecaster.predict_v2 import add_entries

    raw = src["raw"]
    if not src["v2"]:                               # pre-v2 snapshot: only base_rate (for q10_roll60)
        return raw[["game", "question", "base_rate"]].assign(ina_source="not generated (pre-v2 snapshot)")
    logged_ina = pd.to_numeric(raw["ina"], errors="coerce") if "ina" in raw else pd.Series(np.nan, index=raw.index)
    if "no_push" not in raw and src.get("open_games") is not None:     # logged only from 2026-12-19
        raw = raw.assign(no_push=raw["game"].isin(src["open_games"]))
    p = add_entries(raw)                            # q9_hybrid / q10_roll60 / q10_game kept as logged
    p["Ina"] = logged_ina.fillna(p["ina"]).to_numpy()
    p["ina_source"] = np.where(logged_ina.notna(), "logged", "recomputed (ina not logged)")
    return p.rename(columns={"probability": "lebot_now", "ina": "ina_now"})


# ---------------------------------------------------------------- q9_hybrid backfill

def backfill_path(reports: Path, us_date) -> Path:
    return reports / BACKFILL_DIR / f"q9_hybrid_{pd.Timestamp(us_date).date()}.csv"


def backfill_q9_hybrid(con, us_date, src: dict, reports: Path, n_sims: int = 20000) -> Path | None:
    """Re-create q9_hybrid for a past slate: logged threes props (reports/threes_<date>.csv) + simulator
    per-player P(5+) re-run with the injury report as of the source run (17:00 ET if the source has no
    run time) and only data from before the date. None when no threes props were logged."""
    from forecaster.evaluate.sim_check import REPORT_HOUR
    from forecaster.ingest.injuries import latest_report
    from forecaster.models.game import simulate

    d = pd.Timestamp(us_date).date()
    tf = reports / f"threes_{d}.csv"
    if not tf.exists() or not src or not src["v2"]:
        return None
    threes = pd.read_csv(tf)
    when = src["run_et"] if src["run_et"] is not None else pd.Timestamp(dt.datetime.combine(d, dt.time(REPORT_HOUR)))
    try:
        ts, rep = latest_report(when.to_pydatetime())
        injuries = dict(zip(rep["Player Name"], rep["Current Status"])) if len(rep) else {}
    except Exception as err:                        # the live run would have gone on without a report too
        log.warning("no injury report for %s: %s", when, err)
        ts, injuries = None, None
    q9 = src["raw"][src["raw"]["question"].str.upper() == "Q9"]
    rows, cache = [], {}
    for r in q9.itertuples():
        away, home = [s.strip() for s in r.game.split("@")]
        _, sims = simulate(con, home, away, d, injuries=injuries, n=n_sims, seed=0, game_id=r.game_id,
                           cache=cache, return_sims=True)
        pm = r.p_model if pd.notna(getattr(r, "p_model", np.nan)) else r.probability / 100
        hp, val = shadow.q9_hybrid_value(pm, threes[threes["game"] == r.game], shadow.sim_player_p5(sims))
        rows.append({"game": r.game, "question": "Q9", "p_model": pm, "q9_hybrid_props": hp, "q9_hybrid": val,
                     "injury_report_et": ts, "source": src["name"]})
    out = backfill_path(reports, d)
    out.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(out, index=False)
    return out


def load_backfill(reports: Path, us_date) -> pd.DataFrame | None:
    f = backfill_path(reports, us_date)
    return pd.read_csv(f) if f.exists() else None


# ---------------------------------------------------------------- assemble

def fill_roll60(pred: pd.DataFrame, labels: pd.DataFrame) -> pd.DataFrame:
    """q10_roll60 for rows that did not log it (labels strictly before each date: no leak)."""
    out = pred.copy()
    if "q10_roll60" not in out:
        out["q10_roll60"] = np.nan
    miss = (out["question"] == "Q10") & out["q10_roll60"].isna()
    for d in out.loc[miss, "date"].unique():
        m = miss & (out["date"] == d)
        fb = float(pd.to_numeric(out.loc[m, "base_rate"], errors="coerce").mean())
        out.loc[m, "q10_roll60"] = shadow.roll60_value(labels, d, fb)
    return out


def settled(results: pd.DataFrame) -> pd.DataFrame:
    """One row per settled market: y, crowd_brier, crowd_mean and the submitted entries (1-99)."""
    r = results.assign(kind=results["entry"].map(entry_kind), date=pd.to_datetime(results["date"]).dt.date)
    key = ["date", "game", "question"]
    base = r.groupby(key, as_index=False).agg(y=("result", "first"), crowd_brier=("crowd_brier", "mean"),
                                              crowd_mean=("crowd", "mean"))
    base["crowd_mean"] = (100 * base["crowd_mean"]).round(2)
    subm = r.pivot_table(index=key, columns="kind", values="my_prob", aggfunc="first").reset_index()
    base = base.merge(subm, on=key, how="left")
    for k in ENTRIES:
        base[k] = (100 * base[k]).round() if k in base else np.nan   # submitted as integers 1-99
    return base.rename(columns={"Ina": "Ina_submitted"})


def assemble(con, results: pd.DataFrame, reports: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Settled markets joined to their source snapshot's columns, plus one row per slate describing it."""
    m = settled(results)
    labels = con.execute("SELECT game_date, q10 FROM labels").fetchdf()
    parts, info = [], []
    for d, g in m.groupby("date"):
        src = pick_source(d, g[["game", "question", "LeBot"]], reports)
        if src is None:
            info.append({"date": d, "source": "none", "matched": f"0/{len(g)}", "v2": False})
            continue
        un = reports / f"unsettled_{d}.csv"         # AMBIGUITY: the slate's last run, not always the source run
        src["open_games"] = set(pd.read_csv(un)["game"]) if un.exists() else None
        p = frame_from_source(src).assign(date=d)
        bf = load_backfill(reports, d)
        if bf is not None:
            p = p.drop(columns=[c for c in ("q9_hybrid", "q9_hybrid_props") if c in p])
            p = p.merge(bf[["game", "question", "q9_hybrid", "q9_hybrid_props"]], on=["game", "question"], how="left")
        parts.append(p)
        info.append({"date": d, "source": src["name"], "matched": f"{src['n_equal']}/{src['n']}", "v2": src["v2"],
                     "run (ET)": "" if src["run_et"] is None else f"{src['run_et']:%m-%d %H:%M}"})
    pred = fill_roll60(pd.concat(parts, ignore_index=True), labels) if parts else pd.DataFrame()
    keep = [c for c in ["lebot_now", "ina_now", "Ina", "ina_source", "p_model", "mkt_props", *shadow.SHADOW_COLS]
            if c in pred]
    out = m.merge(pred[["date", "game", "question"] + keep], on=["date", "game", "question"], how="left") \
        if len(pred) else m
    return out, pd.DataFrame(info)


# ---------------------------------------------------------------- scoring

def points(p, y, crowd) -> np.ndarray:
    p = pd.to_numeric(pd.Series(p), errors="coerce").to_numpy(float) / 100
    return 100 * (np.asarray(crowd, float) - (p - np.asarray(y, float)) ** 2)


def interval(x: np.ndarray) -> tuple[float, float, float]:
    x = x[~np.isnan(x)]
    if len(x) == 0:
        return np.nan, np.nan, np.nan
    se = x.std(ddof=1) / np.sqrt(len(x)) if len(x) > 1 else np.nan
    return float(x.mean()), float(x.mean() - Z90 * se), float(x.mean() + Z90 * se)


def score_columns(m: pd.DataFrame) -> list[str]:
    return [c for c in ["LeBot", "Ina", "lebot_now", "ina_now", *shadow.SHADOW_COLS, "crowd_mean"]
            if c in m and m[c].notna().any()]


def score_table(m: pd.DataFrame) -> pd.DataFrame:
    """Points per forecast per question (and overall) for every entry, current-method and shadow column."""
    rows = []
    groups = [(q, g) for q, g in m.groupby("question")] + [("all", m)]
    for q, g in groups:
        for c in score_columns(m):
            if q == "all" and c in shadow.BY_NAME:      # shadows cover only their own questions
                continue
            ok = g[c].notna()
            if not ok.any():
                continue
            pts = points(g.loc[ok, c], g.loc[ok, "y"], g.loc[ok, "crowd_brier"])
            mean, lo, hi = interval(pts)
            rows.append({"Q": q, "column": c, "n": int(ok.sum()), "pts/forecast": mean, "total pts": pts.sum(),
                         "90% lo": lo, "90% hi": hi})
    t = pd.DataFrame(rows, columns=["Q", "column", "n", "pts/forecast", "total pts", "90% lo", "90% hi"])
    return t.sort_values("Q", key=lambda s: s.map(lambda q: QORDER.get(q, 99)), kind="stable").reset_index(drop=True)


def wide_scores(scores: pd.DataFrame, value: str = "pts/forecast") -> pd.DataFrame:
    w = scores.pivot(index="Q", columns="column", values=value)
    w = w.loc[sorted(w.index, key=lambda q: QORDER.get(q, 99))]
    return w[[c for c in scores["column"].drop_duplicates() if c in w]]


def vs_entry_table(m: pd.DataFrame) -> pd.DataFrame:
    """Each shadow minus the entry it would replace (LeBot or Ina), paired on the same forecasts."""
    rows = []
    for s in shadow.SHADOWS:
        e = ENTRY_COL[s.baseline]
        if s.name not in m or e not in m:
            continue
        for q in s.questions:
            g = m[(m["question"] == q) & m[s.name].notna() & m[e].notna()]
            if g.empty:
                rows.append({"shadow": s.name, "Q": q, "vs": e, "n": 0})
                continue
            d = points(g[s.name], g["y"], g["crowd_brier"]) - points(g[e], g["y"], g["crowd_brier"])
            mean, lo, hi = interval(d)
            rows.append({"shadow": s.name, "Q": q, "vs": e, "n": len(g), "diff pts/forecast": mean,
                         "diff total": d.sum(), "90% lo": lo, "90% hi": hi,
                         "shadow != entry": int((g[s.name].round() != g[e].round()).sum())})
    return pd.DataFrame(rows, columns=["shadow", "Q", "vs", "n", "diff pts/forecast", "diff total", "90% lo",
                                       "90% hi", "shadow != entry"])


def entries_common(m: pd.DataFrame) -> pd.DataFrame:
    """LeBot (submitted) vs Ina (generated) on the forecasts where both exist."""
    rows = []
    both = m[m["LeBot"].notna() & m["Ina"].notna()] if "Ina" in m else m.iloc[0:0]
    for q, g in [(q, g) for q, g in both.groupby("question")] + [("all", both)]:
        a, b = (points(g[c], g["y"], g["crowd_brier"]) for c in ("LeBot", "Ina"))
        mean, lo, hi = interval(b - a)
        rows.append({"Q": q, "n": len(g), "LeBot pts/f": a.mean(), "Ina pts/f": b.mean(), "LeBot total": a.sum(),
                     "Ina total": b.sum(), "Ina - LeBot /f": mean, "90% lo": lo, "90% hi": hi})
    t = pd.DataFrame(rows)
    return t.sort_values("Q", key=lambda s: s.map(lambda q: QORDER.get(q, 99)), kind="stable") if len(t) else t


def availability(m: pd.DataFrame, info: pd.DataFrame) -> pd.DataFrame:
    """Per slate: how many forecasts each shadow / Ina column has, or why it could not be backfilled."""
    rows = []
    for d, g in m.groupby("date"):
        meta = info[info["date"] == d].iloc[0] if (info["date"] == d).any() else None
        row = {"date": d, "source": None if meta is None else meta["source"],
               "LeBot matched": None if meta is None else meta["matched"]}
        for c in ["Ina", *shadow.SHADOW_COLS]:
            qs = shadow.BY_NAME[c].questions if c in shadow.BY_NAME else tuple(sorted(g["question"].unique()))
            tgt = g[g["question"].isin(qs)]
            n = int(tgt[c].notna().sum()) if c in tgt else 0
            row[c] = f"{n}/{len(tgt)}" if n else f"0/{len(tgt)}: {why_missing(c, meta, d)}"
        rows.append(row)
    return pd.DataFrame(rows)


def why_missing(col: str, meta, d) -> str:
    if meta is None or meta["source"] == "none":
        return "no snapshot"
    if not meta["v2"]:
        return "pre-v2 snapshot (no p_model / mkt_props / ina)"
    if col == "q10_game":
        return "not logged yet (starts 2026-12-19)"
    if col == "q9_hybrid":
        return "no threes props logged"
    if col.startswith("q8_w"):
        return "no points props logged"
    return "inputs not logged"


def q8_detail(m: pd.DataFrame) -> pd.DataFrame:
    g = m[m["question"] == "Q8"].copy()
    cols = ["date", "game", "y", "crowd_mean", "LeBot", "p_model", "mkt_props", "q8_w30", "q8_w70"]
    g = g[[c for c in cols if c in g]].copy()
    for c in ("p_model", "mkt_props"):
        if c in g:
            g[c] = 100 * pd.to_numeric(g[c], errors="coerce")
    sub = m.loc[g.index]
    for c in ("LeBot", "q8_w70", "crowd_mean"):
        if c in sub:
            g[f"pts {c}"] = points(sub[c], sub["y"], sub["crowd_brier"])
    return g.rename(columns={"p_model": "model", "mkt_props": "props"}).reset_index(drop=True)


def q8_by_date(m: pd.DataFrame) -> pd.DataFrame:
    rows = []
    g8 = m[m["question"] == "Q8"]
    for d, g in g8.groupby("date"):
        r = {"date": d, "games": len(g), "30+ happened": int(g["y"].sum()), "crowd mean": g["crowd_mean"].mean(),
             "LeBot mean": g["LeBot"].mean()}
        for c in ("LeBot", "q8_w30", "q8_w70", "crowd_mean"):
            ok = g[c].notna() if c in g else pd.Series(False, index=g.index)
            r[f"{c} pts"] = points(g.loc[ok, c], g.loc[ok, "y"], g.loc[ok, "crowd_brier"]).sum() if ok.any() else np.nan
        rows.append(r)
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- promotion

def load_changes(path: Path = CHANGES_PATH) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame(columns=["date", "question", "entry", "change"])
    c = pd.read_csv(path)
    c["date"] = pd.to_datetime(c["date"]).dt.date
    return c


def changed_this_week(changes: pd.DataFrame, q: str, review_date) -> str:
    rd = pd.Timestamp(review_date).date()
    lo = rd - dt.timedelta(days=CHANGE_WINDOW_DAYS)
    hit = changes[(changes["question"] == q) & (changes["date"] > lo) & (changes["date"] <= rd)]
    return "; ".join(f"{d} {c}" for d, c in zip(hit["date"], hit["change"]))


def promotion_table(m: pd.DataFrame, changes: pd.DataFrame, review_date) -> pd.DataFrame:
    """Paired shadow-minus-current difference per (shadow, question) and the promotion verdict."""
    rows = []
    for s in shadow.SHADOWS:
        base = BASELINE_COL[s.baseline]
        if s.name not in m or base not in m:
            continue
        for q in s.questions:
            g = m[(m["question"] == q) & m[s.name].notna() & m[base].notna()]
            d = points(g[s.name], g["y"], g["crowd_brier"]) - points(g[base], g["y"], g["crowd_brier"])
            mean, lo, hi = interval(d)
            rows.append({"shadow": s.name, "Q": q, "vs": base, "n": len(g), "diff pts/forecast": mean,
                         "90% lo": lo, "90% hi": hi, "backtest agrees": s.backtest_agrees, "needs backtest": s.needs_backtest,
                         "changed this week": changed_this_week(changes, q, review_date)})
    t = pd.DataFrame(rows, columns=["shadow", "Q", "vs", "n", "diff pts/forecast", "90% lo", "90% hi",
                                    "backtest agrees", "needs backtest", "changed this week"])
    t["verdict"] = [verdict(r) for r in t.to_dict("records")]
    for q, g in t[t["verdict"] == "promote"].groupby("Q"):        # at most one promotion per question
        best = g["diff pts/forecast"].idxmax()
        t.loc[g.index.drop(best), "verdict"] = "qualifies, but another shadow ranks higher"
    return t.sort_values(["Q", "shadow"], key=lambda s: s.map(QORDER) if s.name == "Q" else s).reset_index(drop=True)


def verdict(r: dict) -> str:
    if r["n"] < MIN_LIVE:
        return f"keep logging (n < {MIN_LIVE})"
    if not r["diff pts/forecast"] > 0:
        return "no: does not beat the current method"
    if r["needs backtest"] and not r["backtest agrees"]:
        return "no: did not win its backtest"
    if not (r["90% lo"] > 0 or r["backtest agrees"]):
        return "no: interval includes 0 and no backtest"
    if r["changed this week"]:
        return "hold: question changed this week"
    return "promote"


# ---------------------------------------------------------------- calibration + report

def bucket_of(p: float) -> str:
    """AMBIGUITY: "<25, 25-40, 40-60, 60-75, >75" overlap at the edges: 25 and 40 go up, 60 and 75 go down."""
    if p < 25:
        return "<25"
    if p < 40:
        return "25-40"
    if p <= 60:
        return "40-60"
    return "60-75" if p <= 75 else ">75"


def calibration(m: pd.DataFrame, col: str) -> pd.DataFrame:
    g = m[m[col].notna()].copy()
    g["bucket"] = g[col].map(bucket_of)
    g["pts"] = points(g[col], g["y"], g["crowd_brier"])
    rows = []
    for name in BUCKETS:
        b = g[g["bucket"] == name]
        rows.append({"bucket": name, "n": len(b), "mean forecast": b[col].mean() if len(b) else np.nan,
                     "actual yes %": 100 * b["y"].mean() if len(b) else np.nan,
                     "pts/forecast": b["pts"].mean() if len(b) else np.nan})
    return pd.DataFrame(rows)


def render(m, scores, promo, vs_entry, avail, review_date, n_results: int) -> str:
    lines = [f"# Review {review_date}", "",
             f"Generated {dt.datetime.now():%Y-%m-%d %H:%M} local. {len(m)} settled markets from {n_results} result "
             f"rows ({m['date'].min()} to {m['date'].max()}); LeBot RBP total {m.attrs.get('rbp_total', np.nan):.2f}.", "",
             "Points per forecast = 100 x (crowd Brier - Brier), before the match multiplier; crowd Brier = "
             "brier_score + rbp / 100 from the export (all multipliers 1). LeBot = submitted. Ina = the generated "
             "hand-entry column (not in the export). lebot_now / ina_now = the current method recomputed from the "
             "logged inputs (the promotion baseline). crowd_mean = the crowd's average probability (reference: "
             "always >= 0 by Jensen). 90% interval = mean +/- 1.645 se.", "",
             "## Sources and backfill", "",
             "Source = the logged pre-tip snapshot that best reproduces the submitted LeBot values. Cells: forecasts "
             "available / settled markets on that column's questions, with the reason when none.", "",
             md_table(avail, index=False), "",
             "## Points per forecast (rows: question; columns: entry / shadow)", "",
             md_table(wide_scores(scores), fmt="{:.2f}"), "",
             "### Forecast counts", "", md_table(wide_scores(scores, "n"), fmt="{:.0f}"), "",
             "### LeBot vs Ina on the same forecasts", "", md_table(entries_common(m), fmt="{:.2f}", index=False), "",
             "### Shadows vs the entry they would replace (paired, same forecasts)", "",
             md_table(vs_entry, fmt="{:.2f}", index=False), "",
             "## Q8 (30+ scorer)", "", md_table(q8_by_date(m), fmt="{:.1f}", index=False), "",
             md_table(q8_detail(m), fmt="{:.1f}", index=False), "",
             "## Promotion", "",
             f"Rule: promote only if it beats the current method on >= {MIN_LIVE} live forecasts for that question, its "
             "interval excludes 0 or its backtest agrees (q10_game must win its backtest), and nothing else for that question changed in the last "
             f"{CHANGE_WINDOW_DAYS} days (models/method_changes.csv). At most one change per question.", ""]
    promote = promo[promo["verdict"] == "promote"]
    lines += [("**Promote:** " + ", ".join(f"{r.shadow} on {r.Q}" for r in promote.itertuples())) if len(promote)
              else "**Promote:** nothing this week.", "", md_table(promo, fmt="{:.2f}", index=False), "",
              "## Points per forecast with 90% intervals", "", md_table(scores, fmt="{:.2f}", index=False), ""]
    for col in ("LeBot", "Ina", "crowd_mean"):
        if col in m and m[col].notna().any():
            lines += [f"## Calibration, {col} (all questions)", "",
                      md_table(calibration(m, col), fmt="{:.1f}", index=False), ""]
    return "\n".join(lines)


def run(con, review_date=None, reports: Path | None = None, backfill: bool = False) -> Path:
    from forecaster.evaluate.crowd import TABLE_SQL

    review_date = pd.Timestamp(review_date or dt.date.today()).date()
    reports = reports or ROOT / "reports"
    con.execute(TABLE_SQL)
    res = con.execute("SELECT * FROM results WHERE result IS NOT NULL AND date <= ?", [review_date]).fetchdf()
    path = reports / f"review_{review_date}.md"
    if res.empty:
        path.write_text(f"# Review {review_date}\n\nNo settled results yet: run import-results first.\n", encoding="utf-8")
        return path
    if backfill:
        m0 = settled(res)
        for d, g in m0.groupby("date"):
            if load_backfill(reports, d) is None:
                src = pick_source(d, g[["game", "question", "LeBot"]], reports)
                out = backfill_q9_hybrid(con, d, src, reports)
                log.info("q9_hybrid backfill %s -> %s", d, out)
    m, info = assemble(con, res, reports)
    m.attrs["rbp_total"] = float(res["rbp"].sum())
    scores = score_table(m)
    promo = promotion_table(m, load_changes(), review_date)
    path.write_text(render(m, scores, promo, vs_entry_table(m), availability(m, info), review_date, len(res)),
                    encoding="utf-8")
    m.to_csv(reports / f"review_{review_date}.csv", index=False)
    return path
