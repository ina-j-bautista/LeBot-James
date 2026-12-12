"""Q8/Q9/Q10 from the standard two-sided player props (player_points, player_threes).

Per player and book: take the line priced on both sides, de-vig the pair (proportional), and find
the distribution mean that reproduces it:
  points  negative binomial, dispersion from the player's own game-to-game variance (shrunk)
  threes  Poisson
"Line = median": the mean mu solves P(X > line) = de-vigged P(Over). When the de-vigged Over is 50%
that is exactly "the line is the median"; otherwise the price shifts it. mu is the median over books.
Then P(30+), P(25+), P(5+ threes) per player, combined across players as independent events.

Alternate (milestone) lines are not used here; models.market.player_over keeps that path as a
cross-check only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import brentq
from scipy.stats import nbinom, poisson

from forecaster.models.market import any_of, devig_pair, implied, q10_loser_25

POINTS_MARKET, THREES_MARKET = "player_points", "player_threes"
MIN_GAME_MINUTES = 28.0     # variance only from games with a full role (bench cameos inflate it)
RECENT_GAMES = 20           # ... and only the player's last 20 such games
MIN_GAMES = 5               # fewer qualifying games -> league dispersion
SHRINK_GAMES = 10           # pseudo-games of the league dispersion blended into each player's
MIN_PHI, MAX_PHI = 1e-4, 1.0  # phi = 1/r: ~Poisson .. very overdispersed


def two_sided_lines(props: pd.DataFrame, market: str) -> pd.DataFrame:
    """player, book, line, p_over (de-vigged) for every line a book prices on BOTH sides."""
    m = props[props["market"] == market].dropna(subset=["player", "point"])
    rows = []
    for (player, book, line), g in m.groupby(["player", "book", "point"]):
        o, u = g.loc[g["name"] == "Over", "price"], g.loc[g["name"] == "Under", "price"]
        if len(o) and len(u):
            rows.append({"player": player, "book": book, "line": float(line),
                         "p_over": devig_pair(float(implied(o.iloc[0])), float(implied(u.iloc[0])))})
    return pd.DataFrame(rows, columns=["player", "book", "line", "p_over"])


def nb_sf(k: float, mu: float, phi: float) -> float:
    """P(X >= k) for a negative binomial with mean mu and var = mu + phi mu^2."""
    r = 1 / phi
    return float(nbinom.sf(np.ceil(k) - 1, r, r / (r + mu)))


def solve_mean(line: float, p_over: float, sf) -> float | None:
    """mu such that sf(line + 0.5, mu) = p_over (a line of 24.5 means 'Over' = 25+)."""
    k = np.floor(line) + 1
    f = lambda mu: sf(k, mu) - p_over       # increasing in mu
    lo, hi = 1e-3, 120.0
    if f(lo) > 0 or f(hi) < 0:
        return None
    return float(brentq(f, lo, hi, xtol=1e-6))


def player_phi(con, game_date, season: str) -> tuple[dict[str, float], float]:
    """Player name -> NB phi (= 1/size) from points in his last RECENT_GAMES games with 28+ minutes
    (this season and last), shrunk toward the league median phi with SHRINK_GAMES pseudo-games.
    Players with fewer than MIN_GAMES such games get the league phi. Returns (map, league phi)."""
    from forecaster.models.players import load_player_games

    pg = load_player_games(con, game_date, season)
    pg = pg[(~pg["dnp"]) & (pg["minutes"] >= MIN_GAME_MINUTES)].sort_values("game_date")
    pg = pg.groupby("player_name").tail(RECENT_GAMES)
    s = pg.groupby("player_name")["pts"].agg(["mean", "var", "size"])
    s = s[(s["size"] >= MIN_GAMES) & (s["mean"] > 0)]
    s["phi"] = ((s["var"] - s["mean"]) / s["mean"] ** 2).clip(MIN_PHI, MAX_PHI)
    full = s["size"] >= RECENT_GAMES
    league = float(s.loc[full, "phi"].median()) if full.any() else 0.1
    shr = (s["size"] * s["phi"] + SHRINK_GAMES * league) / (s["size"] + SHRINK_GAMES)
    return shr.to_dict(), league


def player_probs(props: pd.DataFrame, phi: dict[str, float], phi_league: float) -> pd.DataFrame:
    """player, mu_pts, p30, p25, lam3, p5 (NaN where the player has no two-sided line)."""
    pts, thr = two_sided_lines(props, POINTS_MARKET), two_sided_lines(props, THREES_MARKET)
    players = sorted(set(pts["player"]) | set(thr["player"]))
    rows = []
    for pl in players:
        f = phi.get(pl, phi_league)
        mus = [m for r in pts[pts["player"] == pl].itertuples()
               if (m := solve_mean(r.line, r.p_over, lambda k, mu: nb_sf(k, mu, f))) is not None]
        lams = [m for r in thr[thr["player"] == pl].itertuples()
                if (m := solve_mean(r.line, r.p_over, lambda k, mu: float(poisson.sf(k - 1, mu)))) is not None]
        mu = float(np.median(mus)) if mus else np.nan
        lam = float(np.median(lams)) if lams else np.nan
        rows.append({"player": pl, "phi": f, "mu_pts": mu,
                     "p30": nb_sf(30, mu, f) if mus else np.nan, "p25": nb_sf(25, mu, f) if mus else np.nan,
                     "lam3": lam, "p5": float(poisson.sf(4, lam)) if lams else np.nan})
    return pd.DataFrame(rows, columns=["player", "phi", "mu_pts", "p30", "p25", "lam3", "p5"])


def market_q8_q10(pp: pd.DataFrame, p_home_win: float | None, sides: dict[str, str]) -> dict[str, float | None]:
    """Combine players. AMBIGUITY: players are independent; players without a line contribute 0
    (books list every regular scorer for points; deep-bench 5+ threes is rare but not zero)."""
    p30, p5 = pp["p30"].dropna(), pp["p5"].dropna()
    out = {"q8": any_of(p30) if len(p30) else None, "q9": any_of(p5) if len(p5) else None, "q10": None}
    p25 = pp.dropna(subset=["p25"])
    h = dict(zip(p25.loc[p25["player"].map(sides) == "home", "player"], p25.loc[p25["player"].map(sides) == "home", "p25"]))
    a = dict(zip(p25.loc[p25["player"].map(sides) == "away", "player"], p25.loc[p25["player"].map(sides) == "away", "p25"]))
    out["q10"] = q10_loser_25(p_home_win, h, a)
    return out


def nb_median(mu: float, phi: float) -> float:
    """Median of the negative binomial with mean mu and var = mu + phi mu^2."""
    r = 1 / phi
    return float(nbinom.median(r, r / (r + mu)))


def points_detail(props: pd.DataFrame, pp: pd.DataFrame) -> pd.DataFrame:
    """Per player with a two-sided points line: median line over books, mean de-vigged P(Over),
    the fitted NB mean and median, and P(30+). For eyeballing the tail."""
    pts = two_sided_lines(props, POINTS_MARKET)
    if pts.empty:
        return pd.DataFrame(columns=["player", "books", "line", "p_over_devig", "mu", "median", "phi", "p30"])
    g = pts.groupby("player").agg(books=("book", "nunique"), line=("line", "median"), p_over_devig=("p_over", "mean"))
    out = g.reset_index().merge(pp[["player", "phi", "mu_pts", "p30"]], on="player", how="left")
    out["median"] = [nb_median(m, f) if pd.notna(m) else np.nan for m, f in zip(out["mu_pts"], out["phi"])]
    out = out.rename(columns={"mu_pts": "mu"})
    return out[["player", "books", "line", "p_over_devig", "mu", "median", "phi", "p30"]].sort_values(
        "p30", ascending=False)


def threes_detail(props: pd.DataFrame, pp: pd.DataFrame) -> pd.DataFrame:
    """Per player with a two-sided threes line: median line over books, mean de-vigged P(Over),
    the fitted Poisson mean and P(5+ threes). For eyeballing Q9."""
    thr = two_sided_lines(props, THREES_MARKET)
    if thr.empty:
        return pd.DataFrame(columns=["player", "books", "line", "p_over_devig", "lam3", "p5"])
    g = thr.groupby("player").agg(books=("book", "nunique"), line=("line", "median"), p_over_devig=("p_over", "mean"))
    out = g.reset_index().merge(pp[["player", "lam3", "p5"]], on="player", how="left")
    return out[["player", "books", "line", "p_over_devig", "lam3", "p5"]].sort_values("p5", ascending=False)
