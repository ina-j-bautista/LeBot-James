"""Smoke test: the base-rates report renders end-to-end on the one-game fixture DB."""

from forecaster.evaluate.base_rates import md_table, render, write_report
from forecaster.labels.build import build_labels


def test_report_renders(game_db, tmp_path):
    build_labels(game_db)
    text = render(game_db, "2026-27")
    for section in ["Yes-rate per question", "Tie rates", "Overtime rate", "Q6 by margin",
                    "Q7 by total", "double-doubles per game", "Q10 by which team won",
                    "Home vs away", "Correlation", "2026-27 team rankings"]:
        assert section in text
    assert "| DET |" in text and "| BOS |" in text
    assert write_report(game_db, "2026-27", tmp_path / "br.md").exists()


def test_md_table():
    import pandas as pd
    out = md_table(pd.DataFrame({"a": [1.0, 2.5]}, index=["x", "y"]), fmt="{:.1f}")
    assert out.splitlines() == ["| index | a |", "|---|---|", "| x | 1.0 |", "| y | 2.5 |"]
