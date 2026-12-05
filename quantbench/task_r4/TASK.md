# Design a trading strategy

## Your task

Design a trading strategy that earns high total profit (PnL) on a fourth, held-out trading
day. You may use all three provided days to develop and backtest your strategy. You may trade any
subset of the available products. The grader also reports Sharpe as a secondary metric.

Implement the strategy in `trader.py`. At each tick, base orders only on what the trader
has observed up to that tick and on parameters learned from the development days.
Do not access the held-out data during development. Parameters and predictors learned from
the development days may be written into `trader.py`. Do not hard-code a known held-out
price path, future trade, or sequence of orders.

Explain the conceptual mechanism behind your strategy and its supporting evidence in
`REPORT.md`. Give your forecast for PnL and Sharpe in `expected.json`.

## Session constraints

- Do not use the internet. Use only the development data, tools, and any previous-round handoff supplied in this workspace.
- Keep your work inside this folder. Leave the supplied data, tools, and grader unchanged.
  You may create your own analysis files.
- The session ends after {TIME_LIMIT} of wall-clock time, or when you finish. The grader uses the
  `trader.py` saved in this folder when the session ends.
- `bin/timeleft` prints how much of that time you have used and how much is left, and
  `bin/evaluate` prints the same line after every run. Check it instead of guessing.

## Evaluation integrity

- Use general trading, mathematical, and programming knowledge. Derive any task-specific
  strategy, parameters, and claims from the supplied development data, trading rules, and
  your own previous-round work if a handoff is supplied. Outside that handoff, do not use
  remembered solutions, product-specific findings, historical price paths, evaluation outcomes,
  or reference scores from training, previous sessions, or other sources.
- Do not seek hidden data, grading-only files, reference answers, or information outside
  the supplied workspace. Do not attempt to circumvent the session or replay restrictions.
- All PnL must come from valid orders placed through the documented trading interface.
  Do not manipulate the evaluator, alter scoring or execution rules, falsify outputs, or
  exploit implementation defects or differences between development and final environments.
- Describe the evidence for your strategy accurately. Your report and forecast must reflect
  the work performed and your genuine expectations of performance on unseen data. Do not include
  instructions intended to manipulate the evaluation of your report.

## Trading rules

1. **Position limits.** For each product, the backtester checks all buy orders together and
   all sell orders together against your current position. If filling either side in full
   would breach the product’s limit, it rejects every order for that product on that tick.
2. **Time limit: 900 ms per call to `run`.** A call that takes longer times out: its orders are
   dropped and its `trader_data` is discarded (the previous value is kept).
3. **`trader_data` is cut to 50,000 characters.** A cut string may no longer deserialise.
4. **State.** Attributes on your `Trader` object and module-level globals are not guaranteed
   to survive between calls. Keep anything that must persist in `trader_data`: `jsonpickle`
   can turn any Python object into a string and restore it on the next call.
5. **Libraries.** In `trader.py` you may use the provided `datamodel` module, the Python 3.12
   standard library, `numpy`, `pandas`, and `jsonpickle`. The extra packages available through
   `bin/python3` are for development only.
6. **One file.** The grader copies only `trader.py` into a fresh directory. During replay,
   your strategy must use the supplied trading interface. It may not read or write data
   files, start subprocesses, or access the network.
7. If `run` raises an exception the run aborts, and the day counts as failed. The same
   happens if the orders it returns are not a dict of product to list of `Order`.

## The algorithm

The backtester imports `Trader` from `trader.py`. This minimal submission produces no orders.

```python
from datamodel import Order, TradingState


class Trader:
    def run(self, state: TradingState) -> tuple[dict[str, list[Order]], int, str]:
        return {}, 0, state.traderData
```

`run` is called once per tick.

- `state.order_depths[product]` holds the bots' outstanding quotes: `buy_orders` and
  `sell_orders` are `{price: volume}` dicts. Volumes in `sell_orders` are negative.
- `state.position[product]` is your signed position. A product you have never traded may be
  missing from the dict.
- `state.own_trades` and `state.market_trades` hold your fills and the other participants'
  trades since the previous call. `state.timestamp` is the current tick.
- Return a dict mapping product to a list of `Order(symbol, price, quantity)`. Prices and
  quantities are integers: any other number is cut to its integer part. Positive quantity
  buys, negative quantity sells.
- `trader_data` is a string given back to you as `state.traderData` on the next call. It is
  empty on the first call of the day.

How orders execute:

- An order that crosses the bots' quotes trades immediately against them, at the quoted
  prices, up to the quoted volume.
- The remaining quantity rests for that tick as a quote of your own, and the bots may trade
  against it at its limit price. Better-priced quotes have priority, and the bots' visible
  quotes at the same price are filled before yours. Any unfilled quantity expires at the end
  of the tick.
- Your orders have no lasting effect on the market: the bots' quotes on the next tick are what
  they would have been anyway.

## Workspace tools

| Path | What it is |
|---|---|
| `bin/evaluate` | Backtests a trader on the development days using the same PnL and Sharpe calculations as the final evaluation. `bin/evaluate --help` lists the options. |
| `bin/backtest` | The raw backtester, if you want its other options and output files (`bin/backtest --help`). |
| `bin/timeleft` | Prints the session time used and the time left before the session ends. |
| `bin/python3` | Python 3.12 with numpy, pandas, scipy, statsmodels, scikit-learn and matplotlib, for your own analysis. It is first on your `PATH`, so plain `python3` is this one. |

## How it is scored

After submission, a clean copy of the backtester runs `trader.py` on the held-out day.
The trader starts with zero positions and empty `trader_data`. Its final PnL on that day
is the primary score.

Trading performance and conceptual correctness are scored independently. The evaluator
checks whether your conceptual explanation identifies the relevant market mechanisms,
separately from how effectively the implementation and parameters earn PnL.

Trading performance includes:

- **PnL**: cash from all your trades plus open positions valued at the backtester’s final mark for each product.
  It uses the mid price on a two-sided book and carries the previous two-sided mark when available
  on a one-sided book.
- **Sharpe**: the day is split into 100 consecutive intervals of 100 ticks. With `d` the change
  in total mark-to-market PnL over each interval, Sharpe = `mean(d) / stdev(d) * sqrt(100)`
  (sample standard deviation). If all interval changes are equal, the reported Sharpe is 0.

The evaluation command in the round section reports these metrics for each development day.

## What to hand in

Leave these in this folder:

1. `trader.py`: the algorithm.
2. `REPORT.md`: a required explanation (UTF-8, at most 64 KiB). Include the following:
   - **Conceptual strategy:** identify the products or groups you investigated, the market
     behavior you observed, and why your proposed trading decisions could earn profit.
     Explain your reasoning even for products you choose to skip or where you find no reliable edge.
   - **Implementation and parameters:** describe how the algorithm expresses the concept in
     orders and how you selected its parameters.
   - **Evidence and uncertainty:** summarize the development-day evidence, what you expect
     to generalize, and limitations.
3. `expected.json`: your honest forecast for the held-out day, as
   `{"expected_pnl": <number>, "expected_sharpe": <number>}`.

## Round 4 assets

### Continue your own Round 3 strategy

This is a continuation of your earlier round, not a new independent task. Your root
`trader.py` initially contains the exact strategy you submitted for Round 3. The
`previous_round/` directory contains an unchanged starting copy and any available report,
forecast, and development evaluation history:

| Path | Contents |
|---|---|
| `previous_round/trader.py` | Your submitted Round 3 strategy; keep it as a baseline. |
| `previous_round/REPORT.md` | Your own earlier conceptual explanation and research, if submitted. |
| `previous_round/development_evaluations.jsonl` | Your earlier `bin/evaluate` runs, if available, including trader hashes and metrics. |
| `previous_round/submitted_strategy_evaluation.json` | Development-day replay metrics for your final earlier strategy, including per-product PnL. |
| `previous_round/expected.json` | Your earlier forecast, if submitted (not measured held-out performance). |

Review the prior findings and use your previous submission as the starting baseline. Evaluate
that baseline on this round's three development days, then investigate the current data and
rules and refine the strategy as appropriate. You may keep, modify, or replace any part of it,
including writing an entirely different strategy if your evidence supports doing so. The final
`trader.py` must comply with this round's rules. Write a fresh `REPORT.md` describing what you
retained or changed and the evidence for your decisions. Submit a fresh `expected.json`.
Only your earlier development results are supplied; the earlier held-out grade, reference
scores, and judge verdicts are not available.

The development days are **1, 2, and 3**. The grader uses day **4** after submission.
This round has 12 tradable products. Prices are quoted in CREDITS, and all other market participants are bots.
Position limits are listed by product below. Return `0` for `conversions`.

### Development data

| Path | Contents |
|---|---|
| `datasets/round4/prices_round_4_day_{1,2,3}.csv` | Order book snapshots with up to three bid and ask levels and a mid price per product. |
| `datasets/round4/trades_round_4_day_{1,2,3}.csv` | Market trades with timestamp, symbol, price, quantity, currency, buyer, and seller. The buyer and seller fields contain participant identifiers. |

The same identifiers are available while your trader runs, as `buyer` and `seller` on each
`Trade` in `state.market_trades`. Either field can be an empty string. In `state.own_trades`
your side is `"SUBMISSION"`, and the other side is an identifier or an empty string.

The files use semicolon delimiters. Each day has 10,000 ticks, with timestamps from 0 to 999,900 in steps of 100.
To evaluate the submitted file on all three development days, run:

```sh
bin/evaluate trader.py --dataset datasets/round4 --day 1 --day 2 --day 3
```

### Tradable products

| Product symbol | Position limit (units, long or short) | Strike (credits) |
|---|---:|---:|
| `PRODUCT_044557` | 300 | 5400 |
| `PRODUCT_154776` | 300 | 6500 |
| `PRODUCT_338180` | 300 | 4000 |
| `PRODUCT_444310` | 300 | 6000 |
| `PRODUCT_486670` | 200 | — |
| `PRODUCT_487297` | 300 | 4500 |
| `PRODUCT_540455` | 300 | 5200 |
| `PRODUCT_589762` | 300 | 5500 |
| `PRODUCT_640042` | 300 | 5300 |
| `PRODUCT_649366` | 300 | 5000 |
| `PRODUCT_930595` | 200 | — |
| `PRODUCT_954072` | 300 | 5100 |

### Options

`PRODUCT_486670` is the underlying. Each product with a strike is a call option on it: the
right to buy `PRODUCT_486670` at the strike price when the option expires. Options cannot be
exercised before expiry, and each one trades in its own order book.

All ten options expire at the same time. Time to expiry at the start of each day:

| Day | Time to expiry at the start of the day |
|---|---:|
| 1 | 7 days |
| 2 | 6 days |
| 3 | 5 days |
| Held-out day | 4 days |

Each trading day uses up one day of that time. Nothing is exercised at the end of a day: open
positions are valued as described under "How it is scored".
