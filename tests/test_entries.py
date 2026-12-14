import pandas as pd

from forecaster import predict_v2 as pv


def _rows():
    return pd.DataFrame({"game_id": ["g"] * 4, "game": ["A @ B"] * 4, "tip_utc": ["2026-12-11T00:00:00Z"] * 4,
                         "question": ["Q1", "Q6", "Q8", "Q9"], "probability": [70, 40, 40, 60],
                         "p_model": [0.70, 0.40, 0.40, 0.60], "base_rate": [0.55, 0.30, 0.54, 0.59],
                         "mkt_props": [None, None, 0.60, 0.80], "method": ["m"] * 4})


def test_q8_is_mean_of_model_and_props_and_model_alone_without_props():
    assert pv.props_blend(0.40, 0.60) == 0.5
    assert pv.props_blend(0.40, None) == 0.40
    out = pv.add_entries(_rows()).set_index("question")
    assert out.loc["Q8", "probability"] == 50
    assert out.loc["Q8", "method"] == "m+props"
    no_props = pv.add_entries(_rows().assign(mkt_props=None)).set_index("question")
    assert no_props.loc["Q8", "probability"] == 40     # model alone without props


def test_q9_is_model_only_even_with_props():
    out = pv.add_entries(_rows()).set_index("question")
    assert out.loc["Q9", "probability"] == 60          # props (0.80) ignored, still logged
    assert out.loc["Q9", "mkt_props"] == 0.80
    assert out.loc["Q9", "ina"] == 60                  # Ina takes LeBot's Q9
    assert out.loc["Q9", "method"] == "m"


def test_ina_bold_on_q1_base_rate_on_q6_lebot_on_q8():
    out = pv.add_entries(_rows()).set_index("question")
    assert out.loc["Q1", "ina"] == 77          # logit(.7)*1.4 -> 0.765
    assert out.loc["Q6", "ina"] == 30          # current-season base rate
    assert out.loc["Q8", "ina"] == out.loc["Q8", "probability"]


def test_add_entries_is_idempotent():
    once = pv.add_entries(_rows())
    twice = pv.add_entries(once)
    assert (once["probability"] == twice["probability"]).all() and (once["ina"] == twice["ina"]).all()


def test_has_tipped():
    now = pd.Timestamp("2026-12-11T00:05:00Z")
    assert pv.has_tipped("scheduled", "2026-12-11T00:00:00Z", now)
    assert not pv.has_tipped("scheduled", "2026-12-11T01:00:00Z", now)
    assert pv.has_tipped("live", "2026-12-11T01:00:00Z", now)


def test_merge_keeps_rows_of_games_not_repriced():
    old = pd.concat([_rows(), _rows().assign(game_id="h", game="C @ D")], ignore_index=True)
    new = _rows().assign(probability=99)
    m = pv.merge_kept(old, new, {"g"})
    assert (m.loc[m["game_id"] == "h", "probability"] == old.loc[old["game_id"] == "h", "probability"].to_numpy()).all()
    assert (m.loc[m["game_id"] == "g", "probability"] == 99).all() and len(m) == 8


def test_late_reports_both_entries():
    prev = pv.add_entries(_rows())
    cur = pv.add_entries(_rows().assign(p_model=[0.74, 0.40, 0.40, 0.60])).assign(question_text="t")
    ch = pv.late_changes_both(prev, cur)
    assert set(ch["entry"]) == {"LeBot", "Ina"} and set(ch["question"]) == {"Q1"}
