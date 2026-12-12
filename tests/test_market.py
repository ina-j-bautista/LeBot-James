"""Phase 5 on SYNTHETIC responses shaped like The Odds API v4 (no key or network needed)."""

import numpy as np
import pandas as pd
import pytest

from forecaster.ingest import odds
from forecaster.models import market

HOME, AWAY = "Indiana Pacers", "Miami Heat"


def ev(markets_by_book):
    return {"id": "evt1", "home_team": HOME, "away_team": AWAY, "commence_time": "2026-12-08T00:00:00Z",
            "bookmakers": [{"key": b, "markets": [{"key": k, "outcomes": outs} for k, outs in mk.items()]}
                           for b, mk in markets_by_book.items()]}


def over_under(player, point, over, under):
    return [{"name": "Over", "description": player, "point": point, "price": over},
            {"name": "Under", "description": player, "point": point, "price": under}]


EVENT = ev({
    "bookA": {
        "h2h": [{"name": HOME, "price": 1.60}, {"name": AWAY, "price": 2.40}],
        "player_points_alternate": over_under("Star A", 29.5, 2.50, 1.55) + over_under("Star A", 24.5, 1.40, 2.90)
                                   + over_under("Guard B", 24.5, 2.20, 1.66),
        "player_threes_alternate": [{"name": "Over", "description": "Shooter C", "point": 4.5, "price": 3.40}],
        "player_double_double": [{"name": "Yes", "description": "Big D", "price": 1.50},
                                 {"name": "No", "description": "Big D", "price": 2.50},
                                 {"name": "Yes", "description": "Big E", "price": 2.20},
                                 {"name": "No", "description": "Big E", "price": 1.66}],
        "team_totals_q1": over_under(HOME, 28.5, 1.90, 1.90) + over_under(AWAY, 26.5, 1.90, 1.90),
    },
    "bookB": {"h2h": [{"name": HOME, "price": 1.65}, {"name": AWAY, "price": 2.30}]},
})


def frame():
    return odds.outcomes_frame(EVENT)


def test_outcomes_frame_flattens_every_outcome():
    f = frame()
    assert set(f["book"]) == {"bookA", "bookB"}
    assert len(f) == sum(len(m["outcomes"]) for b in EVENT["bookmakers"] for m in b["markets"])


def test_devig_and_median_across_books():
    a = market.devig_pair(1 / 1.60, 1 / 2.40)
    b = market.devig_pair(1 / 1.65, 1 / 2.30)
    assert market.q1_home_win(frame(), HOME, AWAY) == pytest.approx(np.median([a, b]))
    assert 0.5 < a < 1 / 1.60     # margin removed


def test_player_thresholds_use_the_right_line():
    p30 = market.player_over(frame(), ["player_points_alternate"], 30)
    assert set(p30) == {"Star A"}
    # milestone line with both sides priced: two-sided de-vig (flat margin is only for Over-only)
    assert p30["Star A"] == pytest.approx(market.devig_pair(1 / 2.50, 1 / 1.55))
    p25 = market.player_over(frame(), ["player_points_alternate"], 25)
    assert set(p25) == {"Star A", "Guard B"}


def test_one_sided_line_uses_assumed_margin():
    p5 = market.player_over(frame(), ["player_threes_alternate"], 5)
    assert p5["Shooter C"] == pytest.approx(1 / 3.40 / (1 + market.ONE_SIDED_MARGIN))


def test_combination_rules():
    assert market.any_of([0.5, 0.5]) == pytest.approx(0.75)
    assert market.at_least_k([0.5, 0.5, 0.5], 2) == pytest.approx(0.5)
    assert market.at_least_k([0.9], 2) == 0.0


def test_q7_symmetric_lines_near_expected():
    p = market.q7_both_25(frame(), HOME, AWAY)
    # both means above 24.5 (28.5 and 26.5 at even money) -> both-25 well above 50% but below either single
    p_home = 1 - market.norm.cdf(24.5, 28.5, market.Q1_TEAM_SD)
    p_away = 1 - market.norm.cdf(24.5, 26.5, market.Q1_TEAM_SD)
    assert p_home * p_away < p < min(p_home, p_away)


def test_market_probs_end_to_end():
    f = frame()
    p = market.market_probs(f[f["market"].isin(["h2h", "team_totals_q1"])], f, HOME, AWAY,
                            roster_of={"Star A": "away", "Guard B": "home"})
    assert set(p) == {"q1", "q2", "q7", "q8", "q9", "q10"}
    assert all(v is None or 0 < v < 1 for v in p.values())
    assert p["q10"] is not None and p["q2"] is not None


class FakeResp:
    def __init__(self, data, credits):
        self._d, self.headers = data, {"x-requests-last": str(credits), "x-requests-remaining": "490"}

    def raise_for_status(self):
        pass

    def json(self):
        return self._d


class FakeSession:
    def __init__(self):
        self.calls = []

    def get(self, url, params, timeout):
        self.calls.append((url, dict(params)))
        return FakeResp([EVENT], credits=3)


def test_client_logs_credits_caches_and_keeps_key_out_of_cache(tmp_path, monkeypatch):
    monkeypatch.setenv("FORECASTER_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("ODDS_API_KEY", "secret-test-key")
    import forecaster.ingest.http as http
    monkeypatch.setattr(http, "THROTTLE_SECONDS", 0.0)
    s = FakeSession()
    c = odds.OddsClient(session=s)
    lines = c.game_lines("2026-12-07")
    assert lines[0]["id"] == "evt1" and c.credits_used == 3
    assert s.calls[0][1]["apiKey"] == "secret-test-key"
    cached = list((tmp_path / "raw" / "odds").rglob("*.json"))
    assert cached and all("secret-test-key" not in p.read_text() for p in cached)


def test_usage_is_recorded_from_headers(tmp_path, monkeypatch):
    monkeypatch.setenv("FORECASTER_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("ODDS_API_KEY", "k")
    import forecaster.ingest.http as http
    monkeypatch.setattr(http, "THROTTLE_SECONDS", 0.0)
    odds.OddsClient(session=FakeSession()).event_odds("2026-12-07", "evt1")
    u = odds.load_usage()
    assert u["used"] == odds.FREE_QUOTA - 490 and u["remaining"] == 490 and u["calls"][-1]["credits"] == 3


def test_budget_guard_blocks_before_any_request(tmp_path, monkeypatch):
    monkeypatch.setenv("FORECASTER_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("ODDS_API_KEY", "k")
    odds.save_usage({"used": odds.BUDGET_LIMIT - 1, "remaining": 51, "calls": []})
    s = FakeSession()
    c = odds.OddsClient(session=s)
    with pytest.raises(odds.BudgetExhausted):
        c.event_odds("2026-12-07", "evt1")          # 2 markets would cross the guard
    with pytest.raises(odds.BudgetExhausted):
        c.game_lines("2026-12-07")
    assert s.calls == []


def test_free_events_call_is_allowed_past_the_guard(tmp_path, monkeypatch):
    monkeypatch.setenv("FORECASTER_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("ODDS_API_KEY", "k")
    import forecaster.ingest.http as http
    monkeypatch.setattr(http, "THROTTLE_SECONDS", 0.0)
    odds.save_usage({"used": odds.BUDGET_LIMIT, "remaining": 50, "calls": []})
    s = FakeSession()
    odds.OddsClient(session=s).events("2026-12-07")
    assert len(s.calls) == 1


NBA_GAME = {"gameId": "0022600010", "homeTeamId": 1610612754, "awayTeamId": 1610612748, "markets": [
    {"name": "2way", "books": [{"name": "FanDuel", "outcomes": [{"type": "home", "odds": "1.600"},
                                                                {"type": "away", "odds": "2.400"}]}]},
    {"name": "spread", "books": [{"name": "FanDuel", "outcomes": [
        {"type": "home", "odds": "1.910", "spread": "-4.5"}, {"type": "away", "odds": "1.910", "spread": "4.5"}]}]},
]}


def test_nba_live_lines_feed_q1():
    f = odds.nba_lines_frame(NBA_GAME)
    assert set(f["market"]) == {"h2h", "spreads"}
    assert f.loc[(f["market"] == "spreads") & (f["name"] == HOME), "point"].item() == -4.5
    assert market.q1_home_win(f, HOME, AWAY) == pytest.approx(market.devig_pair(1 / 1.60, 1 / 2.40))


def test_coverage_lists_books_per_market():
    c = odds.coverage(frame()).set_index("market")
    assert c.loc["h2h", "books"] == "bookA,bookB" and c.loc["h2h", "rows"] == 4


def test_missing_key_is_a_clear_error(monkeypatch, tmp_path):
    monkeypatch.delenv("ODDS_API_KEY", raising=False)
    monkeypatch.setattr(odds, "ROOT", tmp_path)     # no .env there
    with pytest.raises(odds.MissingKey):
        odds.api_key()


def test_eastern_date():
    assert odds.eastern_date("2026-12-08T00:30:00Z") == "2026-12-07"


def test_daily_paid_pull_is_cached_late_runs_never_spend_and_stale_copies_refresh(tmp_path, monkeypatch):
    import os
    import time

    monkeypatch.setenv("FORECASTER_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("ODDS_API_KEY", "k")
    import forecaster.ingest.http as http
    monkeypatch.setattr(http, "THROTTLE_SECONDS", 0.0)
    s = FakeSession()
    c = odds.OddsClient(session=s)
    with pytest.raises(odds.NotCached):
        c.daily_totals("2026-12-08", cached_only=True)          # late run before any pull: no call
    assert s.calls == []
    c.daily_totals("2026-12-08", max_age_hours=6)
    c.daily_totals("2026-12-08", max_age_hours=6)               # same day, fresh: served from cache
    c.daily_totals("2026-12-08", cached_only=True)
    assert len(s.calls) == 1
    cp = next((tmp_path / "raw" / "odds").rglob("*.json"))
    old = time.time() - 7 * 3600
    os.utime(cp, (old, old))
    c.daily_totals("2026-12-08", cached_only=True)              # late: stale but never spends
    assert len(s.calls) == 1
    c.daily_totals("2026-12-08", max_age_hours=6)               # main run: 7 h old -> re-pulled
    assert len(s.calls) == 2


def test_cached_h2h_reads_only_the_cache():
    from forecaster import market_live
    from forecaster.ingest import odds

    class Client:
        def __init__(self, ev):
            self.ev, self.calls = ev, []

        def event_odds(self, day, eid, markets, refresh=True, cached_only=False, max_age_hours=None):
            self.calls.append((markets, refresh, cached_only))
            if self.ev is None:
                raise odds.NotCached("x")
            return self.ev

    ev = {"bookmakers": [{"key": "b", "markets": [{"key": "h2h", "outcomes": [
        {"name": "Boston Celtics", "price": 1.80}, {"name": "San Antonio Spurs", "price": 2.10}]}]}]}
    c = Client(ev)
    p = market_live.cached_h2h(c, "2026-12-11", "e", "Boston Celtics", "San Antonio Spurs")
    assert abs(p - (1 / 1.8) / (1 / 1.8 + 1 / 2.1)) < 1e-9
    assert c.calls == [(("h2h",), False, True)]           # never a paid refresh
    assert market_live.cached_h2h(Client(None), "2026-12-11", "e", "Boston Celtics", "San Antonio Spurs") is None
