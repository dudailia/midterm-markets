"""One-page plain-English summary -> SUMMARY.pdf.

Every number is read from results/summary.json. The page is rendered from HTML
with headless Chrome (set CHROME to its path if it is not in the default place).
"""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
from html import escape
from pathlib import Path

from mm import fetch

RESULTS = fetch.ROOT / "results"
OUT = fetch.ROOT / "SUMMARY.pdf"
REPO = "https://github.com/dudailia/midterm-markets"
PAGE = "https://iliaduda.com/midterm-markets"
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")


def pct(x, d=1):
    return f"{100 * x:.{d}f}%"


def minus(x, d=3):
    return f"{x:.{d}f}".replace("-", "\u2212")


def pts(x):
    return f"{abs(100 * x):.1f}"


def html(s: dict) -> str:
    P = s["primary_t0"]
    h1, h2, h3 = P["h1"], P["h2"], P["h3"]
    c = s["counts"]
    t = {x["tercile"]: x for x in h3["terciles"]}
    acc, con, safe = h1["accuracy_all"], h1["accuracy_contested"], h1["accuracy_safe"]
    diff = h1["diff_contested_minus_all"]
    d3 = h3["diff_thin_minus_thick"]
    thr = s["meta"]["thresholds"]
    card = {"supported": "supported", "not-supported": "not supported", "inconclusive-low-power": "inconclusive (low power)"}
    snaps = s["by_snapshot"]
    commit = s["meta"]["prereg_commit"][:7]
    excl24 = c["contracts_excluded_no_trade_24h"]

    return f"""<!doctype html>
<html><head><meta charset="utf-8"><title>midterm-markets: summary</title>
<style>
@page {{ size: Letter; margin: 0.45in 0.6in; }}
* {{ box-sizing: border-box; }}
body {{ font-family: -apple-system, "Helvetica Neue", Helvetica, Arial, sans-serif; color: #1d1d1f; font-size: 9.6pt; line-height: 1.36; margin: 0; }}
h1 {{ font-size: 16pt; line-height: 1.2; margin: 0 0 4pt; font-weight: 650; letter-spacing: -0.01em; }}
.by {{ color: #555; font-size: 9pt; margin-bottom: 8pt; }}
h2 {{ font-size: 10.5pt; text-transform: uppercase; letter-spacing: 0.06em; color: #006b5c; margin: 10pt 0 3pt; }}
p {{ margin: 0 0 6pt; }}
ul {{ margin: 0 0 6pt; padding-left: 14pt; }}
li {{ margin-bottom: 2pt; }}
.res {{ margin: 0 0 5pt; padding-left: 9pt; border-left: 2.5pt solid #008573; }}
.res b {{ font-weight: 650; }}
.verdict {{ color: #006b5c; font-weight: 600; }}
table {{ border-collapse: collapse; margin: 3pt 0 2pt; font-size: 9pt; }}
td, th {{ padding: 2.5pt 10pt 2.5pt 0; text-align: left; border-bottom: 0.5pt solid #ddd; }}
th {{ font-weight: 600; color: #444; }}
td.n {{ text-align: right; font-variant-numeric: tabular-nums; }}
.links {{ margin-top: 9pt; padding-top: 6pt; border-top: 0.75pt solid #ccc; font-size: 9pt; }}
a {{ color: #006b5c; text-decoration: none; }}
.small {{ font-size: 8.5pt; color: #666; }}
</style></head><body>
<h1>How accurate were prediction markets at the 2026 US midterms, once the safe seats are set aside?</h1>
<div class="by">Ilia Duda &middot; December 2026 &middot; a small pre-registered study on real data</div>

<h2>Question</h2>
<p>After the November 3, 2026 midterms, the press reported that market favorites won about 98% of races. Most races are never in doubt, so that figure says little about forecasting where it was hard. This study asks how Polymarket did in the races that were actually close.</p>

<h2>Method</h2>
<ul>
<li><b>Plan first.</b> The plan, thresholds and tests were committed and tagged (<code>prereg-v1</code>, commit {commit}) before any prices were analyzed. Raw prices were downloaded blind first. A few prices for one contract were seen while checking data coverage, and that is disclosed. The tag became public with the repository, so its timestamp is self-reported.</li>
<li><b>Data.</b> Every Polymarket Senate, House and governor race-winner market: {c['races']} races and {c['contracts_traded_settled']:,} traded contracts, each priced at its last trade before the first polls closed (6 p.m. ET), from Polymarket's public trade records.</li>
<li><b>Groups.</b> A race is <i>safe</i> if its favorite was priced at {thr['safe']:.2f} or higher, and <i>contested</i> if below {thr['contested']:.2f}.</li>
<li><b>Outcomes.</b> Each contract's settlement, checked against the on-chain payout for every contract and against AP-attributed reporting for 20 randomly drawn races (all matched).</li>
<li><b>Statistics.</b> Accuracy with Wilson intervals, Brier score, the Spiegelhalter calibration test with a power analysis, and bootstrap intervals (10,000 resamples, fixed seed).</li>
</ul>

<h2>Results</h2>
<div class="res"><b>1. The headline number is mostly safe seats.</b> <span class="verdict">{card[h1['verdict']]}</span><br>
Favorites won {acc['k']} of {acc['n']} races ({pct(acc['value'])}). {pct(h1['share_safe']['value'])} of races were safe, and their favorites won {safe['k']} of {safe['n']}. In the {con['n']} contested races, favorites won {pct(con['value'])} (95% interval {pct(con['ci'][0])} to {pct(con['ci'][1])}): {pts(diff['value'])} points below the overall rate (interval {pts(diff['ci'][1])} to {pts(diff['ci'][0])} points below).</div>
<div class="res"><b>2. Calibration where it counted.</b> <span class="verdict">{card[h2['verdict']]}</span><br>
In contested races the test found no significant miscalibration (p = {h2['p_value']:.2f}). But with {h2['n']} contracts it can only reliably detect an error of {h2['mde']:.2f} or more, above the 0.10 bar set in advance, so it cannot rule out a smaller one.</div>
<div class="res"><b>3. Thin markets are worse.</b> <span class="verdict">{card[h3['verdict']]}</span><br>
Contested contracts with the least trading actually scored slightly better than the most-traded third (Brier {t['thin']['brier']:.3f} against {t['thick']['brier']:.3f}; lower is better). The interval of the difference ({minus(d3['ci'][0])} to {minus(d3['ci'][1])}) includes zero.</div>

<table>
<tr><th>Favorite accuracy</th><th>30 days out</th><th>1 week out</th><th>1 day out</th><th>Polls closing</th></tr>
<tr><td>All races</td>{''.join(f'<td class="n">{pct(snaps[k]["accuracy_all"]["value"])}</td>' for k in ("t30", "t7", "t1", "t0"))}</tr>
<tr><td>Contested races</td>{''.join(f'<td class="n">{pct(snaps[k]["accuracy_contested"]["value"])}</td>' for k in ("t30", "t7", "t1", "t0"))}</tr>
</table>
<p class="small">The set of contested races is re-drawn at each snapshot.</p>

<h2>Limits</h2>
<ul>
<li>One venue: Polymarket's international exchange. The reported 98% uses other venues, market sets and snapshots, so the two figures are not computed on the same races.</li>
<li>Only {con['n']} races were contested, which is why results 2 and 3 are inconclusive. Contracts in the same race, and races in the same election, are not independent; the tests treat them as if they were.</li>
<li>Many House markets traded little: {excl24} contracts with no trade in the final 24 hours are left out of the contract-level results.</li>
</ul>

<div class="links">
Code, data manifest and every number: <a href="{REPO}">github.com/dudailia/midterm-markets</a><br>
Pre-registration: <a href="{REPO}/tree/prereg-v1">github.com/dudailia/midterm-markets/tree/prereg-v1</a><br>
Interactive page: <a href="{PAGE}">iliaduda.com/midterm-markets</a><br>
<span class="small">Data from Polymarket's public APIs, subject to Polymarket's terms. Nothing here is investment advice; nobody traded on this.</span>
</div>
</body></html>
"""


def main():
    s = json.loads((RESULTS / "summary.json").read_text())
    with tempfile.TemporaryDirectory() as d:
        src = Path(d) / "summary.html"
        src.write_text(html(s))
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={d}/profile",
                        f"--print-to-pdf={OUT}", src.as_uri()], check=True, capture_output=True)
    print(f"wrote {OUT.name}")


if __name__ == "__main__":
    main()
