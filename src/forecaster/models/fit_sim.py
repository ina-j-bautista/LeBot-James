"""Estimate the simulator's free parameters from older seasons (default 2023-24 and 2024-25).

The evaluation seasons (2025-26, 2026-27) are never used here. Three steps:
  1. Moments of team-game residuals: home advantage (points, TOV, PF), pace sd, TOV/PF dispersion.
  2. Game-level grid search (batched sim, one row per real matchup): efficiency shock sd and
     correlation plus the rubber band, matching the residual sd of margin and total and the Q6 rate.
  3. Player level, on a sample of games with the lineups that actually played: Dirichlet
     concentrations for points/threes and the REB/AST dispersion, matched to the Q8/Q9/Q2 rates by
     bisection; and the injury `impact` weight by regressing margin residuals on availability_shift.
"""

from __future__ import annotations

import logging
from dataclasses import replace

import numpy as np
import pandas as pd

from forecaster.models import game as gm
from forecaster.models import interim, players, simulator
from forecaster.models.simulator import SimParams, TeamInput

log = logging.getLogger(__name__)

FIT_SEASONS = ("2023-24", "2024-25")
RATE_COLS = ["tov_h", "tov_a", "pf_h", "pf_a"]   # composites (per 48) -> renamed *_rate

ACTUALS_SQL = """
SELECT g.game_id, COALESCE(g.n_ot, 0) AS n_ot,
       h.q1_pts + h.q2_pts + h.q3_pts + h.q4_pts AS reg_h, a.q1_pts + a.q2_pts + a.q3_pts + a.q4_pts AS reg_a,
       h.tov AS tov_h_act, a.tov AS tov_a_act, h.pf AS pf_h_act, a.pf AS pf_a_act,
       0.5 * (h.fga + 0.44 * h.fta - h.oreb + h.tov + a.fga + 0.44 * a.fta - a.oreb + a.tov) AS poss_act,
       l.q2, l.q3, l.q4, l.q5, l.q6, l.q7, l.q8, l.q9, l.q10, l.q1
FROM games g
JOIN team_box h ON h.game_id = g.game_id AND h.is_home
JOIN team_box a ON a.game_id = g.game_id AND NOT a.is_home
JOIN labels l ON l.game_id = g.game_id
"""


def fit_frame(con, seasons=FIT_SEASONS) -> pd.DataFrame:
    """One row per fit-season game: shrunk matchup composites + actual outcomes."""
    feats = con.execute("SELECT * FROM features WHERE season IN (SELECT UNNEST(?))", [list(seasons)]).fetchdf()
    feats = feats[interim.eligible(feats)]
    parts = []
    for _, f in feats.groupby("season"):
        lg = interim.league_priors(f)       # season-wide league means: fine for fitting parameters
        fs = interim.shrink(f, lg)
        c = pd.DataFrame(gm._composites(fs, lg)).rename(columns={k: f"{k}_rate" for k in RATE_COLS})
        for k in ("game_id", "game_date", "season", "home_team_id", "away_team_id"):
            c[k] = fs[k].values
        parts.append(c)
    d = pd.concat(parts).merge(con.execute(ACTUALS_SQL).fetchdf(), on="game_id")
    d["game_date"] = pd.to_datetime(d["game_date"])
    minutes = 48 + 5 * d["n_ot"]
    for k in RATE_COLS:
        d[f"{k}_exp"] = d[f"{k}_rate"] * minutes / 48
    return d.dropna(subset=["e_h", "e_a", "poss", "reg_h", "reg_a"]).reset_index(drop=True)


def _dispersion(actual: np.ndarray, expected: np.ndarray) -> float:
    """Variance/mean ratio of the counts around their expectations (includes expectation error)."""
    return float(np.clip((actual - expected).var() / expected.mean(), 0.3, 5.0))


def fit_moments(d: pd.DataFrame, prm: SimParams) -> SimParams:
    exp_margin = (d["e_h"] - d["e_a"]) * d["poss"]
    hca_pts = float((d["reg_h"] - d["reg_a"] - exp_margin).mean())
    hca_tov = float(((d["tov_h_act"] - d["tov_a_act"]) - (d["tov_h_exp"] - d["tov_a_exp"])).mean())
    hca_pf = float(((d["pf_h_act"] - d["pf_a_act"]) - (d["pf_h_exp"] - d["pf_a_exp"])).mean())
    tov_phi = _dispersion(np.concatenate([d["tov_h_act"] - hca_tov / 2, d["tov_a_act"] + hca_tov / 2]),
                     np.concatenate([d["tov_h_exp"], d["tov_a_exp"]]))
    pf_phi = _dispersion(np.concatenate([d["pf_h_act"] - hca_pf / 2, d["pf_a_act"] + hca_pf / 2]),
                    np.concatenate([d["pf_h_exp"], d["pf_a_exp"]]))
    minutes = 48 + 5 * d["n_ot"]
    sigma_pace = float(np.log(d["poss_act"] / (d["poss"] * minutes / 48)).std())
    return replace(prm, hca_pts=hca_pts, hca_tov=hca_tov, hca_pf=hca_pf, tov_phi=tov_phi, pf_phi=pf_phi,
                   sigma_pace=sigma_pace)


def batched_game_sim(d: pd.DataFrame, prm: SimParams, reps: int, seed: int = 0) -> dict:
    """Game-level sim with one row per (game, rep), using each game's own composites."""
    idx = np.repeat(np.arange(len(d)), reps)
    col = lambda c: d[c].to_numpy(dtype=float)[idx]  # noqa: E731
    empty = pd.DataFrame()
    home = TeamInput(col("e_h"), col("fg3m_h"), col("tov_h_rate") + prm.hca_tov / 2,
                     col("pf_h_rate") + prm.hca_pf / 2, empty)
    away = TeamInput(col("e_a"), col("fg3m_a"), col("tov_a_rate") - prm.hca_tov / 2,
                     col("pf_a_rate") - prm.hca_pf / 2, empty)
    g = simulator.simulate_game_level(home, away, col("poss"), prm, len(idx), np.random.default_rng(seed))
    g["idx"] = idx
    return g


def game_targets(d: pd.DataFrame, prm: SimParams) -> dict[str, float]:
    """Actual statistics the game-level parameters must reproduce (regulation-only games for the sds)."""
    reg = d[d["n_ot"] == 0]
    exp_margin = (reg["e_h"] - reg["e_a"]) * reg["poss"] + prm.hca_pts
    exp_total = (reg["e_h"] + reg["e_a"]) * reg["poss"]
    return {"sd_margin": float((reg["reg_h"] - reg["reg_a"] - exp_margin).std()),
            "sd_total": float((reg["reg_h"] + reg["reg_a"] - exp_total).std()),
            "q6": float(d["q6"].mean()), "ot": float((d["n_ot"] > 0).mean()),
            "q4": float(d["q4"].mean()), "q5": float(d["q5"].mean()), "q7": float(d["q7"].mean()),
            "q1": float(d["q1"].mean())}


def game_stats(d: pd.DataFrame, g: dict, prm: SimParams) -> dict[str, float]:
    """The same statistics on the batched simulation."""
    i = g["idx"]
    reg = g["n_ot"] == 0
    exp_margin = ((d["e_h"] - d["e_a"]) * d["poss"]).to_numpy()[i] + prm.hca_pts
    exp_total = ((d["e_h"] + d["e_a"]) * d["poss"]).to_numpy()[i]
    return {"sd_margin": float((g["pts_h"] - g["pts_a"] - exp_margin)[reg].std()),
            "sd_total": float((g["pts_h"] + g["pts_a"] - exp_total)[reg].std()),
            "q6": float(g["both_lead_q4"].mean()), "ot": float((g["n_ot"] > 0).mean()),
            "q4": float((g["tov_h"] > g["tov_a"]).mean()), "q5": float((g["pf_h"] > g["pf_a"]).mean()),
            "q7": float(((g["q1_h"] >= 25) & (g["q1_a"] >= 25)).mean()),
            "q1": float((g["pts_h"] > g["pts_a"]).mean())}


def fit_game_level(d: pd.DataFrame, prm: SimParams, reps: int = 10) -> tuple[SimParams, dict]:
    tgt = game_targets(d, prm)
    best, best_loss, best_s = prm, np.inf, None
    for rubber in (0.0, 0.0015, 0.003, 0.0045, 0.006):
        for sigma_eff in (0.0, 0.02, 0.035, 0.05, 0.065):
            for rho in (0.0, 0.3, 0.6):
                cand = replace(prm, rubber=rubber, sigma_eff=sigma_eff, rho_eff=rho)
                s = game_stats(d, batched_game_sim(d, cand, reps), cand)
                loss = (((s["sd_margin"] - tgt["sd_margin"]) / 0.3) ** 2
                        + ((s["sd_total"] - tgt["sd_total"]) / 0.3) ** 2
                        + ((s["q6"] - tgt["q6"]) / 0.01) ** 2)
                if loss < best_loss:
                    best, best_loss, best_s = cand, loss, s
    best, best_s = _fit_tie_shots(d, best, tgt["ot"], reps)
    log.info("game level fit: sim %s | target %s", best_s, tgt)
    return best, {"target": tgt, "sim": best_s}


def _fit_tie_shots(d: pd.DataFrame, prm: SimParams, target_ot: float, reps: int) -> tuple[SimParams, dict]:
    """Scale the last-possession tying-shot make rates so the simulated OT rate matches the actual one."""
    lo, hi = 0.5, 1.6
    base3, base2 = prm.p_tie3, prm.p_tie2
    for _ in range(7):
        mid = (lo + hi) / 2
        cand = replace(prm, p_tie3=min(base3 * mid, 0.6), p_tie2=min(base2 * mid, 0.75))
        s = game_stats(d, batched_game_sim(d, cand, reps), cand)
        lo, hi = (mid, hi) if s["ot"] < target_ot else (lo, mid)
    mid = (lo + hi) / 2
    best = replace(prm, p_tie3=min(base3 * mid, 0.6), p_tie2=min(base2 * mid, 0.75))
    return best, game_stats(d, batched_game_sim(d, best, reps), best)


# ---------------- player level ----------------

def sample_matchups(con, d: pd.DataFrame, n_games: int, seed: int = 0) -> list[dict]:
    """Projections (with the lineups that actually played) for a random sample of fit games."""
    rng = np.random.default_rng(seed)
    pick = d.iloc[rng.choice(len(d), size=min(n_games, len(d)), replace=False)].sort_values("game_date")
    played = con.execute("""SELECT game_id, team_id, player_id FROM player_box
                            WHERE NOT dnp AND minutes > 0""").fetchdf()
    played = played[played["game_id"].isin(set(pick["game_id"]))]
    out, cache = [], {}
    for _, r in pick.iterrows():
        key = (r["game_date"], r["season"])
        if key not in cache:
            pg = players.load_player_games(con, r["game_date"], r["season"])
            cache = {key: (pg, players.league_rates(pg))}   # one date in memory at a time
        pg, lgr = cache[key]
        who = played[played["game_id"] == r["game_id"]]
        projs = []
        for tid in (r["home_team_id"], r["away_team_id"]):
            pr = players.project_team(pg, int(tid), r["season"], None, lgr)
            avail = {int(p): 1.0 for p in who.loc[who["team_id"] == tid, "player_id"]}
            projs.append(gm.apply_availability(pr, avail) if len(pr) else pr)
        out.append({"row": r, "proj_h": projs[0], "proj_a": projs[1],
                    "shift_h": players.availability_shift(projs[0]),
                    "shift_a": players.availability_shift(projs[1])})
    return out


def fit_impact(samples: list[dict], prm: SimParams) -> tuple[float, dict]:
    """OLS slope (through the origin) of the margin residual on the availability-shift difference."""
    x = np.array([s["shift_h"] - s["shift_a"] for s in samples], dtype=float)
    y = np.array([(s["row"]["reg_h"] - s["row"]["reg_a"]) - (s["row"]["e_h"] - s["row"]["e_a"]) * s["row"]["poss"]
                  - prm.hca_pts for s in samples], dtype=float)
    ok = np.isfinite(x) & np.isfinite(y)
    sxx = max((x[ok] ** 2).sum(), 1e-9)
    slope = float((x[ok] * y[ok]).sum() / sxx)
    se = float(np.sqrt(((y[ok] - slope * x[ok]) ** 2).sum() / max(ok.sum() - 1, 1) / sxx))
    log.info("impact slope %.3f (se %.3f) on %d games, shift sd %.2f", slope, se, ok.sum(), x[ok].std())
    return float(np.clip(slope, 0.0, 1.0)), {"slope": slope, "se": se, "n": int(ok.sum())}


def _team_inputs(s: dict, prm: SimParams) -> tuple[TeamInput, TeamInput]:
    r = s["row"]
    d_h, d_a = prm.impact * s["shift_h"] / r["poss"], prm.impact * s["shift_a"] / r["poss"]
    home = TeamInput(r["e_h"] + d_h / 2 - d_a / 2, r["fg3m_h"], r["tov_h_rate"] + prm.hca_tov / 2,
                     r["pf_h_rate"] + prm.hca_pf / 2, s["proj_h"])
    away = TeamInput(r["e_a"] + d_a / 2 - d_h / 2, r["fg3m_a"], r["tov_a_rate"] - prm.hca_tov / 2,
                     r["pf_a_rate"] - prm.hca_pf / 2, s["proj_a"])
    return home, away


def sim_rates(samples: list[dict], prm: SimParams, n: int = 500) -> dict[str, float]:
    """Mean simulated probability of every question over the sample."""
    acc = {q: 0.0 for q in interim.QS}
    for i, s in enumerate(samples):
        h, a = _team_inputs(s, prm)
        p = simulator.run(h, a, float(s["row"]["poss"]), prm, n=n, seed=i)
        for q in acc:
            acc[q] += p[q] / len(samples)
    return acc


def _bisect(samples, prm, name: str, q: str, target: float, lo: float, hi: float, setter, steps: int = 6
            ) -> SimParams:
    """Value (log-scale bisection) whose mean simulated rate of q matches target; rate falls as value rises."""
    for _ in range(steps):
        mid = float(np.sqrt(lo * hi))
        rate = sim_rates(samples, setter(prm, mid))[q]
        lo, hi = (lo, mid) if rate < target else (mid, hi)
    best = float(np.sqrt(lo * hi))
    log.info("%s = %.3f (target %s = %.3f)", name, best, q, target)
    return setter(prm, best)


def fit_player_level(samples: list[dict], prm: SimParams) -> tuple[SimParams, dict]:
    act = {q: float(np.mean([s["row"][q] for s in samples])) for q in interim.QS}
    # lower concentration = more spread between teammates = more 30-point / 5-three games
    prm = _bisect(samples, prm, "alpha_pts", "q8", act["q8"], 0.3, 40.0,
                  lambda p, v: replace(p, alpha_pts=v))
    prm = _bisect(samples, prm, "alpha_3", "q9", act["q9"], 0.1, 30.0,
                  lambda p, v: replace(p, alpha_3=v))
    # smaller NB size = more spread = more 10+ rebound/assist games = more double-doubles
    prm = _bisect(samples, prm, "nb_k reb (ast = 0.7x)", "q2", act["q2"], 0.5, 60.0,
                  lambda p, v: replace(p, nb_k={**p.nb_k, "reb": v, "ast": 0.7 * v}))
    return prm, {"target": act, "sim": sim_rates(samples, prm)}


def fit(con, seasons=FIT_SEASONS, n_player_games: int = 250, prm: SimParams | None = None
        ) -> tuple[SimParams, dict]:
    """Run all three steps. Returns the fitted parameters and a diagnostics dict."""
    prm = prm or SimParams()
    d = fit_frame(con, seasons)
    log.info("fit frame: %d games from %s", len(d), seasons)
    prm = fit_moments(d, prm)
    prm, game_diag = fit_game_level(d, prm)
    samples = sample_matchups(con, d, n_player_games)
    impact, impact_diag = fit_impact(samples, prm)
    prm = replace(prm, impact=impact)
    prm, player_diag = fit_player_level(samples, prm)
    return prm, {"n_games": len(d), "game": game_diag, "impact": impact_diag, "player": player_diag,
                 "seasons": list(seasons)}
