"""Interim model: submission rounding, shrinkage, walk-forward without look-ahead, schedule parsing."""

import numpy as np
import pandas as pd
import pytest

from forecaster.evaluate.interim_backtest import use_model_rule
from forecaster.features.team import MEAN_METRICS, RATIO_METRICS
from forecaster.ingest.schedule import parse_scoreboard
from forecaster.models import interim


def synthetic_frame(n_days=120, per_day=6, seed=1) -> pd.DataFrame:
    """Random game-level frame with every column the interim specs use; labels depend on Q1 net diff."""
    rng = np.random.default_rng(seed)
    n = n_days * per_day
    d = pd.DataFrame({"game_id": [f"g{i}" for i in range(n)],
                      "game_date": pd.Timestamp("2025-10-21") + pd.to_timedelta(np.repeat(np.arange(n_days), per_day), "D"),
                      "season": "2025-26"})
    metrics = MEAN_METRICS + list(RATIO_METRICS) + ["net_rtg"]
    cols = {}
    for side in "ha":
        cols[f"{side}_gp"] = np.repeat(np.arange(n_days), per_day) // 3
        cols[f"{side}_rest_days"] = rng.integers(0, 4, n).astype(float)
        cols[f"{side}_b2b"] = (cols[f"{side}_rest_days"] == 0).astype(float)
        for m in metrics:
            for w in ("std", "l10"):
                cols[f"{side}_{m}_{w}"] = rng.normal(10, 2, n)
    diff = cols["h_net_rtg_std"] - cols["a_net_rtg_std"]
    cols["q1"] = (rng.random(n) < 1 / (1 + np.exp(-diff))).astype(float)
    for q in interim.QS[1:]:
        cols[q] = (rng.random(n) < 0.45).astype(float)
    d = pd.concat([d, pd.DataFrame(cols)], axis=1)
    return d


def test_to_submission_clips_and_rounds():
    assert interim.to_submission([0.0, 0.004, 0.505, 0.994, 1.0]).tolist() == [1, 1, 50, 99, 99]


def test_shrink_blends_toward_league_prior():
    d = pd.DataFrame({"h_gp": [0, 10, 30], "a_gp": [0, 10, 30],
                      "h_pts_std": [np.nan, 120.0, 120.0], "a_pts_std": [np.nan, 100.0, 100.0],
                      "h_pts_l10": [np.nan, 120.0, 120.0], "a_pts_l10": [np.nan, 100.0, 100.0]})
    out = interim.shrink(d, {"pts_std": 110.0, "pts_l10": 110.0}, k=10)
    assert out["h_pts_std"].tolist()[1:] == pytest.approx([115.0, 117.5])  # (10*120+10*110)/20, (30*120+10*110)/40
    assert out["h_pts_l10"].tolist()[1:] == pytest.approx([115.0, 115.0])  # l10 window caps n at 10
    assert d["h_pts_std"].iloc[1] == 120.0  # input untouched


def test_walk_forward_trains_only_on_earlier_games(monkeypatch):
    d = synthetic_frame()
    seen = []
    real_fit = interim.InterimModel.fit.__func__

    def spy(cls, train):
        seen.append(train["game_date"].max())
        return real_fit(cls, train)

    monkeypatch.setattr(interim.InterimModel, "fit", classmethod(spy))
    wf = interim.walk_forward(d, "2026-01-01", refit_days=7)
    blocks = pd.date_range("2026-01-01", d["game_date"].max(), freq="7D")
    assert len(seen) == len(blocks)
    for train_max, block in zip(seen, blocks):
        assert train_max < block
    assert wf["game_date"].min() >= pd.Timestamp("2026-01-01")


def test_model_learns_signal_and_falls_back_early():
    d = synthetic_frame()
    model = interim.InterimModel.fit(d[d["game_date"] < "2026-01-15"])
    test = d[d["game_date"] >= "2026-01-15"]
    p = model.predict(test)
    assert ((p > 0) & (p < 1)).all().all()
    diff = test["h_net_rtg_std"] - test["a_net_rtg_std"]
    assert np.corrcoef(p["q1"], diff)[0, 1] > 0.5
    early = d[d["h_gp"] < interim.MIN_GP]
    assert (model.predict(early)["q1"] == model.base_rates()["q1"]).all()


def test_use_model_rule_needs_both_windows():
    full = pd.DataFrame({"pts_per_game": [1.0, 1.0, -0.5]}, index=["q1", "q2", "q3"])
    cur = pd.DataFrame({"pts_per_game": [0.5, -0.1, 2.0]}, index=["q1", "q2", "q3"])
    assert use_model_rule(full, cur).tolist() == [True, False, False]


def test_parse_scoreboard_keeps_regular_season_and_cup_final():
    def game(gid, home, away):
        return {"gameId": gid, "gameStatus": 1, "gameTimeUTC": "2026-12-08T00:00:00Z", "isNeutral": False,
                "homeTeam": {"teamId": home, "teamTricode": "IND"}, "awayTeam": {"teamId": away, "teamTricode": "MIA"}}
    data = {"scoreboard": {"games": [game("0022601212", 1610612754, 1610612748),
                                     game("0012600001", 1, 2),     # preseason id is dropped
                                     game("0062600001", 3, 4)]}}   # NBA Cup championship is kept
    df = parse_scoreboard(data, "2026-12-07")
    assert df["game_id"].tolist() == ["0022601212", "0062600001"]
    row = df.iloc[0]
    assert (row["season"], row["home_team_id"], row["status"]) == ("2026-27", 1610612754, "scheduled")
