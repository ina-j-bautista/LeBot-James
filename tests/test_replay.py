import datetime as dt

import pandas as pd
import pytest

from forecaster.evaluate import replay
from forecaster.models.asof import LeakageError, check_before


def test_guard_raises_on_game_day_and_later():
    ok = pd.DataFrame({"game_date": pd.to_datetime(["2026-12-05", "2026-12-06"])})
    check_before(ok, "game_date", "2026-12-07", "x")
    for bad in ("2026-12-07", "2026-12-09"):
        with pytest.raises(LeakageError):
            check_before(pd.DataFrame({"game_date": pd.to_datetime([bad])}), "game_date", "2026-12-07", "x")
    row = pd.Series({"h_last_date": pd.Timestamp("2026-12-06"), "a_last_date": pd.Timestamp("2026-12-07")})
    with pytest.raises(LeakageError):
        check_before(row, ["h_last_date", "a_last_date"], "2026-12-07", "features")


def test_simulate_refuses_future_player_rows(monkeypatch):
    """The simulator's data loader goes through the guard: a future row anywhere stops the forecast."""
    from forecaster.models import game, players

    future = pd.DataFrame({"game_date": pd.to_datetime(["2026-12-08"]), "season": ["2026-27"]})
    monkeypatch.setattr(players, "load_player_games", lambda con, d, s: future)

    class Con:
        def execute(self, *a, **k):
            class R:
                def fetchdf(self_):
                    return pd.DataFrame({"game_date": pd.to_datetime(["2026-12-01"])})
            return R()

    monkeypatch.setattr(game, "league_context", lambda f: {})
    with pytest.raises(LeakageError):
        game._date_data(Con(), pd.Timestamp("2026-12-07"), "2026-27", None)


def test_report_time_is_an_hour_before_tip_eastern():
    assert replay.report_time("2026-12-08T00:30:00Z") == dt.datetime(2026, 12, 7, 18, 30)


def test_score_rows_points():
    df = pd.DataFrame({"p": [0.8, 0.8], "y": [1, 0], "p_base": [0.5, 0.5]})
    s = replay.score_rows(df)
    assert s["brier_me"].tolist() == pytest.approx([0.04, 0.64])
    assert s["pts_vs_50"].tolist() == pytest.approx([21.0, -39.0])
    assert s["pts_vs_base"].tolist() == pytest.approx([21.0, -39.0])
