"""Interim model: one regularized logistic regression per question on matchup composites
built from the Phase 3 team features. Stopgap until the Phase 4 simulator.

A "composite" combines what a team does with what its opponent allows, e.g. the home bench
expectation = home bench pts scored + away bench pts allowed. Labels already encode the
settlement rules (tie = No for Q3/Q4/Q5), so the logistic fit learns the tie mass directly.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

QS = [f"q{i}" for i in range(1, 11)]
MIN_GP = 5          # both teams need this many prior games (season-to-date stats are noise before)
MIN_TRAIN = 300     # games needed before a model is fitted; otherwise fall back to the base rate
C = 0.5             # inverse L2 strength on standardized inputs
SHRINK_K = 20       # pseudo-games (chosen by walk-forward sweep: 0/5/10/20/40) of league average blended into each team's rolling stats

_TEAM_STAT = re.compile(r"^([ha])_(.+)_(std|l10)$")


def _f(d, side, metric, w="std"):
    return d[f"{side}_{metric}_{w}"]


def _pair_sum(d, metric):
    """Both teams' rate for + both teams' rate allowed (game-level expectation of a count/flag)."""
    return _f(d, "h", metric) + _f(d, "a", metric) + _f(d, "h", f"opp_{metric}") + _f(d, "a", f"opp_{metric}")


def _home_vs_away(d, metric, w="std"):
    """(home for + away allowed) - (away for + home allowed)."""
    return (_f(d, "h", metric, w) + _f(d, "a", f"opp_{metric}", w)) - (_f(d, "a", metric, w) + _f(d, "h", f"opp_{metric}", w))


def _net_diff(d, w="std"):
    return _f(d, "h", "net_rtg", w) - _f(d, "a", "net_rtg", w)


def _pace_sum(d):
    return _f(d, "h", "pace") + _f(d, "a", "pace")


def _rest(d, side):
    return d[f"{side}_rest_days"].fillna(3).clip(0, 3)


SPECS = {
    "q1": {"net_diff": _net_diff, "net_diff_l10": lambda d: _net_diff(d, "l10"),
           "rest_diff": lambda d: _rest(d, "h") - _rest(d, "a"),
           "h_b2b": lambda d: d["h_b2b"].fillna(0), "a_b2b": lambda d: d["a_b2b"].fillna(0)},
    "q2": {"dd": lambda d: _pair_sum(d, "n_dd"), "pace": _pace_sum, "abs_net": lambda d: _net_diff(d).abs()},
    "q3": {"bench_diff": lambda d: _home_vs_away(d, "bench_pts"),
           "bench_diff_l10": lambda d: _home_vs_away(d, "bench_pts", "l10"),
           "h_b2b": lambda d: d["h_b2b"].fillna(0), "a_b2b": lambda d: d["a_b2b"].fillna(0)},
    "q4": {"tov_diff": lambda d: _home_vs_away(d, "tov"), "tov_pct_diff": lambda d: _home_vs_away(d, "tov_pct"),
           "tov_diff_l10": lambda d: _home_vs_away(d, "tov", "l10")},
    "q5": {"pf_diff": lambda d: _home_vs_away(d, "pf48"),
           # home fouls are driven by how often the away team gets to the line
           "fta_rate_diff": lambda d: (_f(d, "a", "fta_rate") + _f(d, "h", "opp_fta_rate"))
                                      - (_f(d, "h", "fta_rate") + _f(d, "a", "opp_fta_rate")),
           "net_diff": _net_diff,  # trailing team fouls late
           "pf_diff_l10": lambda d: _home_vs_away(d, "pf48", "l10")},
    "q6": {"abs_net": lambda d: _net_diff(d).abs(), "net_diff": _net_diff, "pace": _pace_sum},
    "q7": {"h_q1": lambda d: _f(d, "h", "q1_pts") + _f(d, "a", "opp_q1_pts"),
           "a_q1": lambda d: _f(d, "a", "q1_pts") + _f(d, "h", "opp_q1_pts"),
           "min_q1": lambda d: np.minimum(_f(d, "h", "q1_pts") + _f(d, "a", "opp_q1_pts"),
                                          _f(d, "a", "q1_pts") + _f(d, "h", "opp_q1_pts")),
           "pace": _pace_sum},
    "q8": {"has30": lambda d: _pair_sum(d, "has30"), "pace": _pace_sum,
           # scoring environment: both offenses + both defenses' points allowed per 100
           "rtg_sum": lambda d: _f(d, "h", "off_rtg") + _f(d, "a", "off_rtg")
                                + _f(d, "h", "def_rtg") + _f(d, "a", "def_rtg")},
    "q9": {"has5_3": lambda d: _pair_sum(d, "has5_3"), "fg3a": lambda d: _pair_sum(d, "fg3a")},
    "q10": {"has25": lambda d: _pair_sum(d, "has25"), "abs_net": lambda d: _net_diff(d).abs(),
            "pace": _pace_sum},
}


def team_stat_cols(d: pd.DataFrame) -> list[str]:
    return [c for c in d.columns if _TEAM_STAT.match(c) and pd.api.types.is_numeric_dtype(d[c])]


def league_priors(train: pd.DataFrame) -> dict[str, float]:
    """League-average value of each rolling team stat (home and away pooled), from training rows only."""
    pri = {}
    for c in team_stat_cols(train):
        side, metric, w = _TEAM_STAT.match(c).groups()
        key = f"{metric}_{w}"
        if key not in pri:
            vals = pd.concat([train.get(f"h_{key}"), train.get(f"a_{key}")]).dropna()
            pri[key] = float(vals.mean()) if len(vals) else np.nan
    return pri


def shrink(d: pd.DataFrame, priors: dict[str, float], k: float | None = None) -> pd.DataFrame:
    """Blend each team's rolling stat with the league prior: (n*x + k*prior) / (n + k), n = games in window."""
    k = SHRINK_K if k is None else k
    if not k:
        return d
    d = d.copy()
    for c in team_stat_cols(d):
        side, metric, w = _TEAM_STAT.match(c).groups()
        prior = priors.get(f"{metric}_{w}")
        if prior is None or np.isnan(prior):
            continue
        n = d[f"{side}_gp"].astype(float)
        if w == "l10":
            n = n.clip(upper=10)
        d[c] = (n * d[c] + k * prior) / (n + k)
    return d


def design(d: pd.DataFrame, q: str) -> pd.DataFrame:
    return pd.DataFrame({name: fn(d) for name, fn in SPECS[q].items()}, index=d.index)


def eligible(d: pd.DataFrame) -> pd.Series:
    return (d["h_gp"] >= MIN_GP) & (d["a_gp"] >= MIN_GP)


@dataclass
class QModel:
    q: str
    base: float                 # training yes-rate (fallback)
    pipe: object | None = None  # fitted sklearn pipeline, None if too little data

    def predict_shrunk(self, ds: pd.DataFrame) -> np.ndarray:
        """Probabilities for already-shrunk rows; base rate where the model or inputs are missing."""
        p = np.full(len(ds), self.base)
        if self.pipe is None:
            return p
        X = design(ds, self.q)
        ok = (X.notna().all(axis=1) & eligible(ds)).to_numpy()
        if ok.any():
            p[ok] = self.pipe.predict_proba(X[ok])[:, 1]
        return p


def fit(train_shrunk: pd.DataFrame, q: str) -> QModel:
    """Fit question q on labeled games with complete inputs. Input must already be shrunk."""
    X = design(train_shrunk, q)
    y = train_shrunk[q]
    ok = y.notna() & X.notna().all(axis=1) & eligible(train_shrunk)
    model = QModel(q, float(y[y.notna()].mean()))
    if ok.sum() >= MIN_TRAIN:
        model.pipe = make_pipeline(StandardScaler(), LogisticRegression(C=C, max_iter=1000))
        model.pipe.fit(X[ok], y[ok].astype(int))
    return model


@dataclass
class InterimModel:
    """All ten question models plus the league priors used to shrink inputs."""
    priors: dict[str, float]
    models: dict[str, QModel]

    @classmethod
    def fit(cls, train: pd.DataFrame) -> "InterimModel":
        priors = league_priors(train)
        ts = shrink(train, priors)
        return cls(priors, {q: fit(ts, q) for q in QS})

    def predict(self, d: pd.DataFrame) -> pd.DataFrame:
        """Model probability per question (columns q1..q10) for rows of d, aligned to d.index."""
        ds = shrink(d, self.priors)
        return pd.DataFrame({q: m.predict_shrunk(ds) for q, m in self.models.items()}, index=d.index)

    def base_rates(self) -> dict[str, float]:
        return {q: m.base for q, m in self.models.items()}


def to_submission(p) -> np.ndarray:
    """Clip to [0.01, 0.99] and round to integers 1-99."""
    return np.rint(100 * np.clip(np.asarray(p, dtype=float), 0.01, 0.99)).astype(int)


def load_training(con) -> pd.DataFrame:
    d = con.execute("""SELECT f.*, l.* EXCLUDE (game_id, season, game_date)
                       FROM features f JOIN labels l USING (game_id)""").fetchdf()
    d["game_date"] = pd.to_datetime(d["game_date"])
    return d.sort_values(["game_date", "game_id"]).reset_index(drop=True)


def walk_forward(data: pd.DataFrame, start, refit_days: int = 7) -> pd.DataFrame:
    """Refit every `refit_days` on games strictly before the block, predict the block.

    Returns long format: game_id, game_date, season, q, y, p_model, p_base, eligible.
    """
    start = pd.Timestamp(start)
    end = data["game_date"].max()
    out = []
    block = start
    while block <= end:
        nxt = block + pd.Timedelta(refit_days, unit="D")
        train = data[data["game_date"] < block]
        test = data[(data["game_date"] >= block) & (data["game_date"] < nxt)]
        if len(test):
            elig = eligible(test).to_numpy()
            model = InterimModel.fit(train)
            probs, bases = model.predict(test), model.base_rates()
            for q in QS:
                out.append(pd.DataFrame({
                    "game_id": test["game_id"].to_numpy(), "game_date": test["game_date"].to_numpy(),
                    "season": test["season"].to_numpy(), "q": q, "y": test[q].to_numpy(),
                    "p_model": probs[q].to_numpy(), "p_base": bases[q], "eligible": elig}))
        block = nxt
    res = pd.concat(out, ignore_index=True)
    return res[res["y"].notna()].reset_index(drop=True)


def score(wf: pd.DataFrame) -> pd.DataFrame:
    """Per-question Brier of model vs base rate on eligible games, with a paired t-stat on the gain."""
    rows = []
    for q, g in wf[wf["eligible"]].groupby("q", sort=False):
        bm = (g["p_model"] - g["y"]) ** 2
        bb = (g["p_base"] - g["y"]) ** 2
        gain = bb - bm
        se = gain.std(ddof=1) / np.sqrt(len(gain))
        t = gain.mean() / se if se > 0 else 0.0
        rows.append({"q": q, "n": len(g), "yes_rate": g["y"].mean(), "brier_model": bm.mean(),
                     "brier_base": bb.mean(), "bss": 1 - bm.mean() / bb.mean(),
                     "pts_per_game": 100 * gain.mean(), "t": t,
                     "verdict": "edge" if t >= 2 else ("weak" if t > 0.5 else "none")})
    return pd.DataFrame(rows).set_index("q").loc[QS]


def reliability(wf: pd.DataFrame, q: str, bins: int = 5) -> pd.DataFrame:
    g = wf[(wf["q"] == q) & wf["eligible"]]
    cut = pd.qcut(g["p_model"], bins, duplicates="drop")
    return g.groupby(cut, observed=True).agg(n=("y", "size"), mean_pred=("p_model", "mean"), actual=("y", "mean"))
