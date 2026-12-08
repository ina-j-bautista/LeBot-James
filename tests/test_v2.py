"""Model v2: bold transform, calibration-slope layer, selection rule, fallback logic, --late diff, holdout guard."""

import numpy as np
import pandas as pd
import pytest

from forecaster.evaluate import backtest_v2
from forecaster.models import v2
from forecaster.predict_v2 import late_changes


def test_bold_pushes_log_odds_and_clips():
    assert v2.to_bold_int([0.5])[0] == 50
    # logit(0.7) = 0.847 -> x1.4 = 1.186 -> 0.766
    assert v2.to_bold_int([0.7])[0] == 77
    assert v2.to_bold_int([0.3])[0] == 23                  # symmetric
    assert v2.to_bold_int([0.99])[0] == 97 and v2.to_bold_int([0.01])[0] == 3


def test_recal_recovers_a_compressed_forecaster():
    rng = np.random.default_rng(1)
    z = rng.normal(0, 1, 30000)
    y = (rng.random(len(z)) < 1 / (1 + np.exp(-z))).astype(float)
    timid = 1 / (1 + np.exp(-0.5 * z))                     # half the log-odds it should have
    r = v2.Recal.fit(timid, y)
    assert r.b == pytest.approx(2.0, abs=0.1) and r.a == pytest.approx(0.0, abs=0.05)
    assert v2.slope(r.apply(timid), y)[0] == pytest.approx(1.0, abs=0.05)


def test_recal_walk_forward_uses_only_earlier_rows():
    d = pd.DataFrame({"game_date": pd.date_range("2025-01-01", periods=400, freq="D"),
                      "p": np.linspace(0.2, 0.8, 400), "y": np.tile([0, 1], 200)})
    out = v2.recal_walk_forward(d, "p", block_days=14, min_fit=300)
    assert out.iloc[:300].isna().all() and out.iloc[310:].notna().all()


def _rows(season_gain):
    """Two seasons; candidate 'good' beats base in both, 'mixed' only in one."""
    rows = []
    for s, (good, mixed) in season_gain.items():
        y = np.tile([0, 1], 50)
        rows.append(pd.DataFrame({"season": s, "y": y, "p_base": 0.5,
                                  "p_good": np.where(y == 1, 0.5 + good, 0.5 - good),
                                  "p_mixed": np.where(y == 1, 0.5 + mixed, 0.5 - mixed)}))
    return pd.concat(rows, ignore_index=True)


def test_choose_requires_a_win_in_every_season():
    r = _rows({"A": (0.05, 0.2), "B": (0.05, -0.2)})
    assert v2.choose(r, ["good", "mixed"], ["A", "B"]) == "good"
    r = _rows({"A": (-0.05, 0.2), "B": (0.05, -0.2)})
    assert v2.choose(r, ["good", "mixed"], ["A", "B"]) == "base"


class _Const:
    def __init__(self, vals):
        self.vals = np.asarray(vals, dtype=float)

    def predict(self, ds):
        return self.vals


def test_final_probs_uses_primary_where_it_has_inputs_else_fallback():
    cfg = v2.QConfig("market", "interim", v2.Recal(), v2.Recal(0.0, 1.0))
    fitted = {"market": _Const([0.7, np.nan]), "interim": _Const([0.4, 0.4])}
    p, meth = v2.final_probs(cfg, "q1", fitted, pd.DataFrame(index=[0, 1]), base=0.55)
    assert p == pytest.approx([0.7, 0.4]) and list(meth) == ["market", "interim"]


def test_final_probs_base_fallback():
    cfg = v2.QConfig("mkt", "base")
    p, meth = v2.final_probs(cfg, "q6", {"mkt": _Const([np.nan])}, pd.DataFrame(index=[0]), base=0.3)
    assert p == pytest.approx([0.3]) and list(meth) == ["base"]


def test_stack_predict_matches_logistic():
    p = v2.stack_predict({"coef": [1.0, 0.0], "intercept": 0.0}, [0.7], [0.1])
    assert p[0] == pytest.approx(0.7, abs=1e-6)


def test_late_changes_keeps_only_moves_of_three_or_more():
    prev = pd.DataFrame({"game_id": ["g", "g", "g"], "question": ["Q1", "Q2", "Q3"], "probability": [60, 50, 40]})
    cur = prev.assign(probability=[63, 52, 40], game="A @ B", question_text="t", method="m")
    ch = late_changes(prev, cur)
    assert list(ch["question"]) == ["Q1"] and ch["change"].item() == 3


def test_holdout_refuses_a_second_report(monkeypatch):
    monkeypatch.setattr(v2, "load_config", lambda: ({}, {"holdout_reported_at": "2026-12-08T12:00:00"}))
    with pytest.raises(backtest_v2.HoldoutAlreadyReported):
        backtest_v2.run_holdout(con=None)


def test_season_base_shrinks_current_season_toward_last():
    train = pd.DataFrame({"season": ["2025-26"] * 100 + ["2026-27"] * 100,
                          "q2": [1] * 60 + [0] * 40 + [1] * 40 + [0] * 60})
    # (40 + 100 * 0.6) / (100 + 100) = 0.5
    assert v2.season_base(train, "2026-27", "q2", k=100) == pytest.approx(0.5)
    assert v2.season_base(train, "2027-28", "q2", k=100) == pytest.approx(0.4)   # new season: last season's rate


def test_fit_shift_matches_the_mean():
    p = np.full(1000, 0.6)
    y = np.r_[np.ones(500), np.zeros(500)]
    a = v2.fit_shift(p, y)
    assert v2.apply_shift(p, a).mean() == pytest.approx(0.5, abs=1e-6)


def test_decisions_turn_off_the_slope_layer_and_pin_q10_q6():
    cfg = {"q6": v2.QConfig("mkt", "interim", v2.Recal(0.3, 1.4), v2.Recal(0.1, 0.9)),
           "q10": v2.QConfig("interim", "interim", v2.Recal(0.0, 1.2))}
    out = backtest_v2.apply_decisions(cfg)
    assert out["q6"].primary == "mkt" and out["q6"].fallback == "base_season"
    assert out["q10"].primary == out["q10"].fallback == "base_season"
    assert (out["q6"].recal_primary.a, out["q6"].recal_primary.b) == (0.0, 1.0)


def test_final_probs_season_base():
    cfg = v2.QConfig("base_season", "base_season")
    p, meth = v2.final_probs(cfg, "q10", {}, pd.DataFrame(index=[0, 1]), base=0.56, season_rate=0.53)
    assert p == pytest.approx([0.53, 0.53]) and list(meth) == ["base_season", "base_season"]
