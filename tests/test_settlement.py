"""Settlement sanity: included contracts settle to exactly 0 or 1; everything else is excluded and logged."""

import csv
import json
from collections import Counter

from conftest import RESULTS, UNIVERSE


def test_every_included_contract_settles_0_or_1(contracts):
    assert contracts, "no contracts built"
    for c in contracts:
        assert c["settlement"] in (0.0, 1.0), c["contract_id"]
        assert c["won"] == (c["settlement"] == 1.0)


def test_listing_settlement_matches_onchain_payout(contracts):
    for c in contracts:
        assert c["onchain_payout"] is not None, c["contract_id"]
        assert c["onchain_payout"] == c["settlement"], c["contract_id"]


def test_each_race_has_exactly_one_winner(contracts):
    winners = Counter(c["race_id"] for c in contracts if c["won"])
    for rid in {c["race_id"] for c in contracts}:
        assert winners[rid] == 1, rid


def test_non_binary_settlements_are_excluded_and_logged(contracts):
    included = {c["contract_id"] for c in contracts}
    logged = {r["contract_id"]: r["reason"] for r in csv.DictReader((RESULTS / "exclusions.csv").open())}
    chosen = set(json.loads((UNIVERSE / "chosen_events.json").read_text()).values())
    with (UNIVERSE / "polymarket_markets.jsonl").open() as f:
        for line in f:
            m = json.loads(line)
            cid = f"polymarket:{m['market_id']}"
            if m["event_id"] not in chosen:
                assert logged.get(cid) == "duplicate_event", cid
                continue
            if m["settlement_yes"] not in (0.0, 1.0):
                assert cid not in included, cid
                assert logged.get(cid) in ("unsettled", "fractional_or_voided", "never_traded"), cid


def test_exclusion_counts_match_log():
    rows = list(csv.DictReader((RESULTS / "exclusions.csv").open()))
    counts = {(r["stage"], r["reason"]): int(r["count"]) for r in csv.DictReader((RESULTS / "exclusions_counts.csv").open())}
    assert Counter((r["stage"], r["reason"]) for r in rows) == counts
