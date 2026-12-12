"""Standard two-sided props -> P(30+), P(25+), P(5+ threes) via NB / Poisson."""

import pandas as pd
import pytest
from scipy.stats import poisson

from forecaster.models import props


def _ou(market, player, line, over, under, book="bk"):
    return [{"book": book, "market": market, "name": "Over", "player": player, "point": line, "price": over},
            {"book": book, "market": market, "name": "Under", "player": player, "point": line, "price": under}]


def test_two_sided_lines_devig_and_skip_over_only():
    df = pd.DataFrame(_ou("player_points", "A", 24.5, 1.91, 1.91)
                      + [{"book": "bk", "market": "player_points", "name": "Over", "player": "B", "point": 20.5,
                          "price": 1.8}])
    t = props.two_sided_lines(df, "player_points")
    assert list(t["player"]) == ["A"] and t["p_over"].item() == pytest.approx(0.5)


def test_even_price_makes_the_line_the_median():
    phi = 0.05
    mu = props.solve_mean(24.5, 0.5, lambda k, m: props.nb_sf(k, m, phi))
    assert props.nb_sf(25, mu, phi) == pytest.approx(0.5, abs=1e-5)
    # more dispersion -> fatter right tail at the same median
    mu2 = props.solve_mean(24.5, 0.5, lambda k, m: props.nb_sf(k, m, 0.15))
    assert props.nb_sf(30, mu2, 0.15) > props.nb_sf(30, mu, phi)


def test_poisson_threes():
    lam = props.solve_mean(2.5, 0.45, lambda k, m: float(poisson.sf(k - 1, m)))
    assert float(poisson.sf(2, lam)) == pytest.approx(0.45, abs=1e-5)


def test_market_q8_q10_combines_players():
    df = pd.DataFrame(_ou("player_points", "H1", 29.5, 1.91, 1.91) + _ou("player_points", "A1", 24.5, 1.91, 1.91)
                      + _ou("player_threes", "H1", 3.5, 2.5, 1.55))
    pp = props.player_probs(df, {}, 0.05)
    assert pp.set_index("player").loc["H1", "p30"] == pytest.approx(0.5, abs=1e-4)
    out = props.market_q8_q10(pp, p_home_win=0.6, sides={"H1": "home", "A1": "away"})
    p30 = pp.set_index("player")["p30"]
    assert out["q8"] == pytest.approx(1 - (1 - p30["H1"]) * (1 - p30["A1"]))
    p25 = pp.set_index("player")["p25"]
    assert out["q10"] == pytest.approx(0.6 * p25["A1"] + 0.4 * p25["H1"])
    assert 0 < out["q9"] < 0.5


def test_threes_detail_and_q9_any_of_players():
    df = pd.DataFrame(_ou("player_threes", "S1", 4.5, 1.91, 1.91) + _ou("player_threes", "S2", 2.5, 1.91, 1.91)
                      + _ou("player_points", "S1", 24.5, 1.91, 1.91))
    pp = props.player_probs(df, {}, 0.05)
    t = props.threes_detail(df, pp).set_index("player")
    assert list(t.index) == ["S1", "S2"]                       # sorted by P(5+)
    assert t.loc["S1", "p5"] == pytest.approx(0.5, abs=1e-4)   # even price at 4.5 -> P(5+) = 50%
    out = props.market_q8_q10(pp, p_home_win=0.5, sides={})
    assert out["q9"] == pytest.approx(1 - (1 - t.loc["S1", "p5"]) * (1 - t.loc["S2", "p5"]))
