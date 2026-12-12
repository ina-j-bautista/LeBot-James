"""Upcoming games for a date (US calendar date, as the NBA lists them) from ScoreboardV3."""

from __future__ import annotations

import datetime as dt

import pandas as pd

from forecaster.ingest.games import API_TIMEOUT, current_season
from forecaster.ingest.http import fetch_cached

STATUS = {1: "scheduled", 2: "live", 3: "final"}
# Regular season (002) plus the NBA Cup championship (006): the contest asks about the Cup final too.
# It is not loaded by ingest (not a regular-season game), so it never enters training data.
CONTEST_PREFIXES = ("002", "006")


def fetch_scoreboard(game_date: str) -> dict:
    from nba_api.stats.endpoints import scoreboardv3

    # Always refresh: tip times, statuses and postponements change during the day. The cached
    # copy is still written so a run can be audited afterwards.
    return fetch_cached(
        "scoreboardv3", game_date,
        lambda: scoreboardv3.ScoreboardV3(game_date=game_date, league_id="00", timeout=API_TIMEOUT).get_dict(),
        refresh=True,
    )


def parse_scoreboard(data: dict, game_date: str) -> pd.DataFrame:
    """Contest games: regular season (002) and the NBA Cup championship (006). One row per game."""
    season = current_season(dt.date.fromisoformat(game_date))
    rows = []
    for g in data["scoreboard"]["games"]:
        if not g["gameId"].startswith(CONTEST_PREFIXES):
            continue
        rows.append({
            "game_id": g["gameId"], "game_date": game_date, "season": season,
            "home_team_id": int(g["homeTeam"]["teamId"]), "away_team_id": int(g["awayTeam"]["teamId"]),
            "home_tricode": g["homeTeam"]["teamTricode"], "away_tricode": g["awayTeam"]["teamTricode"],
            "tip_utc": g["gameTimeUTC"], "status": STATUS.get(g["gameStatus"], str(g["gameStatus"])),
            "neutral": bool(g.get("isNeutral")),
        })
    return pd.DataFrame(rows, columns=["game_id", "game_date", "season", "home_team_id", "away_team_id",
                                       "home_tricode", "away_tricode", "tip_utc", "status", "neutral"])


def games_on(game_date: str) -> pd.DataFrame:
    return parse_scoreboard(fetch_scoreboard(game_date), game_date)
