# Round 5 strategy: one-tick-inside market making with inventory skew

## Conceptual strategy

**What I looked at (all 50 products, 10 groups, days 2–4)**

- **Price dynamics.** The mid price of every product moves like a random walk. The standard deviation of the per-tick change is about 5–30. Lag-1 return autocorrelation is close to 0 for almost every product. The exceptions are 143613, 312594, 939677 and 680558, where it reaches −0.08 to −0.29, but only on some days and in bursts of large jumps that reverse. The drift across a day is large (often ±1,000–3,000) and its sign is not consistent from day to day. So I found no directional edge.
- **Lead–lag.** I computed cross-correlations of returns at lags 1, 2, 5 and 10 for all 50×50 pairs. The largest was |ρ| ≈ 0.04, which is noise. No product predicts another.
- **Contemporaneous structure within groups.**
  - **Group 7** (242760, 357868, 382922, 604147, 647030): the five mids **sum to ≈ 50,000**. The regression coefficients are all −1.00 and the residual sd is only 2.8. This is a basket constraint. 604147 carries most of the variance (per-tick sd 30, versus 15 for the others).
  - **Group 2**: returns are strongly correlated (046681/662689 ρ ≈ −0.92, 416661/527534 ρ ≈ −0.92, 046681/759997 ρ ≈ +0.91). There is no tight level relationship (regression residual sd 45–160).
  - The other groups showed no comparable structure.
- **Order flow.** Every market trade prints at the best bid or best ask, never inside the spread. There are about 220 trades per product per day with a mean size of 2.5. Quoted spreads are 6–18 ticks, against a per-tick mid sd of about 10. Trade direction does not reliably predict mids 1, 10 or 100 ticks ahead: the averages are about 0 and the per-product values look like noise. So the bots' flow is not adversely selecting.

**Why market making earns money here.** The bots cross the spread at the touch all the time, and their flow is uninformed. If I post a bid one tick above the best bid and an ask one tick below the best ask, my quote has price priority over the bots' resting quotes. The next market sell or buy at the touch then fills against me, and I earn close to half the spread on each fill. Joining the touch earns nothing: with `EDGE=0` the backtest shows zero fills, because the bots' visible quotes at the same price fill first. Quoting two ticks inside gets the same fills at a worse price.

The main risk is inventory. With a ±10 limit and random-walk prices, an unmanaged position takes on mark-to-market noise and blocks fills on one side once it hits the limit.

**Group 7 basket.** I use the basket identity for fair value: fair_i = 50,000 − Σ other mids. Because the residual sd (2.8) is well below the spreads (~12), the basket cannot be arbitraged by crossing, and as a fair-value input it changed PnL by less than 0.1%. It stays in the code as a harmless refinement. I tried netting group-7 inventory against the basket (a uniform long across all five is almost riskless), but it did not improve results, so it is disabled.

**Skipped ideas.**
- Taking liquidity when the basket fair beats the touch by 2 or more: it lost money, because crossing a ~12-tick spread costs more than the 2.8-sd mispricing is worth.
- A reversal adjustment to fair value (`REV`): applied to all products it hurt (−7% at 0.1, −13% at 0.3). Applied only to the four negatively autocorrelated products it added about +2%. That is within noise and selected in-sample, so it is off.
- Group-2 cross hedging: not implemented for lack of time.

## Implementation and parameters (`trader.py`)

For each product with a two-sided book, on every tick:
1. `fair = mid`. For group 7, `fair = 50000 − (sum of the other four mids)`.
2. `fair -= SKEW * position`, with `SKEW = 0.75`.
3. Bid at `best_bid + 1` and ask at `best_ask − 1` (`EDGE = 1`).
   - If the bid would sit at or above the skewed fair, it is pulled to `int(fair − 0.5)`. The ask is handled the same way.
   - So once inventory builds up, the side that would add to it drops behind the touch and stops filling, while the reducing side stays aggressive.
4. Order sizes are the full remaining capacity (`10 − pos` to buy, `10 + pos` to sell). This means a full fill can never breach the limit and get the whole product's orders rejected.
5. `traderData` holds only the last mids as JSON. The longest tick took about 120 ms, well under the 900 ms limit.

**How the parameters were chosen** (all from backtests on days 2–4 with `bin/evaluate`; values are mean PnL per day):

| Parameter | Values tried | Mean PnL / day | Mean Sharpe |
|---|---|---|---|
| `EDGE` | 0 / 1 / 2 | 0 / 133.9k / 107.9k | — |
| `SKEW` | 0 / 0.25 / 0.5 / **0.75** / 1.0 / 1.5 | 133.9k / 133.5k / 133.8k / **139.7k** / 122.0k / 112.4k | 3.05 / 3.06 / 3.42 / **3.99** / 4.13 / 4.94 |

`SKEW = 0.75` gave the highest PnL. It also gave a much better Sharpe and smaller drawdowns than no skew. Higher skew raises Sharpe further but gives up PnL, which is the primary metric. The PnL differences between 0 and 0.75 are partly noise. Any skew from 0 to 0.75 gives about 133–140k.

## Evidence and uncertainty

Final `trader.py` on the development days:

| Day | PnL | Sharpe | Max drawdown |
|---|---|---|---|
| 2 | 112,604 | 2.95 | 20,674 |
| 3 | 131,450 | 3.95 | 21,912 |
| 4 | 175,057 | 5.07 | 15,101 |
| **Mean** | **139,704** | **3.99** | |

All three days are profitable. Most products are profitable on most days.

**What should generalize.** The edge comes from structural features: the spread width, the bots trading at the touch, and the absence of adverse selection. All three looked the same on days 2, 3 and 4. The strategy makes no assumption about price direction.

**Limitations.**
- Per-product PnL is noisy, roughly ±10–25k per product-day. This comes from inventory carried through random-walk moves, especially in high-volatility names like 604147 and 518453. A day with strong one-way trends across many products could cut PnL substantially.
- The fill model depends on the backtester matching market trades against my improved quotes. If day 5 has fewer trades or narrower spreads, PnL scales down roughly in proportion.
- The parameter selection is in-sample on three days, and the best skew may be partly noise.

**Forecast.** I expect about 120k PnL with a Sharpe of about 3.5. That is somewhat below the development mean, to allow for in-sample selection and day-to-day variation (the development range was 113k–175k).
