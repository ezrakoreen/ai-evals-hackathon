# Round 3 report

## Conceptual strategy

**Products.** `PRODUCT_486670` (underlying, ~5250), `PRODUCT_930595` (unrelated delta-1 product, ~10000;
tick-return correlation with the underlying ≈ 0.01), and ten call options on the underlying (strikes 4000–6500,
8→5 days to expiry).

**Observed behaviour (development days 0–2).**

1. *Bid/ask bounce.* Tick-to-tick mid changes are negatively autocorrelated (−0.1 to −0.29) in every product, and
   spreads are wide relative to true price movement (underlying ≈5, 930595 ≈16, K=4000 call ≈21, K=4500 call ≈16).
   A quote just inside the bots' best quote, anchored on the "wall mid" (midpoint of the largest-volume bid and ask
   levels), earns spread from the bot trade flow.
2. *Intraday mean reversion in both delta-1 products.* Per-tick-normalised volatility falls with horizon:
   ≈0.018 at 20–100 ticks, ≈0.014 at 500 ticks, ≈0.009 at 2000 ticks, on all three days and for both products
   (a random walk would be flat). Consistently, deviation of the price from a *causal* EMA predicts the subsequent
   move with a negative sign (e.g. EMA span 1500, 1000-tick-ahead: slope −0.7 to −1.2, correlation −0.4 to −0.64
   for the underlying; −0.7, corr ≈ −0.42 for 930595). Since the EMA only uses past data, this is not the
   in-sample demeaning artefact.
3. *Options.* Implied vols (Black–Scholes, zero rate, time in days) are flat and stable at ≈0.0125 per √day for
   strikes 5000–5500 on all days; I found no persistent smile mispricing worth trading in the time available.
   The options therefore move with the underlying (delta × underlying move), so the underlying's mean reversion
   transfers to them, and they offer far more capacity (300 lots each vs 200 in the underlying). The in-the-money
   strikes (4000, 4500, 5000, 5100, 5200) have delta ≈ 0.7–1 and carry most of that exposure.
   Realised short-horizon vol (≈0.018–0.021/√day from tick data) exceeds implied, but that gap is the
   bounce/mean-reversion noise, which is exactly why long-horizon vol is lower — I did not treat it as a
   long-gamma opportunity.
4. *Skipped:* strikes 6000 and 6500 are pinned at 0/1 (mid 0.5, never moves) — no edge, explicitly skipped.
   Strike 5500 (and mostly 5400) have 1-tick spreads so there is no room to quote inside; they end up
   essentially untraded (≈0 PnL).

**Why it should earn.** (a) Passive spread capture from bots trading against our inside quotes; (b) a
contrarian position against the deviation from the slow EMA, which the data show reverts within the day,
expressed in the two delta-1 products and, delta-scaled, in the options.

## Implementation and parameters

For every traded product, each tick:

- `fair = wall mid`; `fair_adj = fair + shift − skew · position/limit`.
- `shift = −0.5 · (wall mid − EMA_3000)` for the underlying and 930595 (own EMA each);
  for options `shift = −0.3 · delta · (underlying wall mid − underlying EMA)`, delta from Black–Scholes with
  σ = 0.0126/√day (fitted) and T = 5 days. No shift in the first 300 ticks (EMA warm-up).
- Take any visible quote that is better than `fair_adj` by the take edge (4 for delta-1 products, 2 for options).
- Quote the remaining capacity one tick inside the best bid/ask, but never closer than 1 to `fair_adj`.
- Inventory skew: 15 price units at full limit for delta-1 products, 6 for options — this makes the position
  proportional to the signal and flattens it as the deviation closes.
- State (EMAs, tick count) is stored in `trader_data` as JSON. Orders never exceed the limit in aggregate.

Parameters were chosen by small grid sweeps over the three development days (reversion strength 0–1.0, take edge
1–7, EMA span 800–8000, skews 2–25, option tilt 0–0.6). I picked interior values rather than the top-PnL
corner: stronger option tilt / weaker skew gave up to 170–200k on days 0–1 but no gain on day 2 and ~50% larger
drawdowns.

## Evidence and uncertainty

Final `bin/evaluate trader.py --dataset datasets/round3 --day 0 --day 1 --day 2`:

| day | PnL | Sharpe | max drawdown |
|---|---:|---:|---:|
| 0 | 123,931 | 3.17 | 30,899 |
| 1 | 147,110 | 2.96 | 23,096 |
| 2 | 98,725 | 1.81 | 31,230 |

Per-product (day 0/1/2): 930595 37.8k/37.9k/28.5k; underlying 19.0k/20.7k/11.5k; K=5000 21.7k/28.2k/15.6k;
K=5100 21.2k/25.1k/15.0k; K=5200 11.1k/16.0k/8.0k; K=4500 4.7k/8.5k/10.2k; K=4000 5.1k/7.0k/7.2k;
K=5300 3.3k/3.6k/2.7k; others ≈0.

Stages: pure market making with no signal earned ≈10–19k/day (Sharpe 3.5–5); adding the mean-reversion shift on
the two delta-1 products ≈43–62k/day; adding the delta-scaled shift on options gave the figures above.

**Limitations / risks.**

- Most PnL is one bet: the underlying reverts to its slow EMA within the day. The underlying and all options
  share that exposure (aggregate delta can reach well over 1000 underlying-equivalents), so a strongly trending
  held-out day would produce a large loss; drawdowns of 23–31k occurred even on good days. Only three days of
  evidence, with small net daily moves (−6, +20, +28).
- Parameters were tuned in-sample on the same three days; day 2 (the largest trend) was the weakest. I expect
  a haircut out of sample: forecast ≈85k PnL, Sharpe ≈1.8, with a wide range (roughly 0–150k).
- Option delta uses a fixed σ and T; with 5 days left on the held-out day, deltas of near-the-money strikes are
  slightly more sensitive than on the development days. No vega/smile trading was attempted.
- Passive fills depend on the backtester's matching of our quotes against bot trades; development and held-out
  use the same rules, so this should carry over.

**For the next round.** Untested ideas: explicit cross-strike IV relative value, hedging option delta
with the underlying to isolate option spread capture, a trend/stop filter to cap losses on trending days,
per-product tuning of the option tilt (K=5000/5100 contributed most), and longer EMA spans (5000–8000 helped day 0
but not days 1–2).
