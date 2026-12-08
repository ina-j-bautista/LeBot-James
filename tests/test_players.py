"""Player projections on synthetic game logs, plus the leakage guard on the real fixture game."""

import numpy as np
import pandas as pd
import pytest

from forecaster.models import players

SEASON = "2026-27"


def log(n_games=10, team=1, absent=None, extra=None):
    """8-man rotation over n_games; `absent` = {player_id: set of game indexes he missed}."""
    absent = absent or {}
    mins = {1: 36, 2: 34, 3: 30, 4: 28, 5: 26, 6: 22, 7: 18, 8: 12}
    rows = []
    for i in range(n_games):
        gid = f"G{team}{i:02d}"
        date = pd.Timestamp("2026-11-01") + pd.Timedelta(days=int(2 * i))
        for pid, m in mins.items():
            out = i in absent.get(pid, set())
            rows.append({"game_id": gid, "game_date": date, "season": SEASON, "team_id": team,
                         "player_id": pid + 100 * team, "player_name": f"Player {pid + 100 * team}",
                         "starter": pid <= 5 and not out, "dnp": out, "minutes": 0.0 if out else float(m),
                         "pts": 0 if out else (30 if pid == 1 else 10), "fg3m": 0 if out else 2,
                         "reb": 0 if out else 5, "ast": 0 if out else 3, "stl": 0 if out else 1,
                         "blk": 0 if out else 1})
    df = pd.DataFrame(rows)
    return pd.concat([df, extra]) if extra is not None else df


def test_regular_rotation_projection():
    p = players.project_team(log(), 1, SEASON).set_index("player_id")
    assert len(p) == 8
    assert p.loc[101, "p_play"] == pytest.approx(1.0)
    assert p.loc[101, "min_mean"] == pytest.approx(36.0)
    assert p.loc[101, "p_start"] == 1.0 and p.loc[108, "p_start"] == 0.0
    # star's rate shrinks toward the league average but stays well above teammates
    assert p.loc[102, "pts"] < p.loc[101, "pts"] < 30 / 36


def test_recent_absence_lowers_p_play_and_report_overrides():
    pg = log(absent={1: {7, 8, 9}})           # star missed the last 3 games
    p = players.project_team(pg, 1, SEASON).set_index("player_id")
    assert p.loc[101, "p_play"] < 0.6
    assert p.loc[101, "min_mean"] == pytest.approx(36.0)   # minutes when he does play
    back = players.project_team(pg, 1, SEASON, injuries={"Player 101": "Available"}).set_index("player_id")
    assert back.loc[101, "p_play"] == 1.0
    out = players.project_team(log(), 1, SEASON, injuries={"Player 101": "Out"}).set_index("player_id")
    assert out.loc[101, "p_play"] == 0.0


def test_availability_shift_sign():
    base = players.project_team(log(), 1, SEASON)
    assert abs(players.availability_shift(base)) < 1e-6         # nothing changed vs the recent stats
    out = players.project_team(log(), 1, SEASON, injuries={"Player 101": "Out"})
    assert players.availability_shift(out) < -1                  # star out: team worse
    returning = players.project_team(log(absent={1: {7, 8, 9}}), 1, SEASON, injuries={"Player 101": "Available"})
    assert players.availability_shift(returning) > 0             # star back: better than recent stats


def test_traded_player_counts_for_new_team_only():
    other = log(team=2)
    moved = log(n_games=3, team=2).query("player_id == 201").assign(
        team_id=1, game_id=lambda d: d["game_id"] + "x", game_date=lambda d: d["game_date"] + pd.Timedelta(days=30))
    pg = pd.concat([log(), other, moved])
    assert 201 in set(players.project_team(pg, 1, SEASON)["player_id"])
    assert 201 not in set(players.project_team(pg, 2, SEASON)["player_id"])


def test_previous_season_informs_rates():
    prev = log().assign(season="2025-26", pts=lambda d: np.where(d["player_id"] == 101, 40, d["pts"]),
                        game_id=lambda d: "P" + d["game_id"])
    p_with = players.project_team(pd.concat([log(), prev]), 1, SEASON).set_index("player_id")
    p_without = players.project_team(log(), 1, SEASON).set_index("player_id")
    assert p_with.loc[101, "pts"] > p_without.loc[101, "pts"]


def test_threes_never_exceed_points():
    p = players.project_team(log(), 1, SEASON)
    assert (3 * p["fg3m"] <= p["pts"] + 1e-12).all()


def test_load_player_games_excludes_game_day(game_db):
    """Leakage guard: projections for a date only see games strictly before it."""
    assert players.load_player_games(game_db, "2026-10-20", SEASON).empty
    assert len(players.load_player_games(game_db, "2026-10-21", SEASON)) > 0


def test_prev_season():
    assert players.prev_season("2026-27") == "2025-26"
    assert players.prev_season("2000-01") == "1999-00"
