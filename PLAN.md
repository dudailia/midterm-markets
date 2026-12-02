# Plan: midterm-markets

Working plan for the 2.5-hour study. The pre-registration is the contract; this file is the how.

Scope (owner decision 2026-11-30): Polymarket international only. Kalshi was dropped over its data terms (its API use is limited to a member's own trading); Polymarket US is a coverage limit.

## Measured on real requests (2026-11-30 / 2026-12-01 UTC)

| | Polymarket |
| - | - |
| Auth | none (Gamma, Data API v2, CLOB) |
| Race lists | Gamma `/events/keyset?tag_slug=midterms` (+ `senate-midterms`, `governor-midterms`), gzip required above 50 rows |
| Settlement | `umaResolutionStatus` + `outcomePrices` per market; the price-history series also ends with a settlement point |
| Last trade at or before T | `/v2/trades?condition=..&filter_amount=0` (every fill, block time, size, price, token) |
| Quotes history | none |
| Price series | `/v2/prices-history`: 5m buckets present at T-30 (57 days back) but floor is 60 days; 1m gone (7-day floor); 3h and 12h permanent; `as_of` gives the 5m point at or before T |
| Exchange covered | international exchange (Polygon, chain 137). Polymarket US not covered |

Traps found:
- Polymarket appends the settlement payout (`resolution_seconds` 0) as the last point of any window over a resolved market, stamped at the window end. A naive "last point at or before T" leaks the outcome. The build drops these points and a test checks for it.
- Race events carry up to 12 placeholder outcomes that never trade.
- 8 CA House districts are listed twice (party-labeled and person-labeled events).

## Universe (listing metadata only, before the tag)

| Office | Races | Contracts (traded, settled 0/1) |
| - | - | - |
| Senate | 35 | 79 |
| Governor | 36 | 115 |
| House | 432 | 866 |

Excluded at listing: 3,392 never-traded placeholders, 2 unsettled contracts (MN-01), 54 contracts in duplicate events. No voided or fractional settlements. The 24-hour no-trade rule is applied after the tag.

## Repo layout

```
src/mm/
  fetch.py        cached GET, retry/backoff, 30 s timeout, manifest              (done)
  snapshots.py    T-0, T-1, T-7, T-30 in UTC                                        (done)
  discover.py     race-winner market lists                                          (done)
  races.py        one event per race, race ids, listing exclusions                  (done)
  pull_prices.py  blind raw pull, soonest-expiring first                            (done)
  verify_raw.py   blind check: files, rows, timestamp ranges only                   (done)
  build.py        contract x snapshot table: last trade, staleness, 24h USD volume,
                  Polymarket series price; exclusions log
  stats.py        Wilson, Brier, log loss, Murphy, ECE, reliability bins,
                  Spiegelhalter z, MDE by simulation, bootstrap
  analyze.py      results/summary.json
  groundtruth.py  20-race sample (seed 20261104) and the comparison table
  figures.py      3 PNGs for LinkedIn
  site_data.py    bundle + series file per SCHEMA.md, with a trace map
data/manifest/    request manifest (committed)
data/universe/    market lists, chosen events, races (committed, no prices)
data/raw/         raw responses (gitignored)
data/derived/     tidy tables (gitignored; rebuilt by make build)
results/          summary.json, exclusions, ground truth, figures
tests/
```

## Makefile targets

`data` (discover + races + pull_prices + verify_raw), `build`, `analyze`, `figures`, `site-data`, `test`, `all`, and `summary` (the one-page PDF, added 2026-12-01). `PYTHONPATH=src` is set in the Makefile.

## Tests

1. Trace: every numeric leaf in the site bundle has a summary.json path in the trace map and equals the value there. An untraced number fails.
2. Synthetic gate: `site-data` raises if any input row has `synthetic: true` or a `source` under `tests/fixtures/`; the bundle's `meta.synthetic` must be false.
3. Settlement sanity: every included contract settles to exactly 0 or 1; every voided or fractional one appears in the exclusions log; each included race has exactly one winning contract.
4. Snapshot integrity: for every row, last trade time <= T and staleness >= 0. Unit cases: a trade one second after T is ignored; the Polymarket settlement point at the window end is ignored; NO-token trades convert to 1 - p.
5. Schema: the bundle validates against a JSON Schema written from SCHEMA.md; no `party` key anywhere; probabilities in [0, 1]; missing prices are null, not 0; series file under 4 MB.
6. Stats unit tests: Wilson against known values, Brier and log loss on hand cases, Murphy identity, Spiegelhalter z near N(0,1) under simulated calibration.

## Order of work (about 2.5 hours in total)

| Step | Time | State |
| - | - | - |
| Docs, probes, discovery, universe, blind pull | 40 min | done |
| Owner approval, commit, tag `prereg-v1` | 5 min | done |
| build.py + settlement and snapshot tests | 30 min | done |
| stats.py + unit tests | 20 min | done |
| analyze.py -> summary.json, verdict cards | 20 min | done |
| Ground-truth check (20 races vs AP-attributed reports) | 15 min | done |
| site_data.py + schema, trace and synthetic tests | 20 min | done |
| figures.py | 10 min | done |
| make all from clean, DEVIATIONS, README | 10 min | done |

Cut first if it runs long: (1) the robustness checks (168-hour window, Polymarket series); (2) the T-1 and T-7 calibration panels (keep T-0 and T-30); (3) figure polish. Never cut: the five required tests or the ground-truth check.
