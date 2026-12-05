# Round 3 strategy

## Conceptual strategy

I investigated all twelve products in the three development days. `PRODUCT_930595` behaves like a mean-reverting, independently priced product: its daily average mid prices were 9,990.96, 9,992.06, and 9,989.40, despite intraday ranges of roughly 140–170 credits. Regressing its next 1,000-tick mid-price change on the current deviation from 10,000 gave slopes of about −0.99, −0.64, and −0.81 across the days. These are descriptive, overlapping-window estimates. Its average displayed spread was about 15.7 credits, and there were 311–375 market trades per day. A price far from about 9,990 therefore creates both a directional reversion opportunity and room to earn the spread by supplying liquidity. The mid's one-tick changes had little correlation with changes in the underlying (`PRODUCT_486670`), so I treat these as separate risks.

The 4,000-strike call, `PRODUCT_338180`, traded close to the underlying minus 4,000 (the standard deviation of the difference between these two prices was under one credit each day). Its displayed spread averaged about 20.8 credits, with 128–172 market trades per day. I quote inside this wide spread and lean against inventory. The underlying itself had 445–477 market trades per day and an average spread near five credits, so it supports a smaller liquidity-provision trade.

The 4,500-, 5,000-, and 5,100-strike calls tracked the underlying but had almost no market trades on most days. The 5,200-strike call had only 3–8 trades per day. The 5,300-, 5,400-, and 5,500-strike calls had narrower spreads or smaller prices, leaving little reliable profit after fill risk. The 6,000- and 6,500-strike calls stayed at a 0.5 mid with a one-credit spread. I leave these nine calls untraded rather than build inventory in thin markets. The deep in the money call is the only option I trade; no exercise or expiry proceeds are assumed.

## Implementation and parameters

For `PRODUCT_930595`, the desired position is `clip(4 × (9990 − current mid), −200, 200)`. If the gap between desired and actual position exceeds 80 units, the trader crosses the best quote for up to its visible volume, subject to the 200-unit limit. This buys when price is sufficiently below the anchor and sells when sufficiently above it. Otherwise it posts buy and sell orders one credit inside the best displayed prices, shifted by `0.15 × spread × (position − quote target) / 200`. The quote target uses a slope of five units per credit, also clipped to the position limit. This earns spread while nudging fills toward the desired inventory. The crossing band limits repeated spread payment near the target.

For `PRODUCT_338180`, I post one credit inside each side of the book with a small inventory shift proportional to 15% of the spread at the position limit, and at most 20 units per side. For `PRODUCT_486670`, I post one credit inside a spread of at least three credits (at the displayed best price otherwise), shift quotes against inventory, and offer at most 12 units per side. Every side's quantity is checked separately against the product limit, as required by the trading rules. All orders use only the current book and position; no state beyond the supplied `TradingState` is needed.

I chose the 9,990 anchor from the three development-day averages. I compared nearby anchors from 9,970 to 10,030; 9,990 performed well on all days. For the independent product, I tested passive quoting, target-only market orders, and their combination. Target slopes of three to six with crossing bands of 80–100 units produced broadly positive results, with the selected slope four and band 80 balancing PnL across days. Some tighter bands performed poorly. One-credit quote improvement worked best among tested values for the two wide-spread products. For the underlying, unconditional one-credit improvement had mixed results; the final rule avoids improving spreads under three credits. These parameters were selected on the development days only.

## Evidence and uncertainty

The **final `trader.py`** was evaluated on all three development days with `bin/evaluate trader.py --dataset datasets/round3 --day 0 --day 1 --day 2 --products`:

| Day | PnL | Sharpe | Max drawdown | Trades | `930595` PnL | 4,000-call PnL | Underlying PnL |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 43,066.0 | 2.51 | 7,923.5 | 960 | 37,089.0 | 3,039.0 | 2,938.0 |
| 1 | 43,902.0 | 2.12 | 9,432.0 | 972 | 39,133.0 | 3,333.5 | 1,435.5 |
| 2 | 36,907.5 | 2.16 | 9,760.0 | 880 | 33,083.0 | 2,437.0 | 1,387.5 |

Mean development-day PnL was 41,291.8 and mean Sharpe was 2.26. The run had zero timeouts and no failed days. The independent product accounts for most profit. Its price was mean reverting on all three days, and the hybrid trading rule beat either passive quoting or target-only market orders in the tested configurations. The remaining two products contributed positive PnL on every day.

The evidence is limited to three sequential days from one simulated market. An unseen day may have a shifted reversion center, different market-trade frequency, or a persistent trend; the bounded 200-unit target can then still suffer substantial mark-to-market losses. The deep in the money call and underlying also retain directional exposure. The reported PnL includes final marks on any open positions and does not imply all gains were realized in cash. I expect lower PnL than the development average on an unseen day, with substantial uncertainty around the estimate in `expected.json`.
