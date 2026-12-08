import numpy as np
import pandas as pd
import pytest

from forecaster.models import calibrate


def synthetic(n=2000, bias=0.15, seed=0):
    """Forecasts that are systematically too high: true p = p_sim - bias."""
    rng = np.random.default_rng(seed)
    p_true = rng.uniform(0.2, 0.7, n)
    dates = pd.Timestamp("2025-11-01") + pd.to_timedelta(np.sort(rng.integers(0, 300, n)), unit="D")
    return pd.DataFrame({
        "game_date": dates, "season": np.where(dates < pd.Timestamp("2026-07-01"), "2025-26", "2026-27"),
        "y": (rng.random(n) < p_true).astype(int),
        "p_sim": np.clip(p_true + bias, 0.01, 0.99),
        "p_interim": np.clip(p_true + rng.normal(0, 0.05, n), 0.01, 0.99),
        "p_base": 0.45,
    })


def test_walk_forward_uses_only_earlier_games():
    d = synthetic()
    wf = calibrate.walk_forward(d)
    first_dates = d.sort_values("game_date")["game_date"]
    warm = wf["p_sim_platt"].isna()
    # the warm-up rows are the earliest ones, and there are at least MIN_FIT of them
    assert warm.sum() >= calibrate.MIN_FIT
    assert wf.loc[warm, "game_date"].max() <= wf.loc[~warm, "game_date"].min()
    assert len(wf) == len(first_dates)


@pytest.mark.parametrize("method", ["sim_platt", "sim_iso"])
def test_calibration_removes_bias(method):
    d = synthetic()
    wf = calibrate.walk_forward(d).dropna(subset=[f"p_{method}"])
    assert abs(wf[f"p_{method}"].mean() - wf["y"].mean()) < 0.03
    assert calibrate.brier(wf[f"p_{method}"], wf["y"]) < calibrate.brier(wf["p_sim"], wf["y"])


def test_choose_prefers_calibrated_and_falls_back_to_base():
    d = calibrate.walk_forward(synthetic()).dropna(subset=[f"p_{m}" for m in calibrate.FITTED])
    assert calibrate.choose(d, ["2025-26", "2026-27"]) != "sim"
    noise = d.assign(**{f"p_{m}": 0.9 for m in calibrate.CANDIDATES if m != "base"})
    assert calibrate.choose(noise, ["2025-26", "2026-27"]) == "base"


def test_save_load_roundtrip(tmp_path):
    d = synthetic()
    choices = {"q1": calibrate.Calibrator.fit("sim_platt", d), "q2": calibrate.Calibrator.fit("sim_iso", d),
               "q3": "base", "q4": calibrate.Calibrator.fit("stack", d)}
    calibrate.save(choices, tmp_path / "c.json")
    back = calibrate.load(tmp_path / "c.json")
    assert back["q3"] == "base"
    for q in ("q1", "q2", "q4"):
        assert np.allclose(back[q].predict(d.head(50)), choices[q].predict(d.head(50)))
