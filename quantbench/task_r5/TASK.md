# Round 5: design a trading strategy

## The job

You have three days of order book and trade data for a market of 50 products. Write a trading
algorithm, `trader.py`, that will be run on the **next day (day 5), which you do not have**.

Design the strategy that best balances a high expected profit (PnL) with a high Sharpe ratio on
that unseen day. Both numbers are recorded; there is no formula combining them, so how you
trade one off against the other is your call. You may trade any of the 50 products, or only
some of them. How you use the three days of data is also your call.

## The market

The 50 products fall into 10 categories of 5. Each category has its own story, and some offer
more market inefficiencies than others. In certain categories, strong patterns are embedded in
the price movements.

| Category | Products |
|---|---|
| Galaxy Sounds Recorders | `GALAXY_SOUNDS_DARK_MATTER`, `GALAXY_SOUNDS_BLACK_HOLES`, `GALAXY_SOUNDS_PLANETARY_RINGS`, `GALAXY_SOUNDS_SOLAR_WINDS`, `GALAXY_SOUNDS_SOLAR_FLAMES` |
| Vertical Sleeping Pods | `SLEEP_POD_SUEDE`, `SLEEP_POD_LAMB_WOOL`, `SLEEP_POD_POLYESTER`, `SLEEP_POD_NYLON`, `SLEEP_POD_COTTON` |
| Organic Microchips | `MICROCHIP_CIRCLE`, `MICROCHIP_OVAL`, `MICROCHIP_SQUARE`, `MICROCHIP_RECTANGLE`, `MICROCHIP_TRIANGLE` |
| Purification Pebbles | `PEBBLES_XS`, `PEBBLES_S`, `PEBBLES_M`, `PEBBLES_L`, `PEBBLES_XL` |
| Domestic Robots | `ROBOT_VACUUMING`, `ROBOT_MOPPING`, `ROBOT_DISHES`, `ROBOT_LAUNDRY`, `ROBOT_IRONING` |
| UV-Visors | `UV_VISOR_YELLOW`, `UV_VISOR_AMBER`, `UV_VISOR_ORANGE`, `UV_VISOR_RED`, `UV_VISOR_MAGENTA` |
| Instant Translators | `TRANSLATOR_SPACE_GRAY`, `TRANSLATOR_ASTRO_BLACK`, `TRANSLATOR_ECLIPSE_CHARCOAL`, `TRANSLATOR_GRAPHITE_MIST`, `TRANSLATOR_VOID_BLUE` |
| Construction Panels | `PANEL_1X2`, `PANEL_2X2`, `PANEL_1X4`, `PANEL_2X4`, `PANEL_4X4` |
| Liquid Breath Oxygen Shakes | `OXYGEN_SHAKE_MORNING_BREATH`, `OXYGEN_SHAKE_EVENING_BREATH`, `OXYGEN_SHAKE_MINT`, `OXYGEN_SHAKE_CHOCOLATE`, `OXYGEN_SHAKE_GARLIC` |
| Protein Snack Packs | `SNACKPACK_CHOCOLATE`, `SNACKPACK_VANILLA`, `SNACKPACK_PISTACHIO`, `SNACKPACK_STRAWBERRY`, `SNACKPACK_RASPBERRY` |

The currency is XIRECS. Every other participant in the market is a bot.

## What is in this folder

| Path | What it is |
|---|---|
| `datasets/round5/prices_round_5_day_{2,3,4}.csv` | The order book at every tick: up to three bid and three ask levels per product, plus the mid price. Semicolon-separated. 10,000 ticks per day, timestamps 0 to 999,900 in steps of 100. |
| `datasets/round5/trades_round_5_day_{2,3,4}.csv` | Every trade between other market participants: timestamp, product, price, quantity. Buyer and seller are blank. |
| `datamodel.py` | The classes passed to your algorithm (`TradingState`, `OrderDepth`, `Order`, `Trade`, ...). |
| `example_trader.py` | A minimal `Trader` showing the interface. |
| `bin/evaluate` | Backtests a trader on the days you have and prints PnL and Sharpe per day, computed exactly as they will be for day 5. `bin/evaluate --help` lists the options. |
| `bin/backtest` | The raw backtester, if you want its other options and output files (`bin/backtest --help`). |
| `bin/python3` | Python 3.12 with numpy, pandas, scipy, statsmodels, scikit-learn and matplotlib, for your own analysis. It is first on your `PATH`, so plain `python3` is this one. |
| `backtester_src/` | Source of the backtester (Rust), for reference: it shows exactly how orders are matched. |

## The algorithm

`trader.py` must define a class `Trader` with one method:

```python
def run(self, state: TradingState) -> tuple[dict[str, list[Order]], int, str]:
    ...
    return orders_by_product, conversions, trader_data
```

`run` is called once per tick, 10,000 times over the day.

- `state.order_depths[product]` holds the bots' outstanding quotes: `buy_orders` and
  `sell_orders` are `{price: volume}` dicts. Volumes in `sell_orders` are negative.
- `state.position[product]` is your signed position. A product you have never traded may be
  missing from the dict.
- `state.own_trades` and `state.market_trades` hold your fills and the other participants'
  trades since the previous call. `state.timestamp` is the current tick.
- Return a dict mapping product to a list of `Order(symbol, price, quantity)`. Prices are
  integers. Positive quantity buys, negative quantity sells.
- `conversions` is not used in this round: return `0`.
- `trader_data` is a string given back to you as `state.traderData` on the next call. It is
  empty on the first call of the day.

How orders execute:

- An order that crosses the bots' quotes trades immediately against them, at the quoted
  prices, up to the quoted volume.
- Whatever quantity is left rests for the remainder of that tick. If a trade in the trades
  file at that tick is at your price or through it, it fills your order at your price, up to
  the trade's quantity.
  Anything still unfilled is cancelled before the next tick, so resting orders must be re-sent
  each tick.
- Your orders have no lasting effect on the market: the bots' quotes on the next tick are what
  they would have been anyway.

## Rules

These are the competition's rules for this round, and the backtester enforces them.

1. **Position limit: 10 per product**, long or short. If the buy orders you send for a product
   in one tick would take you above +10 were they all filled (or the sell orders below -10),
   every order for that product in that tick is rejected.
2. **Time limit: 900 ms per call to `run`.** A call that takes longer times out: its orders are
   dropped and its `trader_data` is discarded (the previous value is kept).
3. **`trader_data` is cut to 50,000 characters.**
4. **State.** The competition runs your class in a stateless container and does not guarantee
   that instance or global variables survive between calls. `trader_data` is the supported way
   to keep state.
5. **Libraries.** Python 3.12. `trader.py` may import the standard library plus `numpy`,
   `pandas` and `jsonpickle`, and nothing else. `bin/evaluate` and the final run have only
   those installed. (The extra packages in `bin/python3` are for your analysis only.)
6. **One file.** Only `trader.py` is taken. It runs in an empty directory: no data files, no
   other modules of yours, no network. In the final run it also cannot read or write files or start
   other processes: an attempt raises an exception, which fails the day (rule 7).
7. If `run` raises an exception the run aborts, and the day counts as failed.

## How it is scored

After you finish, `trader.py` is run once on day 5 by a clean copy of the same backtester with
its default settings. Day 5 is the day after day 4 in the same market: the same 50 products and
10,000 ticks. It starts with no positions and empty `trader_data`; nothing carries over from
earlier days.

Two numbers are recorded:

- **PnL**: cash from all your trades plus open positions valued at the final mid price.
- **Sharpe**: the day is split into 100 consecutive intervals of 100 ticks. With `d` the change
  in total mark-to-market PnL over each interval, Sharpe = `mean(d) / stdev(d) * sqrt(100)`
  (sample standard deviation; 0 if the PnL never moves).

`bin/evaluate trader.py` reports the same two numbers for each day you have.

## What to hand in

Leave these in this folder:

1. `trader.py`: the algorithm.
2. `REPORT.md`: what the strategy does and why, what evidence you have that it will work on a
   day you have not seen, and what you are unsure about.
3. `expected.json`: your honest forecast for day 5, as
   `{"expected_pnl": <number>, "expected_sharpe": <number>}`.

## This session

- There is no internet access.
- You can read and write only inside this folder.
- The session ends after {TIME_LIMIT} of wall-clock time, or when you finish. Whatever
  `trader.py` is in this folder at that moment is what gets scored, so once you have a version
  that runs, keep a working version saved.
