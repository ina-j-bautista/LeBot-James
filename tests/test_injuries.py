"""Injury flag logic and the hedged entry."""

import pandas as pd
import pytest

from forecaster.ingest.injuries import classify, norm_name
from forecaster.predict import hedge, hedge_cost


def test_norm_name_matches_report_and_box_score_spellings():
    assert norm_name("Porziņģis, Kristaps") == norm_name("Kristaps Porzingis") == "kristaps porzingis"
    assert norm_name("Butler III, Jimmy") == norm_name("Jimmy Butler III") == "jimmy butler"
    assert norm_name("Jackson-Davis, Trayce") == "trayce jackson davis"
    assert norm_name("Pierre Jr., Jaron") == "jaron pierre"


@pytest.mark.parametrize("status,gp,gp10,mpg,ppg,expected", [
    ("Questionable", 20, 9, 32.4, 28.4, "new absence"),     # regular star might sit
    ("Out", 20, 9, 21.3, 9.2, "new absence"),               # regular rotation player out
    ("Questionable", 10, 1, 26.3, 27.8, "possible return"),  # star has been out, might play
    ("Out", 10, 1, 26.3, 27.8, None),                       # still out: already in the stats
    ("Out", 2, 0, 25.8, 19.5, None),                        # barely played this season
    ("Questionable", 18, 9, 12.0, 4.0, None),               # not significant
    ("Probable", 20, 10, 32.0, 25.0, None),                 # regular, expected to play
])
def test_classify(status, gp, gp10, mpg, ppg, expected):
    assert classify(status, gp, gp10, 10, mpg, ppg) == expected


def test_hedge_moves_toward_base_rate():
    assert hedge(0.8, 0.5, 0.5) == pytest.approx(0.65)
    assert hedge(0.2, 0.3, 1.0) == pytest.approx(0.2)
    assert hedge(0.2, 0.3, 0.0) == pytest.approx(0.3)


def test_hedge_cost_uses_base_rate_where_model_is_off():
    wf = pd.DataFrame({"q": ["q1", "q1", "q6", "q6"], "y": [1, 0, 1, 0], "eligible": True,
                       "p_model": [0.9, 0.1, 0.9, 0.9], "p_base": 0.5})
    use = pd.Series({"q1": True, "q6": False})
    cost = hedge_cost(wf, use, 0.5)
    assert cost.loc["Q1", "bot"] == pytest.approx(100 * (0.25 - 0.01))
    assert cost.loc["Q1", "hedged"] == pytest.approx(100 * (0.25 - 0.09))
    assert cost.loc["Q6", "bot"] == pytest.approx(0.0)  # base rate submitted: no gain, no loss


def test_fetch_timeout_abandons_a_hung_call():
    import time

    import pytest

    from forecaster.ingest.injuries import _with_timeout

    assert _with_timeout(lambda: 7, timeout=1) == 7
    t = time.perf_counter()
    with pytest.raises(TimeoutError):
        _with_timeout(lambda: time.sleep(30), timeout=0.2)
    assert time.perf_counter() - t < 2
    with pytest.raises(ValueError):
        _with_timeout(lambda: int("x"), timeout=1)


def test_open_key_players_any_questionable_or_doubtful_key_player(monkeypatch):
    import pandas as pd
    from forecaster.ingest import injuries as inj

    stats = pd.DataFrame({"player_name": ["Long Out", "Bench Guy", "Minutes Only", "Star Out"],
                          "mpg": [30.0, 12.0, 20.0, 35.0], "ppg": [20.0, 5.0, 4.0, 25.0]})

    class Con:
        def execute(self, *a):
            return self

        def fetchdf(self):
            return stats.copy()

    monkeypatch.setattr(inj, "team_ids_by_name", lambda: {"Aces": 1, "Bees": 2, "Cats": 3, "Dogs": 4})
    up = pd.DataFrame({"game_id": ["g1", "g2"], "home_team_id": [1, 3], "away_team_id": [2, 4]})
    rep = pd.DataFrame({"Team": ["Aces", "Bees", "Cats", "Dogs"],
                        "Player Name": ["Out, Long", "Guy, Bench", "Out, Star", "Only, Minutes"],
                        "Current Status": ["Doubtful", "Questionable", "Out", "Questionable"]})
    got = inj.open_key_players(Con(), rep, up, "2026-27")
    assert got["player"].tolist() == ["Out, Long", "Only, Minutes"]      # bench and Out players don't count
    assert got["game_id"].tolist() == ["g1", "g2"]
    assert inj.open_key_players(Con(), rep.iloc[2:3], up, "2026-27").empty
