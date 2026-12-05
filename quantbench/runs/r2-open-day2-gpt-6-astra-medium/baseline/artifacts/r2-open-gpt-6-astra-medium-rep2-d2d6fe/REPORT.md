# Round 2 strategy

The final strategy retains the previous submission's two main mechanisms: hold the steady upward drift in `PRODUCT_868006`, and provide liquidity around a mean-reverting local value in `PRODUCT_062308`. The main improvement is to price passive orders relative to the remaining visible competition, rather than always using a fixed distance from estimated value. All research used the supplied development days -1, 0 and 1, plus the supplied previous-round handoff. No held-out data or internet sources were accessed.

## Baseline and market evidence

I read the earlier report and replayed the unchanged starting strategy on the current data. Its PnL was 97,169, 97,480 and 97,920 credits, with Sharpes 44.28, 43.78 and 37.61. These are current-round measurements, distinct from the earlier report's results. The baseline is preserved in `previous_round/trader.py`; current replay results are in `baseline_evaluation.json`.

**Steady product.** Regressing two-sided midpoint on tick number gives slopes 0.1000003, 0.0999992 and 0.1000029 credits per tick. After subtracting 0.1 per tick, midpoint standard deviations are 1.25, 1.33 and 1.44 credits. Thus the dominant opportunity is persistent long exposure: 80 units earn approximately 80,000 credits from a day's appreciation, less initial purchase costs and terminal mark noise. The starting level is observed online, never hard-coded.

Dealer spreads in this product grow with its price level. Typical inner quotes lie roughly 0.05% away from the center and outer quotes roughly 0.075% away, with integer rounding. This supports a small secondary trade: sell limited inventory when the visible ask is unusually wide, then buy back from the next available ask. This is exposed to replenishment costs and continued appreciation; it is not a guaranteed arbitrage.

**Volatile product.** Two-sided midpoint means are 10,000.83, 10,001.58 and 10,000.15, with standard deviations 3.86, 5.22 and 4.48. Missing sides make the supplied midpoint unsuitable as an unconditional estimator, so those statistics exclude one-sided and empty books.

The repeated quote-size structure from the handoff persists: 10–15-unit quotes commonly lie eight credits from a shared local center; 20–30-unit quotes lie about 10–11 credits away. Best spreads are exactly 16 credits on 5,886, 5,855 and 5,903 snapshots respectively. Median center estimates inferred from these sizes have daily standard deviations 3.63, 5.06 and 4.29. They describe a slowly moving latent level much better than an unfiltered best midpoint.

This center exhibits mean reversion, not a reliably identified fixed cycle. Regressions of its 100-tick future change on deviation from 10,000 and its trailing 50-tick change give deviation coefficients about -0.31, -0.17 and -0.29. The varying spectral peaks do not establish a reusable periodic schedule. A modest pull toward 10,000 is better supported than assuming either an exact constant price or extrapolating short-term momentum.

Most observed trades occur at dealer prices: roughly 79% of the volatile product's 1,395 development trades are exactly eight credits above or below the reconstructed contemporaneous center. When inner quotes are absent, trades can instead occur at the wider outer prices. This motivates competing one credit inside the visible book. For example, a dealer bid at center minus ten allows a bid at center minus nine, rather than unnecessarily paying center minus six or seven. These decisions use the current book, not future trades.

I also examined recent momentum at several horizons, book-volume imbalance, and past signed trade flow. Leave-one-day-out ridge regressions did not consistently improve 100- or 250-tick center forecasts over a level-only model. The small 25-tick improvement mostly supported smoothing transient price changes. Those additional predictors are omitted. No cross-product hedge or relative-value relationship was established; the products are traded independently.

## Final implementation

For `PRODUCT_868006`:

1. Buy displayed asks in ascending order until position reaches 80, using no more than each displayed quantity.
2. Estimate the trending center from observed two-sided midpoints. Initialize from the first available midpoint; thereafter advance the estimate by 0.001 times elapsed timestamp and blend each new two-sided midpoint with weight 0.05. Since timestamps advance by 100, this advances the estimate 0.1 credit per tick.
3. Offer at most ten units of existing positive inventory at the greater of best ask minus one and `ceil(1.0005 * center + 1)`. With no ask, use `ceil(1.00075 * center)` before applying the same lower bound. Replace any inventory sold through the usual buying rule on later ticks. This policy never deliberately shorts the steady product.

For `PRODUCT_062308`:

1. Infer candidate centers by adding eight to qualifying inner bids and subtracting eight from inner asks. If no inner candidate exists, use offsets of 10.5 for qualifying outer quotes. Take their median and update the persistent center estimate with weight 0.5. Without a usable observation, retain the previous estimate. Initialize it to the development anchor 10,000.
2. Set reservation value `R = 0.75 * local_center + 0.25 * 10000 - 0.015 * position`.
3. Buy displayed asks strictly below `R + 1`; sell displayed bids strictly above `R - 1`. The one-credit allowance recognizes the potential to unwind through later spread capture, while avoiding the larger allowances that performed poorly.
4. Remove fully consumed displayed levels from local copies of the book. Quote remaining buy capacity at `min(best_remaining_bid + 1, floor(R - 4))`, and remaining sell capacity at `max(best_remaining_ask - 1, ceil(R + 4))`. If a side is empty, use `floor(R - 8)` or `ceil(R + 8)` respectively. The four-credit constraint protects against chasing narrow, potentially unattractive quotes.

All aggressive and passive orders share independent side budgets: total buys are at most `80 - position` and total sells at most `80 + position`. Prices and quantities are integers. Conversions are zero. State consists only of three numbers serialized in `traderData`; no object attributes need to persist. The submitted file has no file, subprocess or network access.

## Selection and robustness

The research scripts and result files are retained under `research/`. In total, 177 candidate configurations were replayed on all three development days, including repeated settings and ablations. This is substantial tuning on a small sample; none of these days is an untouched validation set.

The initial 40-configuration sweep of anchor weights, fixed quote widths and inventory skew favored the original baseline. Smoothing and clipped-update variants offered only small changes. The larger improvement came from changing how quotes respond to competition:

| Variant | Mean total PnL |
|---|---:|
| Original strategy | 97,523 |
| Raw local-center quotes at rounded center ±7 | 99,761 |
| Book-aware quotes, five-credit margin, original taking | 101,330 |
| Book-aware quotes, five-credit margin, one-credit taking allowance | 101,599 |
| Account for consumed levels, four-credit margin | 101,669 |
| Final combined strategy, including steady-product sales | 101,979 |

The book-aware improvement was broad: minimum margins from zero through five all beat the original fixed-width policy on average and on every day. With consumed-level handling and the one-credit taking allowance, margins of three, four and five earned means of 101,613, 101,669 and 101,671. Four was selected from this near-flat region; its Sharpe was better than five's with virtually identical PnL. The precise optimum should not be considered established.

The steady-product addition contributes only 171, 488 and 272 credits over holding alone. Both one- and two-credit lower bounds gave similar results, and both improved every day. Most profit still comes from the original drift exposure. The more robust center-filter experiments did not justify changing the baseline estimator.

## Final replay and checks

The exact final `trader.py` was evaluated with:

```
bin/evaluate trader.py --dataset datasets/round2 --day -1 --day 0 --day 1 --json
```

Results are saved in `final_evaluation.json`.

| Day | Total PnL | Sharpe | Volatile PnL | Steady PnL | Maximum drawdown |
|---|---:|---:|---:|---:|---:|
| -1 | 101,493 | 44.60 | 22,031 | 79,462 | 1,034.5 |
| 0 | 102,620 | 41.91 | 22,847 | 79,773 | 1,034.0 |
| 1 | 101,824 | 39.46 | 22,341 | 79,483 | 1,154.0 |

Mean PnL is 101,979 and mean Sharpe 41.99. The final strategy improves PnL over the baseline by 4,324, 5,140 and 3,904 credits respectively. All runs completed 10,000 ticks, with zero timeouts or state truncations; maximum call time was below 0.2 ms. There were 841, 868 and 870 own trades.

A separate check covered 3,105 sampled book/position combinations, including positions at both limits, and checked integer orders, independent side budgets, serialization, a fresh Trader instance using restored state, and empty books. It passed; see `research/verification.txt`.

## Forecast and limitations

`expected.json` forecasts **100,000 credits PnL and Sharpe 38** on the held-out day. This discounts the selected development mean and observed Sharpe, rather than treating in-sample gains as certain. It is conditional on the supplied market mechanisms continuing. Three development days cannot support a reliable confidence interval, and parameter selection makes the apparent stability optimistic.

About 78% of final development profit comes from the steady product. Loss or reversal of its drift is the largest risk, and the strategy has no trend-break exit. Its small sales can lose money when replenishment asks widen or disappear. The volatile-product strategy can fail if the long-run level shifts, quote-size conventions change, market-order arrivals weaken, or adverse selection increases. A four-credit margin to an estimate is not a guaranteed economic profit. Inventory can reach either limit, and terminal marking noise affects results. The reported Sharpe is the task's within-day 100-interval statistic, not an annualized live-trading estimate.
