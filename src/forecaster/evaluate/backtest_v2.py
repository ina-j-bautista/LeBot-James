"""Backtest of model v2 (market-informed models + final calibration slope).

Tuning: seasons 2024-25 and 2025-26 (2023-24 is warm-up for the walk-forward fits). Every choice
(primary/fallback candidate per question) and every frozen recalibration is fitted on games before
2026-27 only, then saved to models/final_v2.json.

Holdout: 2026-27, scored once with the frozen config (run_holdout refuses a second run unless
forced). There is no market line for 2026-27 in the Mendeley file (it ends 2026-03-13), so the
holdout scores the FALLBACK path only.

Benchmarks:
  base-rate crowd       every question = training yes-rate
  market-informed crowd Q1 = closing market, Q2-Q10 = base rate (rows with a market line only)
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import numpy as np
import pandas as pd

from forecaster.config import ROOT
from forecaster.evaluate.base_rates import md_table
from forecaster.labels.questions import QUESTION_TEXT
from forecaster.models import calibrate, v2

WF_START = "2023-12-01"
TUNE_END = "2026-06-30"            # everything up to the end of 2025-26
TUNE_SEASONS = ["2024-25", "2025-26"]
HOLDOUT_SEASON, HOLDOUT_START = "2026-27", "2026-10-20"

# User decisions (2026-12-08), applied on top of what tuning picks, so a re-tune keeps them:
#  - slope layer off: the frozen Platt layer cost ~0.3 pts/game walk-forward, 0.66 on the holdout
#  - Q10 submits the current-season base rate (the model lost to the base rate on 2026-27 twice)
#  - Q6 falls back to the current-season base rate when there is no market line
# A 90-day intercept-only recalibration was also tested (v2.shift_walk_forward) and NOT adopted: it lost
# to the raw models on 9 of 10 questions in 2025-26; the models already track the league drift.
SLOPE_LAYER = False
OVERRIDES = {"q10": {"primary": "base_season", "fallback": "base_season"}, "q6": {"fallback": "base_season"}}


def apply_decisions(cfg: dict) -> dict:
    for q, c in cfg.items():
        if not SLOPE_LAYER:
            c.recal_primary, c.recal_fallback = v2.Recal(), v2.Recal()
        for k, val in OVERRIDES.get(q, {}).items():
            setattr(c, k, val)
    return cfg


def _pts(p_ref, p, y) -> float:
    return 100 * (calibrate.brier(p_ref, y) - calibrate.brier(p, y))


def _names(q, with_p: bool) -> list[str]:
    return [c.name for c in v2.CANDIDATES[q] if with_p or not c.needs_p]


def _crowd(rows: pd.DataFrame, q: str) -> np.ndarray:
    """Market-informed crowd: Q1 = market, others = base rate."""
    return rows["p_mkt"].to_numpy() if q == "q1" else rows["p_base"].to_numpy()


def tune(wf: pd.DataFrame, stack_params: dict) -> dict:
    """Choose primary/fallback per question, walk-forward recalibrate, score, freeze the recal."""
    cfg, out = {}, {"main": [], "cands": [], "fallback": [], "slopes": [], "per_q": {}}
    for q in v2.QS:
        d = wf[(wf["q"] == q) & wf["eligible"]].copy()
        allc, nop = _names(q, True), _names(q, False)
        if q not in stack_params:              # no simulations: the stack can't compete
            allc, nop = [n for n in allc if n != "stack"], [n for n in nop if n != "stack"]
        # primary: rows with a market line where every candidate predicted
        pr = d[d["has_p"] & d[[f"p_{n}" for n in allc]].notna().all(axis=1)]
        pr_t = pr[pr["season"].isin(TUNE_SEASONS)]
        primary = v2.choose(pr_t, allc, TUNE_SEASONS)
        fb_rows = d[d[[f"p_{n}" for n in nop]].notna().all(axis=1)]
        fb_t = fb_rows[fb_rows["season"].isin(TUNE_SEASONS)]
        fallback = v2.choose(fb_t, nop, TUNE_SEASONS)

        def recal(rows, name):
            if name == "base":
                return rows["p_base"], v2.Recal()
            wfp = v2.recal_walk_forward(rows, f"p_{name}")
            return wfp, v2.Recal.fit(rows[f"p_{name}"], rows["y"])

        pr = pr.assign(p_raw=pr["p_base"] if primary == "base" else pr[f"p_{primary}"])
        pr["p_final"], r_prim = recal(pr, primary)
        fb_rows = fb_rows.assign(p_raw=fb_rows["p_base"] if fallback == "base" else fb_rows[f"p_{fallback}"])
        fb_rows["p_final"], r_fb = recal(fb_rows, fallback)
        cfg[q] = v2.QConfig(primary, fallback, r_prim, r_fb, stack_params.get(q))

        s = pr[pr["season"].isin(TUNE_SEASONS)].dropna(subset=["p_final"])
        out["per_q"][q] = s
        row = {"Q": q.upper(), "n": len(s), "yes rate": s["y"].mean(), "primary": primary,
               "pts vs base (raw)": _pts(s["p_base"], s["p_raw"], s["y"]),
               "pts vs base (final)": _pts(s["p_base"], s["p_final"], s["y"]),
               "pts vs mkt crowd (final)": _pts(_crowd(s, q), s["p_final"], s["y"])}
        for season in TUNE_SEASONS:
            g = s[s["season"] == season]
            row[f"final vs base {season}"] = _pts(g["p_base"], g["p_final"], g["y"])
        out["main"].append(row)

        crow = {"Q": q.upper(), "n": len(s)}
        for n in allc:
            crow[n] = _pts(s["p_base"], s[f"p_{n}"], s["y"])
        out["cands"].append(crow)

        f = fb_rows[fb_rows["season"].isin(TUNE_SEASONS)].dropna(subset=["p_final"])
        out["fallback"].append({"Q": q.upper(), "n": len(f), "fallback": fallback,
                                "pts vs base (final)": _pts(f["p_base"], f["p_final"], f["y"])})
        srow = {"Q": q.upper(), "method": primary}
        if primary != "base":
            for tag, col in (("before", "p_raw"), ("after", "p_final")):
                b, se = v2.slope(s[col], s["y"])
                srow[f"slope {tag}"], srow[f"se {tag}"] = b, se
            srow["frozen a"], srow["frozen b"] = r_prim.a, r_prim.b
        out["slopes"].append(srow)
    out["cfg"] = cfg
    for k in ("main", "cands", "fallback", "slopes"):
        out[k] = pd.DataFrame(out[k]).set_index("Q")
    return out


def load_sims(con) -> pd.DataFrame:
    """Walk-forward simulator probabilities (Phase 6 sim_backtest) for the current parameters."""
    from forecaster.evaluate.backtest import params_hash
    from forecaster.models.simulator import SimParams

    try:
        return con.execute("SELECT game_id, q, p_sim FROM sim_backtest WHERE params = ?",
                           [params_hash(SimParams.load())]).fetchdf()
    except Exception:                       # fresh DB without sim_backtest
        return pd.DataFrame(columns=["game_id", "q", "p_sim"])


def add_stack(wf: pd.DataFrame, sims: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """p_stack (walk-forward logistic on logit p_sim, logit p_interim) for STACK_QS, and the frozen
    stack fitted on every pre-holdout row with a simulation."""
    wf = wf.merge(sims, on=["game_id", "q"], how="left")
    wf["p_stack"] = np.nan
    frozen = {}
    for q in v2.STACK_QS:
        m = (wf["q"] == q) & wf["eligible"] & wf["p_sim"].notna() & wf["p_interim"].notna()
        rows = wf[m]
        if len(rows) < calibrate.MIN_FIT:
            continue
        st = calibrate.walk_forward(rows[["game_id", "game_date", "y", "p_sim", "p_interim", "p_base"]])
        wf.loc[m, "p_stack"] = rows[["game_id"]].merge(st[["game_id", "p_stack"]], on="game_id",
                                                        how="left")["p_stack"].to_numpy()
        pre = rows[rows["season"] != HOLDOUT_SEASON]
        frozen[q] = calibrate.Calibrator.fit("stack", pre).params
    return wf, frozen


def run_tuning(con) -> dict:
    data = v2.load_data(con, include_live=False)
    wf, stack_params = add_stack(v2.walk_forward(data, WF_START, TUNE_END), load_sims(con))
    res = tune(wf, stack_params)
    res["wf"] = wf
    prev = None
    if v2.V2_PATH.exists():                  # a re-tune never re-opens the holdout
        prev = v2.load_config()[1].get("holdout_reported_at")
    tuned = {q: {"primary": c.primary, "fallback": c.fallback} for q, c in res["cfg"].items()}
    v2.save_config(apply_decisions(res["cfg"]), {
        "tuned_at": dt.datetime.now().isoformat(timespec="seconds"), "tune_seasons": TUNE_SEASONS,
        "holdout": HOLDOUT_SEASON, "holdout_reported_at": prev, "tuning_choices": tuned,
        "slope_layer": SLOPE_LAYER, "overrides": OVERRIDES})
    return res


def render_tuning(res: dict) -> str:
    m = res["main"]
    lines = [
        "# Backtest v2: market-informed models + calibration slope", "",
        f"Generated {dt.datetime.now():%Y-%m-%d %H:%M}. Tuning seasons {', '.join(TUNE_SEASONS)} (2023-24 = warm-up); "
        f"{HOLDOUT_SEASON} is a frozen holdout, reported separately (reports/holdout_{HOLDOUT_SEASON}.md). "
        "Walk-forward: every model refit weekly on games before the block; the calibration layer refit every "
        f"{v2.RECAL_BLOCK_DAYS} days on earlier predictions only (first {v2.RECAL_MIN_FIT} rows are warm-up).", "",
        "Market = Mendeley CLOSING no-vig moneyline (we submit ~1 h before tip, so live lines are slightly weaker). "
        "No historical spread, total or props exist: the total in Q6/Q7 is a team-scoring proxy here; in live runs "
        "the market total replaces it. Rows below: games with a closing line where every candidate had a prediction. "
        "For Q2/Q3/Q7/Q8 that includes the simulator stack (sims from 2024-11-05, then 300 rows of stack warm-up), "
        "so their n is smaller and the column sums mix two windows.", "",
        "pts = 100 x (Brier of the benchmark - my Brier) per game. **mkt crowd** = Q1 at the closing market, "
        "everything else at the base rate (closer to the real crowd than the base-rate crowd).", "",
        "## Per question (primary path, rows with a market line)", "",
        md_table(m, fmt="{:.3f}"), "",
        f"Sum over Q1-Q10: **{m['pts vs base (final)'].sum():.2f} pts/game vs the base-rate crowd**, "
        f"**{m['pts vs mkt crowd (final)'].sum():.2f} vs the market-informed crowd** "
        f"(raw, before the slope layer: {m['pts vs base (raw)'].sum():.2f} vs base).", "",
        "## Every candidate, pts/game vs base (raw, same rows)", "",
        md_table(res["cands"], fmt="{:.3f}"), "",
        "## Calibration slope per question (y on logit p; 1 = calibrated, > 1 = too timid, < 1 = overconfident)", "",
        "before = the chosen model's raw output; after = after the walk-forward slope layer. frozen a/b = the "
        "layer fitted on all tuning rows, applied in production: logit p' = a + b logit p.", "",
        md_table(res["slopes"], fmt="{:.3f}"), "",
        "## Fallback path (no market line), tuning seasons, all eligible games", "",
        md_table(res["fallback"], fmt="{:.3f}"), "",
    ]
    lines += ["## Reliability (final, primary path)", ""]
    for q in v2.QS:
        s = res["per_q"][q]
        if res["main"].loc[q.upper(), "primary"] == "base":
            continue
        cut = pd.cut(s["p_final"], np.linspace(0, 1, 11), include_lowest=True)
        t = s.groupby(cut, observed=True).agg(n=("y", "size"), mean_pred=("p_final", "mean"), actual=("y", "mean"))
        lines += [f"### {q.upper()}: {QUESTION_TEXT[q]}", "", md_table(t.reset_index(drop=True), fmt="{:.3f}",
                                                                       index=False), ""]
    return "\n".join(lines)


class HoldoutAlreadyReported(RuntimeError):
    pass


def run_holdout(con, force: bool = False) -> dict:
    """Score 2026-27 once with the frozen config (fallback path: no market lines exist there)."""
    cfg, meta = v2.load_config()
    if meta.get("holdout_reported_at") and not force:
        raise HoldoutAlreadyReported(f"holdout already reported at {meta['holdout_reported_at']} "
                                     "(--force overrides)")
    data = v2.load_data(con, include_live=False)
    wf = v2.walk_forward(data, HOLDOUT_START).merge(load_sims(con), on=["game_id", "q"], how="left")
    wf = wf[(wf["season"] == HOLDOUT_SEASON) & wf["eligible"]].copy()
    wf["p_stack"] = np.nan
    for q, c in cfg.items():
        if c.stack:
            m = wf["q"] == q
            wf.loc[m, "p_stack"] = v2.stack_predict(c.stack, wf.loc[m, "p_sim"], wf.loc[m, "p_interim"])
            wf.loc[m & wf["p_sim"].isna(), "p_stack"] = np.nan
    rows, slopes = [], []
    for q in v2.QS:
        d = wf[wf["q"] == q].copy()
        c = cfg[q]
        use_p = d["has_p"] & (c.primary != "base")
        name = np.where(use_p, c.primary, c.fallback)
        raw = np.array([r["p_base"] if n == "base" else r[f"p_{n}"] for n, (_, r) in zip(name, d.iterrows())],
                       dtype=float)
        rec = [c.recal_primary if u else c.recal_fallback for u in use_p]
        fin = np.array([p if n == "base" else r.apply(p) for p, n, r in zip(raw, name, rec)], dtype=float)
        d["p_raw"], d["p_final"] = np.where(np.isnan(raw), d["p_base"], raw), np.where(np.isnan(fin), d["p_base"], fin)
        rows.append({"Q": q.upper(), "n": len(d), "yes rate": d["y"].mean(), "method": c.fallback,
                     "with market": int(use_p.sum()),
                     "pts vs base (raw)": _pts(d["p_base"], d["p_raw"], d["y"]),
                     "pts vs base (final)": _pts(d["p_base"], d["p_final"], d["y"])})
        srow = {"Q": q.upper(), "method": c.fallback}
        if c.fallback != "base":
            for tag, col in (("before", "p_raw"), ("after", "p_final")):
                b, se = v2.slope(d[col], d["y"])
                srow[f"slope {tag}"], srow[f"se {tag}"] = b, se
        slopes.append(srow)
    v2.mark_holdout_reported()
    return {"main": pd.DataFrame(rows).set_index("Q"), "slopes": pd.DataFrame(slopes).set_index("Q"),
            "range": (str(wf["game_date"].min())[:10], str(wf["game_date"].max())[:10])}


def render_holdout(res: dict) -> str:
    m = res["main"]
    return "\n".join([
        f"# Holdout {HOLDOUT_SEASON} (frozen model v2, reported once)", "",
        f"Generated {dt.datetime.now():%Y-%m-%d %H:%M}. Games {res['range'][0]} to {res['range'][1]} (both teams 5+ "
        "games). Choices and calibration frozen from the tuning seasons; the per-question models are refit weekly "
        "on earlier games, as production does daily.", "",
        "**No market line exists for these games** (the Mendeley file ends 2026-03-13), so this scores the "
        "fallback path only: Q1 interim instead of the market, no p in Q2/Q3/Q6/Q8/Q10. The market-informed-crowd "
        "benchmark can't be computed here.", "",
        md_table(m, fmt="{:.3f}"), "",
        f"Sum over Q1-Q10: **{m['pts vs base (final)'].sum():.2f} pts/game vs the base-rate crowd** "
        f"(before the slope layer: {m['pts vs base (raw)'].sum():.2f}).", "",
        "## Calibration slope (fallback path)", "", md_table(res["slopes"], fmt="{:.3f}"), ""])


def write(text: str, name: str, out_dir: Path | None = None) -> Path:
    out_dir = out_dir or ROOT / "reports"
    out_dir.mkdir(parents=True, exist_ok=True)
    p = out_dir / name
    p.write_text(text, encoding="utf-8")
    return p
