"""Discover Polymarket race-winner markets. Market lists only, no prices.

Writes data/universe/polymarket_markets.jsonl with identifiers,
labels, status and settlement. Price-like fields (last trade, bid, ask,
outcome prices before settlement) are deliberately not copied out.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from mm import fetch

GAMMA = "https://gamma-api.polymarket.com"
OUT = fetch.ROOT / "data" / "universe"

STATES = {
    "alabama": "AL", "alaska": "AK", "arizona": "AZ", "arkansas": "AR", "california": "CA",
    "colorado": "CO", "connecticut": "CT", "delaware": "DE", "florida": "FL", "georgia": "GA",
    "hawaii": "HI", "idaho": "ID", "illinois": "IL", "indiana": "IN", "iowa": "IA", "kansas": "KS",
    "kentucky": "KY", "louisiana": "LA", "maine": "ME", "maryland": "MD", "massachusetts": "MA",
    "michigan": "MI", "minnesota": "MN", "mississippi": "MS", "missouri": "MO", "montana": "MT",
    "nebraska": "NE", "nevada": "NV", "new-hampshire": "NH", "new-jersey": "NJ", "new-mexico": "NM",
    "new-york": "NY", "north-carolina": "NC", "north-dakota": "ND", "ohio": "OH", "oklahoma": "OK",
    "oregon": "OR", "pennsylvania": "PA", "rhode-island": "RI", "south-carolina": "SC",
    "south-dakota": "SD", "tennessee": "TN", "texas": "TX", "utah": "UT", "vermont": "VT",
    "virginia": "VA", "washington": "WA", "west-virginia": "WV", "wisconsin": "WI", "wyoming": "WY",
}
ABBR = set(STATES.values())


def pm_events(tag: str, closed: bool) -> list[dict]:
    events, cursor = [], None
    while True:
        params = {"tag_slug": tag, "limit": 100, "closed": str(closed).lower()}
        if cursor:
            params["after_cursor"] = cursor
        p = fetch.get("polymarket", "gamma_events", f"{GAMMA}/events/keyset", params)
        if p is None:
            print(f"  failed page tag={tag} closed={closed}", file=sys.stderr)
            break
        body = fetch.load(p)
        events += body.get("events") or []
        cursor = body.get("next_cursor")
        if not cursor:
            break
    return events


PM_PATTERNS = [
    # (office, regex on slug). Group 'st' = state name or abbr, 'dist' = district.
    ("senate", re.compile(r"^(?P<st>[a-z-]+?)-senate-election-winner(-\d+)?$")),
    ("senate", re.compile(r"^(?P<st>[a-z-]+?)-senate-special-election-winner(-\d+)?$")),
    ("governor", re.compile(r"^(?P<st>[a-z-]+?)-governor(-election)?-winner(-\d+)?$")),
    ("governor", re.compile(r"^(?P<st>[a-z-]+?)-gubernatorial-election-winner(-\d+)?$")),
    ("governor", re.compile(r"^(?P<st>[a-z-]+?)-governor-election-2026$")),
    ("senate", re.compile(r"^(?P<st>[a-z-]+?)-senate-election-2026$")),
    ("house", re.compile(r"^(?P<st>[a-z]{2})-(?P<dist>\d{1,2}|al)-house-election-winner(-\d+)?$")),
    ("house", re.compile(r"^(?P<st>[a-z]{2})-(?P<dist>\d{1,2}|al)-house-election-winner-(by-)?individual(-\d+)?$")),
    ("house", re.compile(r"^(?P<st>[a-z-]+?)-(?P<dist>\d{1,2})(st|nd|rd|th)?-(congressional-)?district-(house-)?election-winner(-\d+)?$")),
    ("house", re.compile(r"^.*house-race-for-the-(?P<st>[a-z]{2})-(?P<dist>\d{1,2}|al)-seat(-\d+)?$")),
]


def pm_classify(slug: str):
    for office, rx in PM_PATTERNS:
        m = rx.match(slug)
        if m:
            st = m.group("st")
            st = STATES.get(st, st.upper())
            if st not in ABBR:
                return None
            dist = m.groupdict().get("dist")
            if office == "house":
                dist = 0 if dist in (None, "al") else int(dist)
            else:
                dist = None
            return office, st, dist
    return None


def discover_polymarket(tags: list[str]) -> list[dict]:
    seen: dict[str, dict] = {}
    for tag in tags:
        for closed in (True, False):
            for ev in pm_events(tag, closed):
                seen[str(ev["id"])] = ev
    rows, unmatched = [], []
    for ev in seen.values():
        end = ev.get("endDate") or ""
        if not end.startswith("2026-11"):
            continue
        cls = pm_classify(ev.get("slug", ""))
        if cls is None:
            unmatched.append(ev.get("slug"))
            continue
        office, st, dist = cls
        for m in ev.get("markets") or []:
            tokens = json.loads(m.get("clobTokenIds") or "[]")
            outcomes = json.loads(m.get("outcomes") or "[]")
            settle = None
            if m.get("closed") and m.get("umaResolutionStatus") == "resolved":
                op = json.loads(m.get("outcomePrices") or "[]")
                settle = float(op[0]) if op else None  # payout of the YES token
            rows.append(
                {
                    "venue": "polymarket",
                    "event_id": str(ev["id"]),
                    "event_slug": ev["slug"],
                    "event_title": ev.get("title"),
                    "office": office,
                    "state": st,
                    "district": dist,
                    "market_id": str(m["id"]),
                    "condition_id": m.get("conditionId"),
                    "question": m.get("question"),
                    "outcome_label": m.get("groupItemTitle"),
                    "yes_token": tokens[0] if tokens else None,
                    "no_token": tokens[1] if len(tokens) > 1 else None,
                    "outcomes": outcomes,
                    "active": m.get("active"),
                    "closed": m.get("closed"),
                    "resolution_status": m.get("umaResolutionStatus"),
                    "settlement_yes": settle,
                    "neg_risk": ev.get("negRisk"),
                    "start_date": m.get("startDate"),
                    "end_date": m.get("endDate"),
                    "closed_time": m.get("closedTime"),
                    "has_volume": (m.get("volumeNum") or 0) > 0,
                    "lifetime_volume": m.get("volumeNum") or 0,  # listing metadata, used only to pick between duplicate events
                    "event_lifetime_volume": ev.get("volume") or 0,
                }
            )
    return rows, sorted(set(unmatched))


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    tags = sys.argv[1:] or ["midterms", "senate-midterms", "governor-midterms"]
    pm, unmatched = discover_polymarket(tags)
    for name, rows in (("polymarket", pm),):
        with (OUT / f"{name}_markets.jsonl").open("w") as f:
            for r in rows:
                f.write(json.dumps(r, sort_keys=True) + "\n")
    (OUT / "polymarket_unmatched_slugs.txt").write_text("\n".join(unmatched) + "\n")
    print(f"polymarket markets={len(pm)} unmatched_slugs={len(unmatched)}")


if __name__ == "__main__":
    main()
