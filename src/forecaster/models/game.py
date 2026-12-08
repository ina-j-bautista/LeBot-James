"""simulate(home, away, date, injuries=None) -> {q: probability}: features + player projections -> simulator.

Team expectations come from the Phase 3 season-to-date team features, shrunk toward the league
average with the interim model's shrinkage (only games before the date are used). Opponent effects
are additive: home points per possession = home offense + away defense - league average.
Injuries shift a team's expected margin by the fitted `impact` x availability_shift (players.py),
split evenly between its offense and its defense.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from forecaster.models import interim, players, simulator
from forecaster.models.asof import check_before
from forecaster.models.simulator import SimParams, TeamInput


@dataclass
class Matchup:
    home: TeamInput
    away: TeamInput
    poss: float          # expected possessions per team in regulation
    shift_h: float       # availability_shift of each team (before impact)
    shift_a: float


def league_context(feats_before: pd.DataFrame) -> dict[str, float]:
    """League priors (for shrinkage) from feature rows of games before the date."""
    return interim.league_priors(feats_before)


def _composites(f: pd.Series, lg: dict[str, float]) -> dict[str, float]:
    """Matchup expectations from one shrunk features row."""
    def lgv(k):
        return lg[f"{k}_std"]
    pace = f["h_pace_std"] + f["a_pace_std"] - lgv("pace")
    rtg = lgv("off_rtg")
    return {
        "poss": pace,
        "e_h": (f["h_off_rtg_std"] + f["a_def_rtg_std"] - rtg) / 100,
        "e_a": (f["a_off_rtg_std"] + f["h_def_rtg_std"] - rtg) / 100,
        "fg3m_h": (f["h_fg3m_std"] + f["a_opp_fg3m_std"] - lgv("fg3m")) / pace,
        "fg3m_a": (f["a_fg3m_std"] + f["h_opp_fg3m_std"] - lgv("fg3m")) / pace,
        # turnovers per 100 possessions -> per 48 minutes at the expected pace
        "tov_h": (f["h_tov_pct_std"] + f["a_opp_tov_pct_std"] - lgv("tov_pct")) * pace / 100,
        "tov_a": (f["a_tov_pct_std"] + f["h_opp_tov_pct_std"] - lgv("tov_pct")) * pace / 100,
        "pf_h": f["h_pf48_std"] + f["a_opp_pf48_std"] - lgv("pf48"),
        "pf_a": f["a_pf48_std"] + f["h_opp_pf48_std"] - lgv("pf48"),
    }


def build_matchup(feat_row: pd.Series, lg: dict[str, float], proj_h: pd.DataFrame, proj_a: pd.DataFrame,
                  prm: SimParams) -> Matchup:
    f = interim.shrink(feat_row.to_frame().T.infer_objects(), lg).iloc[0]
    c = _composites(f, lg)
    sh, sa = players.availability_shift(proj_h), players.availability_shift(proj_a)
    d_h = prm.impact * sh / c["poss"]   # points per possession gained by the home team's lineup change
    d_a = prm.impact * sa / c["poss"]
    home = TeamInput(pts_per_poss=c["e_h"] + d_h / 2 - d_a / 2, fg3m_per_poss=c["fg3m_h"],
                     tov=c["tov_h"] + prm.hca_tov / 2, pf=c["pf_h"] + prm.hca_pf / 2, players=proj_h)
    away = TeamInput(pts_per_poss=c["e_a"] + d_a / 2 - d_h / 2, fg3m_per_poss=c["fg3m_a"],
                     tov=c["tov_a"] - prm.hca_tov / 2, pf=c["pf_a"] - prm.hca_pf / 2, players=proj_a)
    return Matchup(home, away, c["poss"], sh, sa)


def apply_availability(proj: pd.DataFrame, avail: dict[int, float] | None) -> pd.DataFrame:
    """Override p_play by player_id (e.g. 1/0 from who actually played, for fitting and replays)."""
    if not avail:
        return proj
    proj = proj.copy()
    proj["p_play"] = proj["player_id"].map(avail).fillna(0.0)
    return proj


def _team_id(con, team) -> int:
    if isinstance(team, (int,)) or (isinstance(team, str) and team.isdigit()):
        return int(team)
    row = con.execute("""SELECT home_team_id FROM games WHERE home_tricode = ?
                         ORDER BY game_date DESC LIMIT 1""", [str(team).upper()]).fetchone()
    if not row:
        raise KeyError(f"unknown team {team!r}")
    return int(row[0])


def features_row(con, game_date, season: str, home_id: int, away_id: int, game_id: str | None = None) -> pd.Series:
    """Pre-game features for this matchup: the stored row for a played game, else computed fresh."""
    if game_id:
        row = con.execute("SELECT * FROM features WHERE game_id = ?", [game_id]).fetchdf()
        if len(row):
            return row.iloc[0]
    from forecaster.features.build import features_for_matchups

    up = pd.DataFrame([{"game_id": game_id or "SIM", "game_date": pd.Timestamp(game_date), "season": season,
                        "home_team_id": home_id, "away_team_id": away_id}])
    return features_for_matchups(con, up).iloc[0]


def _date_data(con, date: pd.Timestamp, season: str, cache: dict | None):
    """League priors, player games and league per-minute rates for a date (memoized in `cache`)."""
    key = (date, season)
    if cache is not None and key in cache:
        return cache[key]
    feats_before = con.execute("SELECT * FROM features WHERE game_date < ? AND season = ?",
                               [date.date(), season]).fetchdf()
    if len(feats_before) < 50:  # early season: league priors from everything before the date
        feats_before = con.execute("SELECT * FROM features WHERE game_date < ?", [date.date()]).fetchdf()
    pg = players.load_player_games(con, date, season)
    check_before(feats_before, "game_date", date, "league priors")
    check_before(pg, "game_date", date, "player games")
    out = (league_context(feats_before), pg, players.league_rates(pg))
    if cache is not None:
        cache.clear()           # one date at a time keeps memory flat
        cache[key] = out
    return out


def simulate(con, home, away, date, injuries: dict | None = None, n: int = 20_000, seed: int | None = 0,
             game_id: str | None = None, availability: dict[int, dict[int, float]] | None = None,
             prm: SimParams | None = None, return_sims: bool = False, cache: dict | None = None):
    """Probabilities for Q1-Q10 of `away @ home` on `date`, using only data from before `date`.

    injuries: {player name: report status} (both teams in one dict is fine), e.g. {"Giannis Antetokounmpo": "Out"}.
    availability: {team_id: {player_id: p_play}} hard override (replays / fitting).
    cache: pass the same dict across calls to reuse per-date data (league priors, player games).
    """
    from forecaster.ingest.games import current_season

    prm = prm or SimParams.load()
    date = pd.Timestamp(date)
    season = current_season(date.date())
    home_id, away_id = _team_id(con, home), _team_id(con, away)
    lg, pg, lgr = _date_data(con, date, season, cache)
    f = features_row(con, date, season, home_id, away_id, game_id)
    check_before(f, ["h_last_date", "a_last_date"], date, "team features")
    proj_h = players.project_team(pg, home_id, season, injuries, lgr)
    proj_a = players.project_team(pg, away_id, season, injuries, lgr)
    if availability:
        proj_h = apply_availability(proj_h, availability.get(home_id))
        proj_a = apply_availability(proj_a, availability.get(away_id))
    m = build_matchup(f, lg, proj_h, proj_a, prm)
    return simulator.run(m.home, m.away, m.poss, prm, n=n, seed=seed, return_sims=return_sims)
