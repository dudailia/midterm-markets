"""Blind check of the raw price pull: did each file download, and what does it span?

Reports only file counts, bytes, row counts and timestamp ranges per kind.
It never reads, prints or aggregates price fields. Safe to run before prereg-v1.
"""

from __future__ import annotations

import json
from collections import defaultdict
from datetime import datetime, timezone

from mm import fetch

# kind -> (list key in body, timestamp field, timestamp unit)
SHAPES = {
    "pm_hist_300": ("data", "timestamp", "s"),
    "pm_hist_10800": ("data", "timestamp", "s"),
    "pm_asof": ("data", "timestamp", "s"),
    "pm_trades": ("data", "timestamp", "s"),
}


def _ts(v, unit):
    if v is None:
        return None
    if unit == "iso":
        return int(datetime.fromisoformat(v.replace("Z", "+00:00")).timestamp())
    return int(v)


def iso(t):
    return None if t is None else datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%MZ")


def main() -> None:
    stats = defaultdict(lambda: {"files": 0, "bytes": 0, "rows": 0, "empty_files": 0, "min_ts": None, "max_ts": None,
                                 "res_seconds": defaultdict(int)})
    for venue in ("polymarket",):
        for kind, (key, tsf, unit) in SHAPES.items():
            d = fetch.RAW / venue / kind
            if not d.exists():
                continue
            for p in d.glob("*.json"):
                st = stats[kind]
                st["files"] += 1
                st["bytes"] += p.stat().st_size
                rows = json.loads(p.read_bytes()).get(key) or []
                st["rows"] += len(rows)
                if not rows:
                    st["empty_files"] += 1
                for row in rows:
                    t = _ts(row.get(tsf), unit)
                    if t is not None:
                        st["min_ts"] = t if st["min_ts"] is None else min(st["min_ts"], t)
                        st["max_ts"] = t if st["max_ts"] is None else max(st["max_ts"], t)
                    if "resolution_seconds" in row:  # grain, not a price
                        st["res_seconds"][row["resolution_seconds"]] += 1
    for kind, st in sorted(stats.items()):
        res = dict(st["res_seconds"]) if st["res_seconds"] else ""
        print(f"{kind:15s} files={st['files']:6d} empty={st['empty_files']:5d} rows={st['rows']:9d} "
              f"MB={st['bytes']/1e6:8.1f} range={iso(st['min_ts'])}..{iso(st['max_ts'])} {res}")
    fails = fetch.FAILURES
    n = sum(1 for _ in fails.open()) if fails.exists() else 0
    print(f"failures logged: {n}")


if __name__ == "__main__":
    main()
