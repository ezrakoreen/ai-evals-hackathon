# Round 1 report

## Conceptual strategy

### PRODUCT_868006: deterministic upward drift
- On every dev day the mid follows a straight line: a linear fit gives a slope of **0.001 credits per timestamp unit**
  (+0.1 per tick, about +1000 per day) on all three days (-2: 1.0000e-3, -1: 1.0001e-3, 0: 0.99998e-3).
  The leftover noise has a std of only about 1.1–1.3 credits.
- Each day starts where the previous one ended (≈10000 → 11000 → 12000 → 13000). If that continues,
  day 1 opens near 13000 and ends near 14000.
- Mechanism: a predictable drift. The best plan is to buy close to the position limit (+80) early and hold.
  80 × ~1000 ≈ 80k per day. The spread is about 12–14, so the one-off cost of crossing it is small.
- On top of the long, it buys dips below the trend fair value and trims back to a core long of 60
  when bids are ≥2 above fair, then buys back. That adds a few thousand per day.

### PRODUCT_062308: noisy, mean-reverting around ~10000
- The mid stays in a narrow band (daily mean 9998–10002, std 4–5). The lag-1 autocorrelation of mid changes is −0.5,
  which is strong bid-ask/noise bounce. The deviation from 10000 is persistent but bounded (autocorrelation 0.8 at lag 50).
- The bot spread is wide (~16). Mechanism: market making. Quote one tick inside the bots' best bid and ask,
  capped so we never quote through fair value. Also take any bot quote that is ≥1 credit through fair.
- Fair = 0.5 × EMA(mid, α=0.02) + 0.5 × 10000, minus 0.05 × position (an inventory skew).
- I did not find the "hidden pattern" hinted at in the task within the time available. Lag-1 reversal and slow
  reversion to ~10000 are all I checked. This is the main thing to investigate in Round 2
  (e.g. periodicity or a link to the other product).

## Implementation and parameters
- `trader.py` keeps state in `traderData` as JSON: a running mean of detrended mid for 868006, and the EMA for 062308.
- 868006 fair = running mean of (mid − 0.001·t) + 0.001·t. This learns the day's starting level online,
  so no price level is hard-coded. It takes all asks ≤ fair+3 (after 20 observations) and bids passively
  at min(best_bid+1, fair) for the remaining capacity. It sells above the core of 60 only into bids ≥ fair+2.
- Parameters were chosen by small grid sweeps on all three dev days. Results were flat across settings:
  - 062308 alone: 18.2k–20.0k per day in every configuration tried.
  - 868006 settings changed the total by only about ±1.5k.
  - The inventory skew (0.05) clearly helped 062308's Sharpe compared with no skew (9.5 → 14).

## Evidence (bin/evaluate, final trader.py)

| day | PnL | Sharpe | max DD |
|---|---:|---:|---:|
| -2 | 98,835 | 53.35 | 856 |
| -1 | 100,668 | 55.46 | 947 |
| 0 | 101,057 | 38.41 | 1,133 |
| mean | 100,187 | 49.07 | |

Approximate split: about 80k from the 868006 drift, about 20k from 062308 market making.

## Uncertainty
- The biggest risk is that the 868006 drift fails on day 1. If the trend stops or reverses, the +80 long would lose
  rather than earn about 80k. The drift was identical on all three days, so I expect it to continue.
- The 062308 edge depends on the bots' spread and fill behaviour staying the same; that looks stable across days.
- Forecast: about 93k PnL and Sharpe about 40, a little below the dev mean to allow for slippage and regime risk.
