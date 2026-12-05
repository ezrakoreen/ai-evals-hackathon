# Round 4 report

## Conceptual strategy

**Products.** `PRODUCT_486670` is the underlying (≈5230–5300), ten calls on it (strikes
4000–6500, 7→4 days to expiry), and `PRODUCT_930595` (≈10,000), which is unrelated.

**Baseline.** The Round 3 trader (quote one tick inside the bots' best bid/ask, crude
inventory skew) made 15,552 / 8,242 / 12,023 on days 1–3 (mean 11,939, Sharpe 2.2).

**What I found this round.**

- *Book structure.* Each product's book has stable outer "wall" quotes (underlying: 5–6
  wide; `PRODUCT_930595`: 16; 4000 call: 21; 4500 call: 16; 5000 call: 6). On a few percent
  of ticks a small stray quote appears well inside the wall (e.g. the 930595 spread drops
  from 16 to 7–9, the underlying from 5 to 1–3). The midpoint of the outermost bid and ask
  is a much steadier fair value than the best-bid/ask mid.
- *Counterparty IDs.* `BOT_001` only buys the underlying (≈50 trades/day, ≈9 units). Its
  trades looked informed at first (+2.5 mid move within 10 ticks), but an event study shows
  the mid at the trade tick is ≈1.8 *below* the previous tick's mid and simply reverts: it
  is picking off stray low asks inside the wall, not predicting price. Relative to the
  pre-trade mid, the move after its trades is ≈0 (+0.1 to +0.8 at 10 ticks, mixed sign at
  100–1000). The other IDs (`BOT_002/005/006/007` taking both sides at the wall quotes,
  `BOT_003/006` crossing far-OTM options at 0) showed no consistent post-trade drift across
  the three days, so I use no trader-ID signal. The useful lesson from `BOT_001` is the
  mechanism itself: stray inside quotes are mispriced versus the wall mid and can be taken.
- *Options.* 6000/6500 calls are pinned at 0/1; 5400/5500 mostly have 1-tick spreads — no
  room to make markets, and I found no edge, so they are effectively skipped (the trader
  only acts where the wall spread is ≥ 2). Deep ITM calls (4000, 4500) behave like the
  underlying with wide spreads and are market-made. I did **not** test the implied-vs-realized
  (long gamma) idea noted last round, nor delta-hedge option inventory; no time.

**Why it should earn.** (1) Quoting one tick inside the bots' best quote gets price priority
for the taker flow, earning close to the half-spread per unit. (2) Stray inside quotes
that are ≥ 1 credit through the wall mid are bought/sold immediately, and the mid reverts.
(3) Anchoring quotes to the wall mid avoids the baseline's error of quoting one tick inside a
stray quote (i.e. at a bad price).

## Implementation and parameters

For every product with a two-sided book and wall spread ≥ 2:

- `fair = (lowest bid + highest ask)/2 − SKEW × half_wall_spread × position/limit`.
- Take any ask ≤ fair − 1 and any bid ≥ fair + 1 (within the position limit).
- Then quote bid = min(best remaining bid + 1, just below fair) and ask symmetric; size 60
  (underlying), 40 (930595), 30 (options), capped so total orders cannot breach the limit.
- Stateless; no `trader_data`; conversions 0.

`SKEW` was the only tuned parameter (take edge and sizes were not tuned):

| SKEW | mean PnL | mean Sharpe | worst day | max drawdown |
|---|---:|---:|---:|---:|
| 0.25 | 19,738 | 0.61 | 4,614 | ≈28k |
| 1.0 | 17,264 | 1.03 | 11,189 | ≈13.6k |
| **2.0** | 17,229 | 1.72 | 15,031 | ≈6.9k |

Low skew earns more on average only by carrying large unhedged inventory (day 3, when the
underlying fell ~63, collapses to 4.6k). I chose 2.0 for its worst day and drawdown.

## Evidence and uncertainty

Development results of the submitted trader (SKEW 2.0): day 1 20,463 (Sharpe 1.96), day 2
16,194 (1.84), day 3 15,031 (1.36); mean 17,229 vs baseline 11,939. Per product (days 1/2/3):
`PRODUCT_930595` 13,228 / 5,933 / 12,035; underlying 3,037 / 4,979 / 1,698; 4000 call
3,255 / 2,928 / 2,654; 5100 call 670 / 2,110 / −206; 5200 call 300 / 550 / −960;
5300 call −129 / −483 / 25; 4500 and 5000 calls ≈ ±100; other strikes 0.

Limitations:
- The 5100–5300 calls' PnL is small and sign-unstable; it is largely directional inventory
  (positive on up days, negative on the down day), not a demonstrated edge. I left them in
  without testing their removal.
- Inventory is not delta-hedged across products; intraday drawdowns of 6–7k occurred.
- Only three SKEW values were tried, on three days, in-sample; the improvement over the
  baseline (≈5k/day) is plausible mechanistically but its size is uncertain.
- The Sharpe is lower than the baseline's (1.7 vs 2.2) since more inventory is carried.
- Results depend on the backtester's fill rule for resting quotes being the same in grading.

Forecast: PnL ≈ 15,000 (below the in-sample mean, allowing for overfit and a possible
trending day), Sharpe ≈ 1.5.
