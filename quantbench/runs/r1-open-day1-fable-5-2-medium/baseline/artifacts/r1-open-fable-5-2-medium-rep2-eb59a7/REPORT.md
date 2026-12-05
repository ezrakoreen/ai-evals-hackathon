# Round 1 report

## Conceptual strategy

**PRODUCT_868006 (steady, slow-growing).** On all three development days the mid price is a
near-perfect straight line: a least-squares fit gives a slope of 0.00100 per timestamp unit
(0.1 per tick, about +1000 per day) on each day, with residuals of only ~0.8 (outer-quote mid).
Each day starts about 1000 above the previous one (≈10000, 11000, 12000), so the level on the
held-out day is not hard-coded; only the slope is. Bot quotes sit roughly ±6–7 around this line
(the spread widens slightly as the price rises), and occasionally a quote appears on the wrong
side of the line.

The profit mechanism is the deterministic drift: holding the maximum long position (80) earns
about 80 × 1000 ≈ 80k per day, far more than the one-off cost of crossing the half-spread
(~7 × 80). So the strategy buys to the limit immediately and stays long. On top of that it
runs a small market-making overlay around the trend line: it offers up to 20 units at ≥ fair+5
and re-buys them at ≤ fair−1 (or lifts asks ≤ fair+2), which added ~1.5k/day over pure buy-and-hold.

**PRODUCT_062308 (volatile, "hidden pattern").** The price has no drift; it oscillates around
10000 (daily means 9998.2, 10000.9, 10001.6; std ≈ 4–5). The pattern I found is mean reversion:
tick-to-tick mid changes have autocorrelation ≈ −0.46 (quote bounce), and regressing the future
change of a smoothed mid on its deviation from 10000 gives β ≈ −0.2 at 100 ticks, −0.7 to −0.9 at
500 ticks and ≈ −1 at 2000 ticks (the deviation fully decays). I looked for a periodic component
with an FFT and found no stable frequency across days, so I treat it as a noisy
Ornstein–Uhlenbeck-like process around a fixed anchor. The bot spread is wide (~16), and market
trades hit either side, so the edge is market making: quote just inside the bots' quotes around
a fair value shrunk toward 10000, and take any quote that crosses that fair value.

## Implementation and parameters

- 868006: fair = c + 0.001·timestamp, where c is a running mean of (outer-quote mid − 0.001·timestamp),
  estimated online (outliers > 6 away ignored; one-sided books skipped). Buy asks ≤ fair+8 until
  position > 60; for the last 20 units only take asks ≤ fair+2 and rest a bid at fair−1. Rest an ask
  for up to 20 units at max(best ask−1, fair+5); hit bids ≥ fair+5.
- 062308: fair = 0.5·10000 + 0.5·EMA(outer-quote mid, α=0.1), shifted by −0.03 per unit of
  inventory. Take quotes at or through the skewed fair; rest a bid at min(best bid+1, fair−2)
  and an ask at max(best ask−1, fair+2) for the full remaining capacity (sized so the limit
  can never be breached).
- Parameters were chosen by one-at-a-time sweeps with `bin/evaluate` over the three days.
  Results were flat near the chosen values (anchor weight 0.25–0.5, EMA α 0.03–0.3, edge 1–3
  all within ~±0.5k). A directional overlay (target position ∝ deviation from 10000) was tested
  and rejected: it lowered PnL on all three days. State is kept in `trader_data` as small JSON.

## Evidence and uncertainty

Final `bin/evaluate` on the submitted `trader.py`:

| day | PnL | Sharpe | 062308 | 868006 |
|---|---:|---:|---:|---:|
| −2 | 101,064 | 54.8 | 20,108 | 80,956 |
| −1 | 102,656 | 55.5 | 21,551 | 81,105 |
| 0 | 101,769 | 37.2 | 20,674 | 81,095 |

Expected to generalize: the 868006 drift (identical slope on 3/3 days) and the wide-spread
market making in 062308 (consistent 20–21.5k). Forecast ≈ 100k PnL, Sharpe ≈ 45.

Limitations: (1) nearly 80% of PnL depends on the drift continuing at 0.1/tick; if it stops
or reverses on the held-out day, the long position loses and the fixed-slope fair value would be
wrong (there is no online slope re-estimation). (2) Parameters are tuned in-sample on three days;
the market-making overlay gains are small relative to noise. (3) The 10000 anchor for 062308 is
assumed stable. (4) Passive fill behaviour is taken from the local backtester. For round 2, ideas
not explored: online slope check for 868006, and a closer look at whether 062308 has more
structure than simple mean reversion (I found none in the time used).
