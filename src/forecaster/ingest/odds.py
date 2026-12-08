"""The Odds API (v4) client: game lines and player props for NBA games, cached and credit-logged.

Key: ODDS_API_KEY in .env (never logged, never written to the cache). Every response is cached
under data/raw/odds/<date>/; the cache key never contains the API key.

Market keys and credit rules must be checked against the current docs before relying on them
(see docs/odds_api_brief.md). Credits charged per call are read from the response headers
(x-requests-last / x-requests-remaining) and logged, so the real cost is always visible.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import logging
import os
from dataclasses import dataclass, field

import pandas as pd

from forecaster.config import ROOT
from forecaster.ingest.http import fetch_cached

log = logging.getLogger(__name__)

BASE_URL = "https://api.the-odds-api.com/v4"
SPORT = "basketball_nba"
US_EASTERN = dt.timezone(dt.timedelta(hours=-5))

# Main-endpoint markets (one call covers every game).
GAME_MARKETS = ["h2h", "spreads", "totals"]
# Per-event markets. AMBIGUITY: exact keys to be confirmed from the docs (docs/odds_api_brief.md).
PROP_MARKETS = ["player_points", "player_points_alternate", "player_threes", "player_threes_alternate",
                "player_double_double", "totals_q1", "team_totals_q1"]


class MissingKey(RuntimeError):
    pass


def api_key() -> str:
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")
    key = os.environ.get("ODDS_API_KEY", "").strip()
    if not key:
        raise MissingKey("ODDS_API_KEY is not set in .env (see .env.example and docs/odds_api_brief.md)")
    return key


@dataclass
class OddsClient:
    regions: str = "us"
    odds_format: str = "decimal"
    credits_used: int = 0
    log_rows: list = field(default_factory=list)
    session: object = None          # requests-compatible session (injected in tests)

    def _get(self, path: str, params: dict, cache_day: str, refresh: bool = True) -> dict:
        """GET BASE_URL+path. Cached per day under a key built from the path and params (no API key)."""
        import requests

        sess = self.session or requests
        key_src = json.dumps({"path": path, **params}, sort_keys=True)
        cache_key = f"{cache_day}/{hashlib.sha1(key_src.encode()).hexdigest()[:16]}"

        def call():
            r = sess.get(BASE_URL + path, params={**params, "apiKey": api_key()}, timeout=30)
            r.raise_for_status()
            last = int(r.headers.get("x-requests-last", 0) or 0)
            self.credits_used += last
            row = {"path": path, "markets": params.get("markets"), "credits": last,
                   "remaining": r.headers.get("x-requests-remaining")}
            self.log_rows.append(row)
            log.info("odds api %s markets=%s: %s credits (remaining %s)", path, row["markets"], last,
                     row["remaining"])
            return {"params": params, "data": r.json()}

        return fetch_cached("odds", cache_key, call, refresh=refresh)["data"]

    def events(self, day: str) -> list[dict]:
        """Upcoming NBA events (free endpoint), filtered to tip-offs on this US Eastern date."""
        evs = self._get(f"/sports/{SPORT}/events", {}, day)
        return [e for e in evs if eastern_date(e["commence_time"]) == day]

    def game_lines(self, day: str, markets: list[str] = GAME_MARKETS) -> list[dict]:
        return self._get(f"/sports/{SPORT}/odds", {"regions": self.regions, "markets": ",".join(markets),
                                                   "oddsFormat": self.odds_format}, day)

    def event_odds(self, day: str, event_id: str, markets: list[str] = PROP_MARKETS) -> dict:
        return self._get(f"/sports/{SPORT}/events/{event_id}/odds",
                         {"regions": self.regions, "markets": ",".join(markets), "oddsFormat": self.odds_format},
                         day)


def eastern_date(iso_utc: str) -> str:
    t = dt.datetime.fromisoformat(iso_utc.replace("Z", "+00:00"))
    return t.astimezone(US_EASTERN).date().isoformat()


def outcomes_frame(event: dict) -> pd.DataFrame:
    """Flatten one event's odds to rows: book, market, name (Over/Under/team/Yes), player, point, price."""
    rows = []
    for b in event.get("bookmakers", []):
        for m in b.get("markets", []):
            for o in m.get("outcomes", []):
                rows.append({"book": b["key"], "market": m["key"], "name": o.get("name"),
                             "player": o.get("description"), "point": o.get("point"), "price": o.get("price")})
    return pd.DataFrame(rows, columns=["book", "market", "name", "player", "point", "price"])


def match_events(events: list[dict], upcoming: pd.DataFrame) -> dict[str, str]:
    """NBA game_id -> odds event id, matching full team names (the API uses e.g. 'Indiana Pacers')."""
    from nba_api.stats.static import teams

    full = {t["id"]: t["full_name"] for t in teams.get_teams()}
    by_teams = {(e["home_team"], e["away_team"]): e["id"] for e in events}
    out = {}
    for _, g in upcoming.iterrows():
        k = (full.get(int(g["home_team_id"])), full.get(int(g["away_team_id"])))
        if k in by_teams:
            out[g["game_id"]] = by_teams[k]
    return out
