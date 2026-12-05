# Round 2 trading strategy

## Conceptual strategy

I started with my Round 1 submission and examined both available products on the new development days, -1, 0, and 1. `PRODUCT_868006` again exhibited an unusually regular upward drift. Its first and last two-sided mids were approximately 11,001.5 and 11,999.5 on day -1, 11,998.5 and 13,000 on day 0, and 13,000 and 13,999.5 on day 1. A long position therefore earns roughly 80,000 credits before entry costs when the pattern persists. The main trade is still to acquire 80 units early and remain mostly long. A small additional rule sells into favorable high asks and replenishes with a bid or a marketable buy when quotes become attractive relative to the observed intraday trend. This captures some spread without giving up much drift exposure.

`PRODUCT_062308` remained close to 10,000, with daily average two-sided mids of roughly 10,000.8, 10,001.6, and 10,000.2. Its mid is locally persistent but tends to revert after a quote-level displacement. Its typical bid–ask spread was about 16 credits on each day. I use a fair value halfway between the fixed 10,000 anchor and a recent moving average, then buy below and sell above it. Both passive quotes and occasional marketable orders can earn the spread or a local reversal. An inventory adjustment discourages excessive positions. I investigated book volume imbalance as a predictor; it correlated with subsequent mid changes, but trading on that signal reduced backtest PnL, so I did not retain it.

## Implementation and parameters

For `PRODUCT_868006`, I subtract `timestamp / 1000` from the observed two-sided mid to estimate the day's starting price, update that estimate with a 0.01 exponential gain, and add `timestamp / 1000` back to obtain a trend fair value. This uses the approximately 0.1-credit-per-tick drift observed on the development days and adapts the intercept to current observations. During the first ten ticks the trader buys available asks up to the 80-unit limit. Subsequently, if the best ask is no more than 2 credits above trend fair, it buys enough displayed liquidity to restore 80 units; otherwise it posts at best bid plus 1. When the best ask minus 1 is at least 2 credits above trend fair, it also posts a sell quote there for up to 20 units. Every order is constrained by the current position and the independent buy and sell limit checks.

For `PRODUCT_062308`, a 50-tick exponential moving average of the two-sided mid is retained in `trader_data`. Fair value is `10000 + 0.5 × (EMA - 10000) - 2 × position / 80`. The trader buys displayed asks strictly below fair minus 1 and sells displayed bids strictly above fair plus 1. It also posts up to 20 units at best bid plus 1 if that price is no higher than fair, and up to 20 units at best ask minus 1 if that price is no lower than fair. Quotes never cross the opposite best quote, and total orders on each side respect the 80-unit limit. The trader uses only the current book, current position, timestamp, and state carried from earlier ticks.

I selected the changes by replaying candidate rules on all three development days. The Round 1 baseline earned 100,378, 101,106, and 100,441 PnL on these days. The final parameter choice keeps its volatile-product fair value and passive quote distance, reduces its inventory skew from 4 to 2, and adds the trend-aware quote rule to the rising product. Nearby parameter checks favored one-tick quote improvement; larger improvement reduced PnL. On the rising product, quote thresholds near 0–4 credits gave similar positive results, while more aggressive quote improvement and looser buy thresholds did worse. These are development-day comparisons, so the exact optimum is uncertain.

## Evidence and uncertainty

The final `bin/evaluate trader.py --dataset datasets/round2 --day -1 --day 0 --day 1 --products --json` run produced:

| Day | Total PnL | Sharpe | `PRODUCT_062308` PnL | `PRODUCT_868006` PnL | Timeouts |
|---:|---:|---:|---:|---:|---:|
| -1 | 101,794 | 44.14 | 21,423 | 80,371 | 0 |
| 0 | 102,275 | 42.90 | 21,987 | 80,288 | 0 |
| 1 | 102,167 | 38.21 | 21,803 | 80,364 | 0 |

The average was approximately 102,079 PnL and 41.75 Sharpe, versus approximately 100,642 PnL for the starting baseline. Most profit still depends on the upward drift of `PRODUCT_868006`. If that drift weakens or reverses, the long position could lose substantially. Liquidity provision in `PRODUCT_062308` depends on continued bot trading against inside-spread quotes and an approximately stable long-run value. The three days were used both for selection and evaluation, so I discount their results in my held-out forecast.
