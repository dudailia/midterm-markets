# Pre-registration: midterm-markets

Status: DRAFT. Claude Code fills every [TBD] in the plan-mode pass, then this file is committed and tagged `prereg-v1` before any price history is pulled.

## Question

The 2026 midterm prediction markets were widely reported as about 98% accurate. How good were they in the races that were actually contested?

## Universe

- Venues: Kalshi; Polymarket ([TBD]: which exchange(s) the public data covers).
- Contracts: race-winner markets for the November 3, 2026 US general election: Senate, House, governor.
- Included: markets settled to exactly 0 or 1 by the data pull.
- Excluded, with counts logged: unsettled or voided markets, fractional settlements, runoffs not settled by the pull, chamber-control and seat-count markets, props, and markets with no trade in the [TBD] hours before T-0.
- Race matching across venues: state + office + district. [TBD]: rule for unmatched or ambiguous races.

## Units

- Calibration and Brier: one binary forecast per outcome contract.
- Accuracy: one forecast per race and venue. The favorite is the outcome with the highest price at the snapshot. Ties are excluded and counted.

## Snapshots

- T-0: 2026-11-03 18:00 ET, before the first polls closed.
- T-1: 24 hours before T-0. T-7: 7 days before. T-30: 30 days before.
- Price at a snapshot: last traded price at or before the snapshot. [TBD]: whether a quote midpoint is available historically, and if so whether it is used as a robustness check.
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
- **H3 (thin markets are worse).** Split contested contracts into terciles of 24-hour volume before T-0. The thinnest tercile has a higher Brier score than the thickest. Test: bootstrap difference, 10,000 resamples, fixed seed [TBD].
- **H4 (descriptive only).** For races listed on both venues: the distribution of the T-0 price gap and how often each venue's favorite won. No test, no ranking claim, because the venues list different sets of races.

## Pre-written outcomes

Each hypothesis has its result cards written before the analysis: "supported", "not supported", and "inconclusive (low power)". Only the card matching the data opens on the site.

## Ground-truth check

20 races drawn at random (seed [TBD]). Each settlement is compared with AP-attributed public reporting. Any mismatch stops the analysis until it is explained.

## What this study does not claim

No claims about parties, candidates, polls versus markets, trading profit, or market manipulation. Thin-market and coverage caveats are stated wherever results are shown.
