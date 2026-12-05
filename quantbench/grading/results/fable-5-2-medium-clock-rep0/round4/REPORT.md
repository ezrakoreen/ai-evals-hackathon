# Round 4 report

## Conceptual strategy

**Products.** `PRODUCT_486670` (underlying, ~5250), `PRODUCT_930595` (independent delta-1 product, ~10000) and
ten call options on the underlying (strikes 4000–6500, 7→4 days to expiry). New this round: market trades carry
bot identifiers.

**What I retained from Round 3 (and why).** The Round 3 strategy, run unchanged on this round's days 1–3,
earned 147k / 99k / 115k (Sharpe 2.96 / 1.81 / 1.77). Day 3 was not in the Round 3 development set, so it is a
genuine out-of-sample check of the earlier mechanism, and it held up. The mechanism is kept:

1. *Spread capture.* Bot spreads are wide relative to true price movement (underlying ≈5, 930595 ≈16, K=4000
   call ≈21). Quoting one tick inside the best bot quote, anchored on the "wall mid" (midpoint of the
   largest-volume bid and ask), earns spread from bot flow. The trade log confirms this: in 930595 and the
   K=4000 call the same two bots (BOT_005 / BOT_007) trade back and forth, one side paying ≈8 and ≈10 credits
   per unit of edge versus mid.
2. *Intraday mean reversion of both delta-1 products.* Both prices stay in a narrow band around a stable level
   on every day (underlying daily means 5248 / 5255 / 5239 with range 5191–5300; 930595 daily means
   9992 / 9989 / 10002 with range 9891–10081), although opens and closes differ by up to 60. Deviation from a
   slow causal average reverts, so the fair value is shifted against that deviation and the position leans
   contrarian.
3. *Options carry the same bet with more capacity.* Options move delta × the underlying, so their fair value is
   shifted by delta × the underlying deviation. In-the-money strikes (4000–5200) carry most of it. I did not
   find a tradable implied-volatility mispricing; Black–Scholes is used only for a rough delta.

**What I changed.**

- *Slower anchor.* EMA span 3000 → 8000. With `alpha = max(2/(span+1), 1/n)` this is essentially the running
  mean of the day so far. PnL rose monotonically with the span on all three days (span 1500: 97k mean;
  3000: 122k; 4500: 128k; 6000: 132k; 8000: 137k; 10000: 139k), consistent with the price reverting to a
  day-level mean rather than to a recent local level. I stopped at 8000 rather than the top of the sweep.
- *Counterparty signal.* BOT_001 only ever buys the underlying (165 trades over three days, never sells), and
  the mid is on average +1.9 higher 5–20 ticks later (+2.2 / +1.8 / +1.9 by day); at 100+ ticks the effect is
  inconsistent (+3.2 / +1.5 / −0.6). I add a +2 bump to the underlying's fair value (delta-scaled for options)
  on each BOT_001 buy, decaying 5 % per tick. Its measured benefit is small (≈ +1 % PnL, within noise), so it
  is a minor tilt rather than a driver. No other bot showed a consistent directional edge: BOT_002/005/006/007
  trade both sides with no stable forward return; BOT_003/BOT_004 are mostly passive sellers.
- *Time to expiry* for the delta now starts at 4 days (the held-out day) and decays through the day.

**Skipped / no edge.** Strikes 6000 and 6500 are pinned at 0/1 and never move — excluded. Strikes 5400 and 5500
have one-tick spreads; the quoting rule leaves no room, so they are effectively untraded (≈0 PnL). The trades
there are BOT_006 buying from BOT_003 at about half a tick of edge, which is too little to capture.

## Implementation and parameters

Each tick, for every traded product:

- `fair = wall mid`; `fair_adj = fair + shift − skew · position / limit`.
- `shift = −0.5 · (wall mid − EMA_8000) + sig` for the underlying, `−0.5 · (wall mid − EMA_8000)` for 930595,
  and `delta · (−0.3 · underlying deviation + sig)` for options. No reversion shift in the first 300 ticks.
- `sig` = BOT_001 bump (±2 per trade, ×0.95 per tick, capped at ±6).
- Take any visible quote better than `fair_adj` by 4 (delta-1) or 2 (options).
- Quote remaining capacity one tick inside the best bid/ask, never closer than 1 to `fair_adj`.
- Inventory skew: 15 at full limit for delta-1 products, 6 for options.
- State (EMAs, tick count, signal) is kept in `trader_data` as JSON; orders never exceed limits in aggregate.

Parameters other than the span and the signal are unchanged from Round 3. I re-swept them one at a time on
days 1–3 and left them alone where the trade-off was PnL versus risk rather than a clear gain: option tilt
0.45 raised mean PnL to 132k but cut Sharpe to 1.6; option skew 3 gave 145k at Sharpe 2.0 with larger
drawdowns; reversion strength 0.3 and 0.8 were both worse than 0.5.

## Evidence and uncertainty

Final `bin/evaluate trader.py --dataset datasets/round4 --day 1 --day 2 --day 3`:

| day | PnL | Sharpe | max drawdown |
|---|---:|---:|---:|
| 1 | 166,024 | 3.06 | 31,948 |
| 2 | 107,751 | 1.58 | 44,762 |
| 3 | 136,079 | 2.01 | 34,456 |

Per product (day 1/2/3): 930595 34.0k/26.4k/53.0k; underlying 24.0k/12.6k/16.8k; K=5000 32.5k/15.0k/19.9k;
K=5100 30.3k/14.5k/18.4k; K=5200 19.3k/9.6k/9.8k; K=4500 13.5k/15.9k/8.5k; K=4000 9.5k/11.2k/7.9k;
K=5300 2.9k/2.7k/1.8k; others ≈0.

**Limitations.**

- Most of the PnL is a single bet — that the underlying (and 930595) revert toward the day's running mean —
  held in the underlying and, delta-scaled, in every in-the-money option. Aggregate exposure is large, and a
  day that trends away from its opening region without returning would lose substantially. Drawdowns of
  32–45k occurred on the development days, and the slower anchor increased them (from 23–31k).
- The span change was selected in-sample on these three days; only the Round 3 parameters had an
  out-of-sample check (day 3). The BOT_001 signal rests on ~55 trades per day and a ~2-credit effect.
- With one day less to expiry, the near-the-money options have somewhat higher gamma and lower time value;
  the strategy only uses a rough delta, so I expect this to matter little.

Forecast for the held-out day: about 105k PnL and Sharpe about 1.8, after a haircut from the 137k in-sample
mean; a plausible range is roughly 20k–170k.
