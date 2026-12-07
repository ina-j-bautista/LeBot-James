"""Pre-game team-level features, leakage-free by construction.

Pipeline:
  1. team_game_log(): one row per team per played game, own + opponent box-score stats.
  2. Upcoming matchups (not yet played) are appended as placeholder rows with NaN stats.
  3. rolling_team_features(): within each team-season, sorted by date, every window is
     computed and then shifted by one row, so a row only ever sees strictly earlier games.
  4. to_game_rows(): pivot to one row per game with h_* (home) and a_* (away) columns.

Each side also carries `last_date` (date of the most recent game used); the leakage check
asserts last_date < game_date for every row.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

# A team-game is "complete" when its team_box row exists (games without box scores are skipped,
# so a partially loaded season never feeds stale numbers into later games' features).
TEAM_GAME_SQL = """
WITH pl AS (
    SELECT game_id, team_id,
           SUM(fg3m) AS fg3m, SUM(fg3a) AS fg3a,
           SUM(CASE WHEN (COALESCE(pts,0) >= 10)::INT + (COALESCE(reb,0) >= 10)::INT
                        + (COALESCE(ast,0) >= 10)::INT + (COALESCE(stl,0) >= 10)::INT
                        + (COALESCE(blk,0) >= 10)::INT >= 2 THEN 1 ELSE 0 END) AS n_dd,
           MAX(pts) AS max_pts, MAX(fg3m) AS max_fg3m
    FROM player_box GROUP BY game_id, team_id
)
SELECT g.game_id, g.game_date, g.season, t.team_id, t.is_home, o.team_id AS opp_id,
       COALESCE(g.n_ot, 0) AS n_ot,
       t.pts, o.pts AS opp_pts, t.fga, o.fga AS opp_fga, t.fta, o.fta AS opp_fta,
       t.oreb, o.oreb AS opp_oreb, t.tov, o.tov AS opp_tov, t.pf, o.pf AS opp_pf,
       t.q1_pts, o.q1_pts AS opp_q1_pts, t.bench_pts, o.bench_pts AS opp_bench_pts,
       p.fg3m, p.fg3a, op.fg3m AS opp_fg3m, op.fg3a AS opp_fg3a,
       p.n_dd, op.n_dd AS opp_n_dd, p.max_pts, op.max_pts AS opp_max_pts,
       p.max_fg3m, op.max_fg3m AS opp_max_fg3m
FROM team_box t
JOIN team_box o ON o.game_id = t.game_id AND o.team_id <> t.team_id
JOIN games g ON g.game_id = t.game_id
LEFT JOIN pl p ON p.game_id = t.game_id AND p.team_id = t.team_id
LEFT JOIN pl op ON op.game_id = t.game_id AND op.team_id = o.team_id
"""

# Mean-of-game metrics: feature name -> column of the per-game frame (built in add_game_metrics).
MEAN_METRICS = [
    "pts", "opp_pts", "margin", "win",
    "tov", "opp_tov", "pf", "opp_pf",
    "bench_pts", "opp_bench_pts", "q1_pts", "opp_q1_pts",
    "fg3m", "fg3a", "opp_fg3m", "opp_fg3a",
    "n_dd", "opp_n_dd",
    "has30", "opp_has30", "has25", "opp_has25", "has5_3", "opp_has5_3",
    "ot",
]

# Ratio-of-sums metrics: feature name -> (numerator, denominator, scale).
RATIO_METRICS = {
    "off_rtg": ("pts", "poss", 100.0),
    "def_rtg": ("opp_pts", "poss", 100.0),
    "pace": ("poss", "minutes", 48.0),          # possessions per 48 minutes
    "tov_pct": ("tov", "poss", 100.0),          # own turnovers per 100 possessions
    "opp_tov_pct": ("opp_tov", "poss", 100.0),  # turnovers forced per 100 possessions
    "pf48": ("pf", "minutes", 48.0),            # fouls per 48 (OT-neutral)
    "opp_pf48": ("opp_pf", "minutes", 48.0),    # fouls drawn per 48
    "fta_rate": ("fta", "fga", 1.0),
    "opp_fta_rate": ("opp_fta", "opp_fga", 1.0),
}

WINDOWS = {"std": None, "l10": 10}  # season-to-date (expanding) and last 10 games


def team_game_log(con) -> pd.DataFrame:
    df = con.execute(TEAM_GAME_SQL).fetchdf()
    df["game_date"] = pd.to_datetime(df["game_date"])
    return df


def add_game_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """Per-game derived quantities (NaN for placeholder rows, which have no stats)."""
    df = df.copy()
    own = df["fga"] + 0.44 * df["fta"] - df["oreb"] + df["tov"]
    opp = df["opp_fga"] + 0.44 * df["opp_fta"] - df["opp_oreb"] + df["opp_tov"]
    df["poss"] = 0.5 * (own + opp)
    df["minutes"] = np.where(df["pts"].notna(), 48.0 + 5.0 * df["n_ot"].fillna(0), np.nan)
    df["margin"] = df["pts"] - df["opp_pts"]
    played = df["pts"].notna()
    flag = lambda cond: cond.astype(float).where(played)  # noqa: E731
    df["win"] = flag(df["pts"] > df["opp_pts"])
    df["ot"] = flag(df["n_ot"] > 0)
    for side in ("", "opp_"):
        df[f"{side}has30"] = flag(df[f"{side}max_pts"] >= 30)
        df[f"{side}has25"] = flag(df[f"{side}max_pts"] >= 25)
        df[f"{side}has5_3"] = flag(df[f"{side}max_fg3m"] >= 5)
    return df


def _prior(grouped, col: str, window: int | None, how: str) -> pd.Series:
    """Window aggregate over strictly earlier rows of each group (shift(1) after the window)."""
    s = grouped[col]
    if window is None:
        agg = s.transform(lambda x: getattr(x.expanding(min_periods=1), how)().shift(1))
    else:
        agg = s.transform(lambda x: getattr(x.rolling(window, min_periods=1), how)().shift(1))
    return agg


def rolling_team_features(log: pd.DataFrame) -> pd.DataFrame:
    """One row per team-game with pre-game features. `log` rows with NaN stats are upcoming games."""
    df = add_game_metrics(log).sort_values(["team_id", "season", "game_date", "game_id"]).reset_index(drop=True)
    g = df.groupby(["team_id", "season"], sort=False)

    out = df[["game_id", "game_date", "season", "team_id", "opp_id", "is_home"]].copy()
    played_date = df["game_date"].where(df["pts"].notna())
    df["_played_date"] = played_date
    df["_played"] = df["pts"].notna().astype(float)
    out["gp"] = _prior(g, "_played", None, "sum").fillna(0).astype(int)
    out["last_date"] = g["_played_date"].transform(lambda x: x.ffill().shift(1))

    for wname, w in WINDOWS.items():
        for m in MEAN_METRICS:
            out[f"{m}_{wname}"] = _prior(g, m, w, "mean")
        for name, (num, den, scale) in RATIO_METRICS.items():
            out[f"{name}_{wname}"] = scale * _prior(g, num, w, "sum") / _prior(g, den, w, "sum")
        out[f"net_rtg_{wname}"] = out[f"off_rtg_{wname}"] - out[f"def_rtg_{wname}"]
    return out


def schedule_rest(schedule: pd.DataFrame) -> pd.DataFrame:
    """Rest days per team-game from the full schedule (incl. games whose box score isn't loaded).

    `schedule` columns: game_id, game_date, season, home_team_id, away_team_id.
    Returns game_id, team_id, rest_days (0 = back-to-back, NaN = first game of season), b2b.
    """
    tg = upcoming_log_rows(schedule)[["game_id", "game_date", "season", "team_id"]]
    tg = tg.drop_duplicates(["game_id", "team_id"]).sort_values(["team_id", "season", "game_date"])
    prev = tg.groupby(["team_id", "season"])["game_date"].shift(1)
    tg["rest_days"] = (tg["game_date"] - prev).dt.days - 1
    tg["b2b"] = (tg["rest_days"] == 0).astype(float).where(tg["rest_days"].notna())
    return tg[["game_id", "team_id", "rest_days", "b2b"]]


def to_game_rows(team_feats: pd.DataFrame) -> pd.DataFrame:
    """Pivot team-game features into one row per game with h_*/a_* columns."""
    keys = ["game_id", "game_date", "season"]
    feat_cols = [c for c in team_feats.columns if c not in keys + ["opp_id", "is_home"]]
    home = team_feats[team_feats["is_home"]][keys + feat_cols].rename(
        columns={c: f"h_{c}" for c in feat_cols}).rename(columns={"h_team_id": "home_team_id"})
    away = team_feats[~team_feats["is_home"]][["game_id"] + feat_cols].rename(
        columns={c: f"a_{c}" for c in feat_cols}).rename(columns={"a_team_id": "away_team_id"})
    wide = home.merge(away, on="game_id", how="inner")
    lead = ["game_id", "game_date", "season", "home_team_id", "away_team_id"]
    return wide[lead + [c for c in wide.columns if c not in lead]].sort_values(["game_date", "game_id"])


def upcoming_log_rows(upcoming: pd.DataFrame) -> pd.DataFrame:
    """Placeholder team-game rows for unplayed games.

    `upcoming` needs: game_id, game_date, season, home_team_id, away_team_id.
    """
    up = upcoming.copy()
    up["game_date"] = pd.to_datetime(up["game_date"])
    rows = []
    for is_home, tcol, ocol in ((True, "home_team_id", "away_team_id"), (False, "away_team_id", "home_team_id")):
        part = up[["game_id", "game_date", "season"]].copy()
        part["team_id"], part["opp_id"], part["is_home"] = up[tcol].values, up[ocol].values, is_home
        rows.append(part)
    return pd.concat(rows, ignore_index=True)


def compute_team_features(con, upcoming: pd.DataFrame | None = None) -> pd.DataFrame:
    """Game-level pre-game features for every played game with box scores, plus `upcoming` games."""
    log = team_game_log(con)
    schedule = con.execute(
        "SELECT game_id, game_date, season, home_team_id, away_team_id FROM games").fetchdf()
    if upcoming is not None and len(upcoming):
        up = upcoming[~upcoming["game_id"].isin(set(log["game_id"]))]
        log = pd.concat([log, upcoming_log_rows(up)], ignore_index=True)
        schedule = pd.concat([schedule, up[schedule.columns]], ignore_index=True)
    schedule["game_date"] = pd.to_datetime(schedule["game_date"])
    feats = rolling_team_features(log).merge(schedule_rest(schedule), on=["game_id", "team_id"], how="left")
    return to_game_rows(feats)


def unloaded_games(con, team_ids, before) -> pd.DataFrame:
    """Played games of these teams (before `before`) whose box score isn't loaded: features would be stale."""
    ids = [int(t) for t in team_ids]
    return con.execute(f"""
        SELECT game_id, game_date, home_tricode, away_tricode FROM games
        WHERE game_date < ? AND game_id NOT IN (SELECT game_id FROM team_box)
          AND (home_team_id IN ({",".join("?" * len(ids))}) OR away_team_id IN ({",".join("?" * len(ids))}))
          AND season = (SELECT MAX(season) FROM games)
        ORDER BY game_date""", [pd.Timestamp(before).date(), *ids, *ids]).fetchdf()


def leakage_violations(features: pd.DataFrame) -> pd.DataFrame:
    """Rows where a side's most recent source game is on or after the game date (must be empty)."""
    gd = pd.to_datetime(features["game_date"])
    bad = (pd.to_datetime(features["h_last_date"]) >= gd) | (pd.to_datetime(features["a_last_date"]) >= gd)
    return features.loc[bad, ["game_id", "game_date", "h_last_date", "a_last_date"]]
