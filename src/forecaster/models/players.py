"""Player projections for one team on one date, from games strictly before that date.

For each player who could appear: probability of playing, minutes if he plays, probability of
starting, and per-minute rates for PTS (split into 3PM and other points), REB, AST, STL, BLK.
Rates are shrunk toward the player's previous season and the league average, so a player with
few minutes doesn't get an extreme rate.

Pure functions take a player-game DataFrame (columns of PLAYER_GAMES_SQL); `load_player_games`
is the only database access.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

RATE_STATS = ["pts", "fg3m", "reb", "ast", "stl", "blk"]
RECENT_TEAM_GAMES = 10   # availability and minutes look at the team's last N games
SHRINK_MIN = 200.0       # pseudo-minutes of league-average rate in each player's rate
PREV_WEIGHT = 0.5        # weight of a previous-season minute relative to a current one
PREV_MIN_CAP = 1500.0    # cap on previous-season minutes counted
MIN_FLOOR_MPG = 4.0      # players projected below this are dropped (garbage time only)

# Injury report status -> probability of playing. Not listed = recent availability.
# AMBIGUITY: no official mapping exists; these are the usual rough conversion rates.
STATUS_PLAY_PROB = {"Out": 0.0, "Doubtful": 0.15, "Questionable": 0.55, "Probable": 0.92, "Available": 1.0}

PLAYER_GAMES_SQL = """
SELECT p.game_id, g.game_date, g.season, p.team_id, p.player_id, p.player_name, p.starter, p.dnp,
       COALESCE(p.minutes, 0) AS minutes, p.pts, p.fg3m, p.reb, p.ast, p.stl, p.blk
FROM player_box p JOIN games g USING (game_id)
WHERE g.game_date < ? AND g.season IN (?, ?)
"""


def prev_season(season: str) -> str:
    y = int(season[:4]) - 1
    return f"{y}-{str(y + 1)[-2:]}"


def load_player_games(con, game_date, season: str) -> pd.DataFrame:
    """Player-game rows of `season` and the season before, strictly before `game_date`."""
    df = con.execute(PLAYER_GAMES_SQL, [pd.Timestamp(game_date).date(), season, prev_season(season)]).fetchdf()
    df["game_date"] = pd.to_datetime(df["game_date"])
    return df


def league_rates(pg: pd.DataFrame) -> dict[str, float]:
    """Per-minute league rate of each stat (minutes-weighted)."""
    played = pg[~pg["dnp"] & (pg["minutes"] > 0)]
    tot_min = played["minutes"].sum()
    return {s: float(played[s].sum() / tot_min) for s in RATE_STATS}


def current_team(pg: pd.DataFrame, season: str) -> pd.Series:
    """player_id -> team of his most recent appearance this season (handles trades)."""
    cur = pg[(pg["season"] == season) & ~pg["dnp"]].sort_values("game_date")
    return cur.groupby("player_id")["team_id"].last()


def shrunk_rates(pg: pd.DataFrame, season: str, lg: dict[str, float]) -> pd.DataFrame:
    """Per-minute rates per player: (cur + PREV_WEIGHT*prev + SHRINK_MIN*league) / total minutes."""
    played = pg[~pg["dnp"] & (pg["minutes"] > 0)]
    agg = played.groupby(["player_id", played["season"] == season])[["minutes", *RATE_STATS]].sum()
    agg.index = agg.index.set_names(["player_id", "is_cur"])
    cur = agg.xs(True, level="is_cur") if True in agg.index.get_level_values("is_cur") else agg.iloc[:0].droplevel(1)
    prv = agg.xs(False, level="is_cur") if False in agg.index.get_level_values("is_cur") else agg.iloc[:0].droplevel(1)
    ids = cur.index.union(prv.index)
    cur, prv = cur.reindex(ids, fill_value=0.0), prv.reindex(ids, fill_value=0.0)
    w = np.minimum(prv["minutes"], PREV_MIN_CAP) / prv["minutes"].where(prv["minutes"] > 0, 1.0) * PREV_WEIGHT
    denom = cur["minutes"] + w * prv["minutes"] + SHRINK_MIN
    out = pd.DataFrame(index=ids)
    for s in RATE_STATS:
        out[s] = (cur[s] + w * prv[s] + SHRINK_MIN * lg[s]) / denom
    out["fg3m"] = np.minimum(out["fg3m"], out["pts"] / 3)  # threes can't exceed points
    return out


def team_recent_games(pg: pd.DataFrame, team_id: int, season: str, n: int = RECENT_TEAM_GAMES) -> list[str]:
    g = pg[(pg["team_id"] == team_id) & (pg["season"] == season)][["game_id", "game_date"]].drop_duplicates()
    return g.sort_values("game_date")["game_id"].tail(n).tolist()


def project_team(pg: pd.DataFrame, team_id: int, season: str, injuries: dict[str, str] | None = None,
                 lg: dict[str, float] | None = None) -> pd.DataFrame:
    """One row per candidate player: p_play, min_mean (if he plays), p_start, rates, base_share.

    `injuries` maps player name (any format norm_name understands) -> report status.
    `base_share` = his share of the team's minutes over its recent games (zeros for games missed):
    the minutes distribution the team's season stats reflect, used for the injury rating shift.
    """
    from forecaster.ingest.injuries import norm_name

    lg = lg or league_rates(pg)
    team_of = current_team(pg, season)
    roster = team_of[team_of == team_id].index
    recent = team_recent_games(pg, team_id, season)
    cols = ["player_id", "player_name", "p_play", "min_mean", "p_start", "base_share", *RATE_STATS]
    if not len(recent) or not len(roster):
        return pd.DataFrame(columns=cols)

    cur = pg[(pg["season"] == season) & pg["player_id"].isin(roster)]
    rec = cur[cur["game_id"].isin(recent)]
    n_recent = len(recent)
    played = rec[~rec["dnp"] & (rec["minutes"] > 0)]
    by = played.groupby("player_id")
    apps = by.size().reindex(roster, fill_value=0)

    # recency weights over the team's recent games (most recent = 1, decaying)
    order = {gid: i for i, gid in enumerate(recent)}
    wts = 0.85 ** (n_recent - 1 - np.arange(n_recent))
    app_w = played.assign(w=played["game_id"].map(order).map(lambda i: wts[i]))
    p_play_recent = (app_w.groupby("player_id")["w"].sum() / wts.sum()).reindex(roster, fill_value=0.0)

    # minutes when playing: recency-weighted over recent appearances; season mean if none recently
    min_recent = (app_w.assign(wm=app_w["w"] * app_w["minutes"]).groupby("player_id")["wm"].sum()
                  / app_w.groupby("player_id")["w"].sum())
    season_played = cur[~cur["dnp"] & (cur["minutes"] > 0)]
    min_season = season_played.groupby("player_id")["minutes"].mean()
    min_mean = min_recent.reindex(roster).fillna(min_season.reindex(roster))
    # few recent appearances: blend toward the season mean
    k = apps / (apps + 2.0)
    min_mean = (k * min_mean + (1 - k) * min_season.reindex(roster)).fillna(min_mean)

    p_start = season_played.groupby("player_id")["starter"].mean().reindex(roster)
    p_start_recent = by["starter"].mean().reindex(roster)
    p_start = p_start_recent.fillna(p_start).fillna(0.0)

    names = season_played.groupby("player_id")["player_name"].last().reindex(roster)
    base_share = (rec.groupby("player_id")["minutes"].sum().reindex(roster, fill_value=0.0)
                  / (240.0 * n_recent))

    out = pd.DataFrame({"player_id": roster, "player_name": names.values, "p_play": p_play_recent.values,
                        "min_mean": min_mean.values, "p_start": p_start.values, "base_share": base_share.values})
    # a player out for the whole recent window but healthy again would be missed; the injury report
    # status (Probable/Available/Questionable) overrides recent availability when given
    if injuries:
        status = {norm_name(k): v for k, v in injuries.items()}
        st = out["player_name"].map(lambda n: status.get(norm_name(n)))
        known = st.map(lambda s: s in STATUS_PLAY_PROB)
        override = st[known].map(STATUS_PLAY_PROB)
        # Available/Probable can't raise a player above his recent rate unless he's been out
        out.loc[known, "p_play"] = np.where(
            st[known].isin(["Available", "Probable"]),
            np.maximum(out.loc[known, "p_play"], override), override)
    rates = shrunk_rates(pg, season, lg).reindex(out["player_id"])
    for s in RATE_STATS:
        out[s] = rates[s].fillna(lg[s]).values
    # players with p_play = 0 stay: availability_shift needs their share of the past minutes
    out = out[out["min_mean"].fillna(0) >= MIN_FLOOR_MPG]
    return out[cols].sort_values("min_mean", ascending=False).reset_index(drop=True)


def player_value(df: pd.DataFrame) -> pd.Series:
    """Per-minute box-score value used for the injury rating shift (a crude impact proxy)."""
    return df["pts"] + 0.6 * df["ast"] + 0.3 * df["reb"] + 0.7 * (df["stl"] + df["blk"])


def availability_shift(proj: pd.DataFrame) -> float:
    """Change in minutes-weighted team value (per 48 team-minutes) vs what the season stats reflect.

    Negative when a regular is missing, positive when a player the recent stats lacked is back.
    Multiply by the fitted impact weight to get points per game.
    """
    if proj.empty:
        return 0.0
    v = player_value(proj)
    exp_min = proj["p_play"] * proj["min_mean"]
    exp_share = exp_min / max(exp_min.sum(), 1e-9)
    base = proj["base_share"] / max(proj["base_share"].sum(), 1e-9)
    return float(240.0 * ((exp_share - base) * v).sum())
