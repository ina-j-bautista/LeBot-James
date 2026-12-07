"""Label tests.

Real game: BOS @ DET, 2026-10-20 (0022600001), DET won 121-113, regulation. Hand-check
against the official box score:
  Q1 Yes  DET (home) won
  Q2 Yes  Ausar Thompson 11 pts/11 reb, Jayson Tatum 13 pts/11 ast
  Q3 No   bench DET 39 vs BOS 41
  Q4 Yes  TOV DET 17 vs BOS 14
  Q5 No   PF DET 22 vs BOS 26
  Q6 Yes  BOS led 88-82 entering Q4; DET led by up to 13
  Q7 Yes  Q1 DET 27, BOS 28
  Q8 Yes  Paul George 38
  Q9 Yes  Paul George 7 threes (Robinson, J. Green 5)
  Q10 Yes BOS lost, George 38
Synthetic games cover the No branches and tie rules.
"""

import pytest

from forecaster.labels import questions as Q
from forecaster.labels.build import build_labels, load_game

GID = "0022600001"


@pytest.fixture
def g(game_db):
    return load_game(game_db, GID)


# ---------- real game, one test per question ----------

def test_q1_real(g):
    assert Q.q1_home_win(g) == 1


def test_q2_real(g):
    assert Q.count_double_doubles(g) == 2
    assert Q.q2_two_double_doubles(g) == 1


def test_q3_real(g):
    assert (g.home["bench_pts"], g.away["bench_pts"]) == (39, 41)
    assert Q.q3_home_bench_more(g) == 0


def test_q4_real(g):
    assert (g.home["tov"], g.away["tov"]) == (17, 14)
    assert Q.q4_home_more_tov(g) == 1


def test_q5_real(g):
    assert (g.home["pf"], g.away["pf"]) == (22, 26)
    assert Q.q5_home_more_fouls(g) == 0


def test_q6_real(g):
    assert Q.q6_both_lead_q4(g) == 1


def test_q7_real(g):
    assert Q.q7_both_25_q1(g) == 1


def test_q8_real(g):
    assert Q.q8_any_30(g) == 1


def test_q9_real(g):
    assert Q.q9_any_5_threes(g) == 1


def test_q10_real(g):
    assert Q.q10_loser_25(g) == 1


def test_build_labels_table(game_db):
    assert build_labels(game_db) == 1
    row = game_db.execute("SELECT n_double_doubles, q1, q2, q3, q4, q5, q6, q7, q8, q9, q10 "
                          "FROM labels").fetchone()
    assert row == (2, 1, 1, 0, 1, 0, 1, 1, 1, 1, 1)
    assert build_labels(game_db) == 1  # rebuild is idempotent


# ---------- synthetic edge cases ----------

BASE_PLAYER = {"team_id": 1, "pts": 10, "reb": 3, "ast": 3, "stl": 0, "blk": 0, "fg3m": 0}
_DEFAULT = object()
Q4_OK = {"home_end": 100, "away_end": 100}  # matches the default regulation score


def make(game_=None, home=None, away=None, players=None, q4=_DEFAULT):
    """A small synthetic game (home team 1 beats away team 2, all team stats equal)."""
    team = {"bench_pts": 30, "tov": 12, "pf": 20, "q1_pts": 25, "q2_pts": 25, "q3_pts": 25, "q4_pts": 25}
    return Q.GameData(
        game=game_ or {"game_id": "X", "home_team_id": 1, "away_team_id": 2,
                       "home_pts": 100, "away_pts": 90},
        home=team | (home or {}),
        away=team | (away or {}),
        players=players if players is not None else [dict(BASE_PLAYER), dict(BASE_PLAYER, team_id=2)],
        q4=Q4_OK | {"home_led": True, "away_led": False} if q4 is _DEFAULT else q4,
    )


def test_ties_are_no():
    g = make()  # bench, tov, pf all equal
    assert Q.q3_home_bench_more(g) == 0
    assert Q.q4_home_more_tov(g) == 0
    assert Q.q5_home_more_fouls(g) == 0


def test_strictly_more_is_yes():
    g = make(home={"bench_pts": 31, "tov": 13, "pf": 21})
    assert (Q.q3_home_bench_more(g), Q.q4_home_more_tov(g), Q.q5_home_more_fouls(g)) == (1, 1, 1)


def test_q1_away_win():
    g = make(game_={"game_id": "X", "home_team_id": 1, "away_team_id": 2, "home_pts": 99, "away_pts": 101})
    assert Q.q1_home_win(g) == 0


def test_q2_needs_two_players_and_two_categories():
    dd = {"team_id": 1, "pts": 10, "reb": 10, "ast": 0, "stl": 0, "blk": 0, "fg3m": 0}
    single = {"team_id": 2, "pts": 30, "reb": 9, "ast": 9, "stl": 0, "blk": 0, "fg3m": 0}
    assert Q.q2_two_double_doubles(make(players=[dd, single])) == 0
    stl_blk = {"team_id": 2, "pts": 2, "reb": 0, "ast": 0, "stl": 10, "blk": 10, "fg3m": 0}
    assert Q.q2_two_double_doubles(make(players=[dd, stl_blk])) == 1  # STL/BLK count, both teams


def test_q6_rules():
    assert Q.q6_both_lead_q4(make(q4=Q4_OK | {"home_led": True, "away_led": False})) == 0
    assert Q.q6_both_lead_q4(make(q4=Q4_OK | {"home_led": True, "away_led": True})) == 1
    assert Q.q6_both_lead_q4(make(q4=None)) is None


def test_q7_threshold():
    assert Q.q7_both_25_q1(make(away={"q1_pts": 24})) == 0
    assert Q.q7_both_25_q1(make(home={"q1_pts": 25}, away={"q1_pts": 25})) == 1


def test_q8_q9_thresholds():
    p = {"team_id": 2, "pts": 29, "reb": 0, "ast": 0, "stl": 0, "blk": 0, "fg3m": 4}
    assert (Q.q8_any_30(make(players=[p])), Q.q9_any_5_threes(make(players=[p]))) == (0, 0)
    p2 = dict(p, pts=30, fg3m=5)
    assert (Q.q8_any_30(make(players=[p2])), Q.q9_any_5_threes(make(players=[p2]))) == (1, 1)


def test_q10_uses_losing_team_only():
    winner_star = {"team_id": 1, "pts": 40, "reb": 0, "ast": 0, "stl": 0, "blk": 0, "fg3m": 0}
    loser = {"team_id": 2, "pts": 24, "reb": 0, "ast": 0, "stl": 0, "blk": 0, "fg3m": 0}
    assert Q.q10_loser_25(make(players=[winner_star, loser])) == 0  # home (team 1) won
    assert Q.q10_loser_25(make(players=[winner_star, dict(loser, pts=25)])) == 1
    away_win = {"game_id": "X", "home_team_id": 1, "away_team_id": 2, "home_pts": 90, "away_pts": 95}
    assert Q.q10_loser_25(make(game_=away_win, players=[winner_star, loser])) == 1  # team 1 lost


def test_q6_null_when_pbp_does_not_reach_regulation_score():
    team = {"bench_pts": 30, "tov": 12, "pf": 20, "q1_pts": 25, "q2_pts": 25, "q3_pts": 25, "q4_pts": 25}
    ok = {"home_led": True, "away_led": True, "home_end": 100, "away_end": 100}
    assert Q.q6_both_lead_q4(make(home=team, away=team, q4=ok)) == 1
    broken = dict(ok, home_end=60, away_end=55)  # pbp stops scoring at halftime (0022500232)
    assert Q.q6_both_lead_q4(make(home=team, away=team, q4=broken)) is None
