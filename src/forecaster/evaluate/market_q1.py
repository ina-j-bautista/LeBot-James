"""Q1 (home win) vs the closing market: Brier, spread of probabilities, calibration slope, blend weight.

Market data: free Mendeley CSV "Closing odds vs results across 14 sports leagues, 2021-2026"
(DOI 10.17632/5mygfmbjsj.1, CC BY 4.0), NBA file in data/external/. Only home_no_vig_close_prob
is used. It is a CLOSING line (later than our ~1 h pre-tip submission), so it slightly flatters
the market.

Model rows: the Phase 6 walk-forward Q1 predictions (raw simulator, interim, calibrated stack),
rebuilt here with backtest.load_rows + calibrate.walk_forward, so nothing is read from reports/.
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import numpy as np
import pandas as pd

from forecaster.config import ROOT, data_dir
from forecaster.evaluate.base_rates import md_table
from forecaster.models import calibrate

CSV_NAME = "nba_2021_2026_closing_prices_vs_results.csv"
BLEND_MIN_FIT = 150       # overlap games of history before the walk-forward blend is fitted


def load_market(path: Path | None = None) -> pd.DataFrame:
    """CSV -> date, home_team_id, away_team_id, p_mkt, home_won (full team names mapped via nba_api)."""
    from nba_api.stats.static import teams

    path = path or data_dir() / "external" / CSV_NAME
    m = pd.read_csv(path, usecols=["date_utc", "home_team", "away_team", "home_no_vig_close_prob", "home_won",
                                   "n_books"])
    tid = {t["full_name"]: t["id"] for t in teams.get_teams()}
    m["home_team_id"], m["away_team_id"] = m["home_team"].map(tid), m["away_team"].map(tid)
    unmatched = m[m["home_team_id"].isna() | m["away_team_id"].isna()]
    if len(unmatched):
        raise ValueError(f"unmapped team names: {sorted(set(unmatched['home_team']) | set(unmatched['away_team']))}")
    m["date"] = pd.to_datetime(m["date_utc"])
    return m.rename(columns={"home_no_vig_close_prob": "p_mkt"})[
        ["date", "home_team_id", "away_team_id", "p_mkt", "home_won", "n_books"]].astype(
        {"home_team_id": int, "away_team_id": int})


def join_market(games: pd.DataFrame, mkt: pd.DataFrame) -> pd.DataFrame:
    """Attach p_mkt to games (game_id, game_date, home/away ids) by teams and date within +-1 day.

    AMBIGUITY: the CSV's date_utc may be a UTC date (late tips roll to the next day), so the
    nearest date within one day is accepted.
    """
    g = games.assign(date=pd.to_datetime(games["game_date"]))
    j = g.merge(mkt, on=["home_team_id", "away_team_id"], suffixes=("", "_m"))
    j["gap"] = (j["date_m"] - j["date"]).dt.days.abs()
    j = j[j["gap"] <= 1].sort_values("gap").drop_duplicates("game_id")
    return j.drop(columns=["date", "date_m", "gap"])


def logistic_fit(X: np.ndarray, y: np.ndarray, iters: int = 50) -> tuple[np.ndarray, np.ndarray]:
    """Unregularized logistic regression (with intercept) by Newton's method -> (coef, se)."""
    A = np.column_stack([np.ones(len(X)), X])
    b = np.zeros(A.shape[1])
    for _ in range(iters):
        p = 1 / (1 + np.exp(-A @ b))
        H = A.T @ (A * (p * (1 - p))[:, None])
        step = np.linalg.solve(H, A.T @ (y - p))
        b += step
        if np.abs(step).max() < 1e-10:
            break
    p = 1 / (1 + np.exp(-A @ b))
    se = np.sqrt(np.diag(np.linalg.inv(A.T @ (A * (p * (1 - p))[:, None]))))
    return b, se


def calibration_slope(p, y) -> tuple[float, float, float]:
    """Slope (and se) of y on logit(p), plus intercept. Slope > 1: too compressed; < 1: overconfident."""
    b, se = logistic_fit(calibrate.logit(p)[:, None], np.asarray(y, dtype=float))
    return float(b[1]), float(se[1]), float(b[0])


def blend_walk_forward(d: pd.DataFrame, model_col: str, block_days: int = calibrate.BLOCK_DAYS) -> pd.Series:
    """p_blend = logistic(a + b1 logit(model) + b2 logit(market)), refit per block on earlier games only."""
    d = d.sort_values("game_date")
    dates = pd.to_datetime(d["game_date"])
    out = pd.Series(np.nan, index=d.index)
    X = np.column_stack([calibrate.logit(d[model_col]), calibrate.logit(d["p_mkt"])])
    y = d["y"].to_numpy(dtype=float)
    block = dates.min()
    while block <= dates.max():
        nxt = block + pd.Timedelta(days=block_days)
        hist, cur = (dates < block).to_numpy(), ((dates >= block) & (dates < nxt)).to_numpy()
        if hist.sum() >= BLEND_MIN_FIT and cur.any():
            b, _ = logistic_fit(X[hist], y[hist])
            out[d.index[cur]] = 1 / (1 + np.exp(-(b[0] + X[cur] @ b[1:])))
        block = nxt
    return out


def load_rows(con) -> pd.DataFrame:
    """Q1 walk-forward rows (p_sim, p_interim, p_stack, p_base, y) joined to the closing market."""
    from forecaster.evaluate import backtest
    from forecaster.models.simulator import SimParams

    rows = backtest.load_rows(con, SimParams.load())
    q1 = calibrate.walk_forward(rows[rows["q"] == "q1"])
    ids = con.execute("SELECT game_id, home_team_id, away_team_id FROM games").fetchdf()
    return join_market(q1.merge(ids, on="game_id"), load_market())


def summarize(d: pd.DataFrame) -> dict:
    """All tables for the report, on the rows where each source exists."""
    srcs = {"market (closing)": "p_mkt", "model: calibrated stack": "p_stack", "model: raw simulator": "p_sim",
            "model: interim": "p_interim", "base rate": "p_base"}
    both = d.dropna(subset=["p_stack"]).copy()
    both["p_blend"] = blend_walk_forward(both, "p_stack")
    scored = both.dropna(subset=["p_blend"])
    out = {"n_all": len(d), "n_stack": len(both), "n_blend": len(scored),
           "label_agree": float((d["y"] == d["home_won"]).mean()),
           "range": (str(pd.Timestamp(d["game_date"].min()).date()), str(pd.Timestamp(d["game_date"].max()).date()))}

    def table(df, cols):
        rows = []
        for name, c in cols.items():
            p, y = df[c], df["y"]
            r = {"source": name, "n": len(df), "Brier": calibrate.brier(p, y),
                 "pts/game vs base": 100 * (calibrate.brier(df["p_base"], y) - calibrate.brier(p, y)),
                 "std(p)": p.std(), "std(logit p)": calibrate.logit(p).std()}
            if c != "p_base":
                s, se, a = calibration_slope(p, y)
                r.update({"calib slope": s, "slope se": se, "calib intercept": a})
            rows.append(r)
        return pd.DataFrame(rows).set_index("source")

    out["stack_window"] = table(both, srcs)
    out["sim_window"] = table(d, {k: v for k, v in srcs.items() if v != "p_stack"})
    out["blend"] = table(scored, {"market (closing)": "p_mkt", "model: calibrated stack": "p_stack",
                                  "blend (walk-forward)": "p_blend", "base rate": "p_base"})
    # model vs market: slope of logit(model) on logit(market); < 1 means the model is squeezed toward 50
    for c in ("p_stack", "p_sim", "p_interim"):
        dd = d.dropna(subset=[c])
        lm, lx = calibrate.logit(dd[c]), calibrate.logit(dd["p_mkt"])
        out[f"vs_mkt_{c}"] = {"slope": float(np.polyfit(lx, lm, 1)[0]), "corr": float(np.corrcoef(lx, lm)[0, 1])}
    b, se = logistic_fit(np.column_stack([calibrate.logit(both["p_stack"]), calibrate.logit(both["p_mkt"])]),
                         both["y"].to_numpy(dtype=float))
    out["blend_full"] = {"coef": b.tolist(), "se": se.tolist()}
    return out


def render(s: dict) -> str:
    v = s["blend_full"]
    lines = [
        "# Q1 vs the closing market (Mendeley CSV)", "",
        f"Generated {dt.datetime.now():%Y-%m-%d %H:%M}. Games {s['range'][0]} to {s['range'][1]} with both a "
        f"walk-forward model prediction and a closing line: {s['n_all']} (calibrated stack available for "
        f"{s['n_stack']}). Our label vs the CSV's home_won agree on {s['label_agree']:.1%} of games.", "",
        "The market is the CLOSING no-vig line; we submit ~1 h before tip, so the live market will be "
        "slightly weaker than this. calib slope = coefficient of y on logit(p): 1 = calibrated, > 1 = the "
        "probabilities are too compressed toward 50, < 1 = overconfident.", "",
        "## Calibrated-stack window", "", md_table(s["stack_window"], fmt="{:.3f}"), "",
        "## Longer window (raw simulator and interim, from 2025-11-05)", "", md_table(s["sim_window"], fmt="{:.3f}"), "",
        "## Model vs market spread", "",
        "Slope of logit(model) on logit(market) (1 = same spread; < 1 = model squeezed toward 50):", "",
    ]
    for c in ("p_stack", "p_sim", "p_interim"):
        r = s[f"vs_mkt_{c}"]
        lines.append(f"- {c}: slope {r['slope']:.2f}, correlation {r['corr']:.2f}")
    lines += ["", f"## Blend (walk-forward, refit every {calibrate.BLOCK_DAYS} days after {BLEND_MIN_FIT} games)",
              "", md_table(s["blend"], fmt="{:.3f}"), "",
              f"Full-sample fit (descriptive): logit p = {v['coef'][0]:.2f} + {v['coef'][1]:.2f} (se {v['se'][1]:.2f})"
              f" x logit(stack) + {v['coef'][2]:.2f} (se {v['se'][2]:.2f}) x logit(market).", ""]
    return "\n".join(lines)


def run(con, out_dir: Path | None = None) -> tuple[Path, dict]:
    s = summarize(load_rows(con))
    out_dir = out_dir or ROOT / "reports"
    path = out_dir / "market_q1.md"
    path.write_text(render(s), encoding="utf-8")
    return path, s
