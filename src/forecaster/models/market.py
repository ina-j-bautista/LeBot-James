"""Sportsbook prices -> market-implied probabilities for Q1, Q2, Q7, Q8, Q9, Q10.

Steps: decimal odds -> implied probability -> remove the bookmaker margin (vig) per two-way pair ->
median across books -> combine per question. Inputs are outcomes_frame() rows (ingest/odds.py).

Approximations (each marked where used):
  - Player events are treated as independent when combined (union / Poisson-binomial).
  - Lines priced on both sides are de-vigged two-sided; Over-only lines (common for milestones)
    get a flat ONE_SIDED_MARGIN removal.
  - Free-tier plan: no double-double or 1st-quarter markets are requested, so Q2/Q7 stay None
    (the functions remain for a future plan).
  - Q7 uses a bivariate normal for the two teams' 1st-quarter scores.
  - Q10 assumes a player's scoring is independent of whether his team wins.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import multivariate_normal, norm

ONE_SIDED_MARGIN = 0.05   # flat vig removed from an Over price when the book has no Under on that line
Q1_TEAM_SD = 6.3          # sd of a team's 1st-quarter points around its expectation
Q1_TEAM_CORR = 0.25       # correlation of the two teams' Q1 scores (pace)


def implied(price) -> np.ndarray:
    """Decimal odds -> raw implied probability (includes the margin)."""
    return 1.0 / np.asarray(price, dtype=float)


def devig_pair(p_a: float, p_b: float) -> float:
    """Proportional (multiplicative) margin removal for a two-way market; returns side A."""
    return p_a / (p_a + p_b)


def two_way(df: pd.DataFrame, market: str, a: str, b: str, player: str | None = None,
            point: float | None = None) -> float | None:
    """Median over books of the de-vigged probability of outcome `a` vs `b` in one market/line."""
    m = df[df["market"] == market]
    if player is not None:
        m = m[m["player"] == player]
    if point is not None:
        m = m[np.isclose(m["point"].astype(float), point)]
    vals = []
    for _, g in m.groupby("book"):
        pa, pb = g.loc[g["name"] == a, "price"], g.loc[g["name"] == b, "price"]
        if len(pa) and len(pb):                 # both sides priced: two-sided de-vig
            vals.append(devig_pair(implied(pa.iloc[0]), implied(pb.iloc[0])))
        elif len(pa):
            # AMBIGUITY: Over-only milestone line; the true margin is unknown, so remove a flat
            # ONE_SIDED_MARGIN (milestone overs usually carry more vig than this, so p may be high).
            vals.append(min(float(implied(pa.iloc[0])) / (1 + ONE_SIDED_MARGIN), 0.99))
    return float(np.median(vals)) if vals else None


def q1_home_win(game: pd.DataFrame, home_team: str, away_team: str) -> float | None:
    return two_way(game, "h2h", home_team, away_team)


def player_over(props: pd.DataFrame, markets: list[str], threshold: float) -> dict[str, float]:
    """P(stat >= threshold) per player from 'Over (threshold - 0.5)' lines in any of the markets."""
    line = threshold - 0.5
    out = {}
    m = props[props["market"].isin(markets) & np.isclose(props["point"].astype(float), line)]
    for player in m["player"].dropna().unique():
        p = None
        for mk in markets:
            p = two_way(m, mk, "Over", "Under", player=player, point=line)
            if p is not None:
                break
        if p is not None:
            out[player] = p
    return out


def any_of(ps) -> float:
    """P(at least one) for independent events. AMBIGUITY: teammates' big games are not independent."""
    ps = np.asarray(list(ps), dtype=float)
    return float(1 - np.prod(1 - ps)) if len(ps) else np.nan


def at_least_k(ps, k: int) -> float:
    """Poisson-binomial P(at least k of the independent events)."""
    dist = np.array([1.0])
    for p in ps:
        dist = np.convolve(dist, [1 - p, p])
    return float(dist[k:].sum()) if len(dist) > k else 0.0


def q2_two_dd(props: pd.DataFrame) -> float | None:
    m = props[props["market"] == "player_double_double"]
    ps = [p for pl in m["player"].dropna().unique()
          if (p := two_way(m, "player_double_double", "Yes", "No", player=pl)) is not None]
    # AMBIGUITY: books list only likely double-double candidates; others contribute ~0
    return at_least_k(ps, 2) if len(ps) >= 2 else None


def q7_both_25(game: pd.DataFrame, home_team: str, away_team: str, home_spread_q1: float | None = None
               ) -> float | None:
    """Both teams score 25+ in Q1, from the Q1 team totals (preferred) or the Q1 game total + spread."""
    tt = game[game["market"] == "team_totals_q1"]
    means = {}
    for team in (home_team, away_team):
        t = tt[tt["player"] == team]          # team totals carry the team name in `description`
        if len(t):
            pt = float(t["point"].median())
            p_over = two_way(t, "team_totals_q1", "Over", "Under", player=team, point=pt)
            if p_over is not None:
                # shift the line by the over/under imbalance: P(X > pt) = p_over under N(mu, sd)
                means[team] = pt + Q1_TEAM_SD * norm.ppf(np.clip(p_over, 0.02, 0.98))
    if len(means) < 2:
        tot = game[game["market"] == "totals_q1"]
        if not len(tot):
            return None
        total = float(tot["point"].median())
        spread = home_spread_q1 or 0.0     # negative = home favored
        means = {home_team: total / 2 - spread / 2, away_team: total / 2 + spread / 2}
    cov = Q1_TEAM_SD ** 2 * np.array([[1, Q1_TEAM_CORR], [Q1_TEAM_CORR, 1]])
    mu = np.array([means[home_team], means[away_team]])
    # P(X >= 24.5, Y >= 24.5) = P(-X <= -24.5, -Y <= -24.5)
    return float(multivariate_normal(mean=-mu, cov=cov).cdf(np.array([-24.5, -24.5])))


def q10_loser_25(p_home_win: float, home_25: dict[str, float], away_25: dict[str, float]) -> float | None:
    """AMBIGUITY: treats scoring as independent of the result (losing stars score a bit less)."""
    if p_home_win is None or not home_25 or not away_25:
        return None
    return p_home_win * any_of(away_25.values()) + (1 - p_home_win) * any_of(home_25.values())


def market_probs(game: pd.DataFrame, props: pd.DataFrame, home_team: str, away_team: str,
                 roster_of: dict[str, str] | None = None) -> dict[str, float | None]:
    """All market-implied question probabilities for one game (None where the market is missing).

    roster_of: player name -> 'home'/'away' (needed for Q10); players missing from it are ignored there.
    """
    allp = pd.concat([game, props], ignore_index=True)
    p30 = player_over(allp, ["player_points_alternate", "player_points"], 30)
    p25 = player_over(allp, ["player_points_alternate", "player_points"], 25)
    p5 = player_over(allp, ["player_threes_alternate", "player_threes"], 5)
    q1 = q1_home_win(allp, home_team, away_team)
    out = {"q1": q1, "q2": q2_two_dd(allp), "q7": q7_both_25(allp, home_team, away_team),
           "q8": any_of(p30.values()) if p30 else None, "q9": any_of(p5.values()) if p5 else None, "q10": None}
    if roster_of:
        h = {k: v for k, v in p25.items() if roster_of.get(k) == "home"}
        a = {k: v for k, v in p25.items() if roster_of.get(k) == "away"}
        out["q10"] = q10_loser_25(q1, h, a)
    return out
