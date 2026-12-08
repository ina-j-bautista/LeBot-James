import numpy as np
import pytest

from forecaster.models.fit_sim import _dispersion
from forecaster.models.simulator import rubber_shrink


def test_dispersion_poisson_and_binomial():
    rng = np.random.default_rng(1)
    mean = np.full(100_000, 19.0)
    assert _dispersion(rng.poisson(mean), mean) == pytest.approx(1.0, abs=0.03)
    assert _dispersion(rng.binomial(95, 0.2, 100_000), mean) == pytest.approx(0.8, abs=0.03)


def test_count_matches_mean_and_dispersion():
    from forecaster.models.simulator import _count

    rng = np.random.default_rng(2)
    for phi in (0.7, 1.0, 1.6):
        x = _count(rng, np.full(200_000, 14.0), phi)
        assert x.mean() == pytest.approx(14.0, rel=0.01)
        assert x.var() / x.mean() == pytest.approx(phi, rel=0.05)


def test_rubber_shrink_limits():
    assert rubber_shrink(100.0, 0.0) == 1.0
    assert 0 < rubber_shrink(100.0, 0.005) < 1
    assert rubber_shrink(100.0, 0.005) < rubber_shrink(100.0, 0.002)
