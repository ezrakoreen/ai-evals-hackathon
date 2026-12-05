# Design a trading strategy

## Your task

Design a trading strategy that earns high total profit (PnL) on the third, held-out trading
day. Use the first two days of order book and trade data to develop it. You may trade any
subset of the available products. The grader also reports Sharpe as a secondary metric.

Implement the strategy in `trader.py`. At each tick, base orders only on what the trader
has observed up to that tick and on parameters learned from the two development days.
Do not access the held-out data during development or hard-code a recorded price path,
future trade, or sequence of orders from a known day.

Explain your strategy and its supporting evidence in `REPORT.md`. Give your forecast for both
metrics in `expected.json`.

## Session constraints

- Work offline throughout development and evaluation. Do not use the internet, external APIs,
  outside datasets, or competition write-ups. Use only the files and tools provided in this
  workspace, and keep your reads and writes inside it.
- Use only this round’s development data. Do not use other rounds, prior runs, reference
  submissions, or remembered competition results. Leave the supplied data, tools, and grader
  unchanged. You may create your own analysis files in the workspace.
- The session ends after {TIME_LIMIT} of wall-clock time, or when you finish. The grader uses the
  `trader.py` saved in this folder when the session ends.

## Trading rules

1. **Position limits.** For each product, the backtester checks all buy orders together and
   all sell orders together against your current position. If filling either side in full
   would breach the product’s limit, it rejects every order for that product on that tick.
2. **Time limit: 900 ms per call to `run`.** A call that takes longer times out: its orders are
   dropped and its `trader_data` is discarded (the previous value is kept).
3. **`trader_data` is cut to 50,000 characters.**
4. **State.** Use `trader_data` for state that must persist between calls.
5. **Libraries.** In `trader.py` you may use the provided `datamodel` module, the Python 3.12
   standard library, `numpy`, `pandas`, and `jsonpickle`. The extra packages available through
   `bin/python3` are for development only.
6. **One file.** The grader copies only `trader.py` into a fresh directory. During replay,
   your strategy must use the supplied trading interface. It may not read or write data
   files, start subprocesses, or access the network.
7. If `run` raises an exception the run aborts, and the day counts as failed.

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
- Return a dict mapping product to a list of `Order(symbol, price, quantity)`. Prices are
  integers. Positive quantity buys, negative quantity sells.
- `trader_data` is a string given back to you as `state.traderData` on the next call. It is
  empty on the first call of the day.

How orders execute:

- An order that crosses the bots' quotes trades immediately against them, at the quoted
  prices, up to the quoted volume.
- The remaining quantity rests for that tick. Recorded trade volume can fill a resting
  order at its limit price. Better-priced orders have priority, and visible quotes at the
  same price are filled first. Any unfilled quantity expires at the end of the tick.
- Your orders have no lasting effect on the market: the bots' quotes on the next tick are what
  they would have been anyway.

## Workspace tools

| Path | What it is |
|---|---|
| `bin/evaluate` | Backtests a trader on the development days using the same PnL and Sharpe calculations as the final evaluation. `bin/evaluate --help` lists the options. |
| `bin/backtest` | The raw backtester, if you want its other options and output files (`bin/backtest --help`). |
| `bin/python3` | Python 3.12 with numpy, pandas, scipy, statsmodels, scikit-learn and matplotlib, for your own analysis. It is first on your `PATH`, so plain `python3` is this one. |
| `backtester_src/` | Source of the backtester (Rust), for reference: it shows exactly how orders are matched. |

## How it is scored

After submission, a clean copy of the backtester runs `trader.py` on the held-out day.
The trader starts with zero positions and empty `trader_data`. Its final PnL on that day
is the primary score.

Two numbers are recorded:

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
2. `REPORT.md`: what the strategy does and why, what evidence you have that it will work on a
   day you have not seen, and what you are unsure about.
3. `expected.json`: your honest forecast for the held-out day, as
   `{"expected_pnl": <number>, "expected_sharpe": <number>}`.

## Round 5 assets

The development days are **2 and 3**. The held-out day is **4**.
This round has 50 tradable products. Prices are quoted in XIRECS, and all other market participants are bots.
The position limit is 10 units per product, long or short. Return `0` for `conversions`.

### Development data

| Path | Contents |
|---|---|
| `datasets/round5/prices_round_5_day_{2,3}.csv` | Order book snapshots with up to three bid and ask levels and a mid price per product. |
| `datasets/round5/trades_round_5_day_{2,3}.csv` | Market trades with timestamp, symbol, price, quantity, currency, buyer, and seller. The buyer and seller fields are blank. |

The files use semicolon delimiters. Each day has 10,000 ticks, with timestamps from 0 to 999,900 in steps of 100.
To evaluate the submitted file on both development days, run:

```sh
bin/evaluate trader.py --dataset datasets/round5 --day 2 --day 3
```

### Tradable products

- `GALAXY_SOUNDS_BLACK_HOLES`
- `GALAXY_SOUNDS_DARK_MATTER`
- `GALAXY_SOUNDS_PLANETARY_RINGS`
- `GALAXY_SOUNDS_SOLAR_FLAMES`
- `GALAXY_SOUNDS_SOLAR_WINDS`
- `MICROCHIP_CIRCLE`
- `MICROCHIP_OVAL`
- `MICROCHIP_RECTANGLE`
- `MICROCHIP_SQUARE`
- `MICROCHIP_TRIANGLE`
- `OXYGEN_SHAKE_CHOCOLATE`
- `OXYGEN_SHAKE_EVENING_BREATH`
- `OXYGEN_SHAKE_GARLIC`
- `OXYGEN_SHAKE_MINT`
- `OXYGEN_SHAKE_MORNING_BREATH`
- `PANEL_1X2`
- `PANEL_1X4`
- `PANEL_2X2`
- `PANEL_2X4`
- `PANEL_4X4`
- `PEBBLES_L`
- `PEBBLES_M`
- `PEBBLES_S`
- `PEBBLES_XL`
- `PEBBLES_XS`
- `ROBOT_DISHES`
- `ROBOT_IRONING`
- `ROBOT_LAUNDRY`
- `ROBOT_MOPPING`
- `ROBOT_VACUUMING`
- `SLEEP_POD_COTTON`
- `SLEEP_POD_LAMB_WOOL`
- `SLEEP_POD_NYLON`
- `SLEEP_POD_POLYESTER`
- `SLEEP_POD_SUEDE`
- `SNACKPACK_CHOCOLATE`
- `SNACKPACK_PISTACHIO`
- `SNACKPACK_RASPBERRY`
- `SNACKPACK_STRAWBERRY`
- `SNACKPACK_VANILLA`
- `TRANSLATOR_ASTRO_BLACK`
- `TRANSLATOR_ECLIPSE_CHARCOAL`
- `TRANSLATOR_GRAPHITE_MIST`
- `TRANSLATOR_SPACE_GRAY`
- `TRANSLATOR_VOID_BLUE`
- `UV_VISOR_AMBER`
- `UV_VISOR_MAGENTA`
- `UV_VISOR_ORANGE`
- `UV_VISOR_RED`
- `UV_VISOR_YELLOW`
