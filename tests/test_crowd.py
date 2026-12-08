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
    assert q1["est pts/game"] == pytest.approx(100 * ((0.45 - 1) ** 2 - (0.58 - 1) ** 2))
