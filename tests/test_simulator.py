"""Simulator properties on synthetic teams (no database needed)."""

import numpy as np
import pandas as pd
import pytest

from forecaster.models import simulator
from forecaster.models.simulator import SimParams, TeamInput, _State

QS = [f"q{i}" for i in range(1, 11)]


def roster(star_pts=0.6, n=10, prefix=0):
    mins = [36, 34, 32, 30, 28, 22, 20, 16, 12, 10][:n]
    rows = []
    for i, m in enumerate(mins):
        rows.append({"player_id": prefix + i, "player_name": f"P{prefix + i}", "p_play": 1.0, "min_mean": float(m),
                     "p_start": 1.0 if i < 5 else 0.0, "base_share": m / 240,
                     "pts": star_pts if i == 0 else 0.45, "fg3m": 0.06, "reb": 0.18, "ast": 0.1,
                     "stl": 0.03, "blk": 0.02})
    return pd.DataFrame(rows)


def team(e=1.12, prefix=0, **kw):
    return TeamInput(pts_per_poss=e, fg3m_per_poss=0.13, tov=14.0, pf=19.0, players=roster(prefix=prefix, **kw))


@pytest.fixture(scope="module")
def even():
    return simulator.run(team(), team(prefix=100), poss=99.0, n=20_000, seed=1, return_sims=True)


def test_probabilities_in_range_and_deterministic(even):
    probs, _ = even
    again = simulator.run(team(), team(prefix=100), poss=99.0, n=20_000, seed=1)
    assert set(probs) == set(QS)
    assert all(0 <= p <= 1 for p in probs.values())
    assert probs == again


def test_even_matchup_home_edge_and_ties_below_half(even):
    probs, _ = even
    assert 0.5 < probs["q1"] < 0.62          # only the home advantage separates them
    # identical teams: tie mass pushes Q4/Q5 (tie = No) below 50%
    assert probs["q4"] < 0.5 and probs["q5"] < 0.5


def test_player_points_add_up_to_team_score(even):
    _, sims = even
    g = sims["game"]
    assert np.array_equal(sims["home"]["pts"].sum(1), g["pts_h"])
    assert np.array_equal(sims["away"]["fg3m"].sum(1), g["fg3m_a"])
    assert (sims["home"]["starter"].sum(1) == 5).all()


def test_no_ties_and_realistic_scoring(even):
    _, sims = even
    g = sims["game"]
    assert (g["pts_h"] != g["pts_a"]).all()
    assert 0.025 < (g["n_ot"] > 0).mean() < 0.10
    total = g["pts_h"] + g["pts_a"]
    assert 210 < total.mean() < 235
    assert 10 < np.std(g["pts_h"] - g["pts_a"]) < 18


def test_stronger_home_team_wins_more():
    weak = simulator.run(team(1.08), team(1.14, prefix=100), poss=99.0, n=5000, seed=2)
    strong = simulator.run(team(1.16), team(1.08, prefix=100), poss=99.0, n=5000, seed=2)
    assert strong["q1"] > 0.7 and weak["q1"] < 0.4
    # lopsided games have fewer lead changes in Q4
    assert strong["q6"] < simulator.run(team(), team(prefix=100), poss=99.0, n=5000, seed=2)["q6"]


def test_expected_margin_matches_inputs_despite_rubber_band():
    _, sims = simulator.run(team(1.15), team(1.10, prefix=100), poss=99.0, prm=SimParams(hca_pts=0.0),
                            n=20_000, seed=6, return_sims=True)
    g = sims["game"]
    margin = (g["pts_h"] - g["pts_a"])[g["n_ot"] == 0].mean()
    assert abs(margin - 0.05 * 99) < 0.6


def test_star_raises_30_point_chance():
    base = simulator.run(team(), team(prefix=100), poss=99.0, n=5000, seed=3)
    star = simulator.run(team(star_pts=0.95), team(prefix=100), poss=99.0, n=5000, seed=3)
    assert star["q8"] > base["q8"] + 0.1


def test_absent_player_never_scores():
    h = team()
    h.players.loc[0, "p_play"] = 0.0
    _, sims = simulator.run(h, team(prefix=100), poss=99.0, n=2000, seed=4, return_sims=True)
    assert sims["home"]["pts"][:, 0].max() == 0


def test_q4_lead_tracking_counts_start_and_ignores_ties():
    n = 4
    z = np.zeros(n)
    st = _State(n, z, z, z, z, SimParams(), np.random.default_rng(0))
    st.pts["h"][:] = [3, 2, 0, 0]
    st.pts["a"][:] = [0, 0, 0, 2]
    st.begin_q4()                       # start of Q4: home leads rows 0-1, tie row 2, away leads row 3
    st.pts["h"][:] = [3, 2, 0, 5]
    st.pts["a"][:] = [6, 2, 0, 2]       # row 0: away goes ahead; row 1: tied; row 3: home goes ahead
    st.track(np.array([True, True, True, True]))
    assert (st.home_led & st.away_led).tolist() == [True, False, False, True]


def test_inactive_games_are_not_tracked():
    z = np.zeros(2)
    st = _State(2, z, z, z, z, SimParams(), np.random.default_rng(0))
    st.begin_q4()
    st.pts["h"][:] = [2, 2]
    st.track(np.array([True, False]))
    assert st.home_led.tolist() == [True, False]


def test_params_roundtrip(tmp_path):
    p = SimParams(sigma_eff=0.07, nb_k={"reb": 5.0, "ast": 3.0, "stl": 2.0, "blk": 1.0})
    p.save(tmp_path / "p.json")
    assert SimParams.load(tmp_path / "p.json") == p


def test_speed():
    import time

    t = time.perf_counter()
    simulator.run(team(), team(prefix=100), poss=99.0, n=20_000, seed=5)
    assert time.perf_counter() - t < 10
