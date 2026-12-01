"""Snapshot times, fixed by the pre-registration.

T-0 is 2026-11-03 18:00 ET. On that date ET is EST (UTC-5), so T-0 = 23:00 UTC.
T-k is exactly k * 86400 seconds before T-0 (not the same wall-clock time:
T-30 falls in EDT, so it is 19:00 ET on 2026-10-04).
"""

from datetime import datetime, timezone

T0 = int(datetime(2026, 11, 3, 23, 0, tzinfo=timezone.utc).timestamp())
DAY = 86400

SNAPSHOTS = {"t0": T0, "t1": T0 - DAY, "t7": T0 - 7 * DAY, "t30": T0 - 30 * DAY}

# Raw pull window: two days before T-30 (24h volume and staleness at T-30), up to T-0 + 1s.
PULL_START = SNAPSHOTS["t30"] - 2 * DAY
PULL_END = T0 + 1
