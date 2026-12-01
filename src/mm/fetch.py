"""Cached, resume-safe GET with a manifest.

Every response body is written under data/raw/<venue>/<kind>/<key>.json.
Every fetch appends one line to data/manifest/<venue>.jsonl with url, params,
fetched_at, sha256, path, status and size. A request whose raw file already
exists is not sent again (resume-safe).

This module never parses or prints response contents beyond what the caller asks.
"""

from __future__ import annotations

import hashlib
import json
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
MANIFEST_DIR = ROOT / "data" / "manifest"  # one file per venue: safe for parallel venue pulls
FAILURES = ROOT / "data" / "raw" / "failures.jsonl"

TIMEOUT_S = 30.0
MAX_TRIES = 5

_lock = threading.Lock()
_client = httpx.Client(
    timeout=httpx.Timeout(TIMEOUT_S),
    headers={"Accept-Encoding": "gzip", "User-Agent": "midterm-markets-research/0.1"},
    http2=False,
)


def _key(url: str, params: dict) -> str:
    blob = url + "?" + json.dumps(params, sort_keys=True, separators=(",", ":"))
    return hashlib.sha1(blob.encode()).hexdigest()


def raw_path(venue: str, kind: str, url: str, params: dict) -> Path:
    return RAW / venue / kind / f"{_key(url, params)}.json"


def _append(path: Path, rec: dict) -> None:
    with _lock:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a") as f:
            f.write(json.dumps(rec, sort_keys=True) + "\n")


def get(venue: str, kind: str, url: str, params: dict | None = None, *, refresh: bool = False) -> Path | None:
    """Fetch url with params, cache the body, log to the manifest. Returns the raw path or None on failure."""
    params = dict(params or {})
    out = raw_path(venue, kind, url, params)
    if out.exists() and not refresh:
        return out
    delay = 1.0
    last_err = None
    for attempt in range(1, MAX_TRIES + 1):
        t0 = time.monotonic()
        try:
            r = _client.get(url, params=params)
        except httpx.HTTPError as e:  # includes timeouts
            last_err = f"{type(e).__name__}: {e}"
            time.sleep(delay)
            delay *= 2
            continue
        if r.status_code in (429, 500, 502, 503, 504):
            ra = r.headers.get("Retry-After")
            last_err = f"HTTP {r.status_code}"
            time.sleep(float(ra) if ra and ra.replace(".", "").isdigit() else delay)
            delay *= 2
            continue
        body = r.content
        if r.status_code != 200:
            last_err = f"HTTP {r.status_code}: {body[:200]!r}"
            break
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp = out.with_suffix(".tmp")
        tmp.write_bytes(body)
        tmp.replace(out)
        _append(
            MANIFEST_DIR / f"{venue}.jsonl",
            {
                "venue": venue,
                "kind": kind,
                "url": url,
                "params": params,
                "fetched_at": datetime.now(timezone.utc).isoformat(),
                "sha256": hashlib.sha256(body).hexdigest(),
                "path": str(out.relative_to(ROOT)),
                "status": r.status_code,
                "bytes": len(body),
                "elapsed_s": round(time.monotonic() - t0, 3),
            },
        )
        return out
    _append(
        FAILURES,
        {
            "venue": venue,
            "kind": kind,
            "url": url,
            "params": params,
            "at": datetime.now(timezone.utc).isoformat(),
            "error": last_err,
        },
    )
    return None


def load(path: Path):
    return json.loads(path.read_bytes())
