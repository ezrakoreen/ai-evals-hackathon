# Round 3 strategy report

## Conceptual strategy
The edge is **passive market making (spread capture)**. Bots post wide, stable quotes, and the other bots' market trades print almost entirely at the touch: trade price minus mid is roughly ±(half-spread), with std ≈ 7.9 for PRODUCT_930595 (spread 16) and ≈ 2.4 for the underlying PRODUCT_486670 (spread 5). If we quote one tick inside the bots' best bid and ask, incoming market orders fill against us first, so we earn most of the half-spread on each fill.
Mid-price returns are **negatively autocorrelated** (lag-1 ≈ -0.12 to -0.17 for 930595 and 486670), which means short-horizon moves are partly noise. A light EMA of the mid (α = 0.7) filters that noise a little. A heavy EMA (α = 0.15) lagged badly and lost about 27k/day on the underlying, so fair value has to stay close to the current mid.

Products:
- **PRODUCT_930595** (no strike, limit 200, mid ≈ 10000, spread 16, about 1300–1500 units of market trades per day): main profit source.
- **PRODUCT_486670** (underlying, spread 5, about 2700 units traded per day): market made with fair = filtered mid.
- **Deep-ITM calls PRODUCT_338180 (K=4000) and PRODUCT_487297 (K=4500)**: the option mid equals S − K almost exactly, so time value is about 0 and delta is about 1. Fair value is therefore taken from the *underlying* mid minus the strike. The underlying's book is tighter, so it gives a more accurate price than the option's own wide book (spreads 21 and 16). We quote inside these wide spreads. 338180 is the more consistent of the two, at about 3.2k/day.
- **Not traded:** near-the-money and OTM calls (strikes 5000–5500) and the far-OTM calls 6000 and 6500, which sit at 0/1 with zero value. I ran out of time in the 15-minute session before testing a volatility-surface (implied-vol smile) model. The near-the-money options have 1–6 tick spreads and little traded volume (540455 trades about 20 units per day), so I expected little spread-capture edge there. A smile-based relative-value trade is the obvious next step for round 4.

## Implementation and parameters
For each market-made product, each tick:
1. fair = EMA(mid or S−K, α = 0.7) − skew × position. The inventory skew pushes quotes to unwind exposure.
2. Take any bot quote that is at least `edge` better than fair. This rarely triggers.
3. Post a bid at min(best_bid+1, fair−edge) and an ask at max(best_ask−1, fair+edge), sized at 20 units (15 for the options) and capped by the position limit. Buy and sell orders are each checked against the limit, so no order is rejected.

Parameters (edge, size, skew): 930595 (1, 20, 0.08), 486670 (0.5, 20, 0.04), options (1, 15, 0.02). I chose them with a small grid on days 0–2:
- α ∈ {0.15, 0.5, 0.7, 1.0}: 0.7 was best.
- edge ∈ {0, 1, 2}: 1 was best.
- Larger size (40) cut PnL, mainly on day 2.
- Doubling the skew raised Sharpe from 2.0 to 2.6 at about the same PnL.

The grid was small and coarse, so there is little risk of overfitting.

## Evidence (final `bin/evaluate trader.py --dataset datasets/round3 --day 0 --day 1 --day 2`)
| day | PnL | Sharpe | max DD |
|---|---:|---:|---:|
| 0 | 16,700 | 3.08 | 2,907 |
| 1 | 17,425 | 3.03 | 3,182 |
| 2 | 10,320 | 1.72 | 3,551 |
| mean | 14,815 | 2.61 | |

PnL by product, days 0/1/2: 930595 8.6k/13.0k/4.2k; 486670 4.7k/0.6k/2.4k; 338180 3.2k/3.5k/3.0k; 487297 0.2k/0.3k/0.7k.

## Uncertainty
- Spread capture should carry over to the held-out day, because the book structure and trade-at-touch behaviour are identical on all three days.
- The main risk is inventory exposure during trends. On day 2, 930595 earned much less, probably because of a drift against our inventory. Positions can reach ±200 and are marked at the final mid, so a trend late in the day can cost several thousand.
- The deep-ITM fair value assumes zero time value. With 5 days left this should still hold, since these options sit more than 700 above the strike.
- Forecast: about 12k PnL and Sharpe about 2.2, slightly below the development mean to allow for regression.
