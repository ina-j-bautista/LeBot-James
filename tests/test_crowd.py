import pandas as pd
import pytest

from forecaster.evaluate import crowd
from forecaster.ingest.db import connect


def sample():
    return pd.DataFrame({
        "Date": ["2026-12-07"] * 4, "Match": ["MIA @ IND"] * 4,
        "Market": ["Q1", "Will any player score 30+?", "q8", "Q2"],
        "My Probability": [58, 25, 30, 56], "Crowd Value": [0.45, 0.6, 0.6, 0.7],
        "Result": ["Yes", "No", "No", "1"], "RBP": [5.0, 10.0, 8.0, -2.0], "Multiplier": [1, 1, 1, 1],
        "Entry": ["bot", "bot", "hand", "bot"],
    })


def test_normalize_aliases_scales_and_question_text():
    n = crowd.normalize(sample())
    assert n["question"].tolist() == ["Q1", "Q8", "Q8", "Q2"]
    assert n["my_prob"].tolist() == pytest.approx([0.58, 0.25, 0.30, 0.56])
    assert n["result"].tolist() == [1, 0, 0, 1]


def test_unknown_question_is_an_error():
    bad = sample().assign(Market=["Q1", "Who wins MVP?", "Q8", "Q2"])
    with pytest.raises(ValueError):
        crowd.normalize(bad)


def test_import_and_report(tmp_path, monkeypatch):
    path = tmp_path / "res.csv"
    sample().to_csv(path, index=False)
    con = connect(tmp_path / "r.duckdb")
    assert crowd.import_results(con, path) == 4
    assert crowd.import_results(con, path) == 4          # idempotent: replaces, doesn't duplicate
    assert con.execute("SELECT COUNT(*) FROM results").fetchone()[0] == 4
    t = crowd.analyze(con.execute("SELECT * FROM results").fetchdf())
    q1 = t[(t["entry"] == "bot") & (t["Q"] == "Q1")].iloc[0]
    # crowd's average Brier comes from RBP: est pts = RBP / multiplier (5.0), not the crowd-mean Brier
    assert q1["est pts/game"] == pytest.approx(5.0)
    assert q1["crowd-mean Brier"] == pytest.approx((0.45 - 1) ** 2)


def test_contest_export_layout_question_number_and_crowd_brier():
    raw = pd.DataFrame({"entry": ["LeBot James"] * 2, "us_date": ["2026-12-07"] * 2, "game": ["MIA @ IND"] * 2,
                        "question_number": [1, 3], "question": ["Will Indiana Pacers win?",
                                                                "Will Indiana Pacers' bench outscore Miami Heat's bench?"],
                        "my_probability": [58, 71], "crowd_value": [52, 62], "result": [1, 0],
                        "brier_score": [0.1764, 0.5041], "rbp": [6.15, -10.68], "match_multiplier": [1, 2]})
    n = crowd.normalize(raw)
    assert n["question"].tolist() == ["Q1", "Q3"] and str(n["date"].iloc[0]) == "2026-12-07"
    assert n["crowd_brier"].tolist() == pytest.approx([0.1764 + 0.0615, 0.5041 - 0.0534])


def test_crowd_brier_falls_back_to_crowd_mean_without_rbp():
    raw = sample().drop(columns=["RBP"])
    n = crowd.normalize(raw)
    assert n["crowd_brier"].iloc[0] == pytest.approx((0.45 - 1) ** 2)


def test_contest_export_with_tip_utc_maps_to_us_date_and_tricode_game():
    # real rows: Miami Heat @ Indiana Pacers tipped 2026-12-08 00:00 UTC = 19:00 ET on US 2026-12-07
    raw = pd.DataFrame({"entry": ["LeBot James"] * 2, "tip_date_utc": ["2026-12-08", "2026-12-13"],
                        "tip_utc": ["2026-12-08T00:00:00.000Z", "2026-12-13T20:30:00.000Z"],
                        "home": ["Indiana Pacers", "Brooklyn Nets"], "away": ["Miami Heat", "Boston Celtics"],
                        "game": ["Miami Heat @ Indiana Pacers", "Boston Celtics @ Brooklyn Nets"],
                        "question_number": [1, 8], "question": ["Will Indiana Pacers win?", "x"],
                        "my_probability": [58, 49], "crowd_value": [52, 60], "result": [1, 1],
                        "brier_score": [0.1764, 0.2601], "rbp": [6.15, -5.0], "match_multiplier": [1, 1]})
    n = crowd.normalize(raw)
    assert [str(d) for d in n["date"]] == ["2026-12-07", "2026-12-13"]
    assert n["game"].tolist() == ["MIA @ IND", "BOS @ BKN"]
    assert n["question"].tolist() == ["Q1", "Q8"]
