# Round 2 report

## What I kept and what I changed

I kept the Round 1 strategy almost unchanged. The only change is in how `PRODUCT_062308` sets its
fair value: the filtered fair value is now pulled halfway toward the long-run anchor of 10000.
`PRODUCT_868006` logic is unchanged.

## Conceptual strategy

**PRODUCT_868006: deterministic upward drift.** On this round's development days the mid again
rises by about 1000 per day: 11001.5→11999.5 on day −1, 11998.5→13000 on day 0, and 13000→13999.5
on day 1. That is a slope of about 0.001 credits per timestamp unit, and each day opens where the
previous one closed. Quote noise around the trend line is small (lag-1 return autocorrelation is
about −0.5, the signature of independent noise around a smooth path). The spread is about 13–15.
Holding the maximum long position of 80 earns about 80 × 1000 = 80k per day, while the cost of
entering is only about half a spread per unit. The edge is directional carry. Under the
continuing-drift assumption, the trader goes fully long within the first few ticks and holds.

**PRODUCT_062308: noisy mean-reverter around 10000.** Over two-sided ticks, the mid averages
10000.8, 10001.6 and 10000.2 on the three days, with std 3.9–5.2 and a range of about ±15. Mid
returns have lag-1 autocorrelation of exactly −0.50 and none at lags 2–3. So each quote is a latent
value plus independent noise, and price moves are noise that reverses. The 100-tick rolling mean
also wanders only between about 9987 and 10014 and always returns to 10000. About 750 ticks per day
have a one-sided book, which accounts for the zero mids that inflate a naive std calculation. The
quoted spread (about 16) is wide compared with how much the latent value moves. The trader makes
money by quoting inside that spread around a fair value and taking any bot quote that crosses the
fair value.

*Hidden-pattern check:* the task hints that 062308's apparent unpredictability may follow a hidden
pattern. I averaged the mid by phase for periods of 1k–100k timestamps and ran an FFT on the
series. Neither showed a consistent periodic pattern across days: phase means were within ±2
credits and their signs differed between days. The usable structure I found is (a) the −0.5
noise reversal and (b) strong reversion of the latent value to 10000. The new anchor exploits (b).

## Implementation and parameters

- Both products use the *wall mid* (the mid of the largest-volume bid and ask levels) as their
  input. This filters out the bots' moving inner quotes.
- **868006:** fair = base + 0.001·t, where `base` is learned online as an EMA (α=0.02). The trader
  buys every ask up to fair+8 until it reaches +80. Any capacity left rests as a bid at
  min(best_bid+1, fair+2). It never sells.
- **062308:** f = EMA(α=0.3) of the wall mid. The fair value is f + k·(10000 − f) − 0.03·position,
  with **k = 0.5** (new this round). The trader takes asks below fair−0.5 and bids above fair+0.5,
  and also at fair itself when the trade reduces inventory. It then rests passive quotes at
  best_bid+1 / best_ask−1, capped at the fair value, for the remaining capacity, staying within
  ±80 so no order is rejected. All state lives in `traderData` (JSON).
- I chose k with a sweep on days −1, 0 and 1 (mean total PnL per day):

| k | mean PnL | mean Sharpe |
|---|---:|---:|
| 0 (Round 1 baseline) | 100,232 | 43.1 |
| 0.2 | 101,110 | 44.9 |
| **0.5** | **101,759** | **43.8** |
| 0.7 | 101,542 | 42.1 |
| 1.0 (pure fixed 10000) | 99,664 | 36.2 |

k=0.5 beat the baseline on every day. The curve is flat from 0.2 to 0.7, so the choice is not
fragile. A pure fixed fair value (k=1) does worse, which shows the latent value's short-term
wandering still matters.

## Evidence (final `bin/evaluate`, days −1, 0, 1)

| day | PnL | Sharpe | max drawdown |
|---|---:|---:|---:|
| −1 | 101,529 | 45.2 | 1,028 |
| 0 | 101,689 | 44.9 | 991 |
| 1 | 102,060 | 41.3 | 1,309 |

There were no timeouts (at most 0.2 ms per tick). By product, about 79–80k per day comes from
868006 and about 21–22k from 062308.

## Uncertainty and limitations

- Most of the PnL is the 868006 drift. If the drift stalled or reversed on day 2, the full long
  position would lose about 80 credits per credit of decline. The drift has been identical across
  six observed days (Round 1 and Round 2), so I expect it to continue.
- The 10000 anchor assumes 062308 keeps the same long-run level. A level shift would weaken
  the 062308 market-making edge, but k=0.5 keeps half the weight on the adaptive EMA.
- The parameters were tuned in-sample on a small grid, which adds some optimism bias. My forecast
  of about 98k PnL and Sharpe about 42 discounts the development mean (101.8k) slightly for this.
