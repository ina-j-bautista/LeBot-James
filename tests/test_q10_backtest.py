import numpy as np
import pandas as pd

from forecaster.evaluate import q10_backtest as qb
from forecaster.models import v2


def test_base_rate_uses_only_earlier_dates():
    labels = pd.DataFrame({"game_date": pd.to_datetime(["2025-03-01", "2025-11-01", "2025-11-02", "2025-11-02"]),
                           "season": ["2024-25", "2025-26", "2025-26", "2025-26"], "q10": [1, 0, 1, 1]})
    games = labels.iloc[1:]
    got = qb.base_rates(labels, games).tolist()
    assert got[0] == 1.0                                          # only last season known
    assert np.isclose(got[1], v2.SEASON_K / (1 + v2.SEASON_K))    # Nov 1 counted, Nov 2 not
    assert got[1] == got[2]


def test_summary_sign_and_interval():
    y = np.tile([1, 0], 50)
    d = pd.DataFrame({"season": "2025-26", "y": y, "p_base": 0.5, "p_game": np.where(y == 1, 0.6, 0.4)})
    r = qb.summarize(d).set_index("season").loc["both"]
    assert np.isclose(r["diff"], 0.25 - 0.16) and r["95% lo"] <= r["90% lo"] <= r["diff"]


def test_buckets():
    assert [qb.bucket_of(p) for p in (39, 40, 54, 55, 70, 71)] == ["<40", "40-55", "40-55", "55-70", "55-70", ">70"]
