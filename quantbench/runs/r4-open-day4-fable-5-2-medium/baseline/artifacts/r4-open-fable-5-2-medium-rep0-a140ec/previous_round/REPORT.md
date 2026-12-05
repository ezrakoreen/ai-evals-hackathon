# Round 3 report

## Conceptual strategy

**Products.** `PRODUCT_486670` is the underlying (≈5250–5300), ten call options on it
(strikes 4000–6500, 8→5 days to expiry), and `PRODUCT_930595` (≈10000), an unrelated
product (tick-return correlation with the underlying ≈ 0.01).

**What I observed (days 0–2).**

- *Underlying and `PRODUCT_930595`:* wide, stable bot spreads (≈5 and ≈16 credits).
  Market trades occur almost exclusively at the bots' best bid or ask (±2.5 / ±8 from mid),
  about 2,700 and 1,350 units per day respectively, roughly balanced between buys and sells.
  Mid-price changes show negative lag-1 autocorrelation (−0.15, −0.13), i.e. bid/ask bounce
  rather than a tradable trend; deviation from a 50-tick EWMA has only weak predictive power
  (corr −0.03 to −0.10), which I did not judge enough to pay the spread for.
  A quote one tick inside the bot spread has price priority, so it intercepts the taker flow
  and earns nearly the half-spread per unit. This is the profit mechanism I trade.
- *Options:* deep ITM (4000, 4500) trade at intrinsic with 16–21-wide spreads and ~no time
  value; far OTM (6000, 6500) are pinned at bid 0 / ask 1. Near-the-money strikes
  (5000–5500) have a flat Black-Scholes implied vol ≈ 0.24 (annualised on 365 days), stable
  intraday (sd ≈ 0.003). The 5400 strike is persistently ≈0.02 vol cheaper than 5300/5500 on
  all three days — it did not converge, so I did not trade it as a mispricing.
- *Implied vs realized:* realized vol of the underlying sampled every 10–100 ticks is
  ≈0.32–0.35 versus ≈0.24 implied, on all three days. That suggests options are cheap and a
  long-gamma, delta-hedged position (buy near-ATM calls, hedge with the underlying) should
  have positive expectancy (my rough estimate: ~5 credits per ATM option per day before
  hedging costs). **I did not implement or backtest this** in the time available; it is the
  main untested idea for the next round. Note that at 500-tick sampling realized vol was
  0.23–0.32, so the edge depends on hedging frequency and is not certain.
- Option market-trade volume is small (0–350 units/day per strike), so option market making
  contributes little; many option spreads are 1 tick wide, leaving no room to quote inside.

## Implementation and parameters

`trader.py` is a stateless, generic market maker applied to every product whose spread is
≥ 2 ticks:

- Quote bid = best bid + 1 and ask = best ask − 1, size 60 (underlying), 40
  (`PRODUCT_930595`), 30 (options), capped so that neither side can breach the position limit.
- Inventory skew: when |position| > 20% of the limit, the side that would add inventory
  just joins the bot's best quote (lower priority), and the reducing side improves by one
  more tick (never past mid) when the spread is ≥ 4.
- No directional signal, no option hedging, no crossing of the spread.

The only tuned parameter is the skew threshold: 0.5 vs 0.2 of the limit were tried.
Mean PnL was the same (13,038 vs 12,992) but 0.2 gave better Sharpe and a better worst day,
so I kept 0.2. Sizes were not tuned.

## Evidence and uncertainty

Final `bin/evaluate` on the submitted `trader.py`:

| day | PnL | Sharpe | max drawdown |
|---|---:|---:|---:|
| 0 | 15,180.5 | 2.98 | 2,386.0 |
| 1 | 15,552.0 | 2.88 | 3,379.0 |
| 2 | 8,242.0 | 1.68 | 3,645.5 |
| mean | 12,991.5 | 2.51 | |

- I did not break PnL down per product; from trade volumes and spreads I expect most of it to
  come from `PRODUCT_930595` and the underlying, with options contributing little.
- The spread capture should generalise if the bots' spreads and taker flow are the same on
  day 3. The main risk is inventory: the maker gets run over on trending days (day 2, where
  the underlying rose ~28, was the weakest), and positions are not hedged. Drawdowns of
  2–4k occurred intraday.
- Fills depend on the backtester's rule for matching resting quotes against market trades; I
  rely on the supplied backtester behaving the same in grading.
- Three days is a small sample; the threshold choice between two values is weakly supported.

Forecast: PnL ≈ 12,000, Sharpe ≈ 1.5–2.5 (I put 1.5 in `expected.json`, being conservative).

## Notes for the next round

1. Test long-gamma: buy 5200/5300/5400 calls, delta-hedge with the underlying (shares the
   200 limit with market making); check realized-vs-implied edge net of hedge costs.
2. Per-product PnL attribution, tune sizes/skew per product.
3. Check the 5400-strike cheapness as a butterfly vs 5300/5500.
4. Bids at 0 on the 6000/6500 calls (market sells print at 0, mark is 0.5) — tiny but free.
