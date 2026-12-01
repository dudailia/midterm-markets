import math

import numpy as np
import pytest

from mm import stats


def test_wilson_known_values():
    # Reference values (Wilson 1927; e.g. Newcombe 1998 table): 81/263 -> 0.2553, 0.3662
    lo, hi = stats.wilson(81, 263)
    assert lo == pytest.approx(0.2553, abs=1e-4)
    assert hi == pytest.approx(0.3662, abs=1e-4)
    lo, hi = stats.wilson(10, 10)
    assert hi == pytest.approx(1.0) and lo == pytest.approx(0.7225, abs=1e-4)
    assert stats.wilson(0, 0) == (None, None)


def test_brier_and_log_loss_hand_cases():
    assert stats.brier([0.8, 0.3], [1, 0]) == pytest.approx((0.04 + 0.09) / 2)
    assert stats.brier([0.5] * 4, [1, 0, 1, 0]) == pytest.approx(0.25)
    # clipping: a price of 1.0 on a loser costs -log(0.01)
    assert stats.log_loss([1.0], [0]) == pytest.approx(-math.log(0.01))
    assert stats.log_loss([0.7], [1]) == pytest.approx(-math.log(0.7))


def test_bins_edges_and_empty():
    bins = stats.reliability_bins([0.0, 0.05, 0.1, 0.95, 1.0], [0, 0, 1, 1, 1])
    assert len(bins) == 10
    assert bins[0]["n"] == 2 and bins[1]["n"] == 1 and bins[9]["n"] == 2
    assert bins[5]["n"] == 0 and bins[5]["hit_rate"] is None and bins[5]["ci"] == [None, None]


def test_murphy_identity():
    rng = np.random.default_rng(0)
    p = rng.random(5000)
    y = (rng.random(5000) < p).astype(float)
    m = stats.murphy(p, y)
    assert m["reliability"] - m["resolution"] + m["uncertainty"] + m["within_bin"] == pytest.approx(m["brier"], abs=1e-12)
    assert abs(m["within_bin"]) < 0.01


def test_spiegelhalter_null_is_standard_normal():
    rng = np.random.default_rng(1)
    zs = []
    for _ in range(400):
        p = rng.uniform(0.05, 0.95, 300)
        y = rng.random(300) < p
        zs.append(stats.spiegelhalter(p, y)[0])
    zs = np.array(zs)
    assert abs(zs.mean()) < 0.15
    assert 0.85 < zs.std() < 1.15


def test_spiegelhalter_detects_overconfidence():
    rng = np.random.default_rng(2)
    p = rng.uniform(0.05, 0.95, 2000)
    q = stats.overconfident_truth(p, 0.15)
    y = rng.random(2000) < q
    z, pval = stats.spiegelhalter(p, y)
    assert pval < 0.001


def test_overconfident_truth_never_crosses_half():
    q = stats.overconfident_truth([0.52, 0.9, 0.1, 0.5, 0.48], 0.1)
    assert list(np.round(q, 6)) == [0.5, 0.8, 0.2, 0.5, 0.5]


def test_mde_shrinks_with_sample_size():
    rng = np.random.default_rng(3)
    small, _ = stats.mde_overconfidence(rng.uniform(0.05, 0.95, 40), sims=500)
    large, _ = stats.mde_overconfidence(rng.uniform(0.05, 0.95, 1000), sims=500)
    assert large is not None and (small is None or small > large)


def test_bootstrap_interval_covers_true_difference():
    rng = np.random.default_rng(4)
    a, b = rng.normal(1.0, 1, 400), rng.normal(0.0, 1, 400)
    lo, hi = stats.bootstrap(lambda x, y: x.mean() - y.mean(), [a, b], n_boot=2000)
    assert lo < 1.0 < hi and lo > 0.5
