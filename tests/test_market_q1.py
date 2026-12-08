"""Q1-vs-market helpers on synthetic data."""

import numpy as np
import pandas as pd
import pytest

from forecaster.evaluate import market_q1 as mq


def test_join_market_accepts_one_day_gap_and_picks_nearest():
    games = pd.DataFrame({"game_id": ["g1", "g2"], "game_date": ["2026-01-10", "2026-01-12"],
                          "home_team_id": [1, 1], "away_team_id": [2, 3]})
    mkt = pd.DataFrame({"date": pd.to_datetime(["2026-01-11", "2026-03-01", "2026-01-15"]),
                        "home_team_id": [1, 1, 1], "away_team_id": [2, 2, 3], "p_mkt": [0.6, 0.4, 0.5],
                        "home_won": [1, 0, 1]})
    j = mq.join_market(games, mkt)
    assert list(j["game_id"]) == ["g1"] and j["p_mkt"].item() == 0.6     # g2's line is 3 days off


def test_calibration_slope_recovers_compression():
    rng = np.random.default_rng(0)
    z = rng.normal(0, 1.0, 40000)
    y = rng.random(len(z)) < 1 / (1 + np.exp(-z))
    s, se, _ = mq.calibration_slope(1 / (1 + np.exp(-0.5 * z)), y)    # forecaster squeezed to half the logit
    assert s == pytest.approx(2.0, abs=4 * se)
    s1, se1, _ = mq.calibration_slope(1 / (1 + np.exp(-z)), y)
    assert s1 == pytest.approx(1.0, abs=4 * se1)
