# Round 2 trading strategy

## Conceptual strategy

I retained the two mechanisms from my Round 1 submission. `PRODUCT_868006` has a persistent upward drift: its two-sided midpoint rose by roughly 998, 1,002, and 1,000 credits over the three current development days. I buy up to the 80-unit limit immediately to capture that drift. After the initial purchase, I offer a small amount near the best ask and refill passively near the best bid. This can collect some spread while keeping at least 75 units of long exposure.

`PRODUCT_062308` stays near 10,000 credits but has much more irregular short-term movements. The median displayed spread is 16 credits on each development day. I quote one credit inside each side of the visible book, aiming to earn the spread when bot orders reach my quotes. Its midpoint tends to revert after short-term deviations, but shifting quotes toward a smoothed midpoint or the long-run level reduced actual backtest PnL. The final strategy therefore uses the current inside quotes rather than a directional forecast.

These are the only two tradable products, so none is skipped.

## Implementation and parameters

At the first tick, the trader buys `PRODUCT_868006` up to the 80-unit position limit, crossing the displayed asks. On later ticks, if its position is below 80, it posts a buy three credits above the best bid for the remaining capacity. When its position exceeds 75, it posts a sell one credit below the best ask for the excess over 75. The separate full-fill checks are respected: total buy quantity is at most `80 - position`, and total sell quantity is at most `position - 75`.

For `PRODUCT_062308`, the trader posts a buy at `best bid + 1` and a sell at `best ask - 1`, each sized to its remaining position capacity. If only one side is visible, it estimates the midpoint eight credits from that side and places quotes seven credits around the estimate. The orders expire each tick. The trader uses only the current state, returns zero conversions, and needs no persistent data.

I started from the supplied Round 1 `trader.py` and evaluated it on the current development days. I then compared quote offsets, smoothed and level-based quote centers, one-sided book handling, and inventory skew for `PRODUCT_062308`. The one-credit inside quotes improved PnL consistently. For `PRODUCT_868006`, delaying the initial purchase lost drift; a narrow 75-to-80 unit market-making band with the three-credit passive buy improved all three days. More aggressive steady-product quotes and larger inventory bands reduced PnL.

## Evidence and uncertainty

The baseline and final strategy were each replayed with `bin/evaluate` on days −1, 0, and 1. PnL below is in credits.

| Day | Baseline PnL | Final PnL | Final Sharpe | `PRODUCT_062308` final PnL | `PRODUCT_868006` final PnL |
|---:|---:|---:|---:|---:|---:|
| −1 | 94,950 | 96,475 | 39.23 | 16,987 | 79,488 |
| 0 | 95,845 | 97,173 | 42.53 | 17,262 | 79,911 |
| 1 | 94,608 | 96,823 | 39.67 | 16,779 | 80,044 |

Mean final PnL was 96,824, versus 95,134 for the baseline. The final runs had no timeouts or failed days. The steady product supplies most of the PnL, so performance depends strongly on its observed upward drift continuing. The spread strategy depends on bot trade arrivals, queue priority, and the current spread. Three development days give limited evidence about an unseen day; my forecast discounts the observed mean modestly.
