"""Pre-registered analysis -> results/summary.json.

Primary snapshot T-0. Everything here follows PREREGISTRATION.md at tag prereg-v1.
Secondary (robustness, not used for verdicts): 168-hour no-trade window, and
Polymarket's own price-history series in place of the last trade.
"""

from __future__ import annotations

import json
import subprocess
from collections import defaultdict
from datetime import datetime, timezone

import numpy as np

from mm import fetch, stats
from mm.snapshots import SNAPSHOTS

DERIVED = fetch.ROOT / "data" / "derived"
RESULTS = fetch.ROOT / "results"
SEED = 20261103
N_BOOT = 10_000
SAFE, CONTESTED = 0.90, 0.85


def iso(ts):
    return datetime.fromtimestamp(ts, timezone.utc).isoformat().replace("+00:00", "Z")


def git(*args):
    return subprocess.check_output(["git", *args], cwd=fetch.ROOT, text=True).strip()


def band(p):
    if p is None:
        return None
    return "safe" if p >= SAFE else ("contested" if p < CONTESTED else "between")


def race_favorites(contracts, price_key, snap):
    """Favorite per race over every traded contract with a price at the snapshot."""
    by = defaultdict(list)
    for c in contracts:
        p = c[price_key][snap]
        if p is not None:
            by[c["race_id"]].append((p, c["contract_id"], c["won"]))
    fav = {}
    for rid, xs in by.items():
        top = max(p for p, _, _ in xs)
        lead = [x for x in xs if x[0] == top]
        if len(lead) > 1:
            fav[rid] = {"status": "tie", "price": top, "won": None, "band": None}
        else:
            fav[rid] = {"status": "ok", "price": top, "won": lead[0][2], "band": band(top), "contract_id": lead[0][1]}
    return fav


def acc_block(won_list):
    n = len(won_list)
    k = int(sum(won_list))
    lo, hi = stats.wilson(k, n)
    return {"value": (k / n) if n else None, "k": k, "n": n, "ci": [lo, hi]}


def contract_metrics(p, y):
    p, y = np.asarray(p, float), np.asarray(y, float)
    if len(p) == 0:
        return {"n": 0, "brier": None, "log_loss": None, "murphy": None, "ece": None}
    bins = stats.reliability_bins(p, y)
    return {"n": int(len(p)), "brier": stats.brier(p, y), "log_loss": stats.log_loss(p, y),
            "murphy": stats.murphy(p, y), "ece": stats.ece(bins), "bins": bins}


def h1_block(fav):
    ok = [f for f in fav.values() if f["status"] == "ok"]
    won = np.array([f["won"] for f in ok], float)
    is_c = np.array([f["band"] == "contested" for f in ok])
    is_s = np.array([f["band"] == "safe" for f in ok])
    share_safe = {"value": float(is_s.mean()), "k": int(is_s.sum()), "n": int(len(ok))}
    acc_all = acc_block(list(won))
    acc_c = acc_block(list(won[is_c]))
    acc_s = acc_block(list(won[is_s]))
    acc_b = acc_block(list(won[~is_c & ~is_s]))
    data = np.stack([won, is_c.astype(float)], axis=1)

    def diff(sample):
        c = sample[:, 1] == 1
        if not c.any():
            return np.nan
        return sample[c, 0].mean() - sample[:, 0].mean()

    lo, hi, n_undefined = stats.bootstrap_with_count(lambda s: diff(s), [data], n_boot=N_BOOT, seed=SEED)
    d = acc_c["value"] - acc_all["value"]
    if share_safe["value"] > 0.5 and hi < 0:
        verdict = "supported"
    elif share_safe["value"] > 0.5 and lo <= 0 <= hi:
        verdict = "inconclusive-low-power"
    else:
        verdict = "not-supported"
    return {"share_safe": share_safe, "accuracy_all": acc_all, "accuracy_contested": acc_c,
            "accuracy_safe": acc_s, "accuracy_between": acc_b,
            "diff_contested_minus_all": {"value": d, "ci": [lo, hi], "n_boot": N_BOOT, "seed": SEED,
                                         "n_resamples_without_contested": n_undefined},
            "n_ties": sum(1 for f in fav.values() if f["status"] == "tie"), "verdict": verdict}


def h2_block(p, y, sims=2000):
    z, pval = stats.spiegelhalter(p, y)
    mde, powers = stats.mde_overconfidence(p, sims=sims, seed=SEED)
    if pval is not None and pval < 0.05:
        verdict = "not-supported"
    elif mde is not None and mde <= 0.10:
        verdict = "supported"
    else:
        verdict = "inconclusive-low-power"
    return {"n": int(len(p)), "z": z, "p_value": pval, "mde": mde, "mde_definition":
            "smallest shift d toward 0.5 (overconfidence) detected with 80% power at alpha 0.05, 2,000 simulations",
            "power_curve": powers, "mean_price": float(np.mean(p)), "win_rate": float(np.mean(y)), "verdict": verdict}


def h3_block(cs, vol_key="vol24h_usd", price_key="p"):
    order = sorted(cs, key=lambda c: (c[vol_key]["t0"], c["contract_id"]))
    parts = np.array_split(np.arange(len(order)), 3)
    names = ["thin", "mid", "thick"]
    terciles, arrays = [], {}
    for name, ix in zip(names, parts):
        grp = [order[i] for i in ix]
        p = np.array([c[price_key]["t0"] for c in grp], float)
        y = np.array([c["won"] for c in grp], float)
        sq = (p - y) ** 2
        arrays[name] = sq
        decided = p != 0.5
        hit = ((p > 0.5) == (y == 1))[decided]
        vols = [c[vol_key]["t0"] for c in grp]
        terciles.append({"tercile": name, "n": len(grp), "vol_range_usd": [min(vols), max(vols)],
                         "brier": float(sq.mean()), "directional_hit_rate": float(hit.mean()) if len(hit) else None,
                         "mean_price": float(p.mean()), "win_rate": float(y.mean())})
    lo, hi = stats.bootstrap(lambda a, b: a.mean() - b.mean(), [arrays["thin"], arrays["thick"]], n_boot=N_BOOT, seed=SEED)
    d = float(arrays["thin"].mean() - arrays["thick"].mean())
    verdict = "supported" if lo > 0 else ("not-supported" if hi < 0 else "inconclusive-low-power")
    return {"terciles": terciles, "diff_thin_minus_thick": {"value": d, "ci": [lo, hi], "n_boot": N_BOOT, "seed": SEED},
            "verdict": verdict}


def core(contracts_all, include_key, price_key, with_mde=True):
    """All primary metrics at T-0 for one choice of contract set and price source."""
    fav0 = race_favorites(contracts_all, price_key, "t0")
    inc = [c for c in contracts_all if c[include_key] and c[price_key]["t0"] is not None]
    band_t0 = {c["contract_id"]: fav0.get(c["race_id"], {}).get("band") for c in inc}  # no mutation of the inputs
    contested = [c for c in inc if band_t0[c["contract_id"]] == "contested"]
    p_all = [c[price_key]["t0"] for c in inc]
    y_all = [float(c["won"]) for c in inc]
    p_c = np.array([c[price_key]["t0"] for c in contested], float)
    y_c = np.array([float(c["won"]) for c in contested], float)
    out = {
        "h1": h1_block(fav0),
        "contracts_all": contract_metrics(p_all, y_all),
        "contracts_contested": contract_metrics(p_c, y_c),
        "contracts_safe": contract_metrics([c[price_key]["t0"] for c in inc if band_t0[c["contract_id"]] == "safe"],
                                           [float(c["won"]) for c in inc if band_t0[c["contract_id"]] == "safe"]),
        "h3": h3_block(contested, price_key=price_key),
    }
    out["h2"] = h2_block(p_c, y_c) if with_mde else {"n": int(len(p_c)), **dict(zip(["z", "p_value"], stats.spiegelhalter(p_c, y_c)))}
    return out, fav0, inc


def by_snapshot(contracts_all, inc_ids):
    out = {}
    for snap in SNAPSHOTS:
        fav = race_favorites(contracts_all, "p", snap)
        inc = [c for c in contracts_all if c["contract_id"] in inc_ids and c["p"][snap] is not None]
        con = [c for c in inc if fav.get(c["race_id"], {}).get("band") == "contested"]
        ok = [f for f in fav.values() if f["status"] == "ok"]
        out[snap] = {
            "ts": iso(SNAPSHOTS[snap]),
            "accuracy_all": acc_block([f["won"] for f in ok]),
            "accuracy_contested": acc_block([f["won"] for f in ok if f["band"] == "contested"]),
            "accuracy_safe": acc_block([f["won"] for f in ok if f["band"] == "safe"]),
            "share_safe": {"value": float(np.mean([f["band"] == "safe" for f in ok])), "n": len(ok)},
            "n_contested_races": sum(f["band"] == "contested" for f in ok),
            "n_ties": sum(1 for f in fav.values() if f["status"] == "tie"),
            "contracts_all": contract_metrics([c["p"][snap] for c in inc], [float(c["won"]) for c in inc]),
            "contracts_contested": contract_metrics([c["p"][snap] for c in con], [float(c["won"]) for c in con]),
        }
    return out


def power_note(h2):
    if h2["mde"] is None:
        return (f"With {h2['n']} contested contracts, the test cannot detect even a 0.30 overconfidence shift "
                f"with 80% power, so a non-significant result says little.")
    return (f"With {h2['n']} contested contracts, the smallest overconfidence shift the test detects with 80% power "
            f"is {h2['mde']:.3f} (prices pulled that far toward 0.5).")


def by_office(fav0):
    out = {}
    for office in ("senate", "governor", "house"):
        ok = [f for rid, f in fav0.items() if f["status"] == "ok" and rid.split("-")[1] == office]
        out[office] = {"accuracy_all": acc_block([f["won"] for f in ok]),
                       "accuracy_contested": acc_block([f["won"] for f in ok if f["band"] == "contested"]),
                       "share_safe": {"value": float(np.mean([f["band"] == "safe" for f in ok])), "n": len(ok)}}
    return out


POST_HOC_NOTE = ("Post-hoc, not part of the pre-registered analysis. Added 2026-12-01, after the results were "
                 "published, and not used for any verdict. See DEVIATIONS.md.")


def race_clustered_spiegelhalter(contracts_by_race):
    """Spiegelhalter z with the null variance taken per race: exactly one contract in a race wins, with
    probabilities proportional to the prices. Races with one included contract use the binomial variance."""
    num = var = 0.0
    for xs in contracts_by_race.values():
        p = np.array([x[0] for x in xs], float)
        y = np.array([x[1] for x in xs], float)
        a = 1 - 2 * p
        num += float(np.sum((y - p) * a))
        if len(p) == 1:
            var += float(a[0] ** 2 * p[0] * (1 - p[0]))
        else:
            q = p / p.sum()
            var += float(np.sum(a * a * q) - np.sum(a * q) ** 2)
    z = num / np.sqrt(var)
    return float(z), float(2 * stats.norm.sf(abs(z)))


def upsets(fav0, contracts, races_built):
    """Every race whose single T-0 favorite lost, most confident favorite first. Descriptive."""
    by_id = {c["contract_id"]: c for c in contracts}
    winner = {c["race_id"]: c for c in contracts if c["won"]}
    out = []
    for rid, f in fav0.items():
        if f["status"] != "ok" or f["won"]:
            continue
        fc, w = by_id[f["contract_id"]], winner[rid]
        out.append({"race_id": rid, "label": races_built[rid]["label"], "band_t0": f["band"],
                    "favorite_outcome_label": fc["outcome_label"], "favorite_p_t0": f["price"],
                    "winner_outcome_label": w["outcome_label"], "winner_p_t0": w["p"]["t0"]})
    return sorted(out, key=lambda r: (-r["favorite_p_t0"], r["race_id"]))


def post_hoc_block(fav0, contested_contracts, h2_verdict, contracts, races_built):
    """Post-hoc additions: H2 counted once per race, and implied vs actual favorite win rates by band."""
    con = sorted((f for f in fav0.values() if f["status"] == "ok" and f["band"] == "contested"), key=lambda f: f["contract_id"])
    p = np.array([f["price"] for f in con], float)
    y = np.array([float(f["won"]) for f in con], float)
    z, pval = stats.spiegelhalter(p, y)
    mde, powers = stats.mde_overconfidence(p, sims=2000, seed=SEED)
    if pval is not None and pval < 0.05:
        verdict = "not-supported"
    elif mde is not None and mde <= 0.10:
        verdict = "supported"
    else:
        verdict = "inconclusive-low-power"
    by_race = defaultdict(list)
    for c in contested_contracts:
        by_race[c["race_id"]].append((c["p"]["t0"], float(c["won"])))
    zc, pc = race_clustered_spiegelhalter(by_race)
    implied = {}
    for b in ("contested", "between", "safe"):
        fs = [f for f in fav0.values() if f["status"] == "ok" and f["band"] == b]
        a = acc_block([f["won"] for f in fs])
        implied[b] = {"n": a["n"], "mean_favorite_price": float(np.mean([f["price"] for f in fs])),
                      "wins": a["k"], "win_rate": a["value"], "ci": a["ci"]}
    return {
        "note": POST_HOC_NOTE,
        "h2_per_race": {
            "unit": "one contract per contested race: the T-0 favorite",
            "n": int(len(p)), "z": z, "p_value": pval, "mde": mde, "power_curve": powers,
            "mean_price": float(p.mean()), "win_rate": float(y.mean()),
            "verdict_under_h2_rule": verdict, "h2_verdict": h2_verdict, "h2_verdict_unchanged": verdict == h2_verdict,
            "check_race_clustered": {"n_contracts": sum(len(v) for v in by_race.values()), "n_races": len(by_race),
                                     "z": zc, "p_value": pc,
                                     "definition": "all contested contracts, null variance taken per race (one winner per race)"},
        },
        "implied_vs_actual": implied,
        "upsets": upsets(fav0, contracts, races_built),
    }


def main():
    contracts = json.loads((DERIVED / "contracts.json").read_text())
    races_built = json.loads((DERIVED / "races.json").read_text())
    manifest = [json.loads(x) for x in (fetch.MANIFEST_DIR / "polymarket.jsonl").open()]
    price_kinds = {"pm_trades", "pm_hist_300", "pm_hist_10800", "pm_asof"}
    fetched = sorted(m["fetched_at"] for m in manifest if m["kind"] in price_kinds)
    excl_counts = {}
    import csv
    for r in csv.DictReader((RESULTS / "exclusions_counts.csv").open()):
        excl_counts[f"{r['stage']}/{r['reason']}"] = int(r["count"])

    primary, fav0, inc = core(contracts, "included_24h", "p")
    inc_ids = {c["contract_id"] for c in inc}
    snaps = by_snapshot(contracts, inc_ids)
    rob_168, _, inc168 = core(contracts, "included_168h", "p")
    rob_hist, _, _ = core(contracts, "included_24h", "p_hist")

    # per-race and per-contract rows for the site bundle
    winner_p = {c["race_id"]: {s: c["p"][s] for s in ("t30", "t7", "t1", "t0")} for c in contracts if c["won"]}
    race_rows = []
    for rid in sorted(races_built):
        rb = races_built[rid]
        f = fav0.get(rid, {"status": "no_price"})
        race_rows.append({"race_id": rid, "label": rb["label"], "office": rb["office"], "state": rb["state"],
                          "district": rb["district"] if rb["office"] == "house" else None,
                          "venues": ["polymarket"], "favorite_status_t0": f["status"],
                          "favorite_price_t0": f.get("price"), "band_t0": f.get("band"),
                          "contested_t0": f.get("band") == "contested" if f["status"] == "ok" else None,
                          "favorite_won_t0": f.get("won") if f["status"] == "ok" else None, "gap_t0": None,
                          "favorite_p_t0": f.get("price") if f["status"] == "ok" else None,
                          "winner_p": winner_p.get(rid, {s: None for s in ("t30", "t7", "t1", "t0")})})
    contract_rows = [{"id": c["contract_id"], "venue": "polymarket", "race_id": c["race_id"],
                      "outcome_label": c["outcome_label"], "won": c["won"],
                      "p": {s: c["p"][s] for s in ("t30", "t7", "t1", "t0")},
                      "stale_s": {"t0": c["stale_s"]["t0"]}, "vol24h_usd": c["vol24h_usd"]["t0"]}
                     for c in sorted(inc, key=lambda c: c["contract_id"])]
    winners = {c["race_id"]: c for c in contracts if c["won"]}
    series = {rid: {"winner_outcome_label": w["outcome_label"], "polymarket": w["series"]} for rid, w in sorted(winners.items())}

    summary = {
        "meta": {
            "prereg_tag": "prereg-v1",
            "prereg_commit": git("rev-list", "-n", "1", "prereg-v1"),
            "analysis_commit": git("rev-parse", "HEAD"),
            "generated_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "data_pulled_at": fetched[-1], "data_pull_started_at": fetched[0],
            "snapshots": {k: iso(v) for k, v in SNAPSHOTS.items()},
            "venue": {"id": "polymarket", "label": "Polymarket", "source_url": "https://docs.polymarket.com",
                      "coverage_note": "Polymarket international exchange (on-chain, Polygon) via the public Gamma, Data and CLOB APIs. Polymarket US is a separate exchange and is not covered. Kalshi is not covered (its API terms limit use to a member's own trading)."},
            "thresholds": {"safe": SAFE, "contested": CONTESTED},
            "seeds": {"bootstrap": SEED, "groundtruth": 20261104},
            "brier_coinflip": 0.25,
            "series_step_hours": 6,
            "synthetic": False,
        },
        "counts": {
            "races": len(races_built), "races_with_favorite_t0": primary["h1"]["share_safe"]["n"],
            "contracts_traded_settled": len(contracts), "contracts_included": len(inc),
            "contracts_excluded_no_trade_24h": sum(1 for c in contracts if not c["included_24h"]),
            "contracts_excluded_total": sum(v for k, v in excl_counts.items() if k.split("/")[1] in
                                            ("never_traded", "unsettled", "duplicate_event", "fractional_or_voided",
                                             "settlement_mismatch", "race_winner_count", "no_trade_24h_before_t0")),
            "races_on_both": 0,
            "exclusions": excl_counts,
        },
        "primary_t0": primary,
        "by_snapshot": snaps,
        "by_office_t0": by_office(fav0),
        "secondary": {
            "note": "Robustness checks, pre-registered, not used for verdicts.",
            "window_168h": rob_168,
            "price_history_series": rob_hist,
        },
        "power_note": power_note(primary["h2"]),
        "post_hoc": post_hoc_block(fav0, [c for c in inc if fav0.get(c["race_id"], {}).get("band") == "contested"],
                                   primary["h2"]["verdict"], contracts, races_built),
        "verdicts": {"h1": primary["h1"]["verdict"], "h2": primary["h2"]["verdict"], "h3": primary["h3"]["verdict"]},
        "races": race_rows,
        "contracts": contract_rows,
        "series": series,
    }
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=1, default=float) + "\n")
    h = primary
    print("verdicts", summary["verdicts"])
    print("share_safe", h["h1"]["share_safe"], "\nacc_all", h["h1"]["accuracy_all"], "\nacc_contested", h["h1"]["accuracy_contested"])
    print("diff", h["h1"]["diff_contested_minus_all"])
    print("h2", {k: v for k, v in h["h2"].items() if k != "power_curve"})
    print("h3", h["h3"])


if __name__ == "__main__":
    main()
