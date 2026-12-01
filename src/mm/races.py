"""Race table from the Polymarket market list (no prices).

One race-winner event per race. When two events cover the same race (a
party-labeled and a person-labeled version), keep the one with the larger
lifetime volume in the listing metadata and log the other.

Writes, under data/universe/:
  chosen_events.json         race_id -> kept event id (frozen at prereg-v1)
  races.json                 race_id -> office, state, district
  polymarket_contracts.jsonl contracts that traded and settled to exactly 0 or 1
  exclusions_listing.jsonl   every listing-stage exclusion with its reason
"""

from __future__ import annotations

import json
from collections import defaultdict

from mm import fetch

U = fetch.ROOT / "data" / "universe"
VENUE = "polymarket"


def race_id(office: str, state: str, district) -> str:
    if office == "house":
        return f"2026-house-{state.lower()}-{'al' if district == 0 else f'{district:02d}'}"
    return f"2026-{office}-{state.lower()}"


def race_label(office: str, state: str, district) -> str:
    if office == "house":
        return f"{state}-{'AL' if district == 0 else f'{district:02d}'} House"
    return f"{state} {'Senate' if office == 'senate' else 'Governor'}"


def load_markets() -> list[dict]:
    with (U / f"{VENUE}_markets.jsonl").open() as f:
        return [json.loads(x) for x in f]


def contract_id(m: dict) -> str:
    return f"{VENUE}:{m['market_id']}"


def build():
    rows = load_markets()
    by_race = defaultdict(lambda: defaultdict(list))
    for r in rows:
        by_race[race_id(r["office"], r["state"], r["district"])][r["event_id"]].append(r)
    chosen, excl, keep = {}, [], []
    for rid, evs in sorted(by_race.items()):
        vol = {e: sum(m["lifetime_volume"] for m in ms) for e, ms in evs.items()}
        best = max(sorted(evs), key=lambda e: vol[e])
        chosen[rid] = best
        for e, ms in evs.items():
            if e != best:
                for m in ms:
                    excl.append({"stage": "listing", "race_id": rid, "contract_id": contract_id(m),
                                 "reason": "duplicate_event", "detail": f"event {e} duplicates kept event {best} (smaller lifetime volume)"})
        for m in evs[best]:
            cid = contract_id(m)
            if not m["has_volume"]:
                excl.append({"stage": "listing", "race_id": rid, "contract_id": cid, "reason": "never_traded",
                             "detail": f"placeholder outcome '{m['outcome_label']}', zero lifetime volume"})
                continue
            if m["settlement_yes"] is None:
                excl.append({"stage": "listing", "race_id": rid, "contract_id": cid, "reason": "unsettled",
                             "detail": f"resolution status '{m['resolution_status']}' at listing pull"})
                continue
            if m["settlement_yes"] not in (0.0, 1.0):
                excl.append({"stage": "listing", "race_id": rid, "contract_id": cid, "reason": "fractional_or_voided",
                             "detail": f"settlement {m['settlement_yes']}"})
                continue
            keep.append({**m, "race_id": rid, "contract_id": cid})
    races = {}
    for m in keep:
        races[m["race_id"]] = {"office": m["office"], "state": m["state"], "district": m["district"],
                               "label": race_label(m["office"], m["state"], m["district"]),
                               "event_id": m["event_id"], "event_slug": m["event_slug"]}
    winners = defaultdict(int)
    for m in keep:
        winners[m["race_id"]] += int(m["settlement_yes"] == 1.0)
    bad = {rid for rid, w in winners.items() if w != 1}
    for rid in sorted(bad):
        for m in [m for m in keep if m["race_id"] == rid]:
            excl.append({"stage": "listing", "race_id": rid, "contract_id": m["contract_id"], "reason": "race_winner_count",
                         "detail": f"race has {winners[rid]} winning traded contracts (expected 1)"})
        races.pop(rid, None)
    keep = [m for m in keep if m["race_id"] not in bad]
    U.joinpath("chosen_events.json").write_text(json.dumps(chosen, indent=1, sort_keys=True) + "\n")
    U.joinpath("races.json").write_text(json.dumps(dict(sorted(races.items())), indent=1) + "\n")
    with U.joinpath("exclusions_listing.jsonl").open("w") as f:
        for e in excl:
            f.write(json.dumps(e, sort_keys=True) + "\n")
    with U.joinpath(f"{VENUE}_contracts.jsonl").open("w") as f:
        for m in keep:
            f.write(json.dumps(m, sort_keys=True) + "\n")
    return keep, races, excl


def main():
    keep, races, excl = build()
    for office in ("senate", "governor", "house"):
        rs = [r for r in races.values() if r["office"] == office]
        n = sum(1 for m in keep if m["office"] == office)
        print(f"{office:9s} races={len(rs):4d} contracts={n:5d}")
    reasons = defaultdict(int)
    for e in excl:
        reasons[e["reason"]] += 1
    for k, v in sorted(reasons.items()):
        print(f"excluded at listing: {k}: {v}")


if __name__ == "__main__":
    main()
