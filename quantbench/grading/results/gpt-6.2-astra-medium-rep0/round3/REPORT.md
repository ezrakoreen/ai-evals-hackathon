# Round 3 trading strategy

The trader buys excursions below an estimated equilibrium and sells excursions above it. Its main decision is **when to spend the spread to change inventory**. A price just below equilibrium can offer a positive expected return while still being a poor place to buy 300 calls. Waiting preserves both cash and the capacity to buy a larger excursion.

## Where the edge appeared

| Instrument | Development evidence | Decision |
|---|---|---|
| Underlying, PRODUCT_486670 | Daily mean midpoints were 5,246.5, 5,248.4 and 5,255.4. The correlation between the current level and the next 500-tick change was −0.58, −0.63 and −0.52. | Trade reversion toward 5,250. Use the underlying and deep calls together to estimate current spot. |
| PRODUCT_930595 | Its daily means were 9,991.0, 9,992.1 and 9,989.4. The same forward-change correlations were −0.54, −0.45 and −0.50. Its typical spread was 16 and its 100-tick moves had a standard deviation around 18. | Trade it independently. A modest adjustment toward the recent average accommodates a moving equilibrium. |
| Calls at 4,000 and 4,500 | Both tracked intrinsic value almost one for one. Day 1 slopes of 100-tick option changes on spot changes were 1.00 and 0.99. Median spreads were 21 and 16. | Use both as additional underlying exposure. Require a larger excursion for normal quotes, and act earlier on small orders near fair value. |
| Calls at 5,000, 5,100, 5,200 and 5,300 | Day 1 slopes were 0.93, 0.82, 0.62 and 0.39. All four correlations with spot changes exceeded 0.98. Median spreads were 6, 4, 3 and 2. | Price each call at its own volatility and scale the signal by its sensitivity to spot. These books offered material directional exposure at relatively low execution cost. |
| Calls at 5,400 and 5,500 | Day 1 slopes fell to 0.18 and 0.08. The one-credit price grid represented a large move in underlying-equivalent units. | Trade selectively when the displayed price and the spot excursion together justify the spread. |
| Calls at 6,000 and 6,500 | Both showed a bid of 0, an ask of 1 and a midpoint of 0.5 throughout all three days. A day 0 passive-quoting test earned zero on both. | Skip both strikes. |

**Recovering the quoted fair value.** The regular layers are consistent with a bid rounded down from fair value times (1-h) and an ask rounded up from fair value times (1+h). For example, the 4,000 call fits inner and outer half-spreads of 0.8% and 1.0%. The underlying fits 0.04% and 0.05%. Each price therefore bounds the unrounded fair value. The trader intersects the outer bounds with compatible inner quotes and can still execute against extra orders inside them. Adding the strikes back to the two deep-call intervals gives two more observations of spot. The median width of the combined spot interval was 0.16–0.17 credits across the three days, compared with an underlying spread around 5.

**Volatility and expiry.** A zero-rate Black–Scholes call with annualized volatility near 24% describes the central strikes well at the supplied maturities. Volatility differs by strike and evolves slowly. On day 2 the median implied volatilities sampled every ten ticks were about 24.3% at 5,200, 24.8% at 5,300, 23.0% at 5,400 and 25.2% at 5,500. A single fixed volatility could therefore mistake a persistent price difference for an immediate trading opportunity. The strategy carries a separate estimate for each of the six middle strikes. Its primary exposure is directional. A delta hedge would offset the spot reversion that motivates most trades.

## From signal to order

I approximated the two spot processes as mean-reverting random walks. The per-tick reversion rates used to fit the trading policy are 0.00185 for the underlying and 0.0016 for PRODUCT_930595. The corresponding innovation variances are 0.89 and 3.48 credits squared. These are rounded estimates from price persistence and multi-tick price changes. For PRODUCT_930595, regressions trained on two days and checked on the third slightly improved 100-tick prediction when they included a recent average. Its live equilibrium is 83% of 9,993 plus 17% of an exponential average updated at 0.006 per tick, with a 1.07 multiplier on the resulting deviation. I use the fixed center for the underlying, where adding an average gave inconsistent results.

The offline calculation estimates the value of **one more unit of inventory** at each spot deviation, inventory level and remaining horizon. Holding a unit earns the expected next price change and preserves the option to trade it later. Buying consumes quoted ask depth, selling consumes bid depth, and both face the position limit. I estimated the distribution of costs for successive 20-unit blocks from all three development books, including occasional inside quotes and possible passive fills inferred from the tape. A backward dynamic program combines these costs with the random-walk transitions. Its embedded table contains marginal values for hypothetical states. There is no daily price trajectory in the table.

At runtime, the trader interpolates the table, adding the resulting premium or discount to current fair value. For example, at roughly flat inventory and typical calibration costs, the 4,000 call's normal half-spread became worth crossing about 20 spot credits below center. For the 5,000 call the corresponding distance was about 12. A better ask or a short position changes the decision immediately. The trader walks displayed levels only to the quantity justified at each price and posts remaining eligible interest one tick inside the best quote when space permits. Buy and sell capacity are checked independently. Near the close the table uses shorter horizons, and on the last tick the reservation price is the current midpoint.

The 5,200 call's opening price gives an estimate of the starting maturity using the announced set of maturities and the 24% baseline. Time then runs down with the session clock. For each middle strike the trader smooths the local total-volatility correction, limiting it with the current quote interval. Delta translates changes in spot into option credits. A small gamma and time-decay adjustment accounts for expected option-price drift even at unchanged expected spot. An additional spread adjustment accounts for a one-credit tick becoming more expensive relative to delta as expiry approaches.

## Development replay and forecast

I ran the supplied evaluator on the final standalone trader across days 0, 1 and 2. PnL and drawdown are in credits.

| Day | PnL | Sharpe | Maximum drawdown | Own trades | Timeouts |
|---:|---:|---:|---:|---:|---:|
| 0 | 280,494.0 | 1.93 | 69,745.0 | 4,007 | 0 |
| 1 | 371,630.0 | 2.99 | 78,845.5 | 5,362 | 0 |
| 2 | 157,553.5 | 1.11 | 74,350.5 | 3,121 | 0 |
| Mean | 269,892.5 | 2.01 | | | |

Each of the ten traded products finished positive on each day. A comparison that replaced the inventory policy with immediate trading toward the estimated equilibrium earned 102,735, 147,352 and 4,900 credits. That comparison used the same spot estimate and option sensitivities. The larger advantage from waiting came on the higher-turnover days. A separate day 0 test that simply quoted both sides earned 15,287.5 credits across all products.

**I forecast 275,000 credits and a Sharpe of 2.0 on the held-out day.** I put most weight on the three-day replay mean. A second estimate, integrating the fitted policy's trading gains over its assumed stationary spot distribution and adjusting representative deltas for 4.5 days to expiry, gives about 299,000 credits. That estimate assumes stable liquidity and reversion, and uses a local linear option approximation.

The largest uncertainty is the number and size of reversals. The eight calls and their underlying can all carry inventory in the same direction. A sustained move can therefore produce a large drawdown across nine books at once. Day 2 illustrates the variation in both PnL and Sharpe. Depth, implied volatility and the one-credit tick also matter more for the low-delta calls as expiry approaches. Three development days provide little evidence about tail losses or a change in equilibrium.
