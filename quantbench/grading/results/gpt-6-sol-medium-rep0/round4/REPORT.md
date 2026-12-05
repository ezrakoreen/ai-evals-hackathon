# Round 4 trading strategy

## Conceptual strategy

I reviewed all twelve products and started from my Round 3 strategy. `PRODUCT_930595` remains the main opportunity. Its mids average 9,992.06, 9,989.40, and 10,002.50 on development days 1–3, while each day's range spans about 160–170 credits. A regression of its next 1,000-tick mid-price change on its current deviation from 10,000 gives slopes of −0.60, −0.75, and −0.51 on the three days (overlapping observations, descriptive rather than an independent test). Its average displayed spread is 15.7 credits and it has 375, 311, and 336 market trades. I therefore combine bounded inventory that leans toward 10,000 with inside-spread quotes. Reversion is the main source of PnL; spread capture is a secondary source.

The 4,000-strike call (`PRODUCT_338180`) is deep in the money and its mid tracks the underlying (`PRODUCT_486670`) minus 4,000 closely. Its displayed spread is about 21 credits, with 164, 128, and 150 market trades. I quote inside that spread. The underlying has an approximately five-credit spread and 450–477 market trades per day, supporting a smaller liquidity position. These trades use actual option and underlying books; the strategy does not assume option exercise or any payoff at the end of the day.

The other calls are less compelling for this method. The 4,500-, 5,000-, and 5,100-strike calls have at most two recorded market trades per day. The 5,200-strike call has 7, 8, and 32. The 5,300-, 5,400-, and 5,500-strike calls trade more often but have much narrower spreads (roughly one to three credits), leaving less room to quote profitably. The 6,000- and 6,500-strike calls are fixed around a 0.5 mid with a one-credit spread. I leave these products untraded rather than accumulate positions with weak fill economics or uncertain directional exposure.

## Implementation and parameters

For `PRODUCT_930595`, desired position is `clip(4 × (10000 − mid), −200, 200)`. When actual position differs from that target by more than 80 units, I take the best displayed opposite-side quote, up to its visible quantity and the position limit. Otherwise I quote one credit inside the best bid and ask, with a small inventory shift based on a second target of `clip(5 × (10000 − mid), −200, 200)`. The orders expire each tick. This crosses to establish a position after a material price deviation and uses resting orders when close to the target.

For `PRODUCT_338180`, I quote one credit inside both sides, with an inventory shift of 15% of the spread at the 300-unit position limit and at most 20 units per side. For `PRODUCT_486670`, I improve the best quote by one credit only when the spread is at least three credits, skew toward reducing inventory, and offer at most 12 units per side. Each buy and sell side independently respects its product's position limit. All decisions use the current visible book and position, with no stored future information. The strategy returns zero conversions.

I retained the Round 3 target slope, crossing band, quoting increments, and quantities after testing variants on the new development days. Tightening or widening the crossing band, changing the target slope, and moving the `930595` quote by zero or two credits all reduced aggregate development PnL. I tested anchors from 9,980 to 10,005 around the earlier 9,990 setting. The 10,000 anchor gave the highest aggregate PnL among the tested anchors and is consistent with the observed reversion center. Quoting the 4,000 call more aggressively (two or four credits inside) reduced PnL; removing either the call or the underlying also reduced PnL on every day. These comparisons are in-sample parameter checks, not independent evidence of future gains.

## Evidence and uncertainty

The final `trader.py` was run with `bin/evaluate` on all three Round 4 development days:

| Day | PnL | Sharpe | Max drawdown | Trades | `930595` PnL | 4,000-call PnL | Underlying PnL |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 44,083.0 | 2.21 | 10,259.5 | 963 | 39,314.0 | 3,333.5 | 1,435.5 |
| 2 | 36,499.5 | 2.07 | 11,208.0 | 870 | 32,675.0 | 2,437.0 | 1,387.5 |
| 3 | 44,620.0 | 2.50 | 7,124.0 | 959 | 40,256.0 | 2,594.0 | 1,770.0 |

Mean PnL is 41,734 and mean Sharpe is 2.26. The three days are consecutive observations of one market process, and parameter selection used all three, so these results likely overstate out-of-sample performance. The independent product supplies most of the profit. A shifted reversion center, sustained trend, fewer counterparties, or different option/underlying order flow could reduce or reverse profit. Positions are bounded but can still lose substantially before the expected reversion occurs. The forecast in `expected.json` is discounted from the development mean for these risks.
