"""Blind pull of raw Polymarket price history for every snapshot window in the plan.

Runs in order of expiry (soonest first). Saves raw bodies under data/raw/ via
mm.fetch, which logs url, params, fetched_at and sha256 to data/manifest/polymarket.jsonl.

BLIND RULE: this module never prints, summarises or computes anything from
price values. The only things it reports are request counts, failures, bytes,
row counts and timestamp ranges (see mm.verify_raw).

Usage: python -m mm.pull_prices [step ...]
Steps: pm5m pm_asof pm3h pmtrades   (default: all, in that order)
"""

from __future__ import annotations

import json
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed

from mm import fetch
from mm.snapshots import SNAPSHOTS, PULL_START, PULL_END

PM_DATA = "https://data-api.polymarket.com"
UNIVERSE = fetch.ROOT / "data" / "universe"
MAX_PM_SPAN = 15 * 86400 - 1  # explicit start/end windows cap at 15 days


def load_universe(venue: str) -> list[dict]:
    with (UNIVERSE / f"{venue}_markets.jsonl").open() as f:
        return [json.loads(line) for line in f]


def pm_tokens() -> list[dict]:
    """YES tokens of every Polymarket race-winner market that ever traded."""
    return [r for r in load_universe("polymarket") if r["yes_token"] and r["has_volume"]]


def chunks(start: int, end: int, span: int):
    s = start
    while s < end:
        e = min(s + span, end)
        yield s, e
        s = e


def _paged_pm(kind: str, url: str, params: dict) -> int:
    """Follow Polymarket v2 cursor pagination. Returns pages fetched (0 = failure)."""
    pages = 0
    p = dict(params)
    while True:
        path = fetch.get("polymarket", kind, url, p)
        if path is None:
            return pages
        pages += 1
        body = fetch.load(path)
        cur = (body.get("pagination") or {}).get("next_cursor")
        if not cur:
            return pages
        p = {"token_id": params.get("token_id"), "cursor": cur} if "token_id" in params else {**params, "cursor": cur}


def run(jobs, workers: int, label: str) -> None:
    ok = fail = 0
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(fn, *args) for fn, args in jobs]
        for i, f in enumerate(as_completed(futs), 1):
            try:
                n = f.result()
            except Exception as e:  # log and move on
                n = 0
                fetch._append(fetch.FAILURES, {"step": label, "error": repr(e)})
            ok += 1 if n else 0
            fail += 0 if n else 1
            if i % 250 == 0:
                print(f"  {label}: {i}/{len(futs)} done", flush=True)
    print(f"{label}: jobs={len(jobs)} ok={ok} failed={fail}", flush=True)


# ---- Polymarket ----

def step_pm5m() -> None:
    """5-minute buckets over the whole study window. Floor retention ~60 days: expires first."""
    url = f"{PM_DATA}/v2/prices-history"
    jobs = []
    for r in pm_tokens():
        for s, e in chunks(PULL_START, PULL_END, MAX_PM_SPAN):
            jobs.append((_paged_pm, ("pm_hist_300", url, {"token_id": r["yes_token"], "start": s, "end": e, "bucket_seconds": 300})))
    run(jobs, 12, "pm5m")


def step_pm_asof() -> None:
    url = f"{PM_DATA}/v2/prices-history"
    jobs = []
    for r in pm_tokens():
        for name, ts in SNAPSHOTS.items():
            jobs.append((_paged_pm, ("pm_asof", url, {"token_id": r["yes_token"], "as_of": ts})))
    run(jobs, 12, "pm_asof")


def step_pm3h() -> None:
    """3-hour buckets, full market life. Permanent per docs; used for the on-chain payout (settlement) check."""
    url = f"{PM_DATA}/v2/prices-history"
    jobs = [(_paged_pm, ("pm_hist_10800", url, {"token_id": r["yes_token"], "interval": "max", "bucket_seconds": 10800})) for r in pm_tokens()]
    run(jobs, 12, "pm3h")


def step_pmtrades() -> None:
    """Every fill (taker side, any size) per market condition. Exact last trade and 24h volume."""
    url = f"{PM_DATA}/v2/trades"
    conds = sorted({r["condition_id"] for r in pm_tokens() if r["condition_id"]})
    jobs = [(_paged_pm, ("pm_trades", url, {"condition": c, "limit": 1000, "filter_amount": 0})) for c in conds]
    run(jobs, 8, "pmtrades")


STEPS = {
    "pm5m": step_pm5m,
    "pm_asof": step_pm_asof,
    "pm3h": step_pm3h,
    "pmtrades": step_pmtrades,
}


def main() -> None:
    steps = sys.argv[1:] or list(STEPS)
    for s in steps:
        STEPS[s]()


if __name__ == "__main__":
    main()
