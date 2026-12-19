"""Report only: would scaling LeBot's Q2/Q3 log-odds by one factor improve the Brier score?

logit p' = k x logit p (k > 1 bolder, k < 1 closer to 50; no intercept). Writes reports/slope_q2_q3.md;
changes nothing in production.

LeBot Q2/Q3 = the simulator + interim stack. For 2025-26 the stack itself is walk-forward (v2.walk_forward +
backtest_v2.add_stack), because the frozen production stack was fitted on that season. For 2026-27 it is the
frozen production stack (fitted before that season), i.e. what is live.
  best factor     the k with the lowest Brier over all of 2025-26; interval from resampling game dates
  no-peeking gain k refitted for each date on 2025-26 games before it (k = 1 until 100 games), then scored
"""

from __future__ import annotations

import datetime as dt

import numpy as np
import pandas as pd

from forecaster.config import ROOT
from forecaster.evaluate.backtest_v2 import add_stack, load_sims
from forecaster.evaluate.base_rates import md_table
from forecaster.ingest.db import connect
from forecaster.models import calibrate, v2

GRID = np.round(np.arange(0.0, 4.001, 0.01), 2)
N_BOOT, MIN_HIST = 4000, 100
QS = ("q2", "q3")


def losses(p, y) -> np.ndarray:
    """games x grid Brier losses."""
    z = calibrate.logit(p)[:, None] * GRID[None, :]
    return (1 / (1 + np.exp(-z)) - np.asarray(y, float)[:, None]) ** 2


def by_date(x: np.ndarray, dates) -> np.ndarray:
    return pd.DataFrame(x).groupby(np.asarray(dates)).sum().to_numpy()


def boot_mean(x: np.ndarray, dates, rng) -> tuple[float, float]:
    """95% interval of mean(x), resampling dates."""
    s, n = by_date(x[:, None], dates)[:, 0], by_date(np.ones((len(x), 1)), dates)[:, 0]
    w = rng.multinomial(len(s), np.full(len(s), 1 / len(s)), N_BOOT)
    return tuple(np.percentile((w @ s) / (w @ n), [2.5, 97.5]))


def analyse(d: pd.DataFrame, rng) -> tuple[dict, float]:
    d = d.sort_values("game_date").reset_index(drop=True)
    L, i1 = losses(d["p"], d["y"]), int(np.where(GRID == 1.0)[0][0])
    S = by_date(L, d["game_date"])
    best = int(S.sum(0).argmin())
    w = rng.multinomial(len(S), np.full(len(S), 1 / len(S)), N_BOOT)
    ks = GRID[(w @ S).argmin(1)]
    # no peeking: k for a date uses only earlier dates
    cum, n_day = np.vstack([np.zeros(len(GRID)), S.cumsum(0)[:-1]]), d.groupby("game_date").size().to_numpy()
    n_before = np.concatenate([[0], n_day.cumsum()[:-1]])
    k_day = np.where(n_before >= MIN_HIST, cum.argmin(1), i1)
    k_row = np.repeat(k_day, n_day)
    gain = L[:, i1] - L[np.arange(len(d)), k_row]
    lo, hi = boot_mean(gain, d["game_date"], rng)
    used = np.repeat(n_before >= MIN_HIST, n_day)
    return {"games": len(d), "Brier now": L[:, i1].mean(), "best factor": GRID[best], "95% lo": np.percentile(ks, 2.5),
            "95% hi": np.percentile(ks, 97.5), "gain at best (in-sample)": (L[:, i1] - L[:, best]).mean(),
            "no-peeking gain": gain.mean(), "gain 95% lo": lo, "gain 95% hi": hi,
            "factors used": f"{GRID[k_row[used].min()]:.2f}-{GRID[k_row[used].max()]:.2f}"}, GRID[best]


def holdout(d: pd.DataFrame, k: float, rng) -> dict:
    L = losses(d["p"], d["y"])
    i1, ik = (int(np.where(GRID == v)[0][0]) for v in (1.0, k))
    g = L[:, i1] - L[:, ik]
    lo, hi = boot_mean(g, d["game_date"], rng)
    return {"games": len(d), "factor": k, "Brier now": L[:, i1].mean(), "gain": g.mean(),
            "95% lo": lo, "95% hi": hi}


def main() -> None:
    con = connect()
    data, sims = v2.load_data(con), load_sims(con)
    con.close()
    v2.QS = list(QS)                                     # only fit the two questions (this process only)
    wf = v2.walk_forward(data, "2023-12-01")
    wf, _ = add_stack(wf, sims)
    cfg, _ = v2.load_config()
    rng, main_rows, hold, pushed = np.random.default_rng(0), [], [], []
    for q in QS:
        d = wf[(wf["q"] == q) & wf["eligible"]]
        last = d[(d["season"] == "2025-26") & d["p_stack"].notna()].assign(p=lambda x: x["p_stack"])
        row, k = analyse(last, rng)
        main_rows.append({"Q": q.upper(), **row})
        cur = d[(d["season"] == "2026-27") & d["p_sim"].notna() & d["p_interim"].notna()]
        cur = cur.assign(p=v2.stack_predict(cfg[q].stack, cur["p_sim"], cur["p_interim"]))
        pushed.append({"Q": q.upper(), "season": "2025-26", **holdout(last, 1.4, rng)})
        pushed.append({"Q": q.upper(), "season": "2026-27", **holdout(cur, 1.4, rng)})
        hold.append({"Q": q.upper(), **holdout(cur, k, rng)})
    a, b, c = pd.DataFrame(main_rows), pd.DataFrame(hold), pd.DataFrame(pushed)
    print(c.round(4).to_string(index=False), "\n")
    print(a.round(4).to_string(index=False), "\n", b.round(4).to_string(index=False), sep="\n")
    path = ROOT / "reports" / "slope_q2_q3.md"
    path.write_text("\n".join([
        "# LeBot Q2/Q3: calibration slope (report only, LeBot unchanged)", "",
        f"Generated {dt.datetime.now():%Y-%m-%d %H:%M}. logit p' = factor x logit p; 1 = as now, > 1 bolder. "
        "Gain = Brier now - Brier with the factor, per game (x100 = contest points). Intervals resample game dates.",
        "", "## 2025-26", "", "Best factor and its in-sample gain use the whole season (optimistic). The no-peeking gain "
        "refits the factor for each date on earlier 2025-26 games only.", "", md_table(a, fmt="{:.4f}", index=False), "",
        "## Check on 2026-27: the 2025-26 factor applied to the live model", "", md_table(b, fmt="{:.4f}", index=False), "",
        "## For reference: Ina's 1.4x push (every game, no injury exception, no 3-97 clip)", "",
        md_table(c, fmt="{:.4f}", index=False), ""]),
        encoding="utf-8")
    print(f"\nwrote {path}")


if __name__ == "__main__":
    main()
