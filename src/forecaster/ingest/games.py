"""Season ingest: schedule -> per-game box score, summary and play-by-play into DuckDB.

Resumable: each (game, table group) is recorded in ingest_log after a successful load and
skipped on re-runs. Raw responses are cached under data/raw/ by http.fetch_cached.
"""

from __future__ import annotations

import datetime as dt
import logging
from dataclasses import dataclass, field

from forecaster.ingest import parse
from forecaster.ingest.db import replace_rows
from forecaster.ingest.http import fetch_cached

log = logging.getLogger(__name__)

TABLE_GROUPS = ("player_box", "team_box", "game_meta", "pbp")
# which raw sources each table group needs
SOURCES = {
    "player_box": ("box",),
    "team_box": ("box", "summary", "pbp"),  # pbp = fallback when the summary is empty
    "game_meta": ("summary",),
    "pbp": ("pbp",),
}
API_TIMEOUT = 30


def current_season(today: dt.date | None = None) -> str:
    today = today or dt.date.today()
    start = today.year if today.month >= 10 else today.year - 1
    return f"{start}-{str(start + 1)[-2:]}"


# ---------- raw fetchers ----------

def fetch_gamelog(season: str, refresh: bool) -> dict:
    from nba_api.stats.endpoints import leaguegamelog

    return fetch_cached(
        "leaguegamelog", f"{season}_regular",
        lambda: leaguegamelog.LeagueGameLog(
            season=season, season_type_all_star="Regular Season",
            player_or_team_abbreviation="T", timeout=API_TIMEOUT,
        ).get_dict(),
        refresh=refresh,
    )


def fetch_source(source: str, game_id: str) -> dict:
    from nba_api.stats.endpoints import boxscoretraditionalv3, playbyplayv3
    from nba_api.stats.library.http import NBAStatsHTTP

    if source == "summary":
        # Raw request instead of BoxScoreSummaryV3: the nba_api class crashes while parsing the
        # all-null shell the API returns for a few games, which made us retry pointlessly.
        def call():
            return NBAStatsHTTP().send_api_request(
                endpoint="boxscoresummaryv3", parameters={"GameID": game_id, "LeagueID": "00"},
                timeout=API_TIMEOUT,
            ).get_dict()

        data = fetch_cached("boxscoresummaryv3", game_id, call)
        if parse.summary_is_empty(data):  # re-ask once per run in case the NBA has filled it in
            data = fetch_cached("boxscoresummaryv3", game_id, call, refresh=True)
        return data

    endpoint_cls = {
        "box": boxscoretraditionalv3.BoxScoreTraditionalV3,
        "pbp": playbyplayv3.PlayByPlayV3,
    }[source]
    return fetch_cached(
        endpoint_cls.__name__.lower(), game_id,
        lambda: endpoint_cls(game_id=game_id, timeout=API_TIMEOUT).get_dict(),
    )


# ---------- schedule ----------

def load_schedule(con, season: str, refresh: bool | None = None) -> list[dict]:
    """Upsert the season's completed regular-season games; recompute rest days."""
    if refresh is None:
        refresh = season == current_season()  # the current season's log grows daily
    games = parse.parse_gamelog(fetch_gamelog(season, refresh), season)
    con.begin()
    con.execute("DELETE FROM games WHERE season = ?", [season])
    if games:
        cols = list(games[0].keys())
        con.executemany(
            f"INSERT INTO games ({', '.join(cols)}) VALUES ({', '.join('?' for _ in cols)})",
            [[g[c] for c in cols] for g in games],
        )
    con.commit()
    compute_rest_days(con)
    return games


def compute_rest_days(con) -> None:
    """Rest days = days since the team's previous game in the same season minus 1.

    0 = back-to-back. NULL for a team's first game of the season. Uses loaded regular-season
    games only, which are all scheduled before the game, so there is no leakage.
    """
    con.execute("""
        CREATE OR REPLACE TEMP TABLE _rest AS
        WITH tg AS (
            SELECT game_id, season, game_date, home_team_id AS team_id, TRUE AS is_home FROM games
            UNION ALL
            SELECT game_id, season, game_date, away_team_id, FALSE FROM games
        )
        SELECT game_id, is_home,
               date_diff('day', lag(game_date) OVER (PARTITION BY team_id, season ORDER BY game_date, game_id),
                         game_date) - 1 AS rest
        FROM tg
    """)
    con.execute("""
        UPDATE games SET
            home_rest_days = h.rest, home_b2b = h.rest = 0,
            away_rest_days = a.rest, away_b2b = a.rest = 0
        FROM _rest h, _rest a
        WHERE h.game_id = games.game_id AND h.is_home
          AND a.game_id = games.game_id AND NOT a.is_home
    """)


# ---------- per game ----------

def loaded_groups(con, game_id: str) -> set[str]:
    rows = con.execute("SELECT table_group FROM ingest_log WHERE game_id = ?", [game_id]).fetchall()
    return {r[0] for r in rows}


def write_game(con, game_id: str, groups: list[str], raw: dict[str, dict]) -> None:
    """Parse raw responses and write the requested table groups in one transaction."""
    players = parse.parse_player_box(raw["box"]) if "box" in raw else []
    pbp_rows = parse.parse_pbp(raw["pbp"]) if "pbp" in raw else None
    con.begin()
    try:
        if "player_box" in groups:
            replace_rows(con, "player_box", game_id, players)
        if "team_box" in groups:
            if parse.summary_is_empty(raw["summary"]):
                b = raw["box"]["boxScoreTraditional"]
                periods = parse.period_scores_from_pbp(pbp_rows, b["homeTeamId"], b["awayTeamId"])
            else:
                periods = parse.parse_period_scores(raw["summary"])
            g = con.execute("SELECT home_team_id, home_tov, away_team_id, away_tov FROM games "
                            "WHERE game_id = ?", [game_id]).fetchone()
            tov_fallback = {g[0]: g[1], g[2]: g[3]} if g else None
            replace_rows(con, "team_box", game_id, parse.parse_team_box(
                raw["box"], raw["summary"], players, pbp_rows, tov_fallback))
            replace_rows(con, "period_scores", game_id, periods)
        if "game_meta" in groups:
            replace_rows(con, "game_meta", game_id, [parse.parse_game_meta(raw["summary"])])
            replace_rows(con, "game_officials", game_id, parse.parse_officials(raw["summary"]))
            replace_rows(con, "game_inactives", game_id, parse.parse_inactives(raw["summary"]))
        if "pbp" in groups:
            replace_rows(con, "pbp", game_id, pbp_rows)
            replace_rows(con, "quarter_states", game_id, parse.quarter_states(pbp_rows))
        for g in groups:
            con.execute("DELETE FROM ingest_log WHERE game_id = ? AND table_group = ?", [game_id, g])
            con.execute("INSERT INTO ingest_log (game_id, table_group) VALUES (?, ?)", [game_id, g])
        con.commit()
    except Exception:
        con.rollback()
        raise


def ingest_game(con, game_id: str, groups: list[str]) -> list[str]:
    """Load the groups not yet loaded for this game. Returns the groups loaded."""
    todo = [g for g in groups if g not in loaded_groups(con, game_id)]
    if not todo:
        return []
    sources = sorted({s for g in todo for s in SOURCES[g]})
    raw = {s: fetch_source(s, game_id) for s in sources}
    if "summary" in raw and parse.summary_is_empty(raw["summary"]) and "game_meta" in todo:
        # Known gap: no officials/inactives/attendance exist for this game. Not logged as
        # loaded, so a later run picks it up if the NBA fills the summary in.
        log.warning("%s: summary endpoint is empty; skipping game_meta", game_id)
        todo.remove("game_meta")
    if todo:
        write_game(con, game_id, todo, raw)
    return todo


@dataclass
class IngestResult:
    season: str
    scheduled: int = 0
    loaded: int = 0
    skipped: int = 0
    failed: dict[str, str] = field(default_factory=dict)


def ingest_season(con, season: str, groups: list[str] | None = None, limit: int | None = None,
                  today: dt.date | None = None) -> IngestResult:
    groups = list(groups or TABLE_GROUPS)
    games = load_schedule(con, season)
    # Box scores can still be corrected for ~24h after a game; leave the last day alone.
    cutoff = ((today or dt.date.today()) - dt.timedelta(days=1)).isoformat()
    games = [g for g in games if g["game_date"] < cutoff]
    if limit:
        games = games[:limit]
    res = IngestResult(season, scheduled=len(games))
    for i, g in enumerate(games, 1):
        gid = g["game_id"]
        try:
            done = ingest_game(con, gid, groups)
        except Exception as err:
            log.error("%s failed: %s", gid, err)
            res.failed[gid] = str(err)
            continue
        if done:
            res.loaded += 1
            log.info("[%s %d/%d] %s %s@%s loaded %s", season, i, len(games), gid,
                     g["away_tricode"], g["home_tricode"], ",".join(done))
        else:
            res.skipped += 1
    return res
