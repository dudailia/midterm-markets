"""Write the site bundle per SCHEMA.md from results/summary.json.

Every number in the bundle is copied from a named path in summary.json, and the
pairing is written to results/site/trace.json (the trace test checks it).

Refuses to write when:
  - any input row is marked synthetic or comes from a fixture (synthetic gate)
  - summary.json is marked synthetic
  - tracked code, schema or plan files have uncommitted changes (so research_commit is exact);
    generated outputs under results/ and data/ are allowed to differ, since make rebuilds them

Output: $SITE_DATA_DIR/midterm-markets.json and midterm-markets-series.json
(default ~/iliaduda-site/public/data), plus a copy under results/site/.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from mm import fetch

RESULTS = fetch.ROOT / "results"
DERIVED = fetch.ROOT / "data" / "derived"
FIXTURE_MARKERS = ("tests/fixtures", "fixture")
SERIES_LIMIT = 4 * 1024 * 1024


class SyntheticInputError(RuntimeError):
    pass


def check_inputs(summary: dict, rows: list[dict]) -> None:
    """Synthetic gate."""
    if summary.get("meta", {}).get("synthetic"):
        raise SyntheticInputError("summary.json is marked synthetic")
    for r in rows:
        if r.get("synthetic") is not False:
            raise SyntheticInputError(f"input row {r.get('contract_id')} is synthetic or unmarked")
        src = str(r.get("source", ""))
        if not src or any(m in src for m in FIXTURE_MARKERS):
            raise SyntheticInputError(f"input row {r.get('contract_id')} comes from a fixture or has no source ({src!r})")


class Tracer:
    def __init__(self, summary):
        self.s = summary
        self.trace: list[list] = []

    def get(self, spath):
        v = self.s
        for k in spath:
            v = v[k]
        return v

    def copy(self, bpath, spath):
        """Copy the value at summary path into the bundle, recording every numeric leaf."""
        v = self.get(spath)
        self._record(list(bpath), list(spath), v)
        return json.loads(json.dumps(v))

    def _record(self, b, s, v):
        if isinstance(v, bool) or v is None or isinstance(v, str):
            return
        if isinstance(v, (int, float)):
            self.trace.append([b, s])
        elif isinstance(v, dict):
            for k, x in v.items():
                self._record(b + [k], s + [k], x)
        elif isinstance(v, list):
            for i, x in enumerate(v):
                self._record(b + [i], s + [i], x)


def git(*args):
    return subprocess.check_output(["git", *args], cwd=fetch.ROOT, text=True).strip()


def build_bundle(summary: dict, press: list[dict], research_commit: str):
    t = Tracer(summary)
    P = ["primary_t0"]
    bins = lambda snap, grp: t.copy(["calibration", snap, grp], ["by_snapshot", snap, f"contracts_{grp}", "bins"])
    meta = summary["meta"]
    bundle = {
        "meta": {
            "synthetic": False,
            "generated_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "research_commit": research_commit,
            "prereg_tag": meta["prereg_tag"],
            "data_pulled_at": meta["data_pulled_at"],
            "snapshots": {k: meta["snapshots"][k] for k in ("t30", "t7", "t1", "t0")},
            "venues": [{"id": "polymarket", "label": "Polymarket", "source_url": meta["venue"]["source_url"],
                        "coverage_note": meta["venue"]["coverage_note"]}],
            "counts": {
                "races": t.copy(["meta", "counts", "races"], ["counts", "races"]),
                "contracts": t.copy(["meta", "counts", "contracts"], ["counts", "contracts_included"]),
                "races_on_both": t.copy(["meta", "counts", "races_on_both"], ["counts", "races_on_both"]),
                "excluded": t.copy(["meta", "counts", "excluded"], ["counts", "contracts_excluded_total"]),
            },
            "press_context": [{k: p[k] for k in ("claim_paraphrase", "source_name", "url", "date")} for p in press],
        },
        "headline": {
            "accuracy_all": {"value": t.copy(["headline", "accuracy_all", "value"], P + ["h1", "accuracy_all", "value"]),
                             "n": t.copy(["headline", "accuracy_all", "n"], P + ["h1", "accuracy_all", "n"]),
                             "ci": t.copy(["headline", "accuracy_all", "ci"], P + ["h1", "accuracy_all", "ci"])},
            "accuracy_contested": {"value": t.copy(["headline", "accuracy_contested", "value"], P + ["h1", "accuracy_contested", "value"]),
                                   "n": t.copy(["headline", "accuracy_contested", "n"], P + ["h1", "accuracy_contested", "n"]),
                                   "ci": t.copy(["headline", "accuracy_contested", "ci"], P + ["h1", "accuracy_contested", "ci"])},
            "share_safe": {"value": t.copy(["headline", "share_safe", "value"], P + ["h1", "share_safe", "value"]),
                           "n": t.copy(["headline", "share_safe", "n"], P + ["h1", "share_safe", "n"])},
            "brier_all": {"value": t.copy(["headline", "brier_all", "value"], P + ["contracts_all", "brier"]),
                          "n": t.copy(["headline", "brier_all", "n"], P + ["contracts_all", "n"])},
            "brier_contested": {"value": t.copy(["headline", "brier_contested", "value"], P + ["contracts_contested", "brier"]),
                                "n": t.copy(["headline", "brier_contested", "n"], P + ["contracts_contested", "n"])},
            "brier_coinflip": t.copy(["headline", "brier_coinflip"], ["meta", "brier_coinflip"]),
        },
        "calibration": {s: {"all": bins(s, "all"), "contested": bins(s, "contested")} for s in ("t0", "t1", "t7", "t30")},
        "liquidity": [],
        "verdicts": {h: summary["verdicts"][h] for h in ("h1", "h2", "h3")},
        "power": {"h2_mde": t.copy(["power", "h2_mde"], P + ["h2", "mde"]), "note": summary["power_note"]},
        "races": [],
        "contracts": [],
        "post_hoc": {
            "label": "post-hoc, not part of the pre-registered analysis",
            "note": summary["post_hoc"]["note"],
            "h2_per_race": {
                **{k: t.copy(["post_hoc", "h2_per_race", k], ["post_hoc", "h2_per_race", k])
                   for k in ("n", "z", "p_value", "mde", "mean_price", "win_rate")},
                "unit": summary["post_hoc"]["h2_per_race"]["unit"],
                "verdict_unchanged": summary["post_hoc"]["h2_per_race"]["h2_verdict_unchanged"],
            },
            "implied_vs_actual": {
                b: {k: t.copy(["post_hoc", "implied_vs_actual", b, k], ["post_hoc", "implied_vs_actual", b, k])
                    for k in ("n", "mean_favorite_price", "wins", "win_rate", "ci")}
                for b in ("contested", "between", "safe")
            },
        },
    }
    for i, tr in enumerate(summary[P[0]]["h3"]["terciles"]):
        sp = P + ["h3", "terciles", i]
        bundle["liquidity"].append({
            "tercile": tr["tercile"],
            "vol_range_usd": t.copy(["liquidity", i, "vol_range_usd"], sp + ["vol_range_usd"]),
            "n": t.copy(["liquidity", i, "n"], sp + ["n"]),
            "brier": t.copy(["liquidity", i, "brier"], sp + ["brier"]),
            "accuracy": t.copy(["liquidity", i, "accuracy"], sp + ["directional_hit_rate"]),
        })
    for i, r in enumerate(summary["races"]):
        bundle["races"].append({k: r[k] for k in ("race_id", "label", "office", "state", "district", "venues",
                                                   "contested_t0", "favorite_won_t0", "gap_t0")})
        if isinstance(r["district"], int) and not isinstance(r["district"], bool):
            t.trace.append([["races", i, "district"], ["races", i, "district"]])
        bundle["races"][-1]["favorite_p_t0"] = t.copy(["races", i, "favorite_p_t0"], ["races", i, "favorite_p_t0"])
        bundle["races"][-1]["winner_p"] = t.copy(["races", i, "winner_p"], ["races", i, "winner_p"])
    for i, c in enumerate(summary["contracts"]):
        bundle["contracts"].append({
            "id": c["id"], "venue": c["venue"], "race_id": c["race_id"], "outcome_label": c["outcome_label"], "won": c["won"],
            "p": t.copy(["contracts", i, "p"], ["contracts", i, "p"]),
            "stale_s": t.copy(["contracts", i, "stale_s"], ["contracts", i, "stale_s"]),
            "vol24h_usd": t.copy(["contracts", i, "vol24h_usd"], ["contracts", i, "vol24h_usd"]),
        })
    series = {"meta": {"synthetic": False, "research_commit": research_commit,
                       "step_hours": t.copy(["__series__", "meta", "step_hours"], ["meta", "series_step_hours"])},
              "series": {}}
    for rid, s in summary["series"].items():
        series["series"][rid] = {"winner_outcome_label": s["winner_outcome_label"],
                                 "polymarket": t.copy(["__series__", "series", rid, "polymarket"], ["series", rid, "polymarket"])}
    return bundle, series, t.trace


def main():
    summary = json.loads((RESULTS / "summary.json").read_text())
    rows = json.loads((DERIVED / "contracts.json").read_text())
    check_inputs(summary, rows)
    # Generated outputs (rebuilt by make) may differ in timestamps; code, schema and the plan must be committed.
    generated = ("results/", "data/universe/", "data/manifest/", "data/logs/")
    dirty = "\n".join(line for line in git("status", "--porcelain", "--untracked-files=no").splitlines()
                      if not line.split(maxsplit=1)[-1].startswith(generated))
    if dirty and os.environ.get("ALLOW_DIRTY") != "1":
        sys.exit(f"refusing: tracked files have uncommitted changes, so research_commit would not be exact:\n{dirty}")
    commit = git("rev-parse", "HEAD")
    press_path = RESULTS / "press_context.json"
    press = json.loads(press_path.read_text()) if press_path.exists() else []
    bundle, series, trace = build_bundle(summary, press, commit)
    out_dir = Path(os.environ.get("SITE_DATA_DIR", Path.home() / "iliaduda-site" / "public" / "data"))
    local = RESULTS / "site"
    local.mkdir(parents=True, exist_ok=True)
    b_txt = json.dumps(bundle, indent=1) + "\n"
    s_txt = json.dumps(series, separators=(",", ":")) + "\n"
    if len(s_txt.encode()) > SERIES_LIMIT:
        sys.exit("series file over 4 MB: raise step to 12 hours per SCHEMA.md")
    for d in (local, out_dir):
        d.mkdir(parents=True, exist_ok=True)
        (d / "midterm-markets.json").write_text(b_txt)
        (d / "midterm-markets-series.json").write_text(s_txt)
    (local / "trace.json").write_text(json.dumps(trace) + "\n")
    print(f"wrote {str(out_dir).replace(str(Path.home()), '~')}/midterm-markets.json ({len(b_txt)/1e6:.2f} MB) and series ({len(s_txt)/1e6:.2f} MB); "
          f"{len(trace)} traced numbers; research_commit {commit[:10]}")


if __name__ == "__main__":
    main()
