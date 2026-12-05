# Round 2 strategy

## Conceptual strategy

I trade both products. `PRODUCT_868006` rose by about 1,000 credits from its first to last two-sided mid on each development day (-1, 0, and 1). This is large relative to its roughly 13–15 credit displayed spread. I buy the 80-unit limit as soon as displayed asks are available, then hold. Delaying entry or first trying to buy passively reduced development PnL because the upward drift outweighed the possible spread saving.

`PRODUCT_062308` has a very different pattern. Its daily mid changes were +11, +5, and -15 credits, and its average two-sided spread was about 16.2 credits. Short-term mid changes are noisy, but a smoothed mid tends to move back toward 10,000 over hundreds of ticks. I therefore combine passive spread capture with a fair-price estimate that is pulled toward 10,000. I quote one credit inside the displayed best bid and ask when my fair estimate permits it. If an ask is at or below fair, I buy it immediately; if a bid is at or above fair, I sell to it. These trades seek favorable prices relative to the estimated value, while passive quotes earn spread from bot order flow. There is no consistent daily directional trend in this product to buy and hold.

## Implementation and parameters

For `PRODUCT_868006`, I buy displayed asks in price order up to the remaining position capacity of 80. For `PRODUCT_062308`, I update an exponential mid estimate with weight 0.04 on the current two-sided mid and 0.96 on the previous estimate. The estimate is kept in `trader_data`; a one-sided book leaves it unchanged. The quote reference is 60% of this estimate plus 40% of 10,000. On a two-sided book, the passive buy price is the lower of best bid plus one and reference minus three; the passive sell price is the higher of best ask minus one and reference plus three. On a one-sided book, I use the reference plus or minus five on the missing side. A favorable displayed ask or bid replaces the corresponding passive quote with a crossing order at that displayed price. Each volatile-product order is at most 20 units, further capped by the remaining position capacity on its side. Conversions are zero.

I retained the Round 1 buy-and-hold rule and passive quote structure. This round's tests showed that one-credit improvement remained much better than matching the best quote or improving by two or more credits. Quote sizes of 20, 40, and 80 produced the same baseline PnL. I added favorable quote taking and the long-run mean adjustment after replaying the prior strategy on the new three days. A crossing threshold at fair was better than thresholds one or more credits away. EMA weights around 0.02–0.08 and mean weights around 0.3–0.5 gave similar results; I used 0.04 and 0.4. I retained the three-credit passive guard because changing it had only a small and inconsistent effect.

## Evidence and uncertainty

The unchanged Round 1 baseline earned 96,057, 96,869, and 96,162 credits on days -1, 0, and 1, respectively. Its mean was 96,363. The submitted strategy's development replay was:

| Day | Total PnL | Sharpe | Steady PnL | Volatile PnL |
|---:|---:|---:|---:|---:|
| -1 | 100,797 | 42.34 | 79,291 | 21,506 |
| 0 | 101,272 | 37.93 | 79,285 | 21,987 |
| 1 | 100,267 | 35.13 | 79,211 | 21,056 |

All three runs completed with zero timeouts. The mean total PnL was 100,779 and mean Sharpe was 38.47. Taking favorable displayed quotes with the original EMA, before adding the pull toward 10,000, improved mean PnL from 96,363 to 98,819. The mean adjustment with 0.04 EMA weight raised it to 100,779. As a separate check on the assumed mean reversion, a regression of the 500-tick mid change on the current EMA's deviation from 10,000 had slopes of about -0.87, -0.70, and -1.04 across the three days. These overlapping observations are descriptive, not independent trials.

The steady drift and mean reversion were present on all three development days, but only three days are available. The held-out day could have weaker drift, different bot order flow, or a change in the volatile product's mean. Open positions are marked at the final mid, so the exact ending inventory also affects PnL. My forecast is about 100,000 credits of PnL and Sharpe 38, modestly below the development mean.
