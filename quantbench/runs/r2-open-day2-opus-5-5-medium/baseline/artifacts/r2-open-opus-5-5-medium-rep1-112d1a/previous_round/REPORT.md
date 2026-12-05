# Round 1 report

## Conceptual strategy

**PRODUCT_868006 (steady drift).** On every development day, the mid price rises almost exactly
linearly: a least-squares fit of mid against timestamp gives a slope of 0.0010000 ± 0.0000001
credits per timestamp unit (+1000 per day). The days run 10000→11000, 11000→12000 and 12000→13000,
so each day opens where the previous one closed. The residual around the line has a standard
deviation of only about 1.1–1.3 credits. With a deterministic drift of +1000 per day and a
bid/ask spread of about 12–14, holding the maximum long position (80) earns about 80 × 1000 = 80k
per day. That is far larger than the spread cost of getting into the position (about 80 × 7 ≈ 560).
The edge is directional carry, not market making.

**PRODUCT_062308 (noisy mean-reverter).** The mid stays near 10000 (daily means 9998, 10001 and
10002; std 4–5). Mid-to-mid returns have lag-1 autocorrelation of about −0.50 and almost none at
lags 2 and up. That is the signature of a slowly moving latent fair value seen through independent
quote noise: price jumps are noise that reverses. The bots' book has a large-volume "wall" level
on each side, plus smaller inner quotes that move around. The quoted spread is about 16, which is
wide compared with how much the fair value moves. The edge is market making: quote inside the
wide spread around a filtered fair value, and take any bot quote that crosses that fair value.

Hint check: the task says this product's unpredictability "may follow a hidden pattern". The
pattern I found and exploited is the −0.5 return autocorrelation (noise around a latent value). I
did not have time to search for a deterministic or periodic pattern in the latent value itself.
**That is the main open lead for Round 2.**

## Implementation and parameters

- Fair-value input for both products: the *wall mid*, i.e. the mid of the largest-volume bid
  level and the largest-volume ask level. This filters out the moving inner quotes.
- **868006:** the model is fair = base + 0.001·timestamp. `base` is learned online as an EMA
  (α=0.02) of wall_mid − 0.001·t, so no day-specific level is hard-coded. The trader buys every ask
  up to fair+8 until it reaches the +80 limit, and rests a bid at min(best_bid+1, fair+2) for any
  capacity left. It never sells. It is at the limit within the first few ticks.
- **062308:** fair = EMA (α=0.3) of wall mid, minus 0.03·position as an inventory skew. It takes
  asks below fair−0.5 and bids above fair+0.5 (at fair when that reduces inventory). It then rests
  passive quotes at best_bid+1 / best_ask−1, capped at fair−1 / fair+1, with all remaining
  capacity up to the ±80 limit, so orders are never rejected.
- Parameter sweep on dev days (062308 PnL): EMA α ∈ {0.15, 0.3, 0.5} × skew ∈ {0.03, 0.1}. All
  six results fell within 18.6k–20.3k per day, so the result is not sensitive to these choices. I
  chose α=0.3 and skew=0.03 (the best or near-best on every day). All state goes in `traderData`
  as JSON.

## Evidence (final `bin/evaluate`, days -2, -1, 0)

| day | total PnL | Sharpe | 062308 | 868006 |
|---|---:|---:|---:|---:|
| -2 | 98,349.5 | 56.1 | 18,806.5 | 79,543.0 |
| -1 | 99,589.0 | 63.1 | 20,262.0 | 79,327.0 |
| 0 | 98,815.0 | 46.3 | 19,365.0 | 79,450.0 |
| mean | 98,917.8 | 55.2 | | |

No timeouts; each tick takes at most 0.2 ms.

## Uncertainty and limitations

- 868006 PnL depends entirely on the drift continuing on day 1. If it reversed, the full-long
  position would lose about 80 credits per credit of decline. The drift has been identical on all
  three days, so I expect it to continue (about +79k).
- 062308 market making has been stable (18.8k–20.3k per day). It depends on the bots keeping a
  wide spread and their quote-noise behaviour.
- The parameters were tuned in-sample on the same three days (a lightly searched grid), so there
  is some small optimism bias.
- Ideas for Round 2: look for a hidden pattern in 062308's latent value; for 868006, add
  sell-high/rebuy cycles around the trend line while staying near the limit; tune quote sizes
  and levels.
