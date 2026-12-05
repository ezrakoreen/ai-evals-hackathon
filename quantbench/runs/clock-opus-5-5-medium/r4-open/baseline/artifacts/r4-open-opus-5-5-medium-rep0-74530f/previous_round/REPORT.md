# Round 3 report: market making around a "wall mid" fair value

## Conceptual strategy

**What I looked at.** All 12 products on days 0–2: mid level, standard deviation, median top-of-book spread, top-level size, and lag-1 autocorrelation of mid changes.

**What the market does.**
- Every product with moving prices has **negative lag-1 autocorrelation of mid changes** (about −0.09 to −0.29). Most of the tick-to-tick movement in the mid is bid/ask noise around a slower true value, not information.
- Several books have **wide bot spreads**: PRODUCT_930595 (a standalone product, ~10,000, spread ~16), the underlying PRODUCT_486670 (~5,250, spread 5), and the deep in-the-money calls PRODUCT_338180 (K=4000, spread ~21) and PRODUCT_487297 (K=4500, spread ~16).
- **The deep ITM calls are worth about underlying − strike.** On all three days, mid(338180) − (mid(underlying) − 4000) and mid(487297) − (mid(underlying) − 4500) average +0.01 with a standard deviation of about 0.8. With 5–8 days to expiry, time value is negligible and delta is about 1. The underlying's book is much tighter (spread 5 vs 16–21), so it gives a far better fair value for these calls than their own books do.
- The far out-of-the-money calls PRODUCT_154776 (K=6500) and PRODUCT_444310 (K=6000) are fixed at 0.5 with a 1-tick spread. There is nothing to trade there.

**Why the trades can make money.** I estimate fair value from the price levels where the bots show the most size (the "wall mid"), which is steadier than the touch mid. I then quote one tick inside the bots' spread, but never closer to fair than a minimum edge. Bot orders that cross my quotes fill at a price better than fair value, so each fill earns about half the spread net of adverse selection. I also immediately take any bot quote that is already more than 0.5 on the wrong side of fair. Inventory is pushed back toward zero by shifting fair value against the position. For the three delta-1 products (underlying, 338180, 487297), half of that shift is based on their **combined** position, because they carry the same risk.

**Products I skipped:**
- 154776 and 444310: frozen at 0.5, no edge.
- 044557, 589762 and 640042: spreads of 1–2 ticks leave no room to quote inside. The strategy places no orders there.
- 540455, 649366 and 954072 (near-the-money calls, K=5000–5200): market making on their own wall mid broke even (−300 to +800 per day). These are delta 0.5–0.9 positions that nothing hedges. Dropping them left PnL unchanged (16,782 → 16,790 mean) and raised Sharpe from 8.1 to 10.3. Pricing them with Black-Scholes against the underlying, with fitted implied volatility, is the natural next step; I did not have time for it this round.

## Implementation and parameters

`trader.py` is stateless; `traderData` is unused.
- Fair value = average of the bid price and ask price with the largest resting volume. For 338180 and 487297, fair = underlying wall mid − strike, with zero premium as measured above.
- Adjusted fair = fair − SKEW·2·EDGE·(effective position), with SKEW = 0.05. For the delta-1 group, effective position = 0.5·(group position) + 0.5·(own position).
- Taking: buy asks below adjusted fair − 0.5, and sell bids above adjusted fair + 0.5, up to the position limit.
- Making: bid at min(best bid + 1, adjusted fair − EDGE) and ask at max(best ask − 1, adjusted fair + EDGE), 60 lots per side. Order sizes are capped at the room left under the position limit, so orders are never rejected.
- EDGE = 1 by default and 2 for 930595, 338180 and 487297.

I chose parameters with small grid sweeps over all three days:
- EDGE in {0.5, 0.8, 1, 1.2, 1.5, 2} and SKEW in {0.03, …, 0.1}. PnL stayed flat at about 16–17k; Sharpe rose with stronger skew until PnL started to fall. SKEW 0.1 at EDGE 1 was clearly too strong (PnL 6k).
- Group weight in {0, 0.3, 0.5, 0.8}.
- Take threshold in {0, 0.5, 1, 2}; 0.5 was best.

I avoided fine-tuning, because the differences between nearby settings were small.

## Evidence and uncertainty

Final `bin/evaluate trader.py --dataset datasets/round3 --day 0 --day 1 --day 2`:

| day | PnL | Sharpe | max drawdown |
|---|---:|---:|---:|
| 0 | 18,137 | 10.51 | 518.5 |
| 1 | 19,376 | 12.27 | 518.5 |
| 2 | 12,858.5 | 8.01 | 860 |
| mean | 16,790.5 | 10.26 | |

PnL by product, days 0/1/2:

| product | day 0 | day 1 | day 2 |
|---|---:|---:|---:|
| 930595 | 10,017 | 11,851 | 6,860 |
| 486670 (underlying) | 4,676 | 4,021 | 3,496.5 |
| 338180 | 3,282 | 3,133 | 2,547 |
| 487297 | 162 | 371 | −45 |

Every one of the 12 product-days in the final set made money except 487297 on day 2 (−45).

**What I expect to carry over.**
- The spread capture is structural: the bots' spreads and the noise in their quotes look the same on all three days.
- The relation call ≈ underlying − strike should hold even more tightly with 5 days to expiry.

**Limitations.**
- Every parameter was chosen on the same three days I report, with no held-out validation. Even so, the shape of the result is the same each day.
- About 60% of PnL comes from 930595. A trending day there means the strategy holds inventory against the trend; day 2's lower PnL may reflect that.
- Inventory is controlled only by skew, not by hedging.
- Queue and fill modelling in the final backtester is assumed to be the same as in development.

My forecast is about 14,000 PnL with Sharpe about 7. That is deliberately below the development mean to allow for overfitting and for the dependence on 930595.

**Ideas for round 4:**
- Black-Scholes fair values for the near-the-money calls (K=5000–5500), with delta hedging through the underlying or through 338180/487297.
- An EMA or mean-reversion term in fair value for 930595.
- Netting option delta into the underlying's skew.
