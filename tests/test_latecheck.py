import pandas as pd

from forecaster import latecheck as lc

G = {"game_id": "g", "home_team_id": 1, "away_team_id": 2, "home_tricode": "HOM", "away_tricode": "AWY"}
SNAP = {"p_home": 0.626, "p_source": "moneyline", "p_pulled_at": pd.Timestamp("2026-12-19T15:14:29Z")}


def _scorers():
    d = pd.DataFrame({"player": ["Star One", "Two Guy", "Third Man", "Away Ace", "Away Two", "Fluke"],
                      "team_id": [1, 1, 1, 2, 2, 2], "gp": [20, 20, 20, 20, 20, 1],
                      "ppg": [28.0, 20.0, 18.5, 24.0, 10.0, 40.0]})
    return d.assign(key=d["player"].map(lc.norm_name))


def test_line_has_q1_source_time_top_two_status_and_drivers():
    status = {(1, "star one"): "Questionable", (1, "third man"): "Doubtful", (2, "away two"): "Questionable",
              (2, "away ace"): "Out"}
    s = lc.game_line(G, SNAP, _scorers(), status)
    assert s == ("Q1 home 62.6% (moneyline, free NBA feed, Sat 23:14 Manila); "
                 "AWY: Away Ace 24.0 **Out**, Away Two 10.0 **Questionable**; "
                 "HOM: Star One 28.0 **Questionable**, Two Guy 20.0; "
                 "Q8/Q10 drivers: Star One (HOM, Questionable), Third Man (HOM, Doubtful)")


def test_missing_report_and_missing_line_are_stated():
    s = lc.game_line(G, {"p_home": None}, _scorers(), None)
    assert "no market line" in s and "injury report unavailable" in s
    assert lc.game_line(G, {}, _scorers(), {}).endswith("drivers: none")


def test_traded_player_counts_for_latest_team_with_season_ppg():
    pg = pd.DataFrame({"player_id": [7, 7], "player_name": "Tra Ded", "season": "2026-27", "dnp": False,
                       "pts": [10, 30], "team_id": [1, 2], "game_date": pd.to_datetime(["2026-11-01", "2026-12-01"])})
    r = lc.season_scorers(pg, "2026-27").iloc[0]
    assert (r["team_id"], r["ppg"], r["gp"]) == (2, 20.0, 2)


def test_merge_keeps_games_not_repriced_and_render_follows_report_order():
    old = pd.DataFrame({"game_id": ["a", "b"], "game": ["A @ B", "C @ D"], "line": ["old a", "old b"]})
    new = pd.DataFrame({"game_id": ["b"], "game": ["C @ D"], "line": ["new b"]})
    md = lc.render(lc.merge(old, new), ["C @ D", "A @ B"])
    assert [x for x in md if x.startswith("- ")] == ["- **C @ D**: new b", "- **A @ B**: old a"]
