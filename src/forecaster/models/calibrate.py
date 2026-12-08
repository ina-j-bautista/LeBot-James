"""Per-question calibration of the simulator, chosen by walk-forward backtest.

Candidates for each question:
  base        historical yes-rate (training games only)
  interim     the interim logistic model
  sim         raw simulator probability
  sim_platt   logistic regression on logit(p_sim)
  sim_iso     isotonic regression on p_sim
  stack       logistic regression on [logit p_sim, logit p_interim]
Every calibrator is fitted only on predictions for games before the block it is applied to.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression

CALIB_PATH = Path(__file__).with_name("calibration.json")
CANDIDATES = ["base", "interim", "sim", "sim_platt", "sim_iso", "stack"]
FITTED = ["sim_platt", "sim_iso", "stack"]
MIN_FIT = 300          # rows of history before a calibrator is fitted
BLOCK_DAYS = 14
EPS = 1e-3


def logit(p) -> np.ndarray:
    p = np.clip(np.asarray(p, dtype=float), EPS, 1 - EPS)
    return np.log(p / (1 - p))


def _features(method: str, df: pd.DataFrame) -> np.ndarray:
    if method == "sim_platt":
        return logit(df["p_sim"])[:, None]
    if method == "stack":
        return np.column_stack([logit(df["p_sim"]), logit(df["p_interim"])])
    raise ValueError(method)


@dataclass
class Calibrator:
    method: str
    params: dict

    @classmethod
    def fit(cls, method: str, df: pd.DataFrame) -> "Calibrator":
        y = df["y"].astype(int).to_numpy()
        if method == "sim_iso":
            iso = IsotonicRegression(out_of_bounds="clip", y_min=0.0, y_max=1.0).fit(df["p_sim"], y)
            return cls(method, {"x": iso.X_thresholds_.tolist(), "y": iso.y_thresholds_.tolist()})
        lr = LogisticRegression(C=100.0, max_iter=1000).fit(_features(method, df), y)
        return cls(method, {"coef": lr.coef_[0].tolist(), "intercept": float(lr.intercept_[0])})

    def predict(self, df: pd.DataFrame) -> np.ndarray:
        if self.method == "sim_iso":
            return np.interp(df["p_sim"], self.params["x"], self.params["y"])
        z = _features(self.method, df) @ np.array(self.params["coef"]) + self.params["intercept"]
        return 1 / (1 + np.exp(-z))


def walk_forward(df: pd.DataFrame, block_days: int = BLOCK_DAYS) -> pd.DataFrame:
    """Add a p_<method> column for each fitted method, using only earlier games for each block.

    df: one question's rows with game_date, y, p_sim, p_interim, p_base.
    Rows before MIN_FIT rows of history get NaN for the fitted methods.
    """
    df = df.sort_values("game_date").reset_index(drop=True).copy()
    for m in FITTED:
        df[f"p_{m}"] = np.nan
    dates = pd.to_datetime(df["game_date"])
    block = dates.min()
    while block <= dates.max():
        nxt = block + pd.Timedelta(days=block_days)
        hist, cur = dates < block, (dates >= block) & (dates < nxt)
        if hist.sum() >= MIN_FIT and cur.any():
            for m in FITTED:
                df.loc[cur, f"p_{m}"] = Calibrator.fit(m, df[hist]).predict(df[cur])
        block = nxt
    return df


def brier(p, y) -> float:
    return float(np.mean((np.asarray(p, dtype=float) - np.asarray(y, dtype=float)) ** 2))


def choose(scored: pd.DataFrame, seasons: list[str]) -> str:
    """Best candidate by walk-forward Brier among those that beat the base rate in every season.

    `scored`: one question's walk-forward rows where every candidate has a prediction.
    Falls back to 'base' if nothing beats it everywhere.
    """
    ok = []
    for m in CANDIDATES:
        if m == "base":
            continue
        gains = [brier(g["p_base"], g["y"]) - brier(g[f"p_{m}"], g["y"])
                 for s, g in scored.groupby("season") if s in seasons]
        if gains and all(x > 0 for x in gains):
            ok.append((brier(scored[f"p_{m}"], scored["y"]), m))
    return min(ok)[1] if ok else "base"


def save(choices: dict[str, Calibrator | str], path: Path = CALIB_PATH) -> None:
    out = {q: ({"method": c} if isinstance(c, str) else {"method": c.method, "params": c.params})
           for q, c in choices.items()}
    path.write_text(json.dumps(out, indent=2), encoding="utf-8")


def load(path: Path = CALIB_PATH) -> dict[str, Calibrator | str]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    return {q: (Calibrator(v["method"], v["params"]) if "params" in v else v["method"]) for q, v in raw.items()}
