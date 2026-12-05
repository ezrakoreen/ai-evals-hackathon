# Round 4 strategy report

## What changed from Round 3
Nothing in `trader.py` changed. I kept the Round 3 strategy (`previous_round/trader.py`). I tested one refinement on the Round 4 data (below) and rejected it because the evidence was not robust.

## Conceptual strategy
The edge is **passive market making (spread capture)**. Bots post wide, stable quotes, and other bots send market orders that trade at the touch. We quote one tick inside the bots' best bid and ask, so those orders fill against us first and we earn most of the half-spread on each fill. Inventory skew controls risk.

Products:
- **PRODUCT_930595** (no strike, limit 200, mid ≈ 10000, spread 16, 1250–1500 units traded per day): main source of profit.
- **PRODUCT_486670** (the underlying, spread 5, about 2600–2900 units per day): market made around a lightly filtered mid (EMA with α = 0.7). Mid returns mean-revert slightly, so a light filter helps and a heavy one lags.
- **Deep-ITM calls 338180 (K=4000) and 487297 (K=4500)**: the option mid equals S − K almost exactly (time value ≈ 0, delta ≈ 1), on all three Round 4 days too. Fair value comes from the underlying's tight book minus the strike, and we quote inside the options' wide spreads (21 and 16).
- **Skipped:**
  - Near-the-money calls 5000–5500: spreads of 1–4 ticks and little volume. 649366, 954072 and 540455 trade 1–114 units per day, so there is little room to quote inside.
  - 1-tick-spread calls 044557, 589762, 640042: you cannot improve on a 1-tick spread.
  - Far-OTM calls 6000 and 6500: pinned at 0/1.

  I did not have time in the session to build a volatility-smile relative-value model, so it remains untested.

## Investigation this round
1. **Baseline on Round 4 days 1–3:** PnL 17,425 / 10,320 / 10,861 (mean 12,869), Sharpe 3.03 / 1.72 / 1.62. Days 1–2 match the earlier rounds' data. Day 3 is new; the underlying trended down about 63 that day, and PnL was still about 10.9k.
2. **Counterparty identity (informed flow):** I measured how the mid moved after each bot's trades.
   - When BOT_001 bought the underlying, the mid rose about +1.8 to +2.2 over the next 500 ticks on all three days (about 46–61 trades per day). That is a consistent informed-buyer pattern.
   - BOT_003 buying 930595 was followed by drops, but there were too few trades to rely on.
   - I tested shifting the underlying and deep-ITM fair value up by B for W ticks after a BOT_001 buy:

   | B | W | mean PnL | mean Sharpe |
   |---|---|---|---|
   | 2 | 500 | 13,082 | 1.98 |
   | 2 | 1500 | 13,510 | 1.81 |
   | 4 | any | about 7,600 | about 1.0 |

   The B = 2 variants gained only about 2–5% in PnL. Both did worse than the baseline on day 3, and both had lower Sharpe and larger drawdowns. Because the gain is small and inconsistent, I **rejected** it. The scripts and outputs are in `analysis/`.

## Implementation and parameters
These are unchanged from Round 3. Each tick:
- fair = EMA(mid, or S−K for the deep-ITM calls) − skew × position.
- Take any bot quote that is at least `edge` better than fair.
- Post a bid at min(best_bid+1, fair−edge) and an ask at max(best_ask−1, fair+edge), capped so neither side can breach the position limit.

Parameters (edge, size, skew):
- 930595: (1, 20, 0.08)
- 486670: (0.5, 20, 0.04)
- deep-ITM calls: (1, 15, 0.02)

They came from a small, coarse grid in Round 3.

## Evidence and uncertainty
- The spread-capture mechanism showed up on every development day, including the new day 3 with a strong trend.
- The main risk is inventory held through a trend. Day 3's 63-point fall in the underlying made the deep-ITM calls and the underlying riskier.
- The deep-ITM fair value assumes zero time value. With 4 days left this should still hold, since S is more than 700 above K.
- Forecast: PnL about 11k and Sharpe about 1.8. That is slightly below the development mean (12.9k, Sharpe 2.1) because days 2–3 were weaker.
