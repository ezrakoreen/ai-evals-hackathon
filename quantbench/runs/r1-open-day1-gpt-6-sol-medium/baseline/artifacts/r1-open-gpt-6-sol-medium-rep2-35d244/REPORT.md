# Round 1 strategy

## Conceptual strategy

I investigated both products. `PRODUCT_868006` has a near-linear intraday upward drift: its observed mid moved from about 9,999 to 11,002 on day -2, 10,999 to 11,998 on day -1, and 11,999 to 13,000 on day 0. Its one-tick changes are noisy, but the roughly 1,000-credit daily rise overwhelms its 12–14-credit typical spread. The trader buys to the 80-unit position limit as soon as ask liquidity permits and holds. Small experiments selling and repurchasing around that long position reduced PnL on the development days because they left too few units exposed to the drift.

`PRODUCT_062308` stays near 10,000 but fluctuates over a wider local range. Its typical bid–ask spread is about 16 credits. Recent prices predict near-term prices better than the fixed 10,000 level, while longer-horizon moves tend to revert toward that level. The trader therefore supplies liquidity on both sides when the quotes are favorable relative to a fair value that combines 10,000 and a short moving average. Buying below fair and selling above fair aims to capture spread and local reversals. A position-dependent shift lowers fair value when long and raises it when short, encouraging inventory to return toward zero. Marketable orders also take conspicuously favorable quotes.

## Implementation and parameters

For `PRODUCT_868006`, each tick with an ask and less than 80 units held submits one buy order for the remaining capacity at the highest visible ask. That price can reach all displayed ask levels. It never intentionally sells this product.

For `PRODUCT_062308`, the trader updates a 50-tick exponential moving average of the two-sided best-quote midpoint. The reference value is `10000 + 0.5 × (EMA - 10000) - 4 × position / 80`. It buys displayed asks strictly below reference minus 1 and sells displayed bids strictly above reference plus 1, subject to each side's independent 80-unit position check. It then posts up to 20 units at best bid plus 1 if that price is at or below reference, and up to 20 units at best ask minus 1 if that price is at or above reference. Quotes are kept strictly inside the opposite best quote. The EMA is carried in `trader_data`; all decisions use only the current book, current position, and earlier observations.

I compared quote improvement, fair-value band, inventory shift, moving-average weight and length, and taking threshold on all three development days. One-tick quote improvement was consistently better than no improvement or two ticks. Nearby thresholds and reference settings gave similar positive results; the final settings favor a simple, fairly broad region of profitable behavior. Position and order sizing respect the stated limit even if every buy or every sell order fills on a tick.

## Evidence and uncertainty

The required final `bin/evaluate` run on days -2, -1, and 0 produced:

| Day | Total PnL | Sharpe | `PRODUCT_868006` PnL | `PRODUCT_062308` PnL | Timeouts |
|---:|---:|---:|---:|---:|---:|
| -2 | 98,620 | 56.70 | 79,543 | 19,077 | 0 |
| -1 | 99,868 | 55.55 | 79,192 | 20,676 | 0 |
| 0 | 99,234 | 38.06 | 79,319 | 19,915 | 0 |

The three-day average was 99,241 PnL and 50.10 Sharpe. These are development-day backtests, not independent validation: the parameters were selected using these same days. The most consequential risk is that the upward drift in `PRODUCT_868006` changes or stops. The other product's returns depend on bots continuing to trade against inside-spread quotes and on prices remaining approximately anchored near 10,000. A different order-flow mix or a sustained fair-value shift could lower its PnL or leave marked inventory losses. My held-out forecast discounts the development results modestly for these uncertainties.
