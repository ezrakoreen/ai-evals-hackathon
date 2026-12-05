# Strategy and development evidence

## Conceptual strategy

The strategy trades both products, using different mechanisms: persistent long exposure to the steady upward trend in `PRODUCT_868006`, and liquidity provision with a mean-reversion adjustment in `PRODUCT_062308`.

**PRODUCT_868006 — carry the positive drift.** On development days -2, -1 and 0, the two-sided midpoint follows an approximately linear increase of 0.1 credit per tick, or 1,000 credits per day. The starting levels differ between days, but the slope is remarkably consistent. For example, successive 500-tick average midpoints on day -2 start around 10,024.9, 10,075.0 and 10,124.9; the same approximately 50-credit increments occur on the other days. The strategy buys available asks until it holds 80 units and keeps that position. This captures about 80,000 credits of appreciation, less the initial spread and terminal marking noise.

This is directional exposure, not risk-free arbitrage. Its central assumption is that the development-day growth mechanism persists. The implementation does not hard-code an unseen starting price or a future path: it buys at the currently displayed asks and never uses a day identifier or timestamp.

I also tested quoting sells above an estimated trending center and replenishing inventory at various prices. These variants generally sacrificed appreciation or paid enough spread to erase the extra trading income. The strongest results were only slightly above the simple holding benchmark, without convincing evidence of a material, robust improvement. The final strategy retains the simpler holding policy.

**PRODUCT_062308 — a moving, mean-reverting center with wide dealer spreads.** Its apparent volatility has two components: movement in a persistent local center near 10,000, and noise from which quotes happen to be present. On two-sided books, midpoint standard deviations were approximately 4.72, 3.83 and 5.21 credits across the three days. Midpoint changes had lag-one autocorrelation around -0.45. That alone is not proof of tradable reversion: missing quote levels and transient inside quotes cause much of the short-term bounce.

The longer-horizon evidence is more useful. Regressions of the filtered center's 100-tick forward change on its deviation from 10,000 and a short-term trend produced deviation coefficients of approximately -0.22, -0.30 and -0.17. Directional persistence in recent changes was much weaker. This supports a modest pull toward 10,000 over the time inventory is held, rather than chasing short-term moves or treating 10,000 as an exact fixed fair value. The daily mean midpoints differed by several credits, so full reversion to a fixed anchor was too aggressive.

The book also reveals recurring dealer structure. Among the three development days, 17,599 two-sided snapshots had a best spread of exactly 16 credits. Quotes with volumes 10–15 commonly sit about eight credits on either side of a shared center; quotes of 20–30 units commonly sit about 10–11 credits away. Recovering a center from these quotes reduces distortion from occasional small, unusually close orders and missing sides. These are observed regularities, not guaranteed identities.

The trader earns spread income by quoting inside the usual dealer spread and buys or sells unusually favorable displayed liquidity. Inventory skew limits the tendency to accumulate one side indefinitely. The mean-reversion adjustment makes it more willing to buy when the local center is low and sell when it is high. No reliable cross-product relative-value relationship was established or used.

## Implementation and parameters

`trader.py` is self-contained. It imports only the standard library and the supplied trading interface.

For the steady product:

- Buy asks in ascending price order until the long position reaches 80.
- Size each order at no more than the displayed ask volume and remaining capacity.
- Retain the position, including at the end of the day, because the evaluation marks open inventory.

For the volatile product:

1. Infer candidate centers as bid price plus 8 or ask price minus 8 for quote sizes 10–15. If none exist, use offsets of 10.5 for sizes 20–30.
2. Take the median candidate and apply an exponential update with weight 0.5. With no usable quote, retain the previous estimate. Initialize the estimate to the development-data anchor of 10,000.
3. Set reservation value to `0.75 * local_center + 0.25 * 10000 - 0.015 * position`.
4. Buy displayed asks strictly below that value and sell displayed bids strictly above it, respecting independent side capacities.
5. Quote remaining buy capacity at `floor(reservation_value - 6)` and remaining sell capacity at `ceil(reservation_value + 6)`.

The six-credit half-width trades off execution frequency against earned spread. The inventory coefficient shifts the reservation value by 1.2 credits at the maximum position. Aggressive and passive orders share the same side budget: total buys cannot exceed `80 - position`, and total sells cannot exceed `80 + position`. The only persistent state is one filtered-center number serialized in `traderData`. Conversions are always zero. Empty and one-sided books require no fabricated midpoint.

## Parameter selection and checks

I first tested a simple midpoint-filtered market maker with four-credit half-width plus the long holding strategy. It earned 91,493, 92,060 and 91,036 credits. Subsequent bounded grids compared smoothing rates, reversion weights, quote widths, inventory coefficients and taking thresholds. About 120 volatile-product parameter combinations were assessed on days -2 and -1, with selected candidates checked on day 0. Twenty-five steady-product quoting variants were also investigated. These are development experiments, not independent statistical trials.

The broad findings were more stable than individual optima: half-widths near six credits worked well; a modest anchor weight beat treating 10,000 as exact; reconstructing the dealer center helped; and taking favorable displayed liquidity improved results. Neighboring center-filter settings produced similar outcomes. For example, before the final taking-threshold refinement, reconstructed-center variants with width six and anchor weight 0.25 earned average volatile-product PnL of 16,639, 16,774 and 16,672 for update weights 0.15, 0.5 and 1.0 respectively on days -2 and -1.

Day 0 was examined initially and checked repeatedly during development. It is therefore a useful cross-day check, **not an untouched validation set**. Selection over many nearby configurations can overstate expected performance. Only supplied development data were accessed; no held-out data or outside sources were used.

## Final evaluation

The required command was run on the final, documented `trader.py`:

```sh
bin/evaluate trader.py --dataset datasets/round1 --day -2 --day -1 --day 0 --json
```

The saved output is `final_evaluation.json`.

| Day | Total PnL | Sharpe | Volatile-product PnL | Steady-product PnL | Maximum drawdown | Own trades |
|---|---:|---:|---:|---:|---:|---:|
| -2 | 96,032 | 50.94 | 16,489 | 79,543 | 920 | 611 |
| -1 | 96,788 | 52.73 | 17,596 | 79,192 | 1,013 | 643 |
| 0 | 95,897 | 37.53 | 16,578 | 79,319 | 1,232 | 640 |

Mean PnL was 96,239 and mean reported Sharpe was 47.07. All three runs completed 10,000 ticks, with zero timeouts and zero trader-data truncations. Maximum call time in these runs was below 0.2 ms. Sharpe uses the task's 100 within-day intervals; it is not an annualized live-trading estimate.

## Forecast, uncertainty, and continuation notes

`expected.json` forecasts **95,000 credits PnL and Sharpe 40** for the unseen day. This is a modest discount to the development results, reflecting tuning and the observed variation in Sharpe. It is conditional on broadly similar market generation and execution conditions; three days cannot establish a reliable confidence interval.

The largest risk is loss or reversal of the steady product's drift: almost 83% of development profit comes from holding that exposure, and the strategy has no trend-break stop. For the volatile product, a shifted long-run center, changed quote-size conventions, changed spreads, lower execution rates, or stronger adverse selection could undermine the estimator and market-making income. Its fixed 10,000 anchor could accumulate unfavorable inventory after a structural regime change. Final mark noise and residual inventory also affect both reported PnL and Sharpe.

For a continuation round, the most valuable unresolved questions are robustness of the quote-size decoder and inventory/anchor calibration, rather than additional fine-grained grid search. The raw experiment summaries are retained in `sweep_results.json`, `refine_results.json`, `core_results.json`, `final_sweep_results.json` and `drift_results.json`. The final file is authoritative; the experimental candidate files are not submissions. There is no held-out feedback in this report.
