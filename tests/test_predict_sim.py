import pandas as pd
import pytest

from forecaster import predict_sim
from forecaster.models import calibrate


def test_final_prob_per_method():
    platt = calibrate.Calibrator("sim_platt", {"coef": [1.0], "intercept": 0.0})   # identity on logit
    assert predict_sim.final_prob(platt, 0.7, 0.4, 0.5) == pytest.approx(0.7, abs=1e-6)
    assert predict_sim.final_prob("base", 0.7, 0.4, 0.5) == 0.5
    assert predict_sim.final_prob("interim", 0.7, 0.4, 0.5) == 0.4
    assert predict_sim.final_prob("sim", 0.7, 0.4, 0.5) == 0.7
    stack = calibrate.Calibrator("stack", {"coef": [0.0, 1.0], "intercept": 0.0})  # = interim
    assert predict_sim.final_prob(stack, 0.7, 0.4, 0.5) == pytest.approx(0.4, abs=1e-6)


def test_hedge_keeps_share_of_distance():
    assert predict_sim.hedge(0.8, 0.5, 0.5) == pytest.approx(0.65)


def test_unsettled_keeps_only_open_statuses():
    flags = pd.DataFrame({"game": ["A @ B"] * 3, "team": ["B"] * 3, "player": ["x", "y", "z"],
                          "status": ["Questionable", "Out", "Doubtful"], "ppg": [20.0, 25.0, 15.0],
                          "mpg": [30.0, 34.0, 25.0], "flag": ["new absence"] * 3})
    assert predict_sim.unsettled_players(flags)["player"].tolist() == ["x", "z"]
    assert predict_sim.unsettled_players(None).empty


def test_render_md_has_entries_and_methods():
    rows = []
    for q in range(1, 11):
        rows.append({"game_id": "G", "game": "MIA @ IND", "tip_utc": "2026-12-08T00:00:00Z", "status": "scheduled",
                     "neutral": False, "question": f"Q{q}", "question_text": f"text {q}", "probability": 50 + q,
                     "hedged": 50, "method": "sim_platt", "sim_raw": 0.5, "interim": 0.5, "base_rate": 0.5})
    md = predict_sim.render_md(pd.DataFrame(rows), "2026-12-07", "2026-12-07 18:30", pd.DataFrame(), 0.5)
    assert "Bot entry" in md and "Hand entry" in md and "sim_platt" in md and "| MIA @ IND | 51 |" in md
    assert "should hold" in md
