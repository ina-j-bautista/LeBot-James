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


def test_save_closing_csv_keeps_open_and_last_pre_tip_moneyline(tmp_path):
    con, path = connect(tmp_path / "t.duckdb"), tmp_path / "runs" / "closing_lines.csv"
    lines.ensure(con)
    con.execute("INSERT INTO market_lines VALUES ('g1', '2026-12-14 16:08:00', 0.70, -6, 212, true, 'live')")
    up = pd.DataFrame({"game_id": ["g1", "g2"], "away_tricode": ["BKN", "MIA"], "home_tricode": ["DET", "CHI"],
                       "tip_utc": ["2026-12-15T00:00:00Z"] * 2})

    def late(p, at):        # g2 has only a spread-derived p_home: never saved
        snap = {"g1": {"p_home": p, "p_home_ml": p, "ml_pulled_at": pd.Timestamp(at)}, "g2": {"p_home": 0.4}}
        return lines.save_closing_csv(con, "2026-12-14", up, snap, path)

    assert late(0.73, "2026-12-14T22:00:00Z") == 1
    assert late(0.75, "2026-12-14T23:00:00Z") == 1          # replaces p_close, keeps p_open
    assert late(0.99, "2026-12-15T00:05:00Z") == 0          # after tip: ignored
    out = pd.read_csv(path)
    assert out.columns.tolist() == ["date", "game", "p_open", "p_close", "pulled_at", "p_open_source"]
    assert out.iloc[0, :5].tolist() == ["2026-12-14", "BKN @ DET", 0.70, 0.75, "2026-12-14T23:00:00Z"]
    assert pd.isna(out["p_open_source"].iloc[0])            # opened by a pull that logged only 'live'


def test_closing_csv_open_source_set_once_and_blank_for_old_rows(tmp_path):
    con, path = connect(tmp_path / "t.duckdb"), tmp_path / "closing_lines.csv"
    lines.ensure(con)
    path.write_text("date,game,p_open,p_close,pulled_at\n2026-12-14,BKN @ DET,0.7,0.75,2026-12-14T23:00:00Z\n")
    con.execute("""INSERT INTO market_lines VALUES
        ('g1', '2026-12-14 16:00', 0.70, -6, 212, true, 'moneyline'),
        ('g2', '2026-12-14 16:00', 0.40, 3, 212, true, 'spread'),
        ('g3', '2026-12-14 16:00', 0.44, NULL, 212, true, 'cache')""")
    up = pd.DataFrame({"game_id": ["g1", "g2", "g3"], "away_tricode": ["BKN", "MIA", "SAS"],
                       "home_tricode": ["DET", "CHI", "BOS"], "tip_utc": ["2026-12-15T01:00:00Z"] * 3})
    at = pd.Timestamp("2026-12-14T23:30:00Z")
    snap = {g: {"p_home_ml": 0.5, "ml_pulled_at": at} for g in ("g1", "g2", "g3")}
    for _ in range(2):                                      # a second late run changes nothing
        lines.save_closing_csv(con, "2026-12-14", up, snap, path)
        out = pd.read_csv(path).set_index("game")
        assert pd.isna(out.loc["BKN @ DET", "p_open_source"])           # old row stays blank
        assert out.loc["MIA @ CHI", "p_open_source"] == "spread" and out.loc["MIA @ CHI", "p_open"] == 0.40
        assert out.loc["SAS @ BOS", "p_open_source"] == "cache"
