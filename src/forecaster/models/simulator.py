"""Monte Carlo game engine: N simulated games -> Q1-Q10 outcomes, vectorized with numpy.

Per simulated game:
  1. Pace and efficiency shocks (game-level), possessions per quarter for each team.
  2. Each possession scores 0/1/2/3 points (3 = made three). Quarter scores and the Q4 running
     margin come from the possession sequence (home and away alternate), so Q6 is evaluated on a
     real lead path. Late in Q4 the trailing team fouls intentionally: the leader's possession
     becomes two free throws and the trailing team's PF goes up.
  3. Tied after regulation -> 5-minute OT periods until someone wins (counts for every Q but Q6/Q7).
  4. Team TOV and PF are overdispersed counts around their expectations.
  5. Players: who plays, minutes (blowouts shift minutes to the bench), starters; team made threes
     and other points are split among players (Dirichlet-multinomial, so player totals add up to
     the team score); REB/AST/STL/BLK are negative binomial in minutes.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

PARAMS_PATH = Path(__file__).with_name("sim_params.json")
QUARTERS = 4


@dataclass
class SimParams:
    """Free parameters. Defaults are rough NBA values; `fit-sim` re-estimates them from older seasons."""
    sigma_pace: float = 0.035      # sd of the game's pace multiplier
    sigma_eff: float = 0.045       # sd of each team's efficiency multiplier
    rho_eff: float = 0.3           # correlation of the two teams' efficiency shocks (shared whistle/shooting env.)
    rubber: float = 0.003          # pts/possession the offense loses per point of lead (score mean-reversion)
    sigma_3: float = 0.12          # extra sd of each team's 3PM rate (hot/cold shooting nights)
    p1: float = 0.035              # share of possessions ending with exactly 1 point
    hca_pts: float = 2.0           # home advantage, points per game (fitted)
    hca_tov: float = 0.0           # home minus away turnovers beyond the matchup composites (fitted)
    hca_pf: float = 0.0            # home minus away fouls beyond the matchup composites (fitted)
    impact: float = 0.35           # points per game per unit of availability_shift (fitted)
    tov_phi: float = 0.9           # variance/mean of team TOV (<1 binomial-like, >1 negative binomial)
    pf_phi: float = 0.9            # same for team PF
    min_k: float = 12.0            # gamma shape of a player's minutes multiplier
    alpha_pts: float = 4.0         # Dirichlet concentration (per expected share) for player points
    alpha_3: float = 2.0           # same for made threes
    nb_k: dict = field(default_factory=lambda: {"reb": 6.0, "ast": 4.0, "stl": 2.5, "blk": 1.5})
    blowout_start: float = 15.0    # final margin where starters start losing minutes
    blowout_slope: float = 0.012   # starter minutes lost per point beyond it
    p_tie3: float = 0.36           # last possession, down 3: chance the tying three goes in
    p_tie2: float = 0.45           # last possession, down 2: chance of the tying two
    foul_window: int = 3           # leader possessions at the end of Q4 where the trailer fouls
    foul_max_deficit: int = 8
    ft_pct: float = 0.78

    @classmethod
    def load(cls, path: Path = PARAMS_PATH) -> "SimParams":
        if path.exists():
            return cls(**json.loads(path.read_text(encoding="utf-8")))
        return cls()

    def save(self, path: Path = PARAMS_PATH) -> None:
        path.write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")


@dataclass
class TeamInput:
    """Expected per-game quantities for one team in this matchup (opponent already folded in)."""
    pts_per_poss: float     # points per possession
    fg3m_per_poss: float    # made threes per possession
    tov: float              # turnovers per 48 minutes
    pf: float               # personal fouls per 48 minutes
    players: pd.DataFrame   # project_team() output


# ---------------- game level ----------------

def _possession_probs(e: np.ndarray, p3: np.ndarray, p1: float):
    """Outcome probabilities (0, 1, 2, 3 points) that hit expected points e per possession."""
    p3 = np.clip(p3, 0.0, 0.3)
    p2 = np.clip((e - 3 * p3 - p1) / 2, 0.05, 0.6)
    p0 = np.clip(1 - p1 - p2 - p3, 0.0, 1.0)
    return p0, p1 + 0 * p0, p2, p3


def _draw(rng, e: np.ndarray, p3: np.ndarray, p1: float) -> np.ndarray:
    """Points scored on one possession for each of the N games (0/1/2/3, 3 = made three)."""
    p0, p1v, p2, _ = _possession_probs(e, p3, p1)
    u = rng.random(e.shape[0])
    return ((u >= p0).astype(np.int16) + (u >= p0 + p1v) + (u >= p0 + p1v + p2)).astype(np.int16)


def _nb(rng, mean: np.ndarray, k: float) -> np.ndarray:
    """Negative binomial with mean `mean` and size k (gamma-Poisson)."""
    lam = rng.gamma(k, np.maximum(mean, 1e-9) / k)
    return rng.poisson(lam)


def _count(rng, mean: np.ndarray, phi: float) -> np.ndarray:
    """Counts with the given mean and variance/mean ratio phi.

    phi < 1: binomial with n = mean / (1 - phi) trials (under-dispersed, as team TOV/PF are);
    phi = 1: Poisson; phi > 1: negative binomial with size mean / (phi - 1)."""
    mean = np.maximum(np.asarray(mean, dtype=float), 1e-9)
    if abs(phi - 1) < 1e-6:
        return rng.poisson(mean)
    if phi < 1:
        n = np.maximum(np.rint(mean / (1 - phi)), 1).astype(np.int64)
        return rng.binomial(n, np.minimum(mean / n, 1.0))
    return _nb(rng, mean, mean / (phi - 1))


def _stoch_round(rng, x: np.ndarray) -> np.ndarray:
    """Integer with expectation x (floor + Bernoulli of the fraction): low-variance possession counts."""
    fl = np.floor(x)
    return (fl + (rng.random(x.shape) < x - fl)).astype(np.int32)


def rubber_shrink(poss: float, rubber: float) -> float:
    """Share of the efficiency gap that survives as expected final margin under the rubber band.

    Margin per possession pair: m' = m + d - 2*rubber*m, so after P pairs
    E[m] = d * (1 - (1 - 2r)^P) / (2r).  Returns E[m] / (d * P)."""
    if rubber <= 0:
        return 1.0
    a = 2 * rubber
    return (1 - (1 - a) ** poss) / (a * poss)


def _undo_rubber(e_h: float, e_a: float, poss: float, rubber: float) -> tuple[float, float]:
    """Widen the efficiency gap so the expected margin matches the inputs (the team ratings were
    measured on real games, where the mean reversion already happened)."""
    mid, half = (e_h + e_a) / 2, (e_h - e_a) / 2 / rubber_shrink(poss, rubber)
    return mid + half, mid - half


class _State:
    """Running score of the N simulated games, advanced one possession pair at a time."""

    def __init__(self, n, e_h, e_a, p3_h, p3_a, prm: SimParams, rng):
        self.n, self.prm, self.rng = n, prm, rng
        self.e, self.p3 = {"h": e_h, "a": e_a}, {"h": p3_h, "a": p3_a}
        self.pts = {"h": np.zeros(n, np.int32), "a": np.zeros(n, np.int32)}
        self.fg3m = {"h": np.zeros(n, np.int32), "a": np.zeros(n, np.int32)}
        self.pf_extra = {"h": np.zeros(n, np.int32), "a": np.zeros(n, np.int32)}
        self.track_leads = False
        self.home_led = np.zeros(n, bool)
        self.away_led = np.zeros(n, bool)

    @property
    def margin(self):
        return self.pts["h"] - self.pts["a"]

    def possession(self, side: str, active: np.ndarray, late: np.ndarray,
                   last: np.ndarray | None = None) -> None:
        prm, other = self.prm, "a" if side == "h" else "h"
        lead = self.margin if side == "h" else -self.margin       # offense's lead
        # rubber band: the leading offense scores a little less, the trailing one a little more
        e = self.e[side] - prm.rubber * np.clip(lead, -30, 30)
        pts = _draw(self.rng, e, self.p3[side], prm.p1)
        if last is not None and last.any():
            # final possession, down 2 or 3: the offense plays for the tie
            u = self.rng.random(self.n)
            down3, down2 = last & (lead == -3), last & (lead == -2)
            pts = np.where(down3, np.where(u < prm.p_tie3, 3, 0), pts)
            pts = np.where(down2, np.where(u < prm.p_tie2, 2, np.where(u < prm.p_tie2 + 0.08, 3, 0)), pts)
            pts = pts.astype(np.int16)
        made3 = pts == 3
        # trailing team (defense) fouls intentionally late in the period
        # down 3+ the trailer fouls over the whole window; down 1-2 only on the last possession
        deep = (lead >= 3) & (lead <= prm.foul_max_deficit)
        close = (lead >= 1) & (lead <= 2) & (last if last is not None else False)
        foul = late & (deep | close)
        if foul.any():
            ft = self.rng.binomial(2, prm.ft_pct, self.n).astype(np.int16)
            pts = np.where(foul, ft, pts)
            made3 &= ~foul
            self.pf_extra[other] += foul & active
        self.pts[side] += pts * active
        self.fg3m[side] += made3 & active
        if self.track_leads:
            self.track(active)

    def track(self, active: np.ndarray) -> None:
        """Record who has strictly led (a tie is not a lead) in the games still in play."""
        m = self.margin
        self.home_led |= active & (m > 0)
        self.away_led |= active & (m < 0)

    def begin_q4(self) -> None:
        """Start Q6 tracking; the score at the start of Q4 counts as a Q4 state (see labels.q6)."""
        self.track_leads = True
        self.track(np.ones(self.n, bool))

    def period(self, k: np.ndarray, foul_at_end: bool) -> None:
        """Play a period of k[i] possessions per team (home first)."""
        for j in range(int(k.max(initial=0))):
            active = j < k
            if foul_at_end:
                late = active & ((k - j) <= self.prm.foul_window)
                last = active & (k - j == 1)
            else:
                late = last = np.zeros(self.n, bool)
            self.possession("h", active, late, last)
            self.possession("a", active, late, last)


def simulate_game_level(home: TeamInput, away: TeamInput, poss: float, prm: SimParams,
                        n: int, rng) -> dict:
    """Team-level simulation. `poss` = expected possessions per team in regulation."""
    pace = np.exp(rng.normal(0, prm.sigma_pace, n))
    z1, z2 = rng.normal(size=(2, n))
    eh = prm.sigma_eff * z1
    ea = prm.sigma_eff * (prm.rho_eff * z1 + np.sqrt(1 - prm.rho_eff ** 2) * z2)
    hca = prm.hca_pts / 2 / poss
    mh, ma = _undo_rubber(home.pts_per_poss + hca, away.pts_per_poss - hca, poss, prm.rubber)
    e_h = mh * np.exp(eh)
    e_a = ma * np.exp(ea)
    p3_h = home.fg3m_per_poss * np.exp(eh + rng.normal(0, prm.sigma_3, n))
    p3_a = away.fg3m_per_poss * np.exp(ea + rng.normal(0, prm.sigma_3, n))
    st = _State(n, e_h, e_a, p3_h, p3_a, prm, rng)

    per_q = poss * pace / QUARTERS
    q1 = None
    for q in range(QUARTERS):
        if q == QUARTERS - 1:
            st.begin_q4()
        st.period(_stoch_round(rng, per_q), foul_at_end=(q == QUARTERS - 1))
        if q == 0:
            q1 = {s: st.pts[s].copy() for s in ("h", "a")}
    st.track_leads = False
    both_lead_q4 = st.home_led & st.away_led

    n_ot = np.zeros(n, np.int32)
    ot_poss = poss * pace * 5 / 48
    for _ in range(8):
        tied = st.margin == 0
        if not tied.any():
            break
        k = np.where(tied, _stoch_round(rng, ot_poss), 0)
        st.period(k, foul_at_end=True)
        n_ot += tied
    pts_h, pts_a = st.pts["h"].copy(), st.pts["a"].copy()
    still = pts_h == pts_a                          # practically never: break the tie at random
    coin = rng.random(n) < 0.5
    pts_h += still & coin
    pts_a += still & ~coin

    minutes = 48.0 + 5.0 * n_ot
    tov_h = _count(rng, home.tov * pace * minutes / 48, prm.tov_phi)
    tov_a = _count(rng, away.tov * pace * minutes / 48, prm.tov_phi)
    pf_h = _count(rng, home.pf * minutes / 48, prm.pf_phi) + st.pf_extra["h"]
    pf_a = _count(rng, away.pf * minutes / 48, prm.pf_phi) + st.pf_extra["a"]
    return {"pts_h": pts_h, "pts_a": pts_a, "q1_h": q1["h"], "q1_a": q1["a"],
            "fg3m_h": st.fg3m["h"], "fg3m_a": st.fg3m["a"], "n_ot": n_ot, "pace": pace,
            "tov_h": tov_h, "tov_a": tov_a, "pf_h": pf_h, "pf_a": pf_a, "both_lead_q4": both_lead_q4}


# ---------------- players ----------------

def simulate_players(team: TeamInput, pts: np.ndarray, fg3m: np.ndarray, margin: np.ndarray,
                     n_ot: np.ndarray, pace: np.ndarray, prm: SimParams, rng) -> dict:
    """Per-player box lines for one team: pts, fg3m, reb, ast, stl, blk (N x P) and starter mask."""
    pl = team.players
    n, p = len(pts), len(pl)
    plays = rng.random((n, p)) < pl["p_play"].to_numpy()[None, :]
    if p == 0:
        z = np.zeros((n, 0), int)
        return {"pts": z, "fg3m": z, "reb": z, "ast": z, "stl": z, "blk": z, "starter": z.astype(bool)}
    # starters: the 5 available players with the highest start probability (noise breaks ties)
    score = np.where(plays, pl["p_start"].to_numpy()[None, :] + 0.15 * rng.random((n, p)), -1.0)
    top = np.argsort(-score, axis=1)[:, :5]
    starter = np.zeros((n, p), bool)
    np.put_along_axis(starter, top, True, axis=1)
    starter &= plays

    mins = pl["min_mean"].to_numpy()[None, :] * rng.gamma(prm.min_k, 1 / prm.min_k, (n, p)) * plays
    blow = np.clip(np.abs(margin) - prm.blowout_start, 0, None) * prm.blowout_slope
    mins = np.where(starter, mins * np.clip(1 - blow, 0.6, 1)[:, None], mins * (1 + blow)[:, None])
    total = (240.0 + 25.0 * n_ot)[:, None]
    cap = (44.0 + 5.0 * n_ot)[:, None]
    for _ in range(3):                                   # scale to team minutes, respecting the cap
        mins = np.minimum(mins * total / np.maximum(mins.sum(1, keepdims=True), 1e-9), cap)

    def allocate(count, rate, alpha, unit):
        w = mins * pl[rate].to_numpy()[None, :]
        share = w / np.maximum(w.sum(1, keepdims=True), 1e-12)
        conc = alpha * 100 * share                     # Dirichlet noise around the expected shares
        g = np.where(share > 0, rng.gamma(np.maximum(conc, 1e-6)), 0.0)
        pv = g / np.maximum(g.sum(1, keepdims=True), 1e-12)
        units = count // unit
        out = rng.multinomial(units, pv) * unit
        rem = count - units * unit                     # leftover point goes to a random scorer
        if unit > 1 and rem.any():
            out = out + rng.multinomial(rem, pv)
        return out

    rates = pl[["pts", "fg3m"]].to_numpy()
    other_rate = np.maximum(rates[:, 0] - 3 * rates[:, 1], 1e-6)
    pl = pl.assign(other=other_rate)
    p_fg3m = allocate(fg3m, "fg3m", prm.alpha_3, 1)
    other = pts - 3 * fg3m
    p_pts = 3 * p_fg3m + allocate(np.maximum(other, 0), "other", prm.alpha_pts, 2)

    out = {"pts": p_pts, "fg3m": p_fg3m, "starter": starter}
    pace_m = pace[:, None]
    for s in ("reb", "ast", "stl", "blk"):
        out[s] = _nb(rng, mins * pl[s].to_numpy()[None, :] * pace_m, prm.nb_k[s])
    return out


def _dd_count(box: dict) -> np.ndarray:
    ten = sum((box[s] >= 10).astype(np.int8) for s in ("pts", "reb", "ast", "stl", "blk"))
    return (ten >= 2).sum(1)


def outcomes(g: dict, bh: dict, ba: dict) -> dict[str, np.ndarray]:
    """Q1-Q10 per simulated game (bool arrays)."""
    home_win = g["pts_h"] > g["pts_a"]
    bench_h = (bh["pts"] * ~bh["starter"]).sum(1)
    bench_a = (ba["pts"] * ~ba["starter"]).sum(1)
    max_h = bh["pts"].max(1, initial=0)
    max_a = ba["pts"].max(1, initial=0)
    loser_max = np.where(home_win, max_a, max_h)
    return {
        "q1": home_win,
        "q2": (_dd_count(bh) + _dd_count(ba)) >= 2,
        "q3": bench_h > bench_a,
        "q4": g["tov_h"] > g["tov_a"],
        "q5": g["pf_h"] > g["pf_a"],
        "q6": g["both_lead_q4"],
        "q7": (g["q1_h"] >= 25) & (g["q1_a"] >= 25),
        "q8": np.maximum(max_h, max_a) >= 30,
        "q9": np.maximum(bh["fg3m"].max(1, initial=0), ba["fg3m"].max(1, initial=0)) >= 5,
        "q10": loser_max >= 25,
    }


def run(home: TeamInput, away: TeamInput, poss: float, prm: SimParams | None = None,
        n: int = 20_000, seed: int | None = 0, return_sims: bool = False):
    """Simulate n games; returns {q: probability} (and the raw sims if asked)."""
    prm = prm or SimParams.load()
    rng = np.random.default_rng(seed)
    g = simulate_game_level(home, away, poss, prm, n, rng)
    margin = g["pts_h"] - g["pts_a"]
    bh = simulate_players(home, g["pts_h"], g["fg3m_h"], margin, g["n_ot"], g["pace"], prm, rng)
    ba = simulate_players(away, g["pts_a"], g["fg3m_a"], -margin, g["n_ot"], g["pace"], prm, rng)
    oc = outcomes(g, bh, ba)
    probs = {q: float(v.mean()) for q, v in oc.items()}
    if return_sims:
        return probs, {"game": g, "home": bh, "away": ba, "outcomes": oc,
                       "home_players": home.players, "away_players": away.players}
    return probs
