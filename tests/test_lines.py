"""closing_lines / market_lines: closing preferred, last pre-tip live pull otherwise."""

import pandas as pd

from forecaster.ingest import lines
from forecaster.ingest.db import connect


def test_market_p_prefers_closing_then_latest_pre_tip(tmp_path):
    con = connect(tmp_path / "t.duckdb")
    lines.ensure(con)
    con.execute("INSERT INTO closing_lines VALUES ('g1', 0.61, 10, 'mendeley')")
    con.execute("""INSERT INTO market_lines VALUES
        ('g1', '2026-12-08 20:00', 0.55, -3.5, 228.5, true, 'live'),
        ('g2', '2026-12-08 20:00', 0.40, 2.5, 230.5, true, 'live'),
        ('g2', '2026-12-08 22:00', 0.42, 2.0, 231.0, true, 'live'),
        ('g2', '2026-12-09 02:00', 0.90, -9.0, 231.0, false, 'live')""")
    m = lines.market_p(con).set_index("game_id")
    assert m.loc["g1", "p_mkt"] == 0.61 and m.loc["g1", "mkt_source"] == "closing"
    assert m.loc["g2", "p_mkt"] == 0.42 and m.loc["g2", "mkt_total"] == 231.0    # post-tip pull ignored
    assert "g2" not in lines.market_p(con, include_live=False)["game_id"].tolist()
    con.close()


def test_log_pull_is_idempotent_per_timestamp(tmp_path):
    con = connect(tmp_path / "t.duckdb")
    n = lines.log_pull(con, [{"game_id": "g", "p_home": 0.5, "home_spread": None, "total": 220.0}])
    assert n == 1 and con.execute("SELECT count(*) FROM market_lines").fetchone()[0] == 1
    con.close()


def test_log_pull_with_no_lines_is_a_no_op(tmp_path):
    con = connect(tmp_path / "t.duckdb")
    assert lines.log_pull(con, []) == 0
