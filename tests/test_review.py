import datetime as dt

import numpy as np
import pandas as pd

from forecaster.evaluate import review


def test_entry_kind():
    assert review.entry_kind("LeBot James") == "LeBot"
    assert review.entry_kind("Ina") == "Ina"


def test_points_match_rbp_definition():
    # my Brier .09 (p=.7, y=1), crowd Brier .16 -> +7 points
    assert np.isclose(review.points([70], [1], [0.16])[0], 7.0)


def test_buckets_edges():
    assert [review.bucket_of(p) for p in (24, 25, 40, 60, 61, 75, 76)] == \
        ["<25", "25-40", "40-60", "40-60", "60-75", "60-75", ">75"]


def _markets(n, better=True):
    rng = np.random.default_rng(0)
    y = rng.integers(0, 2, n)
    base = np.full(n, 50.0)
    shadow_p = np.where(y == 1, 60.0, 40.0) if better else np.where(y == 1, 40.0, 60.0)
    return pd.DataFrame({"date": dt.date(2026, 12, 1), "game": "A @ B", "question": "Q8", "y": y,
                         "crowd_brier": 0.25, "lebot_now": base, "q8_w30": shadow_p, "q8_w70": base})


def _changes(rows=()):
    c = pd.DataFrame(list(rows), columns=["date", "question", "entry", "change"])
    c["date"] = pd.to_datetime(c["date"]).dt.date
    return c


def test_promotion_rule():
    t = review.promotion_table(_markets(150), _changes(), "2026-12-15").set_index("shadow")
    assert t.loc["q8_w30", "verdict"] == "promote"
    assert t.loc["q8_w70", "verdict"].startswith("no")
    few = review.promotion_table(_markets(99), _changes(), "2026-12-15").set_index("shadow")
    assert few.loc["q8_w30", "verdict"].startswith("keep logging")
    worse = review.promotion_table(_markets(150, better=False), _changes(), "2026-12-15").set_index("shadow")
    assert worse.loc["q8_w30", "verdict"].startswith("no")


def test_promotion_held_when_question_changed_this_week():
    ch = _changes([("2026-12-12", "Q8", "LeBot", "something")])
    t = review.promotion_table(_markets(150), ch, "2026-12-15").set_index("shadow")
    assert t.loc["q8_w30", "verdict"].startswith("hold")
    later = review.promotion_table(_markets(150), ch, "2026-12-20").set_index("shadow")
    assert later.loc["q8_w30", "verdict"] == "promote"


def test_one_promotion_per_question():
    m = _markets(150).assign(q8_w70=lambda d: np.where(d["y"] == 1, 55.0, 45.0))
    t = review.promotion_table(m, _changes(), "2026-12-15").set_index("shadow")
    assert t.loc["q8_w30", "verdict"] == "promote"
    assert t.loc["q8_w70", "verdict"].startswith("qualifies")


def test_run_time_et_evening_and_next_morning_manila():
    # 23:16 Manila on US 2026-12-12 = 10:16 ET; 07:45 Manila is the next Manila morning = 18:45 ET same US date
    assert str(review.run_time_et("2026-12-12", "231606")) == "2026-12-12 10:16:06"
    assert str(review.run_time_et("2026-12-08", "074520")) == "2026-12-08 18:45:20"


def _snap(tmp, name, probs, extra=None):
    df = pd.DataFrame({"game_id": "g", "game": "A @ B", "question": ["Q1", "Q8"], "probability": probs,
                       "base_rate": [0.55, 0.54], **(extra or {})})
    tmp.parent.mkdir(parents=True, exist_ok=True) if hasattr(tmp, "parent") else None
    df.to_csv(name, index=False)


def test_pick_source_prefers_snapshot_matching_submission(tmp_path):
    (tmp_path / "runs" / "2026-12-12").mkdir(parents=True)
    _snap(tmp_path, tmp_path / "predictions_2026-12-12.csv", [60, 50])               # later re-run
    _snap(tmp_path, tmp_path / "runs" / "2026-12-12" / "231606.csv", [60, 47])     # what was submitted
    sub = pd.DataFrame({"game": "A @ B", "question": ["Q1", "Q8"], "LeBot": [60, 47]})
    src = review.pick_source("2026-12-12", sub, tmp_path)
    assert src["name"] == "runs/2026-12-12/231606.csv" and src["n_equal"] == 2
    # tie: the timestamped run wins over the predictions file
    _snap(tmp_path, tmp_path / "predictions_2026-12-12.csv", [60, 47])
    assert review.pick_source("2026-12-12", sub, tmp_path)["name"].startswith("runs/")


def test_settled_crowd_mean_and_entries_scaled():
    res = pd.DataFrame({"entry": ["LeBot James"], "date": ["2026-12-13"], "game": ["A @ B"], "question": ["Q8"],
                        "my_prob": [0.28], "crowd": [0.37], "result": [1], "crowd_brier": [0.5184 + 0.1]})
    s = review.settled(res).iloc[0]
    assert s["LeBot"] == 28 and np.isclose(s["crowd_mean"], 37) and s["y"] == 1
    assert np.isclose(review.points([28], [1], [s["crowd_brier"]])[0], 10.0)


def test_score_table_all_row_excludes_shadows():
    m = _markets(20).assign(LeBot=50.0)
    t = review.score_table(m)
    assert set(t.loc[t["Q"] == "all", "column"]) == {"LeBot", "lebot_now"}
    assert set(t.loc[t["Q"] == "Q8", "column"]) >= {"q8_w30", "q8_w70"}


def test_q10_game_needs_its_backtest(monkeypatch):
    from dataclasses import replace
    from forecaster.models import shadow
    m = _markets(150).assign(question="Q10", q10_game=lambda d: d["q8_w30"])
    s = replace(shadow.BY_NAME["q10_game"], backtest_agrees=False)
    monkeypatch.setattr(shadow, "SHADOWS", (s,))
    assert review.promotion_table(m, _changes(), "2026-12-30")["verdict"][0] == "no: did not win its backtest"
    monkeypatch.setattr(shadow, "SHADOWS", (replace(s, backtest_agrees=True),))
    assert review.promotion_table(m, _changes(), "2026-12-30")["verdict"][0] == "promote"
