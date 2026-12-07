"""Phase 3 feature tests on a small synthetic league (4 teams, 24 game dates, random box scores)."""

from datetime import date, timedelta

import numpy as np
import pandas as pd
import pytest

from forecaster.features.build import LeakageError, _check, build_features_table, features_for_matchups
from forecaster.features.team import compute_team_features
from forecaster.ingest.db import connect

TEAMS = [1, 2, 3, 4]
START = date(2026, 10, 20)


def _insert(con, table, rows):
    cols = list(rows[0].keys())
    con.executemany(f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join('?' for _ in cols)})",
                    [[r[c] for c in cols] for r in rows])


def _write_box(con, gid, home, away, rng):
    team_rows, player_rows = [], []
    for tid, is_home in ((home, True), (away, False)):
        q = rng.integers(20, 36, size=4).tolist()
        bench = int(rng.integers(20, 50))
        team_rows.append(dict(game_id=gid, team_id=tid, is_home=is_home, pts=sum(q),
                              tov=int(rng.integers(8, 22)), tov_team=0, pf=int(rng.integers(15, 28)),
                              fga=int(rng.integers(80, 95)), fta=int(rng.integers(12, 32)),
                              oreb=int(rng.integers(6, 16)), q1_pts=q[0], q2_pts=q[1], q3_pts=q[2],
                              q4_pts=q[3], ot_pts=0, starter_pts=sum(q) - bench, bench_pts=bench))
        for k in range(2):
            pid = tid * 100 + k
            player_rows.append(dict(game_id=gid, team_id=tid, player_id=pid, player_name=f"p{pid}",
                                    starter=k == 0, dnp=False, minutes=30.0,
                                    pts=int(rng.integers(5, 40)), reb=int(rng.integers(0, 15)),
                                    ast=int(rng.integers(0, 12)), stl=1, blk=1, tov=2, pf=3,
                                    fgm=8, fga=16, fg3m=int(rng.integers(0, 8)), fg3a=9, ftm=3, fta=4))
    _insert(con, "team_box", team_rows)
    _insert(con, "player_box", player_rows)
    return team_rows


@pytest.fixture
def league(tmp_path):
    """Every date: two games (rotating pairings). Day 10 is skipped so rest days vary."""
    rng = np.random.default_rng(7)
    con = connect(tmp_path / "league.duckdb")
    pairings = [((1, 2), (3, 4)), ((1, 3), (2, 4)), ((1, 4), (2, 3))]
    games, n = [], 0
    for d in range(25):
        if d == 10:
            continue
        for home, away in pairings[d % 3]:
            if d % 2:
                home, away = away, home
            n += 1
            gid = f"00226{n:05d}"
            tb = _write_box(con, gid, home, away, rng)
            games.append(dict(game_id=gid, game_date=START + timedelta(days=d), season="2026-27",
                              home_team_id=home, away_team_id=away, home_pts=tb[0]["pts"],
                              away_pts=tb[1]["pts"], n_ot=0))
    _insert(con, "games", games)
    yield con
    con.close()


def _games_on(con, d):
    return [r[0] for r in con.execute("SELECT game_id FROM games WHERE game_date = ?", [d]).fetchall()]


def test_no_feature_uses_data_on_or_after_game_date(league):
    """Leakage test: scrambling every box score on/after date D must not change features of games on D."""
    cutoff = START + timedelta(days=15)
    before = compute_team_features(league).set_index("game_id")
    league.execute("""UPDATE team_box SET pts = pts + 50, tov = tov + 9, pf = pf + 9, bench_pts = 0,
                      q1_pts = 99, fga = fga + 20 WHERE game_id IN
                      (SELECT game_id FROM games WHERE game_date >= ?)""", [cutoff])
    league.execute("""UPDATE player_box SET pts = 60, fg3m = 12 WHERE game_id IN
                      (SELECT game_id FROM games WHERE game_date >= ?)""", [cutoff])
    after = compute_team_features(league).set_index("game_id")
    on_or_before = [g for g in before.index if before.loc[g, "game_date"] <= pd.Timestamp(cutoff)]
    pd.testing.assert_frame_equal(before.loc[on_or_before], after.loc[on_or_before])
    later = [g for g in before.index if before.loc[g, "game_date"] > pd.Timestamp(cutoff)]
    assert not before.loc[later, "h_pts_std"].equals(after.loc[later, "h_pts_std"])  # sanity: test has teeth


def test_last_date_strictly_before_game_date(league):
    f = compute_team_features(league)
    assert (pd.to_datetime(f["h_last_date"].dropna()) < f.loc[f["h_last_date"].notna(), "game_date"]).all()
    assert (pd.to_datetime(f["a_last_date"].dropna()) < f.loc[f["a_last_date"].notna(), "game_date"]).all()
    first = f.sort_values("game_date").iloc[0]
    assert first["h_gp"] == 0 and pd.isna(first["h_pts_std"])  # opening game has no history


def test_leakage_guard_raises(league):
    f = compute_team_features(league)
    f.loc[f.index[-1], "h_last_date"] = f.loc[f.index[-1], "game_date"]
    with pytest.raises(LeakageError):
        _check(f)


def test_values_match_brute_force(league):
    f = compute_team_features(league).set_index("game_id")
    gid = _games_on(league, START + timedelta(days=20))[0]
    row = f.loc[gid]
    tid, gdate = int(row["home_team_id"]), row["game_date"].date()
    prior = league.execute("""
        SELECT t.pts, t.tov, t.pf, t.bench_pts, t.q1_pts, o.pts AS opp_pts,
               0.5 * ((t.fga + 0.44 * t.fta - t.oreb + t.tov) + (o.fga + 0.44 * o.fta - o.oreb + o.tov)) AS poss
        FROM team_box t JOIN team_box o ON o.game_id = t.game_id AND o.team_id <> t.team_id
        JOIN games g ON g.game_id = t.game_id
        WHERE t.team_id = ? AND g.game_date < ? ORDER BY g.game_date""", [tid, gdate]).fetchdf()
    assert row["h_gp"] == len(prior)
    assert row["h_pts_std"] == pytest.approx(prior["pts"].mean())
    assert row["h_bench_pts_l10"] == pytest.approx(prior["bench_pts"].tail(10).mean())
    assert row["h_q1_pts_std"] == pytest.approx(prior["q1_pts"].mean())
    assert row["h_off_rtg_std"] == pytest.approx(100 * prior["pts"].sum() / prior["poss"].sum())
    assert row["h_def_rtg_l10"] == pytest.approx(100 * prior["opp_pts"].tail(10).sum() / prior["poss"].tail(10).sum())
    assert row["h_tov_pct_std"] == pytest.approx(100 * prior["tov"].sum() / prior["poss"].sum())
    assert row["h_pace_std"] == pytest.approx(prior["poss"].mean())  # no OT: poss per 48 = poss per game
    assert row["h_pf48_std"] == pytest.approx(prior["pf"].mean())


def test_rest_days_and_b2b(league):
    f = compute_team_features(league).set_index("game_id")
    assert f.loc[_games_on(league, START + timedelta(days=5)), ["h_rest_days", "a_rest_days"]].eq(0).all().all()
    assert f.loc[_games_on(league, START + timedelta(days=5)), "h_b2b"].eq(1).all()
    assert f.loc[_games_on(league, START + timedelta(days=11)), "h_rest_days"].eq(1).all()  # day 10 skipped


def test_upcoming_matchup_equals_played_game_features(league):
    """Features for a game treated as upcoming (box score removed) equal its features as a played game."""
    full = compute_team_features(league).set_index("game_id")
    last_day = START + timedelta(days=24)
    ids = _games_on(league, last_day)
    ph = ",".join("?" * len(ids))
    league.execute(f"DELETE FROM team_box WHERE game_id IN ({ph})", ids)
    league.execute(f"DELETE FROM player_box WHERE game_id IN ({ph})", ids)
    up = league.execute(f"SELECT game_id, game_date, season, home_team_id, away_team_id FROM games "
                        f"WHERE game_id IN ({ph})", ids).fetchdf()
    league.execute(f"DELETE FROM games WHERE game_id IN ({ph})", ids)  # not yet in the schedule table either
    got = features_for_matchups(league, up).set_index("game_id")
    pd.testing.assert_frame_equal(got.sort_index(), full.loc[ids].sort_index(), check_dtype=False)


def test_build_features_table(league):
    assert build_features_table(league) == league.execute("SELECT COUNT(*) FROM games").fetchone()[0]
    cols = {r[0] for r in league.execute("DESCRIBE features").fetchall()}
    for c in ["h_off_rtg_l10", "a_def_rtg_std", "h_pace_std", "h_bench_pts_std", "a_opp_tov_pct_l10",
              "h_pf48_std", "a_opp_fta_rate_std", "h_q1_pts_l10", "a_opp_q1_pts_std", "h_rest_days", "a_b2b"]:
        assert c in cols
