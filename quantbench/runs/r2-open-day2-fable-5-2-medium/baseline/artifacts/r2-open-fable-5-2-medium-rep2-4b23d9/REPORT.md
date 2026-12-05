# Round 2 report

## Conceptual strategy

Round 2 continues the Round 1 strategy; the market structure in the new development days
(−1, 0, 1) is the same as before, so I kept the design and only retuned two parameters.

**PRODUCT_868006 (steady, slow-growing).** The mid price is again an almost perfect straight
line: a least-squares fit gives slope 0.00100 per timestamp unit (0.1 per tick, ≈ +1000 per day)
on each of the three days, with intercepts 11000, 12000, 13000 and residual std ≈ 1.3–1.4.
The level is estimated online, only the slope is fixed. The bot spread is ~13–15 and widens by
about 1 per day as the price level rises (13.1, 14.1, 15.2 on average).

Mechanism: deterministic upward drift. Holding the full long limit (80) earns ≈ 80 × 1000 = 80k
per day, dwarfing the one-off half-spread cost of entering. The strategy buys to the limit at
the open and stays long. A small market-making overlay around the trend line sells up to
20 units when someone pays well above the line and re-buys them below the line, adding ~2k/day.

**PRODUCT_062308 (volatile, "hidden pattern").** No drift; it oscillates around 10000 (daily means
10000.8, 10001.6, 10000.2; std 3.9–5.2) with a wide bot spread (~16). The pattern I can
confirm is mean reversion to the fixed 10000 anchor: regressing the future change of a smoothed
mid on its deviation from 10000 gives β ≈ −0.2 to −0.3 at 100 ticks, −0.7 to −1.05 at 500 ticks,
and ≈ −1 at 2000 ticks. Mechanism: market making inside the wide spread around a fair value shrunk
toward 10000 (market trades hit both sides, ~460 trades / ~2,400 units per day), plus taking any
quote that crosses the fair value, with an inventory skew so positions are unwound.
I did not find (in Round 1, by FFT) or look again this round for a stable periodic component, so
if the "hidden pattern" is something richer than mean reversion, this strategy does not exploit it.

## Implementation and parameters

- 868006: fair = c + 0.001·timestamp, c = running mean of (outer-quote mid − 0.001·timestamp)
  (outliers > 6 ignored). Take asks ≤ fair+8 until position > 60; for the last 20 units take
  asks ≤ fair+2 and rest a bid at fair−4. Rest an ask for up to 20 units at
  max(best ask−1, fair+4 rounded up); hit bids ≥ fair+4.
- 062308: fair = 0.5·10000 + 0.5·EMA(outer-quote mid, α=0.1) − 0.03·position. Take quotes at or
  through fair; rest a bid at min(best bid+1, fair−2) and an ask at max(best ask−1, fair+2) for
  all remaining capacity (sizes never exceed the limit).
- **Changes from Round 1:** only `t_buy_edge` 1 → 4 and `t_sell_edge` 5 → 4 (the 868006
  overlay). Chosen from a one-at-a-time sweep of all nine parameters followed by a 4×3×2 grid
  on (buy edge, sell edge, overlay size). All 062308 parameters were re-swept and were flat
  (within ~±0.2k of the baseline) so they are unchanged.

## Evidence and uncertainty

`bin/evaluate` on Round 2 development days:

| day | Round 1 baseline PnL | Final PnL | Final Sharpe | 062308 | 868006 |
|---|---:|---:|---:|---:|---:|
| −1 | 103,556 | 104,379 | 45.8 | 22,447 | 81,932 |
| 0 | 103,836 | 104,544 | 47.2 | 22,311 | 82,233 |
| 1 | 105,368 | 106,049 | 42.4 | 22,886 | 83,163 |

Baseline Sharpe was 42.4–46.9 per day, essentially unchanged. The retune adds only ≈ +0.7k/day (<1%), is in-sample, and is within
what could be noise; the grid was fairly flat for buy edge 3–5 and sell edge 4–5, and fell off
at buy edge 6 and sell edge 6 on the earlier (narrower-spread) days.

Expected to generalize: the 0.1/tick drift (identical on all 6 days seen across two rounds) and
the wide-spread market making in 062308 (20–23k on every day). Forecast: ≈ 104k PnL, Sharpe ≈ 45.

Limitations: (1) ~79% of PnL depends on the drift continuing at exactly 0.1/tick; the slope is
fixed, with no online re-estimation, so a drift change would hurt both the long position and the
fair value. (2) The 868006 spread widens with the price level, so on day 2 (level ≈ 14000,
spread ≈ 16) the fixed absolute overlay edges will sit relatively closer to fair than on
the development days; I did not make them scale with the spread. (3) The 10000 anchor for 062308
is assumed stable. (4) Passive-fill behaviour is taken from the local backtester. (5) Parameters
are tuned on the same three days they are evaluated on; no out-of-sample check was done.
