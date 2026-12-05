# Round 5 strategy

## Conceptual strategy

I inspected the order books and mid-price changes for all 50 products across days 2, 3, and 4. Most products have two-sided spreads and price paths that wander enough to make directional trades costly. A one-credit improvement over each best bid and ask can earn the spread when another bot trades against the quote. The position limit is small, so the strategy quotes both sides when the recent price gives no strong directional reason to avoid one of them.

There are two conspicuous related-product groups. In group 2, some one-tick returns are strongly correlated or anticorrelated (for example, `PRODUCT_046681` and `PRODUCT_662689` have correlations near -0.92). Their price-level differences drift, so the contemporaneous relationship does not by itself provide a dependable net-of-spread trade. In group 7, the five mid-prices sum to about 50,000 CREDITS on each development day, with occasional brief deviations of roughly 15 to 19 CREDITS. The combined spread across five products is much larger, so taking the whole basket immediately is unattractive. I use the individual books in these groups for passive quotes, as I do in other groups. I did not find a sufficiently reliable cross-product trading signal in groups 1 and 3 through 6 or 8 through 10 to justify crossing spreads.

Many individual products show some reversal after a large move over hundreds of ticks. Three products—`PRODUCT_313388`, `PRODUCT_391641`, and `PRODUCT_522510`—instead showed more persistent medium-horizon momentum in the development samples. The strategy uses these observations to **filter which side it quotes**. It does not pay the spread to initiate a directional position: a direct, spread-crossing mean-reversion test lost money on the development days. This preserves the main spread-capture mechanism while avoiding some quotes likely to become stale.

## Implementation and parameters

For each eligible, two-sided book with a spread of at least four CREDITS, the trader places a buy one credit above the best bid and a sell one credit below the best ask. Each order is at most five units and is reduced so a complete fill of either side stays within the product's ±10-unit limit. The order expires after the current tick under the exchange rules.

The trader maintains a per-product exponential moving average of the observed mid-price, updated by `EMA += (mid - EMA) / 150`. These averages live in `trader_data`. For most products, if the mid is more than 100 CREDITS above the average, it omits the buy quote; if more than 100 below, it omits the sell quote. For the three momentum products above, it reverses that side filter. It skips seven products whose plain two-sided quoting results were negative on at least two development days: `PRODUCT_108575`, `PRODUCT_146130`, `PRODUCT_242760`, `PRODUCT_462876`, `PRODUCT_557437`, `PRODUCT_899479`, and `PRODUCT_917778`. It returns zero conversions.

I compared quote offsets of one to five CREDITS, inventory size, and EMA windows and thresholds on the development days. One credit inside the book gave the best general spread-capture result. The 150-tick average with a 100-CREDIT filter was steadier across days than more aggressive filters; nearby thresholds (90 and 110 CREDITS) also remained profitable. Product exclusion is the least certain parameter because it is selected from only three days.

## Evidence and uncertainty

All figures below are valid-order backtests using `bin/evaluate` on the supplied development data. Each day starts with zero positions and empty `trader_data`.

| Strategy | Day 2 PnL | Day 3 PnL | Day 4 PnL |
| --- | ---: | ---: | ---: |
| Two-sided, all 50 products | 118,366 | 104,450.5 | 177,167.5 |
| Two-sided, seven products skipped | 158,553 | 153,007.5 | 190,329 |
| Final filtered passive strategy | 193,482.5 | 200,975.5 | 203,684 |

The final strategy's Sharpes were 3.85, 4.22, and 4.12, with 6,849, 8,331, and 7,526 fills respectively. It had no timeouts or failed days; observed `run` times were well below the 900 ms limit. The across-day stability supports the spread-capture mechanism, but three days are too few to establish that product exclusions or the reversal filter will have the same benefit on day 5. Bot order flow and price trends can change, and remaining end-of-day inventory is marked at the final mid-price. My held-out forecast discounts the development mean accordingly.
