"""Ingest tests on a real game: BOS @ DET, 2026-10-20 (0022600001), DET won 121-113.

Fixtures are the raw nba_api responses (gzipped) for that game, so no network is used.
"""

import datetime as dt
import gzip
import json
from pathlib import Path

import pytest

from forecaster.ingest import parse
from forecaster.ingest.db import connect
from forecaster.ingest.games import compute_rest_days, current_season, write_game
from forecaster.ingest.validate import run_checks

FIX = Path(__file__).parent / "fixtures"
GID = "0022600001"
DET, BOS = 1610612765, 1610612738


def load(name):
    with gzip.open(FIX / name, "rt", encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture(scope="module")
def raw():
    return {"box": load(f"{GID}_box.json.gz"), "summary": load(f"{GID}_sum.json.gz"),
            "pbp": load(f"{GID}_pbp.json.gz")}


@pytest.fixture
def con(tmp_path):
    c = connect(tmp_path / "test.duckdb")
    yield c
    c.close()


def test_helpers():
    assert parse.parse_minutes("33:15") == pytest.approx(33.25)
    assert parse.parse_minutes("PT10M30.00S") == pytest.approx(10.5)
    assert parse.parse_minutes("") == 0.0
    assert parse.parse_clock("PT11M32.00S") == 692.0
    assert parse.season_from_game_id(GID) == "2026-27"
    assert current_season(dt.date(2026, 12, 7)) == "2026-27"
    assert current_season(dt.date(2027, 3, 1)) == "2026-27"


def test_gamelog_home_away():
    games = parse.parse_gamelog(load("gamelog_2026-27_head.json.gz"), "2026-27")
    g = next(g for g in games if g["game_id"] == GID)
    assert (g["home_tricode"], g["away_tricode"]) == ("DET", "BOS")
    assert (g["home_pts"], g["away_pts"], g["n_ot"]) == (121, 113, 0)
    assert (g["home_tov"], g["away_tov"]) == (17, 14)
    assert g["game_date"] == "2026-10-20"


def test_player_box(raw):
    rows = parse.parse_player_box(raw["box"])
    det = [r for r in rows if r["team_id"] == DET]
    assert sum(r["starter"] for r in det) == 5
    assert sum(r["dnp"] for r in det) == 3  # three DNP - Coach's Decision
    ausar = next(r for r in rows if r["player_id"] == 1641709)
    assert ausar["starter"] and ausar["minutes"] == pytest.approx(33.25)
    assert (ausar["pts"], ausar["reb"], ausar["ast"]) == (11, 11, 5)


def test_team_box(raw):
    players = parse.parse_player_box(raw["box"])
    teams = {t["team_id"]: t for t in parse.parse_team_box(raw["box"], raw["summary"], players)}
    det = teams[DET]
    assert det["is_home"] and det["pts"] == 121
    assert (det["q1_pts"], det["q2_pts"], det["q3_pts"], det["q4_pts"], det["ot_pts"]) == (27, 18, 37, 39, 0)
    assert (det["starter_pts"], det["bench_pts"]) == (82, 39)
    assert det["tov"] == 17 and det["pf"] == 22
    assert teams[BOS]["q1_pts"] == 28


def test_meta(raw):
    meta = parse.parse_game_meta(raw["summary"])
    assert meta["attendance"] == 20178 and meta["lead_changes"] == 16 and meta["times_tied"] == 8
    refs = {o["name"] for o in parse.parse_officials(raw["summary"])}
    assert refs == {"Ed Malloy", "Kevin Scott", "Aaron Smith"}
    assert any(i["name"] == "Taurean Prince" for i in parse.parse_inactives(raw["summary"]))


def test_pbp_and_quarter_states(raw):
    rows = parse.parse_pbp(raw["pbp"])
    assert (rows[-1]["score_home"], rows[-1]["score_away"]) == (121, 113)
    qs = {q["period"]: q for q in parse.quarter_states(rows)}
    q4 = qs[4]
    assert (q4["home_start"], q4["away_start"]) == (82, 88)
    assert (q4["home_end"], q4["away_end"]) == (121, 113)
    assert q4["home_led"] and q4["away_led"]  # BOS led entering Q4, DET won
    assert q4["away_max_lead"] >= 6 and q4["home_max_lead"] >= 8


def test_quarter_states_tie_is_not_lead():
    rows = [
        {"game_id": "x", "period": 1, "score_home": 0, "score_away": 0},
        {"game_id": "x", "period": 1, "score_home": 2, "score_away": 2},
    ]
    q = parse.quarter_states(rows)[0]
    assert not q["home_led"] and not q["away_led"]
    assert q["home_max_lead"] == q["away_max_lead"] == 0


def test_write_game_validates_and_is_idempotent(con, raw):
    games = parse.parse_gamelog(load("gamelog_2026-27_head.json.gz"), "2026-27")
    g = next(g for g in games if g["game_id"] == GID)
    cols = list(g.keys())
    con.execute(f"INSERT INTO games ({', '.join(cols)}) VALUES ({', '.join('?' for _ in cols)})",
                [g[c] for c in cols])
    groups = ["player_box", "team_box", "game_meta", "pbp"]
    write_game(con, GID, groups, raw)
    write_game(con, GID, groups, raw)  # re-run replaces, doesn't duplicate
    assert con.execute("SELECT count(*) FROM team_box").fetchone()[0] == 2
    assert con.execute("SELECT count(*) FROM ingest_log").fetchone()[0] == 4
    assert all(not rows for rows in run_checks(con).values())


def test_rest_days(con):
    rows = [
        ("A1", "2026-10-20", 1, 2), ("A2", "2026-10-21", 3, 1),  # team 1 back-to-back
        ("A3", "2026-10-24", 1, 2),                              # team 1: 2 days rest
    ]
    for gid, d, h, a in rows:
        con.execute("INSERT INTO games (game_id, game_date, season, home_team_id, away_team_id) "
                    "VALUES (?, ?, '2026-27', ?, ?)", [gid, d, h, a])
    compute_rest_days(con)
    got = {r[0]: r[1:] for r in con.execute(
        "SELECT game_id, home_rest_days, away_rest_days, home_b2b, away_b2b FROM games").fetchall()}
    assert got["A1"] == (None, None, None, None)
    assert got["A2"] == (None, 0, None, True)
    assert got["A3"] == (2, 3, False, False)


def test_empty_summary_fallback_matches_real_summary(raw):
    """Some games (e.g. 0022500259) return an all-null summary; pbp must reproduce it."""
    empty = {"boxScoreSummary": {"gameId": None, "homeTeam": None, "awayTeam": None}}
    assert parse.summary_is_empty(empty) and not parse.summary_is_empty(raw["summary"])
    players = parse.parse_player_box(raw["box"])
    pbp_rows = parse.parse_pbp(raw["pbp"])
    real = parse.parse_team_box(raw["box"], raw["summary"], players)
    tov_from_gamelog = {DET: 17, BOS: 14}  # LeagueGameLog TOV for this game
    fallback = parse.parse_team_box(raw["box"], empty, players, pbp_rows, tov_from_gamelog)
    assert fallback == real
    with pytest.raises(ValueError):
        parse.parse_team_box(raw["box"], empty, players, pbp_rows)  # no tov source
    b = raw["box"]["boxScoreTraditional"]
    from_pbp = parse.period_scores_from_pbp(pbp_rows, b["homeTeamId"], b["awayTeamId"])
    key = lambda r: (r["team_id"], r["period"])
    assert sorted(from_pbp, key=key) == sorted(parse.parse_period_scores(raw["summary"]), key=key)


def test_stale_score_after_buzzer_beater_is_ignored():
    """0022301202: a replay event logged after the winning three still carries the old score."""
    acts = [
        {"actionId": 1, "actionNumber": 1, "period": 4, "clock": "PT00M04.30S", "actionType": "Turnover",
         "scoreHome": "119", "scoreAway": "112"},
        {"actionId": 2, "actionNumber": 2, "period": 4, "clock": "PT00M00.00S", "actionType": "period",
         "scoreHome": "119", "scoreAway": "112"},
        {"actionId": 3, "actionNumber": 3, "period": 4, "clock": "PT00M00.30S", "actionType": "Made Shot",
         "scoreHome": "122", "scoreAway": "112"},
        {"actionId": 4, "actionNumber": 4, "period": 4, "clock": "PT00M00.00S", "actionType": "Instant Replay",
         "scoreHome": "119", "scoreAway": "112"},
    ]
    rows = parse.parse_pbp({"game": {"gameId": "X", "actions": acts}})
    assert (rows[-1]["score_home"], rows[-1]["score_away"]) == (122, 112)
    assert parse.quarter_states(rows)[-1]["home_end"] == 122


def test_overturned_basket_is_corrected_by_next_score():
    acts = [
        {"actionId": 1, "actionNumber": 1, "period": 1, "clock": "PT05M00.00S", "actionType": "Made Shot",
         "scoreHome": "12", "scoreAway": "10"},
        {"actionId": 2, "actionNumber": 2, "period": 1, "clock": "PT04M40.00S", "actionType": "Made Shot",
         "scoreHome": "12", "scoreAway": "12"},   # later: replay overturns home's last basket
        {"actionId": 3, "actionNumber": 3, "period": 1, "clock": "PT04M30.00S", "actionType": "Free Throw",
         "scoreHome": "11", "scoreAway": "12"},
    ]
    rows = parse.parse_pbp({"game": {"gameId": "X", "actions": acts}})
    assert (rows[-1]["score_home"], rows[-1]["score_away"]) == (11, 12)
