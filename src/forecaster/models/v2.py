"""Model v2: market-informed per-question models + a final calibration (slope) layer.

Per question there is a list of candidate models. Each is an L2 logistic regression (same recipe as
the interim model: shrunk team features, standardized inputs) on a dict of named feature functions,
except Q1 "market", which is the de-vigged moneyline itself.

  p        = no-vig home win probability (Mendeley closing line in backtests, live line in production)
  mkt_dev  = |p - 0.5|: how lopsided the game is
  exp_total = expected game total. AMBIGUITY: no historical totals exist (Mendeley is moneyline-only),
             so models are fitted on a proxy built from shrunk team scoring (pts for/against). In
             production the market total replaces it. Both estimate E[total | info] on the points
             scale (regression calibration), so the fitted coefficient carries over; the backtest
             cannot show what the market total adds beyond the proxy.

Every question gets a PRIMARY candidate (may need p) and a FALLBACK (no p), chosen on the tuning
seasons by the Phase 6 rule (best Brier among candidates that beat the base rate in every season).
The chosen output then goes through a Platt recalibration logit(p') = a + b logit(p), fitted
walk-forward in backtests and frozen (fitted on all tuning rows) for production.
"""

from __future__ import annotations

import datetime as dt
import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from forecaster.models import calibrate, interim

QS = interim.QS
V2_PATH = Path(__file__).with_name("final_v2.json")
REFIT_DAYS = 7
RECAL_BLOCK_DAYS = 14
RECAL_MIN_FIT = 300
BOLD_FACTOR, BOLD_LO, BOLD_HI = 1.4, 0.03, 0.97
SEASON_K = 100          # pseudo-games of last season's rate blended into the current-season base rate
SHIFT_WINDOW_DAYS = 90  # recent-calibration window: intercept-only shift fitted on the last 90 days
SHIFT_MIN_ROWS = 150    # fewer recent rows than this -> no shift


def season_base(train: pd.DataFrame, season: str, q: str, k: float = SEASON_K) -> float:
    """Current-season yes-rate, shrunk toward last season's rate with k pseudo-games.

    The league drifted (Q2 ~59% -> ~48%, Q8 63% -> 53% from 2025-26), so an all-seasons rate is stale."""
    from forecaster.models.players import prev_season

    cur = train.loc[train["season"] == season, q].dropna()
    prev = train.loc[train["season"] == prev_season(season), q].dropna()
    prior = float(prev.mean()) if len(prev) else float(train[q].mean())
    return float((cur.sum() + k * prior) / (len(cur) + k))


def fit_shift(p, y, iters: int = 50) -> float:
    """Intercept-only recalibration: a such that mean(sigmoid(logit p + a)) = mean(y) (slope fixed at 1)."""
    z, y = calibrate.logit(p), np.asarray(y, dtype=float)
    a = 0.0
    for _ in range(iters):
        q = 1 / (1 + np.exp(-(z + a)))
        step = (y - q).sum() / max((q * (1 - q)).sum(), 1e-9)
        a += step
        if abs(step) < 1e-10:
            break
    return float(a)


def apply_shift(p, a: float) -> np.ndarray:
    return 1 / (1 + np.exp(-(calibrate.logit(p) + a)))


def shift_walk_forward(df: pd.DataFrame, col: str, window_days: int = SHIFT_WINDOW_DAYS, block_days: int = 7,
                       min_rows: int = SHIFT_MIN_ROWS) -> pd.Series:
    """Each block: shift fitted on rows in the previous `window_days` only (0 if too few rows)."""
    df = df.sort_values("game_date")
    dates = pd.to_datetime(df["game_date"])
    out = pd.Series(np.nan, index=df.index)
    block = dates.min()
    while block <= dates.max():
        nxt = block + pd.Timedelta(days=block_days)
        hist = ((dates < block) & (dates >= block - pd.Timedelta(days=window_days))).to_numpy()
        cur = ((dates >= block) & (dates < nxt)).to_numpy()
        if cur.any():
            a = fit_shift(df[col].to_numpy()[hist], df["y"].to_numpy()[hist]) if hist.sum() >= min_rows else 0.0
            out[df.index[cur]] = apply_shift(df[col].to_numpy()[cur], a)
        block = nxt
    return out


# --- feature functions --------------------------------------------------------------------------

def mkt_p(d: pd.DataFrame) -> pd.Series:
    return d["p_mkt"]


def mkt_dev(d: pd.DataFrame) -> pd.Series:
    return (d["p_mkt"] - 0.5).abs()


def total_proxy(d: pd.DataFrame) -> pd.Series:
    """Expected game points from (shrunk) season-to-date scoring: each side's for + opponent's allowed."""
    return (d["h_pts_std"] + d["a_opp_pts_std"] + d["a_pts_std"] + d["h_opp_pts_std"]) / 2


def exp_total(d: pd.DataFrame) -> pd.Series:
    proxy = total_proxy(d)
    if "mkt_total" in d:
        return d["mkt_total"].where(d["mkt_total"].notna(), proxy)
    return proxy


MKT = {"mkt_p": mkt_p, "mkt_dev": mkt_dev}


@dataclass(frozen=True)
class Candidate:
    name: str
    specs: dict | None        # feature name -> fn(df); None = Q1 market passthrough / stack
    needs_p: bool
    kind: str = "logit"       # logit | market | stack (logistic on logit p_sim, logit p_interim; frozen)


def _interim(q):
    return Candidate("interim", interim.SPECS[q], False)


STACK = Candidate("stack", None, False, "stack")
STACK_QS = ["q2", "q3", "q7", "q8"]     # where the Phase 6 backtest picked the simulator stack


CANDIDATES: dict[str, list[Candidate]] = {
    "q1": [_interim("q1"), Candidate("market", None, True, "market")],
    "q2": [_interim("q2"), Candidate("interim_p", {**interim.SPECS["q2"], **MKT}, True), STACK],
    "q3": [_interim("q3"), Candidate("interim_p", {**interim.SPECS["q3"], **MKT}, True), STACK],
    "q4": [_interim("q4")],
    "q5": [_interim("q5")],
    "q6": [_interim("q6"), Candidate("mkt", MKT, True),
           Candidate("mkt_total", {**MKT, "exp_total": exp_total}, True)],
    "q7": [_interim("q7"), Candidate("interim_total", {**interim.SPECS["q7"], "exp_total": exp_total}, False),
           Candidate("interim_total_p", {**interim.SPECS["q7"], "exp_total": exp_total, "mkt_dev": mkt_dev}, True),
           STACK],
    "q8": [_interim("q8"), Candidate("interim_p", {**interim.SPECS["q8"], **MKT}, True), STACK],
    "q9": [_interim("q9")],
    "q10": [_interim("q10"), Candidate("mkt", MKT, True)],
}


NON_MODEL = ("base", "base_season", "stack")


def candidate(q: str, name: str) -> Candidate:
    return next(c for c in CANDIDATES[q] if c.name == name)


# --- fitting ------------------------------------------------------------------------------------

def design(d: pd.DataFrame, specs: dict) -> pd.DataFrame:
    return pd.DataFrame({k: fn(d) for k, fn in specs.items()}, index=d.index)


@dataclass
class Fitted:
    """One fitted candidate. pipe is None when there was too little training data."""
    cand: Candidate
    pipe: object | None

    def predict(self, ds: pd.DataFrame) -> np.ndarray:
        """Probabilities for shrunk rows; NaN where inputs (or p) are missing or teams lack history."""
        out = np.full(len(ds), np.nan)
        if self.cand.kind == "market":
            return ds["p_mkt"].to_numpy(dtype=float)
        if self.cand.kind == "stack":
            raise ValueError("stack predictions need p_sim and p_interim: use stack_predict")
        if self.pipe is None:
            return out
        X = design(ds, self.cand.specs)
        ok = (X.notna().all(axis=1) & interim.eligible(ds)).to_numpy()
        if ok.any():
            out[ok] = self.pipe.predict_proba(X[ok])[:, 1]
        return out


def fit_candidate(ts: pd.DataFrame, q: str, cand: Candidate) -> Fitted:
    """ts: shrunk training rows with labels (and p_mkt where known)."""
    if cand.kind != "logit":
        return Fitted(cand, None)
    X = design(ts, cand.specs)
    y = ts[q]
    ok = y.notna() & X.notna().all(axis=1) & interim.eligible(ts)
    if ok.sum() < interim.MIN_TRAIN:
        return Fitted(cand, None)
    pipe = make_pipeline(StandardScaler(), LogisticRegression(C=interim.C, max_iter=1000))
    pipe.fit(X[ok], y[ok].astype(int))
    return Fitted(cand, pipe)


def attach_market(d: pd.DataFrame, mp: pd.DataFrame) -> pd.DataFrame:
    """Left-join p_mkt / mkt_total / mkt_spread by game_id (NaN where no line)."""
    d = d.drop(columns=[c for c in ("p_mkt", "mkt_total", "mkt_spread", "mkt_source") if c in d])
    return d.merge(mp, on="game_id", how="left")


def load_data(con, include_live: bool = False) -> pd.DataFrame:
    """Labeled games with features and market columns, sorted by date."""
    from forecaster.ingest.lines import market_p

    return attach_market(interim.load_training(con), market_p(con, include_live))


def walk_forward(data: pd.DataFrame, start, end=None, refit_days: int = REFIT_DAYS) -> pd.DataFrame:
    """Refit every candidate every `refit_days` on games strictly before the block.

    Returns long rows: game_id, game_date, season, q, y, has_p, eligible, p_base, p_<candidate>...
    """
    start = pd.Timestamp(start)
    end = pd.Timestamp(end) if end is not None else data["game_date"].max()
    out, block = [], start
    while block <= end:
        nxt = block + pd.Timedelta(days=refit_days)
        train = data[data["game_date"] < block]
        test = data[(data["game_date"] >= block) & (data["game_date"] < nxt) & (data["game_date"] <= end)]
        if len(test):
            pri = interim.league_priors(train)
            ts, te = interim.shrink(train, pri), interim.shrink(test, pri)
            for q in QS:
                rows = {"game_id": test["game_id"].to_numpy(), "game_date": test["game_date"].to_numpy(),
                        "season": test["season"].to_numpy(), "q": q, "y": test[q].to_numpy(),
                        "has_p": test["p_mkt"].notna().to_numpy(), "eligible": interim.eligible(test).to_numpy(),
                        "p_mkt": test["p_mkt"].to_numpy(), "p_base": float(train[q].mean()),
                        "p_base_season": season_base(train, str(test["season"].iloc[0]), q)}
                for c in CANDIDATES[q]:
                    if c.kind != "stack":          # stack is fitted later, on these walk-forward outputs
                        rows[f"p_{c.name}"] = fit_candidate(ts, q, c).predict(te)
                out.append(pd.DataFrame(rows))
        block = nxt
    res = pd.concat(out, ignore_index=True)
    return res[res["y"].notna()].reset_index(drop=True)


# --- recalibration (the "slope" layer) ----------------------------------------------------------

@dataclass
class Recal:
    a: float = 0.0
    b: float = 1.0

    @classmethod
    def fit(cls, p, y) -> "Recal":
        from forecaster.evaluate.market_q1 import logistic_fit

        coef, _ = logistic_fit(calibrate.logit(p)[:, None], np.asarray(y, dtype=float))
        return cls(float(coef[0]), float(coef[1]))

    def apply(self, p) -> np.ndarray:
        return 1 / (1 + np.exp(-(self.a + self.b * calibrate.logit(p))))


def recal_walk_forward(df: pd.DataFrame, col: str, block_days: int = RECAL_BLOCK_DAYS,
                       min_fit: int = RECAL_MIN_FIT) -> pd.Series:
    """Platt-recalibrate df[col], each block fitted on earlier rows only (NaN during warm-up)."""
    df = df.sort_values("game_date")
    dates = pd.to_datetime(df["game_date"])
    out = pd.Series(np.nan, index=df.index)
    block = dates.min()
    while block <= dates.max():
        nxt = block + pd.Timedelta(days=block_days)
        hist, cur = (dates < block).to_numpy(), ((dates >= block) & (dates < nxt)).to_numpy()
        if hist.sum() >= min_fit and cur.any():
            r = Recal.fit(df[col].to_numpy()[hist], df["y"].to_numpy()[hist])
            out[df.index[cur]] = r.apply(df[col].to_numpy()[cur])
        block = nxt
    return out


def slope(p, y) -> tuple[float, float]:
    """Calibration slope (coef of y on logit p) and its se. 1 = calibrated, > 1 = too timid."""
    from forecaster.evaluate.market_q1 import calibration_slope

    s, se, _ = calibration_slope(p, y)
    return s, se


# --- selection ----------------------------------------------------------------------------------

def choose(rows: pd.DataFrame, names: list[str], seasons: list[str]) -> str:
    """Phase 6 rule: lowest Brier among candidates beating the base rate in every season, else 'base'."""
    ok = []
    for n in names:
        gains = [calibrate.brier(g["p_base"], g["y"]) - calibrate.brier(g[f"p_{n}"], g["y"])
                 for s, g in rows.groupby("season") if s in seasons]
        if len(gains) == len(seasons) and all(x > 0 for x in gains):
            ok.append((calibrate.brier(rows[f"p_{n}"], rows["y"]), n))
    return min(ok)[1] if ok else "base"


# --- frozen config + production -----------------------------------------------------------------

@dataclass
class QConfig:
    primary: str                      # candidate name or 'base'
    fallback: str                     # no-p candidate name or 'base'
    recal_primary: Recal = field(default_factory=Recal)
    recal_fallback: Recal = field(default_factory=Recal)
    stack: dict | None = None         # frozen stack: {"coef": [b_sim, b_interim], "intercept": a}

    def uses_sim(self) -> bool:
        return "stack" in (self.primary, self.fallback)


def stack_predict(params: dict, p_sim, p_interim) -> np.ndarray:
    z = (params["intercept"] + params["coef"][0] * calibrate.logit(p_sim)
         + params["coef"][1] * calibrate.logit(p_interim))
    return 1 / (1 + np.exp(-z))


def save_config(cfg: dict[str, QConfig], meta: dict, path: Path = V2_PATH) -> None:
    out = {"meta": meta, "questions": {q: {"primary": c.primary, "fallback": c.fallback,
                                           "recal_primary": vars(c.recal_primary),
                                           "recal_fallback": vars(c.recal_fallback), "stack": c.stack}
                                       for q, c in cfg.items()}}
    path.write_text(json.dumps(out, indent=2), encoding="utf-8")


def load_config(path: Path = V2_PATH) -> tuple[dict[str, QConfig], dict]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    cfg = {q: QConfig(v["primary"], v["fallback"], Recal(**v["recal_primary"]), Recal(**v["recal_fallback"]),
                      v.get("stack")) for q, v in raw["questions"].items()}
    return cfg, raw["meta"]


def mark_holdout_reported(path: Path = V2_PATH) -> None:
    raw = json.loads(path.read_text(encoding="utf-8"))
    raw["meta"]["holdout_reported_at"] = dt.datetime.now().isoformat(timespec="seconds")
    path.write_text(json.dumps(raw, indent=2), encoding="utf-8")


def raw_probs(cfg: QConfig, q: str, name: str, fitted: dict[str, Fitted], ds: pd.DataFrame) -> np.ndarray:
    """A model candidate's uncalibrated output (NaN where it lacks inputs)."""
    if name == "stack":
        return stack_predict(cfg.stack, ds[f"p_sim_{q}"].to_numpy(dtype=float), fitted["interim"].predict(ds))
    return fitted[name].predict(ds)


def final_probs(cfg: QConfig, q: str, fitted: dict[str, Fitted], ds: pd.DataFrame, base: float,
                season_rate: float | None = None, shift: tuple[float, float] = (0.0, 0.0)
                ) -> tuple[np.ndarray, np.ndarray]:
    """Calibrated probability per row and the method used (primary where it has inputs, else fallback).

    Model outputs go through the frozen Platt layer (identity when the slope layer is off), then the
    recent intercept shift. 'base' = all-seasons rate, 'base_season' = current-season rate.
    ds needs a p_sim_<q> column when the question uses the stack."""
    season_rate = base if season_rate is None else season_rate

    def run(name, recal, a):
        if name == "base":
            return np.full(len(ds), base)
        if name == "base_season":
            return np.full(len(ds), season_rate)
        return apply_shift(recal.apply(raw_probs(cfg, q, name, fitted, ds)), a)

    prim = run(cfg.primary, cfg.recal_primary, shift[0])
    fb = run(cfg.fallback, cfg.recal_fallback, shift[1])
    fb = np.where(np.isnan(fb), season_rate, fb)
    use_prim = ~np.isnan(prim)
    return np.where(use_prim, prim, fb), np.where(use_prim, cfg.primary, cfg.fallback)


@dataclass
class Production:
    """All chosen candidates fitted on every labeled game before the slate."""
    cfg: dict[str, QConfig]
    priors: dict
    fitted: dict[str, dict[str, Fitted]]
    bases: dict[str, float]
    season_bases: dict[str, float] = field(default_factory=dict)
    shifts: dict[str, tuple[float, float]] = field(default_factory=dict)

    @classmethod
    def fit(cls, train: pd.DataFrame, cfg: dict[str, QConfig], season: str) -> "Production":
        """season: the slate's season (for the current-season base rate)."""
        pri = interim.league_priors(train)
        ts = interim.shrink(train, pri)
        fitted = {}
        for q, c in cfg.items():
            names = {n for n in (c.primary, c.fallback, "interim") if n not in NON_MODEL}
            fitted[q] = {n: fit_candidate(ts, q, candidate(q, n)) for n in names}
        return cls(cfg, pri, fitted, {q: float(train[q].mean()) for q in QS},
                   {q: season_base(train, season, q) for q in QS})

    def predict(self, d: pd.DataFrame) -> pd.DataFrame:
        """Long rows per (game, q): p (calibrated), method, p_interim."""
        ds = interim.shrink(d, self.priors)
        rows = []
        for q, c in self.cfg.items():
            p, meth = final_probs(c, q, self.fitted[q], ds, self.bases[q], self.season_bases.get(q),
                                  self.shifts.get(q, (0.0, 0.0)))
            rows.append(pd.DataFrame({"game_id": d["game_id"].to_numpy(), "q": q, "p": p, "method": meth,
                                      "p_interim": self.fitted[q]["interim"].predict(ds),
                                      "p_base": self.season_bases.get(q, self.bases[q])}))
        return pd.concat(rows, ignore_index=True)


def bold(p, factor: float = BOLD_FACTOR) -> np.ndarray:
    """Push a probability `factor` x further from 50 in log-odds, clipped to [0.03, 0.97]."""
    return np.clip(1 / (1 + np.exp(-factor * calibrate.logit(p))), BOLD_LO, BOLD_HI)


def to_bold_int(p, factor: float = BOLD_FACTOR) -> np.ndarray:
    return np.rint(100 * bold(p, factor)).astype(int)
