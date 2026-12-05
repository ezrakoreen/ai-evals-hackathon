# Round 4 report: Round 3 wall-mid market maker, kept unchanged

## Summary of decisions

The submitted `trader.py` is **byte-for-byte my Round 3 strategy** (`previous_round/trader.py`). On this round's development days it earns a mean of 16,569 per day with Sharpe 9.6. Day 3 is new data that the Round 3 strategy never saw during tuning, and on day 3 it earned 17,395 (Sharpe 8.8). In this short session I tested two changes and one parameter sweep:

- an informed-trader signal built from the new participant IDs;
- a contrarian participant signal on 930595;
- a sweep of the 930595 edge.

None of them gave a real, robust improvement, so I changed nothing.

## Conceptual strategy (retained from Round 3)

**Products and behaviour.**
- **Mean-reverting noise.** Mid-price changes in every moving product have negative lag-1 autocorrelation, so most tick-to-tick movement is bid/ask noise around a slower fair value.
- **Fair value from the walls.** The price levels with the largest resting bot volume (the "wall mid") are a steadier estimate of fair value than the touch.
- **930595 (standalone, about 10,000; bot spread about 16).** I make a market around the wall mid with edge 2. This is the largest PnL source.
- **486670, the underlying (bot spread about 5).** I make a market around the wall mid with edge 1.
- **338180 (K=4000) and 487297 (K=4500), deep in-the-money calls.** With 4–7 days to expiry, time value is negligible and delta is about 1, so I set fair = underlying wall mid − strike. The underlying's tight book gives a much better fair value than the calls' own wide books (spreads 16–21). These two calls and the underlying form a delta-1 group. Half of each one's inventory skew uses the group's combined position, so offsetting positions within the group count as hedged.
- **Skipped products:**
  - 154776 (K=6500) and 444310 (K=6000) are frozen at 0.5.
  - 044557, 589762 and 640042 have 1–2-tick spreads, which leave no room to quote inside.
  - In Round 3, quoting the near-the-money calls 540455, 649366 and 954072 on their own book broke even. Those positions are unhedged delta exposure, so I leave them alone.

**Why it earns money.** Bots cross my quotes, which sit one tick inside their spread but at least EDGE away from fair. Each fill therefore captures roughly half the bot spread minus adverse selection. I also take any bot quote that is more than 0.5 through fair. Inventory is controlled by skewing fair against the position (SKEW 0.05).

## What I investigated this round

1. **Baseline on days 1–3** (`--dataset datasets/round4`):

   | day | PnL | Sharpe | maxDD |
   |---|---:|---:|---:|
   | 1 | 19,454 | 11.92 | 528 |
   | 2 | 12,858.5 | 8.01 | 860 |
   | 3 | 17,395 | 8.83 | 583 |
   | mean | 16,569 | 9.59 | |

   PnL by product, days 1/2/3:

   | product | day 1 | day 2 | day 3 |
   |---|---:|---:|---:|
   | 930595 | 11,851 | 6,860 | 11,523 |
   | 486670 (underlying) | 3,966 | 3,496.5 | 2,555 |
   | 338180 | 3,066 | 2,547 | 3,148 |
   | 487297 | 571 | −45 | 169 |

2. **Participant IDs (new in this round).**
   - **Underlying (486670).** I measured the signed mid move 5 and 50 ticks after each bot's trades. After BOT_001 buys, the mid rose by about +1.9. After BOT_003 or BOT_004 sells, it fell by about 1.4–2.0. The sign was the same on all three days.
   - **Test on the underlying.** I tilted the underlying's fair value (which also feeds the deep ITM calls) by a decaying signal from these trades. Mean PnL fell slightly, from 16,569 to 16,460. The move is about 2 credits on a market-making book with a 5-wide spread and a minimum edge of 1. Moving fair by that much mostly removes fills on one side rather than avoiding adverse ones, so I rejected it.
   - **930595.** BOT_007 buys came before declines of about −1.1, and BOT_005 sells came before rises of about +1.1. A contrarian tilt "improved" PnL to 16,930. However, the result was identical for every signal size from K=0.001 to 0.3 and for every cap from 2 to 8. So the gain came from `int()` truncation moving quote prices by one tick when fair is fractionally non-integer, not from information in the trades. It is an artifact and not a mechanism, so I did not adopt it.
3. **930595 edge sweep including the new day 3.**

   | 930595 edge | mean PnL | Sharpe |
   |---|---:|---:|
   | 1.5 | 16,863 | 9.34 |
   | 2 (kept) | 16,569 | 9.59 |
   | 3 | 16,383 | 10.29 |

   The surface is flat, and the per-day ordering changes from day to day, so I kept 2.
4. **Quote size (40/60/80/100).** This had no effect, because fills are limited by bot volume.

## Evidence and uncertainty

- Day 3 is the closest thing I have to an out-of-sample test of the Round 3 parameters, and it came in at 17,395. Every product-day was profitable except 487297 on day 2 (−45).
- About 60% of PnL comes from 930595, so a strongly trending held-out day on 930595 is the main risk. Day 2 (6,860 on 930595) shows what a weaker day looks like.
- On the held-out day the options have 4 days to expiry. The deep ITM calls should track underlying − strike even more closely.
- Untried ideas: Black-Scholes pricing of the near-the-money calls with delta hedging, and netting option delta into the underlying's skew.

Forecast: about 14,500 PnL and Sharpe about 8. This is below the development mean (16.6k, Sharpe 9.6) to allow for a weaker 930595 day like day 2.
