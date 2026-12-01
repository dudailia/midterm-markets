"""Ground-truth check: 20 races drawn with the pre-registered seed.

`python -m mm.groundtruth draw` writes results/groundtruth_sample.csv (race, office,
the venue's winning outcome label). The AP-attributed winner, source and URL are
filled in from public reporting and saved as results/groundtruth_reports.csv
(race_id, ap_winner, source_name, url, accessed, note).
`python -m mm.groundtruth check` joins the two into results/groundtruth_check.csv
and exits non-zero on any mismatch or missing report.
"""

from __future__ import annotations

import csv
import json
import sys
import unicodedata

import numpy as np

from mm import fetch

SEED = 20261104
N = 20
DERIVED = fetch.ROOT / "data" / "derived"
RESULTS = fetch.ROOT / "results"


def draw() -> list[str]:
    races = json.loads((DERIVED / "races.json").read_text())
    ids = sorted(races)
    rng = np.random.default_rng(SEED)
    pick = rng.choice(len(ids), size=N, replace=False)
    return [ids[i] for i in pick]


def winners() -> dict[str, str]:
    rows = json.loads((DERIVED / "contracts.json").read_text())
    return {r["race_id"]: r["outcome_label"].strip() for r in rows if r["won"]}


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    for tok in ("(d)", "(r)", "(i)"):
        s = s.replace(tok, "")
    return " ".join(s.replace(".", " ").replace(",", " ").split())


def surname(s: str) -> str:
    parts = norm(s).split()
    parts = [p for p in parts if p not in ("jr", "sr", "ii", "iii", "iv")]
    return parts[-1] if parts else ""


def main() -> None:
    cmd = sys.argv[1] if len(sys.argv) > 1 else "draw"
    races = json.loads((DERIVED / "races.json").read_text())
    if cmd == "draw":
        w = winners()
        RESULTS.mkdir(exist_ok=True)
        with (RESULTS / "groundtruth_sample.csv").open("w", newline="") as f:
            wr = csv.writer(f)
            wr.writerow(["race_id", "label", "venue_winner_label"])
            for rid in draw():
                wr.writerow([rid, races[rid]["label"], w[rid]])
        print("wrote results/groundtruth_sample.csv")
        return
    sample = list(csv.DictReader((RESULTS / "groundtruth_sample.csv").open()))
    reports = {r["race_id"]: r for r in csv.DictReader((RESULTS / "groundtruth_reports.csv").open())}
    bad = 0
    with (RESULTS / "groundtruth_check.csv").open("w", newline="") as f:
        cols = ["race_id", "label", "venue_winner_label", "ap_winner", "match", "source_name", "url", "accessed", "note"]
        wr = csv.DictWriter(f, fieldnames=cols)
        wr.writeheader()
        for s in sample:
            rep = reports.get(s["race_id"])
            if rep is None or not rep.get("ap_winner"):
                match = "no_report"
                bad += 1
                rep = rep or {}
            else:
                vl = s["venue_winner_label"]
                # party-labeled outcomes ("Democratic Party") are compared through the note field
                if norm(vl) in ("democratic party", "republican party", "democrat", "republican"):
                    match = "yes" if rep.get("ap_winner_party_label", "").strip().lower() == norm(vl) else "check"
                else:
                    match = "yes" if surname(vl) == surname(rep["ap_winner"]) else "no"
                bad += match != "yes"
            wr.writerow({"race_id": s["race_id"], "label": s["label"], "venue_winner_label": s["venue_winner_label"],
                         "ap_winner": rep.get("ap_winner", ""), "match": match, "source_name": rep.get("source_name", ""),
                         "url": rep.get("url", ""), "accessed": rep.get("accessed", ""), "note": rep.get("note", "")})
    print(f"ground truth: {len(sample)} races, {bad} not matched")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
