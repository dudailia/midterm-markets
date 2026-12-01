# Pre-registration: midterm-markets

Status: FROZEN at tag `prereg-v1`. Every [TBD] was filled in the plan-mode pass, and this file was committed and tagged before any price history was analyzed. Later changes go in DEVIATIONS.md.

Blind cache note (rule 2 changed by the owner on 2026-11-30, because fine-grained Polymarket history expires on a rolling basis): Raw price history was cached blind on 2026-12-01 between 03:19 and 03:30 UTC (2026-11-30 22:19 to 22:30 ET), before this pre-registration was frozen. Polymarket was pulled in full. The Kalshi pull was paused partway, and on 2026-11-30 the owner dropped Kalshi from the study (see "Changes before the tag"); the partial Kalshi cache and its manifest entries were deleted without being examined. No price values from that cache were examined before the tag. Disclosure: before the blind pull, while measuring API coverage on 2026-11-30, a handful of price values for one contract were printed to the terminal (Polymarket, Ohio Senate, the contract labeled "Sherrod Brown (D)": hourly prices in the 6 hours before T-0, T-7 and T-30, three `as_of` points, a few post-close trades, and that event's listing fields `lastTradePrice` and `outcomePrices`). Settlement values for a few Kalshi races (HI governor, NV-03) were also printed during discovery. No other price values were seen. Nothing in this file was changed after seeing them: the thresholds, metrics and hypotheses below are as drafted before any data was pulled.

## Question

The 2026 midterm prediction markets were widely reported as about 98% accurate. How good were they in the races that were actually contested?

## Changes before the tag

- 2026-11-30, owner decision: Kalshi is dropped. Kalshi's Developer Agreement (v1.1) limits API use to "facilitating a members own trading on the Exchange" and prohibits caching or storing API data for other purposes. The study is Polymarket only. H4 (cross-venue comparison) needs two venues and is dropped. Kalshi appears on the site only as press context, by citing Kalshi's own published research with a link. No Kalshi data is in this repo.
- 2026-11-30, owner decision: Polymarket US is left out and stated as a coverage limit.
- 2026-11-30, owner decision: verdict rules added under "Pre-written outcomes".

## Universe

- Venue: Polymarket, the international exchange only. The public Gamma, Data and CLOB APIs serve the on-chain exchange on Polygon (chain id 137, per `GET /v2/status`). Coverage limit: Polymarket US is a separate exchange with its own API (gateway.polymarket.us) and is not covered. Why: the international exchange is the one with fine-grained public history for these races, and Polymarket US's data terms are unclear.
- Contracts: race-winner markets for the November 3, 2026 US general election: Senate, House, governor.
- Included: markets settled to exactly 0 or 1 by the data pull.
- Excluded, with counts logged: unsettled or voided markets, fractional settlements, runoffs not settled by the pull, chamber-control and seat-count markets, props, and markets with no trade in the 24 hours before T-0. Why 24: H3 uses 24-hour volume, so every included contract has a defined, positive volume, and a price that did not move for a full day on election eve is not a live forecast. This rule is applied once, at T-0, and fixes the contract set for every snapshot. At T-1, T-7 and T-30 a contract with no trade at or before the snapshot has a null price there and drops out of that snapshot only. Robustness, not used for verdicts: the T-0 results recomputed with a 168-hour window.
- Never-traded contracts (placeholder outcomes such as "Person A" or "Other" with zero lifetime volume) are excluded and counted separately from the 24-hour rule.
- Races included: one race-winner event per race. When Polymarket lists two race-winner events for the same race (a party-labeled and a person-labeled version), the one with the larger lifetime volume in the listing metadata is kept and the other is logged. Why: the choice uses listing metadata only, not prices or outcomes, and keeps one forecast per race. The chosen event list is frozen in `data/universe/chosen_events.json` at the tag.
- Out of scope, logged: DC delegate and territory races (not one of the 435 seats or 50 governors), county-level, first-round-only, margin, concession and combo markets. Georgia and Louisiana race-winner events that settle "inclusive of any run-offs" are in if settled by the pull.
- Race key: state + office + district (at-large = district 0; a Senate special election gets its own key only if the state also holds a regular Senate race). Each included race must have exactly one traded contract that settled 1; otherwise the race is excluded and logged.

## Units

- Calibration and Brier: one binary forecast per outcome contract.
- Accuracy: one forecast per race. The favorite is the outcome with the highest price at the snapshot. Ties are excluded and counted. The race favorite, and so the safe or contested label, is taken over every traded contract in the race that has a trade at or before the snapshot, whatever its staleness. Why: if the 24-hour rule dropped a stale leader, the trailing candidate would become the favorite by accident. The 24-hour rule applies to the contract-level units (calibration, Brier, log loss, H2, H3).

## Snapshots

- T-0: 2026-11-03 18:00 ET, before the first polls closed.
- T-1: 24 hours before T-0. T-7: 7 days before. T-30: 30 days before.
- Price at a snapshot: last traded price at or before the snapshot, taken from Polymarket's trade records (`/v2/trades`, every fill, any size). A trade on either token of the binary market counts, with a NO-token trade converted to 1 - price. Why: both are trades in the same binary market.
- T-k is exactly k x 86,400 seconds before T-0 (so T-30 is 2026-10-04 19:00 EDT).
- Quote midpoint: not available historically. Polymarket's public history has no bid or ask series, so there is no midpoint check. Polymarket's own price-history series (`/v2/prices-history`, definition not documented) is a second robustness check and also feeds the site's price-path series. Points with `resolution_seconds` 0 that the API appends after resolution (the settlement payout) are dropped, because they would leak the outcome.
- 24-hour volume: USD notional (size x price, summed over trades) in the 24 hours before the snapshot.
- Staleness: seconds since the last trade, recorded for each price.

## Definitions

- Safe race at a snapshot: the favorite is priced at 0.90 or higher.
- Contested race at a snapshot: the favorite is priced below 0.85.
- Races in between (0.85 to 0.90) are reported but belong to neither group, so the two groups stay clearly apart.

## Metrics

- Directional accuracy, with a Wilson 95% interval.
- Brier score, compared with 0.25 (a coin flip on a binary contract).
- Log loss, with prices clipped to [0.01, 0.99].
- Reliability diagram: 10 equal-width bins, Wilson 95% intervals per bin.
- Murphy decomposition of the Brier score: reliability, resolution, uncertainty.
- Expected calibration error, reported as descriptive only.

## Hypotheses (primary snapshot: T-0)

- **H1 (headline is mostly safe seats).** Most races are safe at T-0, and directional accuracy in contested races is lower than overall accuracy. Reported: share of safe races, accuracy in each group with intervals, and the difference with its interval.
- **H2 (calibration where it counted).** In contested races, a market price of p wins about p of the time. Test: Spiegelhalter z-test on the contested-band contracts. Report the minimum detectable miscalibration at this sample size (80% power, alpha 0.05). If power is low, say so next to the result.
- **H3 (thin markets are worse).** Split contested contracts into terciles of 24-hour volume before T-0. The thinnest tercile has a higher Brier score than the thickest. Test: bootstrap difference, 10,000 resamples, fixed seed 20261103 (numpy `default_rng`). Why: any fixed seed works; this one is the election date and was chosen before seeing data. Terciles are cut on the contested contracts at T-0 (sorted by 24-hour volume, ties broken by contract id, split into three groups as equal as possible). The bootstrap resamples contracts with replacement within each tercile.
- **H4 (dropped before the tag).** Was: a descriptive cross-venue comparison. Dropped with Kalshi; see "Changes before the tag".

## Pre-written outcomes

Each hypothesis has its result cards written before the analysis: "supported", "not supported", and "inconclusive (low power)". Only the card matching the data opens on the site. Verdict rules (owner-approved 2026-11-30):

- **H1.** Accuracy and the safe share are computed over races with a favorite at T-0. The interval is a 95% percentile bootstrap of (contested accuracy minus overall accuracy), resampling races with replacement, 10,000 resamples, seed 20261103. Supported: safe share above 0.50 and the interval entirely below 0. Inconclusive (low power): safe share above 0.50 and the interval includes 0. Not supported: safe share 0.50 or below, or the interval entirely at or above 0.
- **H2.** Not supported: Spiegelhalter two-sided p below 0.05. Supported: p at or above 0.05 and the minimum detectable miscalibration (MDE) at most 0.10. Inconclusive (low power): p at or above 0.05 and MDE above 0.10. MDE: the smallest shift d (grid 0.005 to 0.300, step 0.005) at which the test rejects in at least 80% of 2,000 simulations (seed 20261103), where each contested contract's true win probability is its T-0 price moved d toward 0.5 (overconfidence), capped at 0.5 for prices within d of it, and outcomes are drawn independently.
- **H3.** Supported: the 95% bootstrap interval of (Brier of the thinnest tercile minus Brier of the thickest) is entirely above 0. Inconclusive (low power): the interval includes 0. Not supported: the interval is entirely below 0.

## Ground-truth check

20 races drawn at random (seed 20261104, numpy `default_rng`, drawn without replacement from the sorted list of included race ids). Each settlement is compared with AP-attributed public reporting. Any mismatch stops the analysis until it is explained.

## What this study does not claim

No claims about parties, candidates, polls versus markets, trading profit, or market manipulation. Thin-market and coverage caveats are stated wherever results are shown.
