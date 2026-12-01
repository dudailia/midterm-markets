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
