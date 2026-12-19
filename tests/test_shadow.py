import numpy as np
import pandas as pd

from forecaster import predict_v2 as pv
from forecaster.models import shadow


def _rows():
    return pd.DataFrame({"game_id": ["g"] * 4, "game": ["A @ B"] * 4, "tip_utc": ["2026-12-11T00:00:00Z"] * 4,
                         "question": ["Q1", "Q8", "Q9", "Q10"], "probability": [70, 40, 60, 51],
                         "p_model": [0.70, 0.40, 0.60, 0.51], "base_rate": [0.55, 0.54, 0.59, 0.51],
                         "mkt_props": [None, 0.60, 0.80, None], "method": ["m"] * 4})


def test_props_weight():
    assert shadow.props_weight(0.40, 0.60, 0.3) == 0.7 * 0.40 + 0.3 * 0.60
    assert shadow.props_weight(0.40, None, 0.7) == 0.40


def test_derived_shadows_only_on_their_questions_and_submissions_unchanged():
    base = pv.add_entries(_rows()).set_index("question")
    assert base.loc["Q8", "q8_w30"] == 46 and base.loc["Q8", "q8_w70"] == 54
    assert base.loc["Q1", "ina_b12"] == 73 and base.loc["Q1", "ina_b16"] == 80   # 73.4, 79.5; 1.4x gives 76.6
    assert pd.isna(base.loc["Q9", "q8_w30"]) and pd.isna(base.loc["Q8", "ina_b12"])
    assert base.loc["Q8", "probability"] == 50 and base.loc["Q1", "ina"] == 77    # live entries untouched


def test_q5_shift_logged_but_not_submitted():
    rows = _rows().iloc[:2].assign(question=["Q5", "Q1"], probability=[45, 45], p_model=[0.45, 0.45], mkt_props=None)
    out = pv.add_entries(rows).set_index("question")
    assert out.loc["Q5", "q5_shift"] == 57                  # logit(.45) + .5 -> 57.4
    assert pd.isna(out.loc["Q1", "q5_shift"])
    assert out.loc["Q5", "probability"] == 45 and out.loc["Q5", "ina"] == 45


def test_derived_shadows_idempotent():
    once = pv.add_entries(_rows())
    twice = pv.add_entries(once)
    for c in ("q8_w30", "q8_w70", "q5_shift", "ina_b12", "ina_b16"):
        assert once[c].equals(twice[c])


def test_roll_rate_uses_only_the_60_days_before():
    d = pd.date_range("2026-10-01", "2026-12-20")
    labels = pd.DataFrame({"game_date": np.repeat(d, 3), "q10": 0.0})
    labels.loc[labels["game_date"] >= "2026-12-13", "q10"] = 1.0        # slate day and later: must not leak
    labels.loc[labels["game_date"] < "2026-10-14", "q10"] = 1.0         # older than 60 days: excluded
    assert shadow.roll_rate(labels, "2026-12-13") == 0.0
    assert shadow.roll_rate(labels, "2026-12-13", min_games=10_000) is None
    assert shadow.roll60_value(labels, "2026-10-02", fallback=0.51) == 51


def test_hybrid_props_uses_sim_only_for_players_without_a_line():
    threes = pd.DataFrame({"player": ["Jayson Tatum"], "p5": [0.20]})
    sim = pd.DataFrame({"player_name": ["Jayson Tatum", "Derrick White"], "p5_sim": [0.50, 0.10]})
    assert np.isclose(shadow.hybrid_props(threes, sim), 1 - 0.8 * 0.9)
    assert shadow.hybrid_props(None, sim) is None
    assert np.isclose(shadow.hybrid_props(threes, None), 0.20)


def test_sim_player_p5():
    sims = {"home_players": pd.DataFrame({"player_name": ["A", "B"]}),
            "away_players": pd.DataFrame({"player_name": ["C"]}),
            "home": {"fg3m": np.array([[5, 0], [0, 6], [1, 1], [5, 0]])},
            "away": {"fg3m": np.array([[0], [0], [0], [7]])}}
    out = shadow.sim_player_p5(sims).set_index("player_name")["p5_sim"]
    assert out.to_dict() == {"A": 0.5, "B": 0.25, "C": 0.25}


def test_q9_hybrid_value_uses_sim_for_unlined_players():
    threes = pd.DataFrame({"player": ["A One"], "p5": [0.20]})
    sim = pd.DataFrame({"player_name": ["A One", "B Two"], "p5_sim": [0.90, 0.10]})   # A's sim value ignored
    hp, val = shadow.q9_hybrid_value(0.60, threes, sim)
    assert np.isclose(hp, 1 - 0.8 * 0.9)                    # 0.28
    assert val == 44                                         # mean(0.60, 0.28)
    assert shadow.q9_hybrid_value(0.60, threes.iloc[0:0], sim) == (None, None)


def test_q10_game_is_the_simulated_loser_share():
    from forecaster.models.simulator import outcomes
    g = {"pts_h": np.array([110, 90, 110]), "pts_a": np.array([100, 100, 100]), "both_lead_q4": np.zeros(3, bool),
         **{k: np.zeros(3) for k in ("tov_h", "tov_a", "pf_h", "pf_a", "q1_h", "q1_a")}}
    box = lambda pts: {"pts": np.array(pts)[:, None], "starter": np.ones((3, 1), bool),
                       **{k: np.zeros((3, 1), int) for k in ("fg3m", "reb", "ast", "stl", "blk")}}
    q10 = outcomes(g, box([40, 25, 10]), box([24, 40, 25]))["q10"]
    assert q10.tolist() == [False, True, True]              # the winner's 40 never counts; 25 does


def test_q10_game_logged_not_submitted():
    rows = _rows().assign(q10_game=[None, None, None, 63])
    out = pv.add_entries(rows).set_index("question")
    assert out.loc["Q10", "probability"] == 51 and out.loc["Q10", "ina"] == 51 and out.loc["Q10", "q10_game"] == 63
    md = "\n".join(pv.q10_shadow_lines(pv.add_entries(rows)))
    assert "NOT submitted" in md and "63" in md
    assert pv.q10_shadow_lines(_rows()) == []
