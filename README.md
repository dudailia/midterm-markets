# midterm-markets

[![tests](https://github.com/dudailia/midterm-markets/actions/workflows/tests.yml/badge.svg)](https://github.com/dudailia/midterm-markets/actions/workflows/tests.yml)

How accurate was Polymarket at the 2026 US midterms once the races that were never in doubt are set aside?

This is a small pre-registered study on real data. The plan, thresholds and tests in [`PREREGISTRATION.md`](PREREGISTRATION.md) were committed and tagged [`prereg-v1`](https://github.com/dudailia/midterm-markets/tree/prereg-v1) at commit `6865964` before any prices were analyzed. Raw price history was downloaded and cached blind before the tag, because Polymarket's fine-grained history expires. While API coverage was being checked, before that download, a few prices for one contract (Ohio Senate) were seen; the pre-registration discloses exactly which. The tag was made locally and became public only when this repo was published, so its timestamp is self-reported. Changes after the tag are in [`DEVIATIONS.md`](DEVIATIONS.md).

Nothing here is investment advice. Nobody traded on this. The study is about market accuracy, not parties or candidates.

## What the headline number is made of

After election night, the venues and the press reported that market favorites won about 98% of settled races. Polymarket's own claim was that its favorites were right in 419 of 426 settled markets. The press sources are listed, with links, in [`results/press_context.json`](results/press_context.json).

On Polymarket's Senate, House and governor race-winner markets, priced at the last trade at or before 2026-11-03 18:00 ET (when the first polls closed), the favorite won 477 of 502 races: **95.0%** (95% interval 92.8% to 96.6%). The 503rd race, Iowa Senate, was an exact tie at 0.50 and has no favorite. The set of markets and the snapshot differ from the press figures, so the two numbers are not directly comparable.

Most of those races were never close. 400 of the 502 (79.7%) had a favorite priced at 0.90 or higher, and the favorite won 399 of them. In the 75 races where the favorite was priced below 0.85, the favorite won 53: **70.7%** (59.6% to 79.8%).

![Favorites won 95% of races; in contested races, 71%](results/figures/a-safe-vs-contested.png)

## Method

- **Venue.** Polymarket, international exchange, through its public Gamma, Data and CLOB APIs. Kalshi was dropped because its API terms limit use to a member's own trading. Polymarket US is a separate exchange and is not covered.
- **Markets.** Race-winner markets for the 2026-11-03 general election: 35 Senate, 36 governor and 432 House races. One event per race. Three House seats are missing: LA-05 and LA-06 had only first-round markets on Polymarket, which are out of scope, and MN-01 had not settled. Contracts that never traded (placeholder outcomes) are excluded. So are unsettled ones (MN-01) and duplicate listings of the same race. That leaves 1,060 traded contracts in 503 races, and race-level accuracy uses all of them. The contract-level results (Brier, calibration, H2, H3) also drop contracts with no trade in the 24 hours before T-0, which leaves 810.
- **Price.** Last trade at or before each snapshot, from Polymarket's trade records, with a trade on the NO token converted to 1 minus its price. Snapshots: T-0 = 2026-11-03 18:00 ET, and 1, 7 and 30 days before.
- **Groups.** A race is safe when its favorite is priced at 0.90 or higher, and contested when the favorite is below 0.85.
- **Outcomes.** Each contract's settlement (exactly 0 or 1). It matched the on-chain payout for all 1,060 traded contracts. In a random sample of 20 races (seed 20261104), every settlement matched AP-attributed reporting ([`results/groundtruth_check.csv`](results/groundtruth_check.csv)).
- **Metrics.** Directional accuracy with Wilson intervals, Brier score, log loss, 10-bin reliability diagram, Murphy decomposition, Spiegelhalter calibration test, bootstrap intervals (10,000 resamples, seed 20261103).

## Results

All numbers are at T-0 and come from [`results/summary.json`](results/summary.json).

| | Contracts | Brier | Log loss | Reliability | Resolution |
| - | - | - | - | - | - |
| All | 810 | 0.042 | 0.151 | 0.003 | 0.212 |
| Contested races | 154 | 0.174 | 0.523 | 0.013 | 0.089 |
| Safe races | 600 | 0.004 | | | |

A coin flip scores 0.25 on Brier.

**H1, the headline is mostly safe seats: supported.** 79.7% of races were safe at T-0. Accuracy in contested races was 24.4 points below overall accuracy (95% bootstrap interval 15.9 to 33.5 points below). This is partly true by construction: a favorite priced below 0.85 should lose more often than one priced at 0.95. H1 is about what the headline number is made of. Whether the prices were right where races were close is H2.

**H2, calibration in contested races: inconclusive (low power).** Contested contracts averaged a price of 0.487 and won 48.7% of the time. That match is close to automatic, not evidence: each race's prices sum to about one and exactly one contract wins. The Spiegelhalter test finds no significant miscalibration (z = -1.44, p = 0.15). But with 154 contracts, the smallest overconfidence the test detects with 80% power is 0.11, which is above the pre-registered bar of 0.10. So the test cannot rule out a miscalibration of about that size.

![Reliability diagram at T-0](results/figures/b-reliability-t0.png)

**H3, thin markets are worse: inconclusive (low power).** Contested contracts split into three groups by 24-hour volume before T-0. The thinnest third had a lower Brier score than the thickest (0.143 against 0.178). The difference, -0.035, has a 95% interval of -0.096 to 0.027, which includes zero. The data do not show thin markets doing worse; the point estimate goes the other way.

**H4, cross-venue comparison:** dropped before the tag, with Kalshi.

**Over time.** Favorite accuracy across all races rose from 93.4% at T-30 to 95.0% at T-0. In contested races it was 67.9% at T-30 and 70.7% at T-0. The set of contested races changes between snapshots.

![The eventual winner's price from T-30 to T-0](results/figures/c-convergence.png)

**Secondary checks** (pre-registered, not used for verdicts): with a 168-hour no-trade window instead of 24 hours, and with Polymarket's own price-history series in place of the last trade, all three verdicts stay the same.

## Post-hoc additions (not part of the pre-registered analysis)

Added on 2026-12-01, after the results above were published. No verdict uses them, and [`DEVIATIONS.md`](DEVIATIONS.md) records them (entries 7 to 9). The numbers are in `results/summary.json` under `post_hoc`.

**H2 counted once per race.** Contracts in the same race are not independent: their prices sum to about one and exactly one of them wins. In a two-way race both contracts add the same term to the Spiegelhalter statistic, so the pre-registered test counts each race about twice. Counting each contested race once, through its T-0 favorite (75 contracts):

| | Contracts | z | p | Smallest overconfidence detected with 80% power |
| - | - | - | - | - |
| Pre-registered H2 (every contested contract) | 154 | -1.44 | 0.15 | 0.11 |
| Post-hoc, one contract per race | 75 | -0.99 | 0.32 | 0.17 |

The H2 verdict is unchanged: still no significant miscalibration, and with half the units the test is even less able to rule out an error of 0.10, so the card stays "inconclusive (low power)". As a check, keeping all 154 contracts but taking the null variance per race gives z = -1.02, p = 0.31.

**Implied against actual** (descriptive). For each group of races, the favorite's average T-0 price, which is the win rate the market implied, against how often the favorite actually won:

| Races | Favorite's average price | Favorite won | 95% interval |
| - | - | - | - |
| Contested (below 0.85) | 0.699 | 53 of 75 (70.7%) | 59.6% to 79.8% |
| In between (0.85 to 0.90) | 0.872 | 25 of 27 (92.6%) | 76.6% to 97.9% |
| Safe (0.90 or higher) | 0.973 | 399 of 400 (99.75%) | 98.60% to 99.96% |

In contested races the favorites won about as often as their prices implied. In safe races they won slightly more often than implied: the interval sits entirely above the 0.973 average price. That is consistent with the known favorite-longshot pattern, but it was not tested.

**Upsets** (descriptive). The 25 races where the T-0 favorite lost, from the most confident favorite down. The winner's price is its own last trade at or before T-0, so the two prices need not sum to one. Candidate names, with Polymarket's own outcome labels kept verbatim, are in `summary.json` under `post_hoc.upsets`.

| # | Race | Group at T-0 | Favorite's price | Winner's price |
| - | - | - | - | - |
| 1 | TN-04 House | safe | 0.98 | 0.02 |
| 2 | MS Senate | in between | 0.87 | 0.13 |
| 3 | NC-06 House | in between | 0.86 | 0.15 |
| 4 | NC-05 House | contested | 0.81 | 0.19 |
| 5 | IN-05 House | contested | 0.81 | 0.25 |
| 6 | NC-14 House | contested | 0.78 | 0.21 |
| 7 | TX-09 House | contested | 0.73 | 0.27 |
| 8 | OH-10 House | contested | 0.72 | 0.28 |
| 9 | SC Senate | contested | 0.71 | 0.30 |
| 10 | CO-04 House | contested | 0.67 | 0.31 |
| 11 | TX Governor | contested | 0.66 | 0.35 |
| 12 | NC-09 House | contested | 0.65 | 0.35 |
| 13 | KS Governor | contested | 0.64 | 0.36 |
| 14 | FL-09 House | contested | 0.63 | 0.37 |
| 15 | TX-23 House | contested | 0.63 | 0.36 |
| 16 | MO-02 House | contested | 0.61 | 0.40 |
| 17 | OH-15 House | contested | 0.59 | 0.42 |
| 18 | NC-13 House | contested | 0.59 | 0.40 |
| 19 | NC-03 House | contested | 0.57 | 0.42 |
| 20 | NJ-02 House | contested | 0.55 | 0.46 |
| 21 | NY-17 House | contested | 0.53 | 0.49 |
| 22 | CA-40 House | contested | 0.53 | 0.46 |
| 23 | CO-05 House | contested | 0.53 | 0.47 |
| 24 | NV-02 House | contested | 0.53 | 0.48 |
| 25 | SC-01 House | contested | 0.52 | 0.49 |

## Limitations

- **Power.** Only 75 races were contested at T-0, with 154 contracts. H2 and H3 are inconclusive for that reason, and the intervals are wide.
- **Last trade, not a quote.** Polymarket's public history has no bid or ask series, so each price is the last trade, and one small trade can set it. The thinnest contested contract had $1.77 of volume in the 24 hours before T-0. The secondary check with Polymarket's own price series gives the same verdicts.
- **Thin markets.** Many House contracts traded little. 250 traded contracts had no trade in the 24 hours before T-0 and are left out of the contract-level results. Their races still count for the race-level favorite. The median included contract's last trade was about 2.9 hours before T-0.
- **One venue, one market set.** Polymarket lists different races from other venues, and the press figures use different market sets and snapshots, so the 95.0% here and the reported 98% are not computed on the same races.
- **Exchange coverage.** Polymarket international only. Polymarket US is not covered.
- **Ground truth.** 20 of 20 sampled settlements matching AP reporting rules out only a high error rate (roughly above 15%). The stronger check is that every one of the 1,060 settlements matched the on-chain payout.
- **Ties.** The Iowa Senate race had both contracts at exactly 0.50 at T-0 and is left out of race-level accuracy, as pre-registered.
- **Price series.** Polymarket's price-history endpoint has no documented definition. Its range and point-in-time forms disagree by up to 0.04 on the same 5-minute bucket. It is used only for the secondary check and the price paths, never for a verdict.
- **Independence.** Contracts in the same race are not independent (their prices roughly sum to one), and the tests treat them as if they were. In a two-way race both contracts add the same term to the Spiegelhalter statistic, so the H2 test overstates the evidence and its MDE is too small. Both errors push toward a significant result or a "supported" verdict; neither happened. The post-hoc per-race version above confirms the H2 verdict does not change. The two contracts of a race can also fall in different H3 terciles, so the H3 interval is somewhat too narrow. Races in the same election are correlated too, through the national environment, so the effective sample is smaller than the race count and every interval here is, if anything, too narrow.

## Reproduce

Python 3.12 and [uv](https://docs.astral.sh/uv/).

```
uv sync
make all      # data, build, analyze, figures, site-data, test
make test     # the test suite alone
make summary  # SUMMARY.pdf (needs Google Chrome)
```

`make site-data` also copies the site bundle to `$SITE_DATA_DIR`, which defaults to `~/iliaduda-site/public/data` (the author's site repo). Set `SITE_DATA_DIR` to another folder when you run it yourself.

### What is in this repo, what is only local, and what can no longer be fetched

**In the repo:** the code, the request manifest ([`data/manifest/polymarket.jsonl`](data/manifest/polymarket.jsonl): URL, parameters, fetch time and SHA-256 of every response), the market lists frozen at the tag (`data/universe/`, listing metadata only), and every derived output (`results/`, including each included contract's snapshot prices and 6-hour price path, the site bundle and the figures).

**Only on the author's machine:** the raw API responses (`data/raw/`, about 1.6 GB) and the tables built from them (`data/derived/`). They are not published, because of Polymarket's terms. Without them you can check that every published number traces to `results/summary.json` and that the headline numbers recompute from its per-race rows (the CI run does this: the tests that need raw data skip and say why). You cannot rebuild `summary.json` itself without re-fetching.

**Re-fetching** (`make data`, resume-safe, no API key, about 10,000 requests). What a pull made today can and cannot recover:

| Data | Used for | Can it be re-fetched? |
| - | - | - |
| Market listing (Gamma) | the race and contract lists, settlements | Yes, but as it is today. Markets may have been added or edited, so `make data` rewrites `data/universe/`; the tests fail if `chosen_events.json` no longer matches the tag. Compare with the committed lists. |
| Every trade (`/v2/trades`) | every price and volume behind the verdicts | Probably. The API returned each market's full history when pulled, Polymarket documents no expiry, and the fills are on-chain on Polygon. Not tested over time. |
| 3-hour price history | the on-chain settlement check | Yes. Polymarket keeps 3-hour and 12-hour history permanently. |
| 5-minute price history (range and `as_of` queries) | the secondary price-series check and the 6-hour price paths (figure c, site series) | **No, not in full.** Polymarket keeps 5-minute history for about 60 days. The window around T-30 (2026-10-04) ages out in early December 2026, and T-0 (2026-11-03) in early January 2027. After that, a fresh pull cannot reproduce the secondary check or the price paths. |

So the pre-registered verdicts rest only on data that should stay available: the listing (frozen here) and the trades. The secondary check and the price paths rest on data that is expiring, and only the hashes in the manifest will remain to show what was fetched.

Tests: the site bundle's numbers trace to `summary.json`; the site-data step refuses synthetic or fixture input; settlements are exactly 0 or 1; no price uses information after its snapshot; the bundle validates against [`SCHEMA.md`](SCHEMA.md); the headline numbers and the post-hoc additions are recomputed with separate code.

## Files

- [`SUMMARY.pdf`](SUMMARY.pdf): a one-page plain-English summary
- [`PREREGISTRATION.md`](PREREGISTRATION.md), [`DEVIATIONS.md`](DEVIATIONS.md), [`DECISIONS.md`](DECISIONS.md)
- [`results/summary.json`](results/summary.json): every number in this README and on the site
- [`results/exclusions.csv`](results/exclusions.csv) and [`results/exclusions_counts.csv`](results/exclusions_counts.csv)
- [`results/groundtruth_check.csv`](results/groundtruth_check.csv)
- [`src/mm/`](src/mm/): pull, build, statistics, analysis, figures, site bundle

## Data source and licence

All market data comes from [Polymarket](https://polymarket.com) through its public APIs, and remains subject to the [Polymarket Terms of Use](https://polymarket.com/tos). No raw data is redistributed here: the raw API responses stay local and are not in this repo. The repo ships the code, the request manifest and derived data only: the statistics, plus each contract's last-trade price at the four snapshots and its 6-hour price path.

Code under the MIT licence ([`LICENSE`](LICENSE)).

Ilia Duda, [iliaduda.com](https://iliaduda.com)
