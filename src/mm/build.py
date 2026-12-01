"""Build the tidy contract and race tables from the raw Polymarket cache.

Inputs (all local):
  data/universe/polymarket_contracts.jsonl   traded contracts settled to 0/1 (from mm.races)
  data/universe/exclusions_listing.jsonl     listing-stage exclusions
  data/raw/polymarket/pm_trades/*            every fill per market condition
  data/raw/polymarket/pm_hist_300/*          5-minute price-history buckets
  data/raw/polymarket/pm_hist_10800/*        3-hour price history (settlement point check)

Outputs:
  data/derived/contracts.json   one row per included contract with prices at each snapshot
  data/derived/races.json       one row per race with the favorite at each snapshot
  data/derived/series.json      winner-contract price path, 6-hour steps, T-30 to T-0
  results/exclusions.csv        every exclusion with stage, reason and detail
  results/exclusions_counts.csv counts by stage and reason

Pre-registered rules applied here (PREREGISTRATION.md):
  - price at T = last trade at or before T, either token, NO converted to 1 - p
  - staleness = T - time of that trade
  - 24-hour volume = sum of size x price over trades in (T - 24h, T]
  - contracts with no trade in the 24 hours before T-0 are excluded (contract-level units)
  - race favorite = highest last-trade price over every traded contract in the race
"""

from __future__ import annotations

import csv
import json
from collections import defaultdict

from mm import fetch
from mm.snapshots import DAY, SNAPSHOTS, T0

U = fetch.ROOT / "data" / "universe"
RAW = fetch.RAW / "polymarket"
DERIVED = fetch.ROOT / "data" / "derived"
RESULTS = fetch.ROOT / "results"
MANIFEST = fetch.MANIFEST_DIR / "polymarket.jsonl"

SAFE = 0.90
CONTESTED = 0.85
SERIES_STEP = 6 * 3600


def band(fav_price):
    if fav_price is None:
        return None
    if fav_price >= SAFE:
        return "safe"
    if fav_price < CONTESTED:
        return "contested"
    return "between"


def load_jsonl(p):
    with open(p) as f:
        return [json.loads(x) for x in f]


def manifest_index():
    """(kind, key param value) -> list of raw paths, in fetch order."""
    idx = defaultdict(list)
    for m in load_jsonl(MANIFEST):
        k = m["kind"]
        if k == "pm_trades":
            idx[(k, m["params"]["condition"])].append(fetch.ROOT / m["path"])
        elif k in ("pm_hist_300", "pm_hist_10800", "pm_asof"):
            tok = m["params"].get("token_id")
            if tok:
                idx[(k, tok)].append(fetch.ROOT / m["path"])
    return idx


def trades_for(cond: str, idx) -> list[dict]:
    """All fills for a condition, de-duplicated, in feed order (newest first)."""
    seen, out = set(), []
    for p in idx.get(("pm_trades", cond), []):
        for t in fetch.load(p).get("data") or []:
            key = (t.get("transaction_hash"), t.get("token_id"), t.get("proxy_wallet"), t.get("side"),
                   t.get("size"), t.get("price"), t.get("timestamp"))
            if key in seen:
                continue
            seen.add(key)
            out.append(t)
    return out


def yes_trades(trades: list[dict], yes_token: str, no_token: str):
    """Convert fills to (ts, yes_price, usd_notional, feed_order). Unknown tokens are dropped."""
    out = []
    for i, t in enumerate(trades):
        tok = t.get("token_id")
        p = float(t["price"])
        size = float(t["size"])
        if tok == yes_token:
            yp = p
        elif tok == no_token:
            yp = 1.0 - p
        else:
            continue
        out.append((int(t["timestamp"]), yp, size * p, i))
    return out


def last_at_or_before(yt, T):
    """Last trade with ts <= T. Ties on ts: the first in feed order (the feed is newest first)."""
    best = None
    for ts, yp, usd, i in yt:
        if ts > T:
            continue
        if best is None or ts > best[0] or (ts == best[0] and i < best[3]):
            best = (ts, yp, usd, i)
    return best


def volume_window(yt, T, seconds):
    return sum(usd for ts, yp, usd, i in yt if T - seconds < ts <= T)


def history_points(paths, drop_settlement=True):
    """Price-history points (ts, price, res). Settlement points (resolution_seconds 0) are dropped."""
    pts = {}
    settle = []
    for p in paths:
        for d in fetch.load(p).get("data") or []:
            r = int(d.get("resolution_seconds", -1))
            if r == 0:
                settle.append((int(d["timestamp"]), float(d["price"])))
                if drop_settlement:
                    continue
            pts[int(d["timestamp"])] = (float(d["price"]), r)
    return sorted((ts, pr, r) for ts, (pr, r) in pts.items()), settle


def hist_at(points, T):
    """Last bucket that closes at or before T: bucket start + width <= T."""
    best = None
    for ts, pr, r in points:
        if ts + max(r, 0) <= T:
            best = (ts, pr, r)
        else:
            break
    return best


def build():
    DERIVED.mkdir(parents=True, exist_ok=True)
    RESULTS.mkdir(parents=True, exist_ok=True)
    contracts = load_jsonl(U / "polymarket_contracts.jsonl")
    races_meta = json.loads((U / "races.json").read_text())
    excl = load_jsonl(U / "exclusions_listing.jsonl")
    for slug in (U / "polymarket_unmatched_slugs.txt").read_text().split():
        excl.append({"stage": "listing", "race_id": "", "contract_id": "", "reason": "out_of_scope_event",
                     "detail": f"event slug {slug} is not a Senate, House or governor race-winner market"})
    idx = manifest_index()

    rows = []
    for c in contracts:
        trades = trades_for(c["condition_id"], idx)
        yt = yes_trades(trades, c["yes_token"], c["no_token"])
        hist, _ = history_points(idx.get(("pm_hist_300", c["yes_token"]), []))
        _, settle3h = history_points(idx.get(("pm_hist_10800", c["yes_token"]), []), drop_settlement=False)
        row = {
            "contract_id": c["contract_id"], "race_id": c["race_id"], "office": c["office"],
            "outcome_label": c["outcome_label"], "won": c["settlement_yes"] == 1.0,
            "settlement": c["settlement_yes"], "yes_token": c["yes_token"],
            "n_trades_total": len(yt), "p": {}, "last_trade_ts": {}, "stale_s": {}, "vol24h_usd": {},
            "vol168h_usd": {}, "p_hist": {},
            "onchain_payout": settle3h[-1][1] if settle3h else None,
            "source": "polymarket-api", "synthetic": False,
        }
        for name, T in SNAPSHOTS.items():
            lt = last_at_or_before(yt, T)
            row["p"][name] = lt[1] if lt else None
            row["last_trade_ts"][name] = lt[0] if lt else None
            row["stale_s"][name] = (T - lt[0]) if lt else None
            row["vol24h_usd"][name] = volume_window(yt, T, DAY)
            row["vol168h_usd"][name] = volume_window(yt, T, 7 * DAY)
            h = hist_at(hist, T)
            row["p_hist"][name] = h[1] if h else None
        # series: 6-hour steps from T-30 to T-0 on the 5-minute history
        series = []
        t = SNAPSHOTS["t30"]
        while t <= T0:
            h = hist_at(hist, t)
            if h is not None:
                series.append([t, h[1]])
            t += SERIES_STEP
        row["series"] = series
        rows.append(row)

    # settlement cross-check: Gamma settlement vs the on-chain payout point in the price history
    keep = []
    for r in rows:
        if r["onchain_payout"] is not None and r["onchain_payout"] != r["settlement"]:
            excl.append({"stage": "build", "race_id": r["race_id"], "contract_id": r["contract_id"],
                         "reason": "settlement_mismatch",
                         "detail": f"listing settlement {r['settlement']} vs on-chain payout {r['onchain_payout']}"})
            continue
        keep.append(r)
    rows = keep

    # race favorites over every traded contract with a trade at or before T
    by_race = defaultdict(list)
    for r in rows:
        by_race[r["race_id"]].append(r)
    races = {}
    for rid, rs in sorted(by_race.items()):
        race = {"race_id": rid, **races_meta[rid], "n_contracts_traded": len(rs), "fav": {}}
        for name in SNAPSHOTS:
            priced = [(r["p"][name], r["contract_id"], r["won"]) for r in rs if r["p"][name] is not None]
            if not priced:
                race["fav"][name] = {"status": "no_price", "price": None, "won": None, "band": None, "contract_id": None}
                continue
            top = max(p for p, _, _ in priced)
            leaders = [x for x in priced if x[0] == top]
            if len(leaders) > 1:
                race["fav"][name] = {"status": "tie", "price": top, "won": None, "band": None, "contract_id": None}
                continue
            p, cid, won = leaders[0]
            race["fav"][name] = {"status": "ok", "price": p, "won": won, "band": band(p), "contract_id": cid}
        races[rid] = race

    # contract-level inclusion: trade in the 24 hours before T-0 (primary) and 168 hours (robustness)
    for r in rows:
        r["included_24h"] = r["vol24h_usd"]["t0"] > 0
        r["included_168h"] = r["vol168h_usd"]["t0"] > 0
        r["race_band_t0"] = races[r["race_id"]]["fav"]["t0"]["band"]
        if not r["included_24h"]:
            excl.append({"stage": "build", "race_id": r["race_id"], "contract_id": r["contract_id"],
                         "reason": "no_trade_24h_before_t0",
                         "detail": "no trade in the 24 hours before T-0 (still counted for the race favorite)"})

    for name in SNAPSHOTS:
        for rid, race in races.items():
            st = race["fav"][name]["status"]
            if st != "ok":
                excl.append({"stage": "build", "race_id": rid, "contract_id": "", "reason": f"race_{st}_{name}",
                             "detail": f"race has no single favorite at {name} ({st}); left out of race-level accuracy there"})

    (DERIVED / "contracts.json").write_text(json.dumps(rows, indent=0))
    (DERIVED / "races.json").write_text(json.dumps(races, indent=1))
    with (RESULTS / "exclusions.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["stage", "reason", "race_id", "contract_id", "detail"])
        w.writeheader()
        for e in excl:
            w.writerow({k: e.get(k, "") for k in w.fieldnames})
    counts = defaultdict(int)
    for e in excl:
        counts[(e["stage"], e["reason"])] += 1
    with (RESULTS / "exclusions_counts.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["stage", "reason", "count"])
        for (s, r), n in sorted(counts.items()):
            w.writerow([s, r, n])
    return rows, races, excl, counts


def main():
    rows, races, excl, counts = build()
    print(f"contracts built={len(rows)} included_24h={sum(r['included_24h'] for r in rows)} races={len(races)}")
    for (s, r), n in sorted(counts.items()):
        print(f"  excluded {s}/{r}: {n}")


if __name__ == "__main__":
    main()
