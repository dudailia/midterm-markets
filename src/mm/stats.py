"""Pure statistics used by the analysis. No I/O."""

from __future__ import annotations

import math

import numpy as np
from scipy.stats import norm

Z95 = float(norm.ppf(0.975))


def wilson(k: int, n: int, z: float = Z95):
    """Wilson score interval for k successes in n trials."""
    if n == 0:
        return (None, None)
    ph = k / n
    den = 1 + z * z / n
    centre = (ph + z * z / (2 * n)) / den
    half = z * math.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / den
    return (max(0.0, centre - half), min(1.0, centre + half))


def brier(p, y) -> float:
    p, y = np.asarray(p, float), np.asarray(y, float)
    return float(np.mean((p - y) ** 2))


def log_loss(p, y, lo: float = 0.01, hi: float = 0.99) -> float:
    p = np.clip(np.asarray(p, float), lo, hi)
    y = np.asarray(y, float)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def bin_index(p, nbins: int = 10):
    """Equal-width bins on [0, 1]; a price of exactly 1.0 goes in the top bin."""
    p = np.asarray(p, float)
    return np.minimum((p * nbins).astype(int), nbins - 1)


def reliability_bins(p, y, nbins: int = 10):
    p, y = np.asarray(p, float), np.asarray(y, float)
    idx = bin_index(p, nbins) if len(p) else np.array([], int)
    out = []
    for b in range(nbins):
        m = idx == b
        n = int(m.sum())
        lo, hi = round(b / nbins, 10), round((b + 1) / nbins, 10)
        if n == 0:
            out.append({"lo": lo, "hi": hi, "n": 0, "mean_price": None, "hit_rate": None, "ci": [None, None]})
            continue
        k = int(y[m].sum())
        ci = wilson(k, n)
        out.append({"lo": lo, "hi": hi, "n": n, "mean_price": float(p[m].mean()), "hit_rate": k / n, "ci": [ci[0], ci[1]]})
    return out


def murphy(p, y, nbins: int = 10):
    """Binned Murphy decomposition. brier = reliability - resolution + uncertainty + within_bin."""
    p, y = np.asarray(p, float), np.asarray(y, float)
    n = len(p)
    obar = float(y.mean())
    idx = bin_index(p, nbins)
    rel = res = 0.0
    for b in range(nbins):
        m = idx == b
        nk = int(m.sum())
        if nk == 0:
            continue
        pk, ok = float(p[m].mean()), float(y[m].mean())
        rel += nk * (pk - ok) ** 2
        res += nk * (ok - obar) ** 2
    rel, res = rel / n, res / n
    unc = obar * (1 - obar)
    bs = brier(p, y)
    return {"brier": bs, "reliability": rel, "resolution": res, "uncertainty": unc, "within_bin": bs - (rel - res + unc)}


def ece(bins) -> float:
    n = sum(b["n"] for b in bins)
    return float(sum(b["n"] * abs(b["mean_price"] - b["hit_rate"]) for b in bins if b["n"]) / n)


def spiegelhalter(p, y):
    """Spiegelhalter z-test for calibration. Returns (z, two-sided p)."""
    p, y = np.asarray(p, float), np.asarray(y, float)
    num = float(np.sum((y - p) * (1 - 2 * p)))
    var = float(np.sum((1 - 2 * p) ** 2 * p * (1 - p)))
    if var <= 0:
        return (None, None)
    z = num / math.sqrt(var)
    return (z, float(2 * norm.sf(abs(z))))


def overconfident_truth(p, d: float):
    """True probability = price moved d toward 0.5, never past it."""
    p = np.asarray(p, float)
    return np.where(p > 0.5, np.maximum(p - d, 0.5), np.where(p < 0.5, np.minimum(p + d, 0.5), 0.5))


def mde_overconfidence(p, alpha=0.05, power=0.80, sims=2000, seed=20261103, step=0.005, max_d=0.30):
    """Smallest overconfidence shift d at which the Spiegelhalter test rejects in >= power of sims."""
    p = np.asarray(p, float)
    rng = np.random.default_rng(seed)
    grid = np.round(np.arange(step, max_d + step / 2, step), 6)
    powers = {}
    for d in grid:
        q = overconfident_truth(p, d)
        y = rng.random((sims, len(p))) < q
        num = ((y - p) * (1 - 2 * p)).sum(axis=1)
        var = float(np.sum((1 - 2 * p) ** 2 * p * (1 - p)))
        z = num / math.sqrt(var)
        pw = float(np.mean(2 * norm.sf(np.abs(z)) < alpha))
        powers[float(d)] = pw
        if pw >= power:
            return float(d), powers
    return None, powers


def bootstrap(stat_fn, groups, n_boot=10_000, seed=20261103):
    """Percentile bootstrap. `groups` is a list of arrays resampled independently; stat_fn(*samples) -> float."""
    lo, hi, _ = bootstrap_with_count(stat_fn, groups, n_boot, seed)
    return lo, hi


def bootstrap_with_count(stat_fn, groups, n_boot=10_000, seed=20261103):
    """As bootstrap(), also returning how many resamples gave an undefined statistic (NaN); those are dropped."""
    rng = np.random.default_rng(seed)
    vals = np.empty(n_boot)
    for i in range(n_boot):
        samples = [g[rng.integers(0, len(g), len(g))] for g in groups]
        vals[i] = stat_fn(*samples)
    ok = vals[~np.isnan(vals)]
    if len(ok) == 0:
        return float("nan"), float("nan"), int(n_boot)
    return float(np.percentile(ok, 2.5)), float(np.percentile(ok, 97.5)), int(n_boot - len(ok))
