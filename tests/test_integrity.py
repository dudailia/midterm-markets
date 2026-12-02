"""Study-integrity tests: independent recomputation, pre-registration freeze, scope, verdict rules."""

import csv
import json
import math
import random
import subprocess

import numpy as np
import pytest

from conftest import RESULTS, ROOT, UNIVERSE
from mm import analyze
from mm.snapshots import SNAPSHOTS


def git(*a):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True)


# ---- pre-registration freeze ----

def test_prereg_tag_exists_and_file_unchanged_since():
    assert git("rev-parse", "-q", "--verify", "refs/tags/prereg-v1").returncode == 0
    diff = git("diff", "--stat", "prereg-v1", "--", "PREREGISTRATION.md", "data/universe/chosen_events.json")
    assert diff.stdout.strip() == "", "PREREGISTRATION.md or chosen_events.json changed after the tag; use DEVIATIONS.md"


def test_tag_is_annotated():
    assert git("cat-file", "-t", "prereg-v1").stdout.strip() == "tag"


def test_summary_uses_preregistered_constants(summary):
    m = summary["meta"]
    assert m["thresholds"] == {"safe": 0.90, "contested": 0.85}
    assert m["seeds"] == {"bootstrap": 20261103, "groundtruth": 20261104}
    assert m["snapshots"]["t0"] == "2026-11-03T23:00:00Z"
    assert m["snapshots"]["t30"] == "2026-10-04T23:00:00Z"
    assert summary["primary_t0"]["h1"]["diff_contested_minus_all"]["n_boot"] == 10_000


# ---- scope ----

def test_no_kalshi_data_anywhere():
    assert not (ROOT / "data" / "raw" / "kalshi").exists()
    assert not list((ROOT / "data" / "manifest").glob("kalshi*"))
    assert not list(UNIVERSE.glob("kalshi*"))
    for line in (ROOT / "data" / "manifest" / "polymarket.jsonl").open():
        assert "kalshi" not in line


def test_every_traded_listing_contract_is_included_or_logged(contracts):
    included = {c["contract_id"] for c in contracts}
    logged = {r["contract_id"] for r in csv.DictReader((RESULTS / "exclusions.csv").open()) if r["contract_id"]}
    for line in (UNIVERSE / "polymarket_markets.jsonl").open():
        m = json.loads(line)
        cid = f"polymarket:{m['market_id']}"
        assert cid in included or cid in logged, cid


def test_included_contract_counts_add_up(summary, contracts):
    c = summary["counts"]
    assert c["contracts_traded_settled"] == len(contracts)
    assert c["contracts_included"] + c["contracts_excluded_no_trade_24h"] == len(contracts)
    assert len(summary["contracts"]) == c["contracts_included"]


# ---- independent recomputation of the headline numbers ----

def test_headline_recomputed_independently(contracts, summary):
    """Recompute favorites, bands and accuracy from the built rows with separate, plain code."""
    by_race = {}
    for c in contracts:
        if c["p"]["t0"] is not None:
            by_race.setdefault(c["race_id"], []).append((c["p"]["t0"], c["won"]))
    won_all, won_con, n_safe = [], [], 0
    for rid, xs in by_race.items():
        top = max(p for p, _ in xs)
        if sum(1 for p, _ in xs if p == top) > 1:
            continue
        fav_won = next(w for p, w in xs if p == top)
        won_all.append(fav_won)
        if top >= 0.90:
            n_safe += 1
        if top < 0.85:
            won_con.append(fav_won)
    h1 = summary["primary_t0"]["h1"]
    assert h1["accuracy_all"]["n"] == len(won_all)
    assert h1["accuracy_all"]["value"] == pytest.approx(sum(won_all) / len(won_all))
    assert h1["accuracy_contested"]["value"] == pytest.approx(sum(won_con) / len(won_con))
    assert h1["share_safe"]["value"] == pytest.approx(n_safe / len(won_all))


def test_brier_recomputed_independently(contracts, summary):
    inc = [c for c in contracts if c["included_24h"]]
    b = sum((c["p"]["t0"] - c["won"]) ** 2 for c in inc) / len(inc)
    assert summary["primary_t0"]["contracts_all"]["brier"] == pytest.approx(b)
    assert summary["primary_t0"]["contracts_all"]["n"] == len(inc)


def test_snapshot_prices_match_an_independent_raw_scan(contracts):
    """For 40 random contracts, rescan the raw trade files with separate code and compare the T-0 and T-30 prices."""
    from mm import fetch

    paths = {}
    for line in (fetch.MANIFEST_DIR / "polymarket.jsonl").open():
        m = json.loads(line)
        if m["kind"] == "pm_trades":
            paths.setdefault(m["params"]["condition"], []).append(fetch.ROOT / m["path"])
    uni = {json.loads(x)["contract_id"]: json.loads(x) for x in (UNIVERSE / "polymarket_contracts.jsonl").open()}
    rng = random.Random(7)
    for c in rng.sample(contracts, 40):
        u = uni[c["contract_id"]]
        fills = {}
        for p in paths[u["condition_id"]]:
            for t in json.loads(p.read_bytes())["data"]:
                fills[(t["transaction_hash"], t["token_id"], t["proxy_wallet"], t["side"], t["size"], t["price"], t["timestamp"])] = t
        for snap in ("t0", "t30"):
            T = SNAPSHOTS[snap]
            best_ts, prices = None, []
            for t in fills.values():
                ts = int(t["timestamp"])
                if ts > T or t["token_id"] not in (u["yes_token"], u["no_token"]):
                    continue
                yp = float(t["price"]) if t["token_id"] == u["yes_token"] else 1 - float(t["price"])
                if best_ts is None or ts > best_ts:
                    best_ts, prices = ts, [yp]
                elif ts == best_ts:
                    prices.append(yp)
            if best_ts is None:
                assert c["p"][snap] is None
            else:
                assert c["last_trade_ts"][snap] == best_ts
                assert any(math.isclose(c["p"][snap], yp, abs_tol=1e-9) for yp in prices), (c["contract_id"], snap)


# ---- verdict rules (pre-registered), on synthetic inputs ----

def _fav(n_safe, n_con_won, n_con_lost, n_between=0):
    fav = {}
    i = 0
    for _ in range(n_safe):
        fav[f"r{i}"] = {"status": "ok", "price": 0.95, "won": True, "band": "safe"}; i += 1
    for _ in range(n_con_won):
        fav[f"r{i}"] = {"status": "ok", "price": 0.6, "won": True, "band": "contested"}; i += 1
    for _ in range(n_con_lost):
        fav[f"r{i}"] = {"status": "ok", "price": 0.6, "won": False, "band": "contested"}; i += 1
    for _ in range(n_between):
        fav[f"r{i}"] = {"status": "ok", "price": 0.87, "won": True, "band": "between"}; i += 1
    return fav


def test_h1_rules():
    assert analyze.h1_block(_fav(400, 50, 30))["verdict"] == "supported"
    assert analyze.h1_block(_fav(40, 50, 30))["verdict"] == "not-supported"  # safe share not above 0.5
    better = _fav(400, 60, 0)
    for k in list(better)[:120]:  # safe favorites lose often, contested ones never: contested beats overall
        better[k]["won"] = False
    assert analyze.h1_block(better)["verdict"] == "not-supported"
    assert analyze.h1_block(_fav(12, 4, 1))["verdict"] == "inconclusive-low-power"


def test_h2_rules():
    rng = np.random.default_rng(0)
    p = rng.uniform(0.15, 0.85, 3000)
    y = (rng.random(3000) < p).astype(float)
    assert analyze.h2_block(p, y, sims=300)["verdict"] == "supported"  # calibrated, large n: small MDE
    small = analyze.h2_block(p[:30], y[:30], sims=300)
    assert small["verdict"] in ("inconclusive-low-power", "not-supported") and (small["mde"] is None or small["mde"] > 0.10)
    q = np.where(p > 0.5, 0.5 + (p - 0.5) * 0.2, 0.5 - (0.5 - p) * 0.2)  # strongly overconfident prices
    y2 = (rng.random(3000) < q).astype(float)
    assert analyze.h2_block(p, y2, sims=300)["verdict"] == "not-supported"


def _contract(i, vol, p, won):
    return {"contract_id": f"c{i:04d}", "vol24h_usd": {"t0": vol}, "p": {"t0": p}, "won": won}


def test_h3_rules():
    rng = np.random.default_rng(1)
    worse_thin = [_contract(i, i, 0.5 if i < 300 else (0.9 if w else 0.1), w)
                  for i, w in enumerate(rng.random(900) < 0.5)]
    assert analyze.h3_block(worse_thin)["verdict"] == "supported"
    better_thin = [_contract(i, i, 0.5 if i >= 600 else (0.9 if w else 0.1), w)
                   for i, w in enumerate(rng.random(900) < 0.5)]
    assert analyze.h3_block(better_thin)["verdict"] == "not-supported"
    same = [_contract(i, i, 0.5, w) for i, w in enumerate(rng.random(90) < 0.5)]
    assert analyze.h3_block(same)["verdict"] == "inconclusive-low-power"


def test_h3_terciles_are_ordered_and_balanced(summary):
    t = summary["primary_t0"]["h3"]["terciles"]
    assert [x["tercile"] for x in t] == ["thin", "mid", "thick"]
    assert t[0]["vol_range_usd"][1] <= t[1]["vol_range_usd"][0] <= t[1]["vol_range_usd"][1] <= t[2]["vol_range_usd"][0]
    ns = [x["n"] for x in t]
    assert max(ns) - min(ns) <= 1 and sum(ns) == summary["primary_t0"]["h2"]["n"]


# ---- outputs ----

def test_figures_exist_at_linkedin_size():
    from matplotlib.image import imread

    for name in ("a-safe-vs-contested", "b-reliability-t0", "c-convergence", "d-implied-vs-actual"):
        p = RESULTS / "figures" / f"{name}.png"
        assert p.exists(), name
        h, w = imread(p).shape[:2]
        assert (w, h) == (2160, 2700)


def test_prose_has_no_em_dashes():
    for name in ("README.md", "PREREGISTRATION.md", "DEVIATIONS.md", "DECISIONS.md", "PLAN.md", "SCHEMA.md"):
        p = ROOT / name
        if p.exists():
            assert "—" not in p.read_text(), name


def test_groundtruth_all_match():
    rows = list(csv.DictReader((RESULTS / "groundtruth_check.csv").open()))
    assert len(rows) == 20 and all(r["match"] == "yes" for r in rows)
    assert all(r["url"].startswith("https://") for r in rows)


def test_summary_page_numbers_come_from_summary(summary):
    from mm import summary_pdf

    page = summary_pdf.html(summary)
    h1 = summary["primary_t0"]["h1"]
    for x in (f"{100 * h1['accuracy_all']['value']:.1f}%", f"{100 * h1['accuracy_contested']['value']:.1f}%",
              f"{100 * h1['share_safe']['value']:.1f}%", f"p = {summary['primary_t0']['h2']['p_value']:.2f}"):
        assert x in page, x
    assert (ROOT / "SUMMARY.pdf").exists()


# ---- post-hoc additions (not pre-registered), recomputed with separate plain code ----

def _race_favorites_t0(summary, band):
    return [(r["favorite_p_t0"], r["favorite_won_t0"]) for r in summary["races"]
            if r["favorite_status_t0"] == "ok" and r["band_t0"] == band]


def test_post_hoc_h2_once_per_race(summary):
    """Spiegelhalter z with one contract per contested race (the T-0 favorite), computed by hand."""
    xs = _race_favorites_t0(summary, "contested")
    num = sum((float(w) - p) * (1 - 2 * p) for p, w in xs)
    var = sum((1 - 2 * p) ** 2 * p * (1 - p) for p, w in xs)
    z = num / math.sqrt(var)
    pval = math.erfc(abs(z) / math.sqrt(2))
    h = summary["post_hoc"]["h2_per_race"]
    assert h["n"] == len(xs) == summary["primary_t0"]["h1"]["accuracy_contested"]["n"]
    assert h["z"] == pytest.approx(z) and h["p_value"] == pytest.approx(pval)
    from mm import stats
    mde, _ = stats.mde_overconfidence(np.array([p for p, _ in xs]), sims=2000, seed=20261103)
    assert h["mde"] == mde
    # the pre-registered H2 rule applied to this sample gives the same card as the published H2 verdict
    card = "not-supported" if pval < 0.05 else ("supported" if mde is not None and mde <= 0.10 else "inconclusive-low-power")
    assert card == h["verdict_under_h2_rule"] == summary["verdicts"]["h2"] and h["h2_verdict_unchanged"] is True
    assert "post-hoc" in summary["post_hoc"]["note"].lower()


def test_post_hoc_race_clustered_check_uses_the_h2_contracts(summary):
    c = summary["post_hoc"]["h2_per_race"]["check_race_clustered"]
    assert c["n_contracts"] == summary["primary_t0"]["h2"]["n"]
    assert c["n_races"] == summary["primary_t0"]["h1"]["accuracy_contested"]["n"]


def test_post_hoc_implied_vs_actual(summary):
    h1 = summary["primary_t0"]["h1"]
    for band in ("contested", "between", "safe"):
        xs = _race_favorites_t0(summary, band)
        row = summary["post_hoc"]["implied_vs_actual"][band]
        assert row["n"] == len(xs) == h1[f"accuracy_{band}"]["n"]
        assert row["mean_favorite_price"] == pytest.approx(sum(p for p, _ in xs) / len(xs))
        assert row["wins"] == sum(1 for _, w in xs if w) == h1[f"accuracy_{band}"]["k"]
        assert row["ci"] == h1[f"accuracy_{band}"]["ci"]


def test_post_hoc_upsets_are_every_losing_favorite(summary):
    u = summary["post_hoc"]["upsets"]
    lost = {r["race_id"]: r for r in summary["races"] if r["favorite_status_t0"] == "ok" and r["favorite_won_t0"] is False}
    h1 = summary["primary_t0"]["h1"]["accuracy_all"]
    assert len(u) == len(lost) == h1["n"] - h1["k"]
    assert [r["favorite_p_t0"] for r in u] == sorted((r["favorite_p_t0"] for r in u), reverse=True)
    for r in u:
        assert r["favorite_p_t0"] == lost[r["race_id"]]["favorite_p_t0"]
        assert r["winner_p_t0"] == lost[r["race_id"]]["winner_p"]["t0"]
        assert r["band_t0"] == lost[r["race_id"]]["band_t0"]


def test_core_does_not_mutate_its_inputs(contracts):
    import copy
    rows = copy.deepcopy(contracts)
    analyze.core(rows, "included_24h", "p", with_mde=False)
    assert rows == contracts
