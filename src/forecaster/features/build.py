"""Public API: the features table and per-game lookups."""

from __future__ import annotations

import logging

import pandas as pd

from forecaster.features.team import compute_team_features, leakage_violations, unloaded_games

log = logging.getLogger(__name__)


class LeakageError(RuntimeError):
    pass


def _check(features: pd.DataFrame) -> pd.DataFrame:
    bad = leakage_violations(features)
    if len(bad):
        raise LeakageError(f"{len(bad)} games use data on/after their game date, e.g.\n{bad.head()}")
    return features


def build_features_table(con) -> int:
    """(Re)build the `features` table for every played game with box scores. Returns rows written."""
    feats = _check(compute_team_features(con))
    con.register("_feats", feats)
    con.execute("CREATE OR REPLACE TABLE features AS SELECT * FROM _feats")
    con.unregister("_feats")
    return len(feats)


def build_features(con, game_id: str) -> dict:
    """Pre-game features for one played game (computed from data before its date)."""
    feats = _check(compute_team_features(con))
    row = feats[feats["game_id"] == game_id]
    if row.empty:
        raise KeyError(f"{game_id}: no box score loaded")
    return row.iloc[0].to_dict()


def features_for_matchups(con, upcoming: pd.DataFrame) -> pd.DataFrame:
    """Pre-game features for unplayed games.

    `upcoming` columns: game_id, game_date, season, home_team_id, away_team_id.
    """
    teams = set(upcoming["home_team_id"]) | set(upcoming["away_team_id"])
    stale = unloaded_games(con, teams, pd.to_datetime(upcoming["game_date"]).min())
    if len(stale):
        log.warning("%d earlier games of these teams have no box score loaded (run ingest first):\n%s",
                    len(stale), stale.to_string(index=False))
    feats = _check(compute_team_features(con, upcoming))
    return feats[feats["game_id"].isin(set(upcoming["game_id"]))].reset_index(drop=True)
