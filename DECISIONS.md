# Decisions made for the owner

The owner is away overnight (2026-11-30 to 2026-12-01) and asked for every open question to be answered with the recommended option and logged here. Owner answers given before the run are marked "owner".

| # | When (ET) | Question | Decision | Why |
| - | - | - | - | - |
| 1 | 2026-11-30 22:39 | Kalshi terms | owner: Polymarket only; Kalshi cache and manifest entries deleted; H4 dropped before the tag | Kalshi Developer Agreement limits API use to a member's own trading |
| 2 | 2026-11-30 22:39 | Polymarket US | owner: left out, stated as a coverage limit | terms unclear, 3-hour points only |
| 3 | 2026-11-30 22:39 | Verdict rules | owner: accepted as proposed; with one venue "pooled" means Polymarket | |
| 4 | 2026-11-30 22:39 | Outcome labels with "(D)"/"(R)" or party names | owner: verbatim, no party field | rule 5 |
| 5 | 2026-11-30 22:45 | Verdict cards the owner's rules did not spell out (H1 and H3 when the interval includes 0 or points the other way) | Interval includes 0: "inconclusive (low power)". Interval entirely on the wrong side, or H1 safe share 0.50 or below: "not supported". Written into PREREGISTRATION.md before the tag | completes the three-card set with the most literal reading |
| 6 | 2026-11-30 22:45 | How "minimum detectable miscalibration" is defined for H2 | Overconfidence shift: true probability = price moved d toward 0.5; 2,000 simulations; grid step 0.005; seed 20261103. Written into PREREGISTRATION.md before the tag | overconfidence is the miscalibration a favorite-heavy market is most suspected of; the rule needs a concrete d |
| 7 | 2026-11-30 22:45 | Race favorite when the 24-hour rule drops a stale leader | Favorite taken over every traded contract with a trade at or before T; the 24-hour rule applies to contract-level units only. Written into PREREGISTRATION.md before the tag | otherwise a trailing candidate could become the "favorite" by accident |
| 8 | 2026-11-30 22:45 | H3 bootstrap unit | contracts, resampled within each tercile | terciles are contract-level |
| 9 | 2026-11-30 22:45 | CLAUDE.md still lists Kalshi as a source | left unchanged (owner's file); README and PREREGISTRATION.md state the Polymarket-only scope | not mine to rewrite |
| 10 | 2026-11-30 23:00 | Polymarket's two price-history forms disagree | Measured: for all 4,240 contract-snapshot pairs the range query and the `as_of` query return the same 5-minute bucket, but in 1,277 (30%) the price differs (median 0.002, max 0.040). The secondary series uses the range query; the snapshot-integrity test checks the bucket timestamp and a 0.05 tolerance on price. Recorded as a limitation | the series definition is undocumented; the primary price is the last trade, so no verdict depends on it |
| 11 | 2026-11-30 23:00 | Last-trade ties (two fills in the same second) | take the first in the feed's order (the feed is newest first) | deterministic; same-second fills are almost always the same order at one price |
| 12 | 2026-11-30 23:00 | Bundle shape with one venue | `verdicts.h4` and `cross_venue` are left out; `meta.venues` has one entry; `races[].venues` is `["polymarket"]`; `gap_t0` is null. SCHEMA.md updated in both copies to say so | the site plan already renders nothing for H4 when those keys are absent |
| 13 | 2026-11-30 23:00 | `liquidity[].accuracy` (schema field) for contract terciles | the contract-level directional hit rate (price above 0.5 and won, or below 0.5 and lost; 0.5 left out), descriptive only | race-level accuracy is not defined for a tercile of contracts; the schema needs a number |
| 14 | 2026-11-30 23:00 | Calibration "contested" panel at T-1, T-7, T-30 | contracts in races contested at that snapshot (the pre-registered "at a snapshot" definition) | literal reading of the definition |
