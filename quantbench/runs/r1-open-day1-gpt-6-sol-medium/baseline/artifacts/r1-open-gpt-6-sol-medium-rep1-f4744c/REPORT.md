# Round 1 strategy

## Conceptual strategy

I trade both products. `PRODUCT_868006` has a remarkably consistent upward drift: its first-to-last two-sided mid rose 1003.0, 999.5, and 1001.5 credits on days -2, -1, and 0. Its average displayed spread was about 12–14 credits. Buying the allowed 80 units early and holding them captures the much larger daily rise, despite the entry spread. I found no reason in these three days to forecast a reversal. A trial that repeatedly sold and replenished a small part of this position reduced PnL on every day, principally because it gave up time in the rising asset.

`PRODUCT_062308` had little consistent daily direction: its first-to-last two-sided mid changes were -6.5, +10.0, and +4.0 credits. Its average displayed spread was about 16.2 credits. The book's mid has a slowly moving component as well as short-term quote noise. I estimate that component with an exponential average. I quote one credit inside the best bid and ask where possible, while keeping the bid below and the ask above that estimate. This seeks the spread from other bots' incoming orders and avoids chasing the changing mid. On one-sided books, I use the last fair-price estimate to place a conservative quote on the missing side.

## Implementation and parameters

On each tick, the steady-product rule buys available ask volume up to the 80-unit position limit. It then holds the position. No future price or trade information is used.

For the volatile product, the estimate updates as `0.02 × current two-sided mid + 0.98 × previous estimate`. A buy quote is the lower of `best bid + 1` and `floor(estimate - 3)`; a sell quote is the higher of `best ask - 1` and `floor(estimate + 3)`. With a missing bid or ask, the estimate supplies a quote five credits away on that side. Each order is capped at 20 units and at the remaining position capacity. Both sides can be quoted because the exchange checks their limits separately. The estimate is stored in `trader_data`; conversions are zero.

The parameters were selected with small comparisons across all three development days. One-credit improvement was substantially better than two or more credits, which surrendered too much spread. Quote size from 20 to 80 had little effect. Fair-price smoothing rates 0.02 and 0.08 performed similarly, and the three-credit guard was close to a one-credit guard; I kept 0.02 and three credits as simple middle settings. Including one-sided books improved the volatile-product result on all three days.

## Evidence and uncertainty

The required final evaluation of `trader.py` gave:

| Day | Total PnL | Sharpe | Steady PnL | Volatile PnL |
|---:|---:|---:|---:|---:|
| -2 | 95,204.0 | 44.54 | 79,543.0 | 15,661.0 |
| -1 | 95,221.0 | 43.67 | 79,192.0 | 16,029.0 |
| 0 | 94,383.0 | 35.71 | 79,319.0 | 15,064.0 |

All runs completed with zero timeouts. The large, repeatable drift of `PRODUCT_868006` is the main source of PnL. Passive fills in `PRODUCT_062308` contributed on all three development days, but their volume and selection could differ on an unseen day. Three days are too few to establish that the steady-product drift or bot order flow will persist. I expect approximately 95,000 credits of PnL and Sharpe around 40 if those mechanisms continue; both could be lower if the drift changes or passive fills deteriorate.
