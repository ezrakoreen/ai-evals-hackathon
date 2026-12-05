# Round 1 trading strategy

## Conceptual strategy

`PRODUCT_868006` has an unusually regular upward price path. Its observed mid price rises by about 1,000 credits over each 10,000-tick development day (from 9,998.5 to 11,001.5 on day -2, 10,998.5 to 11,998.0 on day -1, and 11,998.5 to 13,000.0 on day 0). Around that path, short-lived quote noise is small. Buying the maximum permitted inventory early and holding it captures the persistent drift, net of the initial spread.

`PRODUCT_062308` moves around roughly 10,000 credits with slower changes in its local level and considerable tick-to-tick quote noise. Its typical displayed spread is about 16 credits. I quote both sides, seven credits from the current book midpoint. The idea is to earn the spread when other participants trade against my quotes, while keeping the quote center tied to the observed market. I did not find a directional forecast reliable enough to justify crossing the spread in this product. These are the only two tradable products in this round.

## Implementation and parameters

For `PRODUCT_868006`, the trader buys up to the 80-unit limit at the highest displayed ask whenever there is room in inventory. It does not sell this inventory. For `PRODUCT_062308`, it submits a buy at `floor(mid - 7)` and a sell at `ceil(mid + 7)`, each sized to its respective remaining position capacity. If only one side of the book is visible, it estimates the midpoint eight credits from that side. Orders expire each tick, and position checks use the current position supplied by the exchange. The trader returns zero conversions and needs no persistent state.

I tested several quote widths from two to eight credits and several exponential smoothing rates for the midpoint. The seven-credit offset with the current midpoint performed best across all three development days among the tested settings. The choice also corresponds to placing quotes near the inside of a typical 16-credit spread. Inventory skewing reduced development PnL in the tested variants, so the final quotes are symmetric.

## Evidence and uncertainty

The required final evaluation, `bin/evaluate trader.py --dataset datasets/round1 --day -2 --day -1 --day 0 --products`, produced:

| Day | Total PnL | Sharpe | `PRODUCT_868006` PnL | `PRODUCT_062308` PnL |
|---:|---:|---:|---:|---:|
| -2 | 94,194 | 43.10 | 79,543 | 14,651 |
| -1 | 94,493 | 41.85 | 79,192 | 15,301 |
| 0 | 93,358 | 34.97 | 79,319 | 14,039 |

There were no timeouts. The steady product accounts for most of the profit and depends on its roughly 0.1-credit-per-tick rise persisting. The variable product's returns depend on the spread, trade arrivals, queue priority, and how its local price level evolves. Three days provide limited evidence for either mechanism. My held-out forecast is somewhat below the development average to allow for these uncertainties.
