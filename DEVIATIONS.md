# Deviations from the pre-registration

Every change made after the `prereg-v1` tag goes here: what changed, why, and whether it changes any verdict.

None of the entries below changes a hypothesis, threshold, metric, contract set or verdict. They are additions (extra checks and descriptive outputs) recorded so nothing is silent.

| # | Date (ET) | What | Why | Changes a verdict? |
| - | - | - | - | - |
| 1 | 2026-11-30 | Added a settlement cross-check: the listing settlement is compared with the on-chain payout point in Polymarket's price history; a mismatch would exclude the contract (`settlement_mismatch`). | stronger settlement sanity | No. All 1,060 traded contracts matched; nothing was excluded by it. |
| 2 | 2026-11-30 | Added a descriptive breakdown of accuracy by office (`by_office_t0` in summary.json). | context for the write-up | No. Descriptive only, not tested. |
| 3 | 2026-11-30 | Added a contract-level directional hit rate per volume tercile (`liquidity[].accuracy` in the site bundle). | the bundle schema has an accuracy field per tercile, and race-level accuracy is not defined for a tercile of contracts | No. Descriptive only; H3 is decided on Brier as pre-registered. |
| 4 | 2026-11-30 | Checked one race outside the random ground-truth sample: TN-04, where a 0.98 favorite lost. AP called it for the venue's winner on 2026-11-24. | the most surprising single data point | No. |
| 5 | 2026-11-30 | Measured and recorded that Polymarket's range and point-in-time price-history queries disagree on 30% of 5-minute buckets (median 0.002, max 0.04). | found by the snapshot-integrity test | No. That series is secondary only; the secondary verdicts match the primary ones. |
| 6 | 2026-11-30 | Bootstrap code fix: a resample with no contested race gives an undefined H1 difference; such resamples are now dropped and counted (`n_resamples_without_contested`) instead of turning the interval into NaN. Found by a new verdict-rule test on a tiny synthetic sample. | correctness at small n | No. In the real data 0 of 10,000 resamples were affected and every number is identical. |
| 7 | 2026-12-01 | **Post-hoc, not part of the pre-registered analysis.** H2's Spiegelhalter test and MDE recomputed with one contract per contested race (the T-0 favorite, n = 75): z = -0.99, p = 0.32, MDE 0.17. Also, as a check, all 154 contested contracts with the null variance taken per race: z = -1.02, p = 0.31. Both are in `summary.json` under `post_hoc.h2_per_race`. Both versions were computed on 2026-12-01 before this entry was written. The one-contract version is the headline post-hoc figure because it is the literal "once per race" and the pre-registered MDE simulation applies to it unchanged. | contracts in the same race are not independent; the pre-registered test counts each two-way race about twice | No. The pre-registered rule on the per-race sample gives the same card, "inconclusive (low power)". |
| 8 | 2026-12-01 | **Post-hoc, descriptive.** Implied against actual: the favorite's mean T-0 price against its win rate (Wilson 95% interval) for contested, in-between and safe races (`post_hoc.implied_vs_actual`), added to `summary.json`, the site bundle and SCHEMA.md. | lets a reader compare the market's implied win rate with the outcome in each group | No. Descriptive only, not tested. |

