# Round 2 report: keep the Round 1 strategy (re-validated, refinements tested and rejected)

Final `trader.py` is **byte-identical to the Round 1 submission** (`previous_round/trader.py`). It was re-tested on this round's
dev days (-1, 0, 1). A materially better fair-value predictor for PRODUCT_062308 was found, but it *lowered* PnL when used
for quoting, so it was not adopted.

## Conceptual strategy

### PRODUCT_868006: deterministic linear drift (directional carry)
- Linear fits of mid against timestamp give a slope of 0.0010000 credits per timestamp unit on every day:
  -1: 0.99999e-3, 0: 0.99998e-3, 1: 1.00004e-3.
  Each day opens exactly where the previous one ended (intercepts 11000, 12000, 13000), so the day adds about +1000.
  The residual std is about 2.2–2.5 credits and the spread is about 13–15.
- Mechanism: a predictable, very low-noise trend. The trader holds close to the +80 limit all day,
  which is worth about 80 × 1000 ≈ 80k. It also buys dips below the online trend fair value and trims to a core long of 60
  on rich bids, then buys back. The day's level is learned online as the running mean of (mid − 0.001·t), so no price level is hard-coded.
- Day 2 should open near 14000. Only the slope (0.001) is a learned parameter.

### PRODUCT_062308: mean-reverting noise around 10000; market making
- Mid (empty-book ticks excluded): the daily mean is 10000.2–10001.6 and the std is 4.5–5.7.
  The lag-1 autocorrelation of mid changes is exactly −0.50 on all days, and zero at lags 2+.
  That is the signature of a slow latent value plus i.i.d. quote noise.
  The level is persistent but mean-reverting: its autocorrelation is about 0.7 at lag 1, 0.6 at lag 50 and 0.3 at lag 200.
- Bot quotes are wide (spread 16 at the mode, sometimes 18–21). Bot trades split about 50/50 between hitting the bid and lifting the ask,
  and the mid slightly *reverses* after them: about −0.2 after buys and +0.2 after sells over the next 10 ticks.
  The taker flow is therefore uninformed, which is the ideal setting for a passive market maker.
- Mechanism: quote one tick inside the bots' best bid and ask, never through fair value. Also take bot quotes that sit ≥1 through fair.
  Fair = 0.5·EMA(mid, α=0.02) + 0.5·10000, with an inventory skew of −0.05·position.
  The profit is the captured half-spread on uninformed flow, plus reversion of the level toward 10000.

### "Hidden pattern" investigation (new this round)
- Order-book information is strongly predictive of the next mids. Book imbalance at level 1 and (wall-mid − mid)
  each correlate about +0.58 with the next-tick mid change (the wall-mid is the midpoint of the largest-volume levels).
  (mid − 10000) and (mid − EMA) correlate about −0.2 and −0.45 respectively (reversion).
- A leave-one-day-out linear model predicts the average mid over the next 10 ticks:
  fair ≈ 0.12·mid + 0.52·wall-mid + 0.22·microprice + 0.12·EMA + 0.02·10000.
  Its RMSE is 0.92–0.94, against 1.5 for raw mid and 2.3–3.0 for the Round 1 fair. It was stable across held-out folds.
- **It did not translate into PnL.** Swapping it in for the MM fair cut the mean dev PnL from 101.0k to 96.7k.
  Blends gave 0.3 → 100.2k and 0.6 → 98.6k. Wider take thresholds (3, 5) and wider quote offsets did not fix it.
  My interpretation: the MM profit comes from bots crossing our inside quotes, and those fills are worth most when our quotes stay
  anchored to the slow value rather than chasing the noisy book. A fair that tracks the book moves our quotes with the noise.
  The quotes then sit nearer the side that is about to be crossed, which reduces both fill count and edge per fill.
  The fills fell from about 1000 to about 815 per day.
- No link between the products was found: correlation of their returns was 0.00 at lags −1, 0 and +1.
  FFT of the 062308 mid showed no dominant periodicity, and trade arrival gaps look random.

## Implementation and parameters
- State is JSON in `traderData`: the running detrended mean for 868006 and the EMA for 062308.
- Parameter sweeps on days -1, 0 and 1 (mean PnL) for the 062308 MM:
  - take edge: 1 → 101.0k, 2 → 100.5k, 3 → 99.7k
  - quote offset from fair: 0–3 → 100.8–101.0k, 6 → 97.8k
  - skew: 0.02 → 101.2k (Sharpe 43), 0.05 → 101.0k (Sharpe 46), 0.1 → 100.3k (Sharpe 48.6)

  It is a flat plateau. I kept the Round 1 values, which sit in its middle, rather than chase a +0.2k edge.

## Evidence (bin/evaluate, final trader.py)
| day | PnL | Sharpe | max DD | 062308 | 868006 |
|---|---:|---:|---:|---:|---:|
| -1 | 99,991 | 45.8 | 882 | 21,078 | 78,913 |
| 0 | 101,956 | 49.5 | 910 | 21,901 | 80,055 |
| 1 | 101,177 | 43.5 | 1,186 | 21,312 | 79,865 |
| mean | 101,041 | 46.3 | | | |

These results are consistent with Round 1's days (-2, -1, 0: mean 100.2k).

## Uncertainty / forecast
- The dominant risk is the 868006 drift breaking on day 2. It has held on 5 distinct days, but a reversal would turn about +80k into a loss.
  The MM leg (about 21k) has been very stable across days.
- Forecast: PnL ≈ 96k and Sharpe ≈ 42, slightly below the dev mean to allow for regime and fill uncertainty.
