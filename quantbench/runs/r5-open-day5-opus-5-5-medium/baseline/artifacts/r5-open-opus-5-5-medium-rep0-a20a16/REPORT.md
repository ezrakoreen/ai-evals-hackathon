# Round 5 strategy: passive market-making one tick inside the touch on all 50 products

## Conceptual strategy

**What I looked at** (scripts are in `analysis/`):
- **Per-product returns** (`a1.py`): every product moves like a near-random walk. Tick-to-tick changes have a standard deviation of about 5 to 30, and lag-1 autocorrelation is about 0. A few products (143613, 312594, 939677, and 680558 on day 4) show mild negative autocorrelation of -0.1 to -0.3, which fits bid/ask bounce.
- **Lead-lag between products** (`a2.py`): across all 50×50 pairs at lags 1, 2, 5 and 10, the largest cross-correlations are about ±0.04. At 10k ticks that is close to noise, and the top pairs change from day to day, so I found no usable lead-lag.
- **Structure within groups** (`a3.py`, `a4.py`):
  - **Group 7** (242760, 357868, 382922, 604147, 647030): the five mids sum to 50,000. The deviation has a standard deviation of about 2.8 and no autocorrelation. Product 604147 has double the volatility because it mirrors the sum of the other four. This is a real basket constraint. But the deviation is small next to half-spreads of 4 to 8, and it barely predicts next-tick moves (correlation about -0.03). So I don't trade it as a separate arbitrage.
  - **Group 2**: return correlations within the group are about ±0.92 (046681 vs 662689, 046681 vs 759997, 416661 vs 527534). But the pair levels drift: the sums and differences have autocorrelation of 0.97 or more at lag 50, and their means shift by hundreds between days. That makes them good hedges for each other, but they are not mean-reverting spreads I could trade profitably within the time I had.
  - **Groups 1, 3, 4, 5, 6, 8, 9 and 10**: the products are uncorrelated with each other. I found no structure.
- **Market trades** (`a5.py`): about 220 trades per product per day, all exactly at the best bid or best ask. These are bots crossing the spread. Quoted spreads are wide (6 to 18 ticks).

**Why the strategy can make money.** The bot takers cross a wide spread and trade with the best quote available. If I post one tick inside the touch on both sides, my quote is the best price, so incoming taker flow fills against me rather than against the bots' resting quotes. Each fill earns roughly half the spread minus one tick, measured against mid. Mids follow a random walk without strong adverse drift after fills, so this captured spread is the edge. Inventory risk is capped by the ±10 position limit.

Tests that support this:
- Quoting at the touch (joining the bots' prices) got **zero fills**. Bot quotes at the same price fill first.
- Quoting 1 tick inside and 2 ticks inside got the **same number of fills** (9,420, 11,514 and 10,285 on days 2, 3 and 4). So the taker flow does not depend on my price, as long as I am the best quote. One tick inside gives the most spread per fill.

## Implementation and parameters

For every product with a two-sided book and a spread above 2 ticks, `trader.py` does the following each tick:
- Post a buy for `10 - pos` at best bid + 1.
- Post a sell for `10 + pos` at best ask - 1.

These sizes mean a full fill on either side can never break the position limit, so the backtester never rejects the orders. It keeps no state, and each tick runs in under 1 ms.

I picked the parameters with backtests on days 2 to 4 (mean PnL per day):

| Variant | Mean PnL/day | Sharpe |
|---|---:|---:|
| Join the touch (0 ticks inside) | 0 | 0 |
| 1 tick inside, no skew (**submitted**) | 133.8k | 3.05 |
| 2 ticks inside | 108.7k | 2.48 |
| 1 tick inside, price skew 0.1 per unit of inventory | 115.6k | 3.57 |
| 1 tick inside, skew 0.3 | 83.4k | 5.03 |
| 1 tick inside, skew 0.6 | 61.7k | 4.83 |
| 1 tick inside, skew 1.0 | 53.5k | 4.29 |

Skewing quotes against inventory lowers the drawdown (about 30k down to about 7k) and raises Sharpe. But it costs a lot of fills and PnL. PnL is the main score, so I submit the version with no skew.

## Evidence and uncertainty

**Development results** with the submitted file:

| Day | PnL | Sharpe | Max drawdown |
|---:|---:|---:|---:|
| 2 | 118,767 | 2.46 | 30.0k |
| 3 | 105,131 | 2.51 | 37.3k |
| 4 | 177,519 | 4.16 | 24.2k |

PnL per product is noisy: about a third of the 150 product-days are negative. That noise comes from carrying up to ±10 units of random-walk inventory. Summed over 50 products, the spread capture dominates.

**Forecast for day 5:** about 115k PnL and Sharpe about 2.7. I put the forecast a little below the development mean because inventory P&L is mostly random and could be negative on the held-out day.

**Limitations:**
- The strategy relies on the bots' taker flow and spreads staying as they were on days 2 to 4.
- Strong trends in a few products would hurt, because I keep holding inventory against them.
- I did not use the group 7 basket constraint or the group 2 hedges. Both could reduce inventory risk with more work.
