"""Sportsbook prices for NBA games: free NBA live odds for game lines, The Odds API (v4) for props.

Plan: Odds API FREE tier only (500 credits/month, no historical). Never assume a paid plan.
  - Game lines (moneyline, spread) come from nba_api's live Odds endpoint (free, no key, keyed by
    NBA game id). It has no totals. The Odds API main endpoint is only a fallback (game_lines()).
  - Per-event props: standard two-sided player_points, player_threes (~2 credits per game, once a
    day: cached). Alternates (player_*_alternate) only on request, as a cross-check (+2 per game).
  - Totals: one main-endpoint call per day, markets=totals (1 credit, cached for the day).
  - Budget guard: every Odds API response's x-requests-used / x-requests-remaining is stored in
    data/odds_usage.json; no credit-costing call is made once usage reaches BUDGET_LIMIT (450), or
    when the call's estimated cost would cross it. /events is free and refreshes the reading.

Key: ODDS_API_KEY in .env (never logged, never written to the cache). Every response is cached
under data/raw/odds/<date>/; the cache key never contains the API key.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import logging
import os
from dataclasses import dataclass, field

import pandas as pd

from forecaster.config import ROOT, data_dir
from forecaster.ingest.http import cache_path, fetch_cached

log = logging.getLogger(__name__)

BASE_URL = "https://api.the-odds-api.com/v4"
SPORT = "basketball_nba"
US_EASTERN = dt.timezone(dt.timedelta(hours=-5))

FREE_QUOTA = 500        # credits per month on the free tier
BUDGET_LIMIT = 450      # stop all credit-costing Odds API calls at this monthly usage

# Main-endpoint markets (fallback only: game lines normally come free from nba_api).
GAME_MARKETS = ["h2h", "spreads", "totals"]
# Per-event markets: cost = unique markets returned x regions.
PROP_MARKETS = ["player_points", "player_threes"]
ALT_MARKETS = ["player_points_alternate", "player_threes_alternate"]   # cross-check only


class NotCached(RuntimeError):
    """cached_only=True and nothing is cached for this call today (no credits spent)."""


class MissingKey(RuntimeError):
    pass


class BudgetExhausted(RuntimeError):
    pass


def usage_path():
    return data_dir() / "odds_usage.json"


def load_usage() -> dict:
    p = usage_path()
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"used": 0, "remaining": None, "calls": []}


def save_usage(u: dict) -> None:
    p = usage_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(u, indent=1), encoding="utf-8")


def check_budget(est_cost: int) -> None:
    """Raise BudgetExhausted if a call costing est_cost credits would take usage past BUDGET_LIMIT."""
    used = load_usage()["used"]
    if used + est_cost > BUDGET_LIMIT:
        raise BudgetExhausted(f"Odds API usage {used} + est. {est_cost} credits would pass the "
                              f"{BUDGET_LIMIT}-credit monthly guard; no call made")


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

    def _get(self, path: str, params: dict, cache_day: str, est_cost: int = 0, refresh: bool = True,
             cached_only: bool = False, max_age_hours: float | None = None) -> dict:
        """GET BASE_URL+path. Cached per day under a key built from the path and params (no API key).

        est_cost > 0 marks a credit-costing call: it is refused (before any request) if it could
        cross BUDGET_LIMIT. Every response, free or not, updates the stored usage reading.
        """
        import requests

        sess = self.session or requests
        key_src = json.dumps({"path": path, **params}, sort_keys=True)
        cache_key = f"{cache_day}/{hashlib.sha1(key_src.encode()).hexdigest()[:16]}"

        cp = cache_path("odds", cache_key)
        if (not refresh and not cached_only and max_age_hours is not None and cp.exists()
                and (dt.datetime.now().timestamp() - cp.stat().st_mtime) / 3600 > max_age_hours):
            refresh = True                   # today's copy is too old for a main run: pull again
        if cached_only and (refresh or not cp.exists()):
            raise NotCached(f"{path} not cached for {cache_day}")
        key = api_key()                      # outside fetch_cached: a missing key is not retried

        def call():
            r = sess.get(BASE_URL + path, params={**params, "apiKey": key}, timeout=30)
            r.raise_for_status()
            last = int(r.headers.get("x-requests-last", 0) or 0)
            self.credits_used += last
            row = {"time": dt.datetime.now().isoformat(timespec="seconds"), "path": path,
                   "markets": params.get("markets"), "credits": last,
                   "remaining": r.headers.get("x-requests-remaining")}
            self.log_rows.append(row)
            record_usage(r.headers, row)
            log.info("odds api %s markets=%s: %s credits (remaining %s)", path, row["markets"], last,
                     row["remaining"])
            return {"params": params, "data": r.json()}

        if est_cost and (refresh or not cache_path("odds", cache_key).exists()):
            check_budget(est_cost)           # before fetch_cached, so a refusal is never retried
        return fetch_cached("odds", cache_key, call, refresh=refresh)["data"]

    def _n_regions(self) -> int:
        return len(self.regions.split(","))

    def events(self, day: str) -> list[dict]:
        """Upcoming NBA events (free endpoint), filtered to tip-offs on this US Eastern date."""
        evs = self._get(f"/sports/{SPORT}/events", {}, day)
        return [e for e in evs if eastern_date(e["commence_time"]) == day]

    def game_lines(self, day: str, markets: tuple[str, ...] = tuple(GAME_MARKETS)) -> list[dict]:
        """Fallback only (costs markets x regions credits); prefer nba_live_lines()."""
        return self._get(f"/sports/{SPORT}/odds", {"regions": self.regions, "markets": ",".join(markets),
                                                   "oddsFormat": self.odds_format}, day,
                         est_cost=len(markets) * self._n_regions())

    def daily_totals(self, day: str, cached_only: bool = False, max_age_hours: float | None = None) -> list[dict]:
        """Game totals for every NBA event: one call per day (1 credit), then served from the cache
        (re-pulled when the cached copy is older than max_age_hours)."""
        return self._get(f"/sports/{SPORT}/odds", {"regions": self.regions, "markets": "totals",
                                                   "oddsFormat": self.odds_format}, day,
                         est_cost=self._n_regions(), refresh=False, cached_only=cached_only,
                         max_age_hours=max_age_hours)

    def event_odds(self, day: str, event_id: str, markets: tuple[str, ...] = tuple(PROP_MARKETS),
                   refresh: bool = True, cached_only: bool = False, max_age_hours: float | None = None) -> dict:
        """Per-event props. Charged per unique market RETURNED x regions; estimated at the maximum."""
        return self._get(f"/sports/{SPORT}/events/{event_id}/odds",
                         {"regions": self.regions, "markets": ",".join(markets), "oddsFormat": self.odds_format},
                         day, est_cost=len(markets) * self._n_regions(), refresh=refresh, cached_only=cached_only,
                         max_age_hours=max_age_hours)


def record_usage(headers, row: dict) -> None:
    """Store the latest monthly usage reading from the response headers and append the call log."""
    u = load_usage()
    used, remaining = headers.get("x-requests-used"), headers.get("x-requests-remaining")
    if used not in (None, ""):
        u["used"] = int(float(used))
    elif remaining not in (None, ""):
        u["used"] = FREE_QUOTA - int(float(remaining))
    u["remaining"] = None if remaining in (None, "") else int(float(remaining))
    u["calls"] = (u.get("calls", []) + [row])[-500:]
    save_usage(u)
    if u["used"] >= BUDGET_LIMIT:
        log.warning("Odds API usage %s >= %s: further credit-costing calls are blocked", u["used"], BUDGET_LIMIT)


# --- free game lines from the NBA's own live odds feed -------------------------------------------

NBA_MARKETS = {"2way": "h2h", "spread": "spreads"}


def nba_live_lines(day: str) -> dict[str, pd.DataFrame]:
    """NBA game_id -> outcomes_frame-shaped rows (h2h, spreads) from nba_api's live Odds endpoint.

    Free, no key, no totals. The feed lists today's and upcoming games, so it is cached per day
    (re-fetched on each call) and filtered later by game_id.
    """
    from nba_api.live.nba.endpoints import odds as live_odds

    data = fetch_cached("nba_odds", day, lambda: live_odds.Odds(timeout=30).get_dict(), refresh=True)
    return {g["gameId"]: nba_lines_frame(g) for g in data.get("games", [])}


def nba_lines_frame(game: dict) -> pd.DataFrame:
    """One live-odds game -> rows. name = full team name, so market.q1_home_win works unchanged."""
    from nba_api.stats.static import teams

    full = {t["id"]: t["full_name"] for t in teams.get_teams()}
    side_name = {"home": full.get(int(game["homeTeamId"])), "away": full.get(int(game["awayTeamId"]))}
    rows = []
    for m in game.get("markets", []):
        mk = NBA_MARKETS.get(m.get("name"))
        if mk is None:
            continue
        for b in m.get("books", []):
            for o in b.get("outcomes", []):
                point = o.get("spread")
                rows.append({"book": b.get("name"), "market": mk, "name": side_name.get(o.get("type")),
                             "player": None, "point": None if point in (None, "") else float(point),
                             "price": float(o["odds"])})
    return pd.DataFrame(rows, columns=["book", "market", "name", "player", "point", "price"])


def eastern_date(iso_utc: str) -> str:
    t = dt.datetime.fromisoformat(iso_utc.replace("Z", "+00:00"))
    return t.astimezone(US_EASTERN).date().isoformat()


def coverage(df: pd.DataFrame) -> pd.DataFrame:
    """Which books returned each market, and how many outcome rows (logged on every live run)."""
    if not len(df):
        return pd.DataFrame(columns=["market", "books", "rows"])
    return (df.groupby("market").agg(books=("book", lambda s: ",".join(sorted(set(s)))), rows=("book", "size"))
            .reset_index())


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
