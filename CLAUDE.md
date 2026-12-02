# midterm-markets (research repo)

## What this is

A small, pre-registered study on real data: how good was Polymarket at the 2026 US midterms (Nov 3, 2026) once you stop counting the races that were never in doubt?

Scope: Polymarket only, the international exchange. Kalshi was dropped before the pre-registration was tagged, because its API terms limit use to a member's own trading; Kalshi appears only as cited press context (its own published research, linked), and no Kalshi data is in this repo. Polymarket US is a separate exchange and is left out as a coverage limit. H4 (the cross-venue comparison) was dropped with Kalshi.

The press reported that market favorites won roughly 98% of races. That number is mostly made of safe seats. This study separates safe races from contested ones and checks calibration, accuracy and liquidity where the markets were actually tested.

Owner: Ilia Duda (iliaduda.com). Output feeds a paper page on iliaduda.com and a LinkedIn post. It has to survive a careful technical reader checking every line.

## Non-negotiable rules

1. **Real data only.** Every number comes from data pulled in this repo. Nothing invented, estimated or "illustrative". If something can't be measured, say so.
2. **Pre-register first.** `PREREGISTRATION.md` was committed and tagged `prereg-v1` (commit 6865964) before any price history was analyzed; raw prices were cached blind first, as disclosed there. Market lists and counts are allowed before the tag; prices are not. After the tag, changes go in `DEVIATIONS.md` with a reason.
3. **Negative or boring results are valid.** Never round toward a nicer story. If the contested-band result is "markets were well calibrated there too", that is the result.
4. **Measure, don't assume.** API coverage, data resolution, rate limits, and settlement values are checked on real requests.
5. **Politically neutral.** This is about market accuracy, not parties or candidates. No party field, no party colors, no commentary on who should have won. Outcomes keep the venue's own labels.
6. **No trading claims.** Nobody traded, nobody profited, nothing here is investment advice.
7. **Data terms.** Polymarket's data terms apply (https://polymarket.com/tos). Raw responses stay local in `data/raw/` (gitignored). The public repo ships code, the manifest, and derived data and statistics, never raw responses.

## Sources

- Polymarket: public Data API and CLOB API, no auth. Docs index: https://docs.polymarket.com/llms.txt (price history: `/v2/prices-history` on data-api.polymarket.com, and `/prices-history` on clob.polymarket.com). Fine-grained history expires on a rolling basis; measure what is still available.
- Kalshi: not used (dropped over its API terms, see Scope). Cite only Kalshi's own published research as press context.
- Polymarket has more than one exchange (international and US). The data covers the international exchange only (Polygon, chain id 137).
- Ground truth is each contract's settlement value, cross-checked against AP-attributed public reporting for a random sample.

## Stack

Python 3.12, `uv` for env and deps. httpx (with retry and backoff), polars, numpy, scipy, pytest, matplotlib for the static figures. One `Makefile`:

- `make data`: pull and cache raw responses (resume-safe)
- `make build`: tidy contract and race tables, exclusions log
- `make analyze`: `results/summary.json`
- `make figures`: the LinkedIn PNGs
- `make site-data`: writes the bundle into `~/iliaduda-site/public/data/` per `SCHEMA.md`
- `make summary`: the one-page SUMMARY.pdf (needs Google Chrome)
- `make test`: all tests
- `make all`: everything in order

## Tests that must exist

- **Trace test:** every number in the site bundle equals the value at a named path in `results/summary.json`.
- **Synthetic gate:** `site-data` refuses to write if any input row is marked synthetic or comes from a fixture.
- **Settlement sanity:** every included contract has a settlement of exactly 0 or 1. Voided and fractional settlements are excluded and logged.
- **Snapshot integrity:** a price at time T uses only observations at or before T (no look-ahead).
- **Schema test:** the bundle validates against `SCHEMA.md`.

## Working rules

- `git add <paths>`, never `git commit -a`.
- Small commits with plain messages.
- Plain English in all prose. No marketing words, no em dashes.
- When a request hangs past 30 seconds, time it out, log it, move on.
