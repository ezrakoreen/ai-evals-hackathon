# Round 4 strategy

I trade reversals in the underlying through spot and eight calls, and trade a second mean-reverting product independently. The main change from Round 3 is a short-horizon order-flow forecast. Recent net purchases of the underlying by BOT_002 raise the price I am willing to pay across the call chain. The final strategy averaged 290,358 credits per development day, compared with 286,533 for the inherited strategy. Most of the profit still comes from inventory held through spot reversals.

## Where the edge appears

| Market | Development evidence and decision |
|---|---|
| PRODUCT_486670 | Its daily mean spot estimates were 5,248, 5,255 and 5,239. Correlations between spot level and its next 500-tick change were −0.63, −0.52 and −0.57. I kept the 5,250 anchor. Adding a moving average to the spot forecast gave inconsistent improvements when fitting two days and predicting the third. |
| Calls at 4,000 and 4,500 | Adding strike to either deep call's quoted fair gives another measurement of spot. Their usual spreads were 21 and 16 credits, versus 5 for spot. I use them for directional exposure, reserving capacity for sufficiently large deviations or unusually cheap displayed orders. |
| Calls at 5,000 through 5,300 | Median spreads were 6, 4, 3 and 2 credits in strike order. All four give exposure to the same reversal at different deltas. Their combined PnL was 198,246 credits on day 1 and 45,093 on day 2. A delta hedge would give up much of the forecast return. |
| Calls at 5,400 and 5,500 | Both had median one-credit spreads. The one-credit grid matters increasingly as delta falls. I trade these with strike-specific volatility, rounding and time decay. The 5,500 call contributed only 1,608–6,334 credits per day. |
| Calls at 6,000 and 6,500 | Both midpoints stayed at 0.5 on every development tick. Each recorded 317 BOT_006 purchases from BOT_003 across the three days. Prints at the zero bid give little opportunity to earn the spread with visible orders ahead in the queue. I skip both. |
| PRODUCT_930595 | Daily means were 9,992, 9,989 and 10,003. Correlations of level with the next 500-tick move were −0.45, −0.50 and −0.51. Its moves had little contemporaneous correlation with spot. Its 100-tick forecast improved on each left-out day when a fixed center was supplemented by an exponential average with a 100-tick half-life. I use a slower, partially moving center for inventory decisions. |

### What the participant tape adds

BOT_002 traded against BOT_005 or BOT_006 in 1,151 underlying prints. I signed shares positive for a BOT_002 purchase and negative for a sale. After controlling for the current distance from 5,250, its direction predicted a small further move. For trades against BOT_005, the mean signed 50-tick residual moves were +0.67, +0.68 and +0.53 credits across days. Against BOT_006 they were −0.58, +0.50 and +0.33. These are small compared with a typical spread. A signal that only marginally improves a standalone spot trade can still help time an order the inventory policy already wants to place.

I tested the signal with a one-tick delay. Fitting a linear 50-tick forecast on the other two days gave mean squared errors of 47.16, 38.76 and 43.62 with spot deviation alone. Adding signed BOT_002 volume with a 35-tick half-life reduced them to 46.18, 38.39 and 43.25. The effect was less consistent at 100 ticks. These overlapping forecast windows measure prediction error, and do not represent thousands of independent trials.

The other identifiers helped interpret liquidity. BOT_001 appeared only as an underlying buyer in the supplied tape. BOT_007 traded both ways in PRODUCT_930595 and the 4,000 call. BOT_003 sold several high-strike calls in equal quantities on the same tick, sometimes including both nearly worthless strikes. Counting those legs as separate informed opinions would overstate the evidence. I found no comparably consistent directional signal for the second spot market.

## From forecast to orders

I retained the Round 3 fair-value reconstruction. For a regular bid rounded down from fair times a spread factor, the bid and the next integer bracket the unrounded price. The ask gives a second bound. Intersecting compatible regular layers and the two deep-call estimates recovers spot even when a small inside order distorts the midpoint.

For the six middle strikes, I invert the opening 5,200 call to estimate the session's starting maturity. The estimates were 7.15, 6.00 and 5.07 days and rounded to the published maturities. The updated range includes four days. Annual volatility priors in strike order are 24.25%, 23.7%, 24.25%, 24.65%, 23.05% and 24.9%, rounded from the development books. Each tick advances the expiry clock. If the model value falls outside the observed fair-price interval, I adjust volatility using vega. Inside a wide interval I give its midpoint little weight. This avoids interpreting every integer price change in a cheap call as a large volatility shock.

I rebuilt the marginal inventory tables for this round. The offline calculation in `fit_policy.py` values one additional unit given spot deviation, current inventory, remaining trading horizon and, for calls, total implied variance. It propagates the value backward under a mean-reverting spot process with innovation variance 0.89 and per-tick reversion 0.00155. The second product uses two-credit units, variance 0.875 in those units and reversion 0.00195 around a center that is 65% of 9,995 and 35% of a live exponential average. These parameters approximate the observed price changes and persistence. The calculation reprices calls over spot moves and includes one tick of time decay.

The trader can earn a better entry by waiting, but it risks missing the reversal. To price that trade-off, the calculation includes regular inner and outer depth, occasional small limits near fair, and passive fills at estimated development frequencies. For example, the 4,000 call typically offered about 11 units at the inner level and another 22 at the outer one. The low-delta tables retain integer price rounding. I solve at 10-unit inventory spacing and store paired averages at 20-unit spacing. Runtime interpolation gives a reservation price for each inventory increment.

I update flow from the reported market and own trades. BOT_002 fills against BOT_005 have weight 1.25 and other BOT_002 fills have weight 0.85. To translate the flow into an order, I change the drift for a 64-tick horizon by shifting spot deviation by 90 times the filtered signed volume. At the fitted reversion rate this implies about seven credits of expected 50-tick movement per unit of filtered flow, close to the two-day regression fits. I add the change in short-horizon reservation value to the full-horizon value. This lets news affect the next execution without treating it as a permanent shift in equilibrium.

At each displayed price I take only the quantity supported by the inventory curve, then post eligible residual interest one tick inside when the spread permits. Bid and ask capacity are computed separately. The last tick uses the executable opportunity relative to the closing midpoint. Only the opening maturity estimate, live volatilities, moving center and filtered flow persist between calls.

## Development replay and forecast

| Day | Round 3 baseline PnL | Revised policy without flow | Final PnL | Final Sharpe | Maximum drawdown |
|---:|---:|---:|---:|---:|---:|
| 1 | 371,630 | 357,220 | 378,447.5 | 2.94 | 78,490.5 |
| 2 | 157,553.5 | 155,349.5 | 169,659.5 | 1.26 | 74,146.0 |
| 3 | 330,415.5 | 338,396 | 322,965.5 | 2.55 | 86,314.0 |

The final replay had zero timeouts. Disabling only the participant adjustment cost about 6,702 credits per day on average, although it improved day 3 by 15,431. A longer-lived flow adjustment produced a higher three-day mean in one trial, heavily concentrated on day 1. I chose the shorter horizon because its forecasting evidence held up better across days.

**My day 4 forecast is 280,000 credits and a Sharpe of 2.1.** I rounded down from the final development means of 290,358 and 2.25, allowing for parameter selection on these days, weaker exposure in high strikes nearer expiry, and uncertainty about the participant signal. Days 1 and 2 also appeared in the prior round's calibration. A long excursion can put the underlying and eight call inventories on the same losing side, so the number and timing of reversals dominate the uncertainty.
