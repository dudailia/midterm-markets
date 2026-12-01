"""Snapshot integrity: a price at time T uses only observations at or before T (no look-ahead)."""

import json

import pytest

from mm import build, fetch
from mm.snapshots import SNAPSHOTS, T0

YES, NO = "yes-token", "no-token"


def _trade(tok, price, size, ts):
    return {"token_id": tok, "price": price, "size": size, "timestamp": ts}


def test_trade_one_second_after_T_is_ignored():
    yt = build.yes_trades([_trade(YES, 0.9, 10, T0 + 1), _trade(YES, 0.6, 10, T0 - 5)], YES, NO)
    ts, p, usd, _ = build.last_at_or_before(yt, T0)
    assert (ts, p) == (T0 - 5, 0.6)


def test_trade_exactly_at_T_is_used():
    yt = build.yes_trades([_trade(YES, 0.7, 1, T0)], YES, NO)
    assert build.last_at_or_before(yt, T0)[1] == 0.7


def test_no_token_trade_converts_to_one_minus_p():
    yt = build.yes_trades([_trade(NO, 0.3, 5, T0 - 1)], YES, NO)
    ts, p, usd, _ = build.last_at_or_before(yt, T0)
    assert p == pytest.approx(0.7) and usd == pytest.approx(1.5)


def test_foreign_tokens_are_dropped():
    assert build.yes_trades([_trade("other", 0.5, 1, T0 - 1)], YES, NO) == []


def test_volume_window_is_half_open():
    yt = build.yes_trades([_trade(YES, 0.5, 2, T0 - 86400), _trade(YES, 0.5, 2, T0 - 86399), _trade(YES, 0.5, 2, T0 + 1)], YES, NO)
    assert build.volume_window(yt, T0, 86400) == pytest.approx(1.0)


def test_settlement_point_is_dropped_from_price_history(tmp_path):
    p = tmp_path / "h.json"
    p.write_text(json.dumps({"data": [
        {"timestamp": T0 - 600, "price": 0.62, "resolution_seconds": 300},
        {"timestamp": T0 - 300, "price": 0.63, "resolution_seconds": 300},
        {"timestamp": T0, "price": 1.0, "resolution_seconds": 0},
    ]}))
    pts, settle = build.history_points([p])
    assert settle == [(T0, 1.0)]
    assert all(r != 0 for _, _, r in pts)
    assert build.hist_at(pts, T0)[1] == 0.63


def test_history_bucket_must_close_by_T():
    pts = [(T0 - 300, 0.5, 300), (T0 - 100, 0.9, 300)]  # second bucket closes after T0
    assert build.hist_at(pts, T0)[1] == 0.5


# ---- on the real build output ----

def test_real_rows_never_look_ahead(contracts):
    for c in contracts:
        for name, T in SNAPSHOTS.items():
            ts = c["last_trade_ts"][name]
            if ts is None:
                assert c["p"][name] is None
                continue
            assert ts <= T, (c["contract_id"], name)
            assert c["stale_s"][name] == T - ts >= 0


def test_real_series_points_are_within_window(contracts):
    for c in contracts:
        for t, p in c["series"]:
            assert SNAPSHOTS["t30"] <= t <= T0
            assert 0.0 <= p <= 1.0


def test_history_bucket_matches_server_as_of(contracts):
    """Our bucket choice at T is the same bucket the server's own as_of(T) returns, for every contract and snapshot.

    Measured 2026-12-01: the bucket timestamps agree in all cases, but about 30% of the prices differ
    between the range and as_of forms of /v2/prices-history (median 0.002, max 0.04). The series
    definition is undocumented, so it is secondary only; the primary price is the last trade.
    """
    from mm import build

    idx = build.manifest_index()
    asof = {}
    for line in (fetch.MANIFEST_DIR / "polymarket.jsonl").open():
        m = json.loads(line)
        if m["kind"] == "pm_asof":
            asof[(m["params"]["token_id"], m["params"]["as_of"])] = fetch.ROOT / m["path"]
    checked = 0
    for c in contracts:
        for name, T in SNAPSHOTS.items():
            path = asof.get((c["yes_token"], T))
            if path is None:
                continue
            data = json.loads(path.read_bytes()).get("data") or []
            if not data:
                assert c["p_hist"][name] is None
                continue
            assert data[0]["timestamp"] + data[0]["resolution_seconds"] <= T
            hist, _ = build.history_points(idx[("pm_hist_300", c["yes_token"])])
            ours = build.hist_at(hist, T)
            assert ours is not None and ours[0] == data[0]["timestamp"], (c["contract_id"], name)
            assert abs(ours[1] - float(data[0]["price"])) <= 0.05, (c["contract_id"], name)
            checked += 1
    assert checked > 0.9 * 4 * len(contracts)
