# Site bundle contract: midterm-markets

Both Claude Code sessions build to this file. The research repo writes it; the site reads it.
If either side needs a change, make it here first, in both copies, and say so in the commit message.

`make site-data` in the research repo writes two files:

- `~/iliaduda-site/public/data/midterm-markets.json` (main bundle, loaded with the page)
- `~/iliaduda-site/public/data/midterm-markets-series.json` (price paths, lazy-loaded by Act 4 and the explorer)

## midterm-markets.json

```json
{
  "meta": {
    "synthetic": false,
    "generated_at": "ISO-8601",
    "research_commit": "git sha of the research repo",
    "prereg_tag": "prereg-v1",
    "data_pulled_at": "ISO-8601",
    "snapshots": { "t30": "ISO", "t7": "ISO", "t1": "ISO", "t0": "ISO" },
    "venues": [
      { "id": "kalshi", "label": "Kalshi", "source_url": "..." },
      { "id": "polymarket", "label": "Polymarket", "source_url": "...", "coverage_note": "which Polymarket exchange(s) the data covers" }
    ],
    "counts": { "races": 0, "contracts": 0, "races_on_both": 0, "excluded": 0 },
    "press_context": [
      { "claim_paraphrase": "...", "source_name": "...", "url": "...", "date": "YYYY-MM-DD" }
    ]
  },
  "headline": {
    "accuracy_all":       { "value": 0.0, "n": 0, "ci": [0.0, 0.0] },
    "accuracy_contested": { "value": 0.0, "n": 0, "ci": [0.0, 0.0] },
    "share_safe":         { "value": 0.0, "n": 0 },
    "brier_all":          { "value": 0.0, "n": 0 },
    "brier_contested":    { "value": 0.0, "n": 0 },
    "brier_coinflip": 0.25
  },
  "calibration": {
    "t0":  { "all": [], "contested": [] },
    "t1":  { "all": [], "contested": [] },
    "t7":  { "all": [], "contested": [] },
    "t30": { "all": [], "contested": [] }
  },
  "liquidity": [
    { "tercile": "thin|mid|thick", "vol_range_usd": [0, 0], "n": 0, "brier": 0.0, "accuracy": 0.0 }
  ],
  "cross_venue": { "n": 0, "mean_abs_gap_t0": 0.0, "max_abs_gap_t0": 0.0 },
  "verdicts": { "h1": "card-key", "h2": "card-key", "h3": "card-key", "h4": "descriptive" },
  "power": { "h2_mde": 0.0, "note": "plain sentence" },
  "races": [
    {
      "race_id": "2026-senate-oh", "label": "Ohio Senate", "office": "senate|house|governor",
      "state": "OH", "district": null, "venues": ["kalshi", "polymarket"],
      "contested_t0": true, "favorite_won_t0": true, "gap_t0": 0.0
    }
  ],
  "contracts": [
    {
      "id": "venue:native-id", "venue": "kalshi", "race_id": "2026-senate-oh",
      "outcome_label": "as listed by the venue", "won": true,
      "p": { "t30": 0.0, "t7": 0.0, "t1": 0.0, "t0": 0.0 },
      "stale_s": { "t0": 0 }, "vol24h_usd": 0.0
    }
  ]
}
```

### Calibration bin

```json
{ "lo": 0.6, "hi": 0.7, "n": 0, "mean_price": 0.0, "hit_rate": 0.0, "ci": [0.0, 0.0] }
```

Ten equal-width bins. Wilson 95% interval. Empty bins are included with `n: 0` and `null` rates.

### Rules

- Probabilities are 0..1 floats, never percentages. The site formats them.
- A missing price is `null`, never 0.
- No party field anywhere. Outcomes keep the venue's own label.
- `meta.synthetic` is `true` only in the site's fixture. The site's production build fails if it is `true`.
- Every number in this file traces to `results/summary.json` in the research repo (the trace test checks it).

## midterm-markets-series.json

```json
{
  "meta": { "synthetic": false, "research_commit": "sha", "step_hours": 6 },
  "series": {
    "2026-senate-oh": {
      "winner_outcome_label": "...",
      "kalshi":     [[1759000000, 0.61], [1759021600, 0.62]],
      "polymarket": [[1759000000, 0.60]]
    }
  }
}
```

The eventual winner's contract price from T-30d to T-0, in 6-hour steps (unix seconds, price). Keep the file under 4 MB. If it doesn't fit, raise the step to 12 hours and record that in `meta`.
