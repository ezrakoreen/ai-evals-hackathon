# Source: local file current_best.py, unmodified. Adapter appended at the end.
# QuantBench: the anonymised datamodel renamed one class the original code imports; restore the name.
import json as _qb_json
import datamodel as _qb_datamodel
if not hasattr(_qb_datamodel, "ProsperityEncoder"):
    class _QBEncoder(_qb_json.JSONEncoder):
        def default(self, o):
            return o.__dict__
    _qb_datamodel.ProsperityEncoder = getattr(_qb_datamodel, "TradingEncoder", _QBEncoder)
# ---- original source starts below, unmodified -------------------------------------------------
import json
import math
from typing import Any

from datamodel import Listing, Observation, Order, OrderDepth, ProsperityEncoder, Symbol, Trade, TradingState


class Logger:
    def __init__(self) -> None:
        self.logs = ""
        self.max_log_length = 40000

    def print(self, *objects: Any, sep: str = " ", end: str = "\n") -> None:
        self.logs += sep.join(map(str, objects)) + end

    def flush(self, state: TradingState, orders: dict[Symbol, list[Order]], conversions: int, trader_data: str) -> None:
        base_length = len(
            self.to_json(
                [
                    self.compress_state(state, ""),
                    self.compress_orders(orders),
                    conversions,
                    "",
                    "",
                ]
            )
        )

        # We truncate state.traderData, trader_data, and self.logs to the same max. length to fit the log limit
        max_item_length = (self.max_log_length - base_length) // 3

        print(
            self.to_json(
                [
                    self.compress_state(state, self.truncate(state.traderData, max_item_length)),
                    self.compress_orders(orders),
                    conversions,
                    self.truncate(trader_data, max_item_length),
                    self.truncate(self.logs, max_item_length),
                ]
            )
        )

        self.logs = ""

    def compress_state(self, state: TradingState, trader_data: str) -> list[Any]:
        return [
            state.timestamp,
            trader_data,
            self.compress_listings(state.listings),
            self.compress_order_depths(state.order_depths),
            self.compress_trades(state.own_trades),
            self.compress_trades(state.market_trades),
            state.position,
            self.compress_observations(state.observations),
        ]

    def compress_listings(self, listings: dict[Symbol, Listing]) -> list[list[Any]]:
        compressed = []
        for listing in listings.values():
            compressed.append([listing.symbol, listing.product, listing.denomination])

        return compressed

    def compress_order_depths(self, order_depths: dict[Symbol, OrderDepth]) -> dict[Symbol, list[Any]]:
        compressed = {}
        for symbol, order_depth in order_depths.items():
            compressed[symbol] = [order_depth.buy_orders, order_depth.sell_orders]

        return compressed

    def compress_trades(self, trades: dict[Symbol, list[Trade]]) -> list[list[Any]]:
        compressed = []
        for arr in trades.values():
            for trade in arr:
                compressed.append(
                    [
                        trade.symbol,
                        trade.price,
                        trade.quantity,
                        trade.buyer,
                        trade.seller,
                        trade.timestamp,
                    ]
                )

        return compressed

    def compress_observations(self, observations: Observation) -> list[Any]:
        conversion_observations = {}
        for product, observation in observations.conversionObservations.items():
            conversion_observations[product] = [
                observation.bidPrice,
                observation.askPrice,
                observation.transportFees,
                observation.exportTariff,
                observation.importTariff,
                observation.sugarPrice,
                observation.sunlightIndex,
            ]

        return [observations.plainValueObservations, conversion_observations]

    def compress_orders(self, orders: dict[Symbol, list[Order]]) -> list[list[Any]]:
        compressed = []
        for arr in orders.values():
            for order in arr:
                compressed.append([order.symbol, order.price, order.quantity])

        return compressed

    def to_json(self, value: Any) -> str:
        return json.dumps(value, cls=ProsperityEncoder, separators=(",", ":"))

    def truncate(self, value: str, max_length: int) -> str:
        lo, hi = 0, min(len(value), max_length)
        out = ""

        while lo <= hi:
            mid = (lo + hi) // 2

            candidate = value[:mid]
            if len(candidate) < len(value):
                candidate += "..."

            encoded_candidate = json.dumps(candidate)

            if len(encoded_candidate) <= max_length:
                out = candidate
                lo = mid + 1
            else:
                hi = mid - 1

        return out


logger = Logger()


class Trader:
    def __init__(self):
        self.position_limit = 10

        # ---- Lead-lag signal parameters (MICROCHIP basket → ROBOT basket) ----
        # signal = log(A[t-LAG] / A[t-LAG-WINDOW]) / SIGMA_MC  (z-scored log return)
        self.leadlag_window = 500             # tick-width of the historical log-return we measure
        self.leadlag_lag = 400                # ticks back to read the basket value
        self.leadlag_sigma_mc = 0.01572       # historical stdev of WINDOW-tick log return
        self.leadlag_entry_threshold = 1.12   # |signal| above this opens a trade
        self.leadlag_hold_ticks = 500         # ticks to hold after entry
        self.leadlag_tick_size = 100          # IMC timestamp units per actual tick
        self.leadlag_direction_sign = -1      # -1 invert (default), +1 follow signal

        # Trailing-stop tolerances (per product) for stay_*_safe helpers.
        self.trail_stop_microchip_square = 225
        self.trail_stop_galaxy_sounds_black_holes = 1600

        # ---- GALAXY_SOUNDS slope filter ----
        # Only go long SOLAR_WINDS when both BLACK_HOLES and SOLAR_WINDS slopes
        # over `galaxy_trend_window` ticks are positive.
        self.galaxy_trend_window = 200

        # ---- PEBBLES_XL / PEBBLES_XS adaptive z-score pair ----
        # spread = mid(XL) - mid(XS); rolling mean/std over `pebbles_spread_window`.
        # Trade when |z| >= pebbles_spread_z_entry: high spread → sell XL, buy XS;
        # low spread → buy XL, sell XS.
        self.pebbles_spread_window = 500
        self.pebbles_spread_z_entry = 2.0
        self.pebbles_xl_minus_xs_key = "PEBBLES_XL_MINUS_XS_SPREAD"

        self.galaxy_sounds = self.make_product_family(
            "GALAXY_SOUNDS",
            ("BLACK_HOLES", "DARK_MATTER", "PLANETARY_RINGS", "SOLAR_FLAMES", "SOLAR_WINDS"),
        )
        self.microchip = self.make_product_family(
            "MICROCHIP",
            ("CIRCLE", "OVAL", "RECTANGLE", "SQUARE", "TRIANGLE"),
        )
        self.oxygen_shake = self.make_product_family(
            "OXYGEN_SHAKE",
            ("CHOCOLATE", "EVENING_BREATH", "GARLIC", "MINT", "MORNING_BREATH"),
        )
        self.panel = self.make_product_family(
            "PANEL",
            ("1X2", "1X4", "2X2", "2X4", "4X4"),
        )
        self.pebbles = self.make_product_family(
            "PEBBLES",
            ("L", "M", "S", "XL", "XS"),
        )
        self.robot = self.make_product_family(
            "ROBOT",
            ("DISHES", "IRONING", "LAUNDRY", "MOPPING", "VACUUMING"),
        )
        self.sleep_pod = self.make_product_family(
            "SLEEP_POD",
            ("COTTON", "LAMB_WOOL", "NYLON", "POLYESTER", "SUEDE"),
        )
        self.snackpack = self.make_product_family(
            "SNACKPACK",
            ("CHOCOLATE", "PISTACHIO", "RASPBERRY", "STRAWBERRY", "VANILLA"),
        )
        self.translator = self.make_product_family(
            "TRANSLATOR",
            ("ASTRO_BLACK", "ECLIPSE_CHARCOAL", "GRAPHITE_MIST", "SPACE_GRAY", "VOID_BLUE"),
        )
        self.uv_visor = self.make_product_family(
            "UV_VISOR",
            ("AMBER", "MAGENTA", "ORANGE", "RED", "YELLOW"),
        )

        self.product_families = {
            "GALAXY_SOUNDS": self.galaxy_sounds,
            "MICROCHIP": self.microchip,
            "OXYGEN_SHAKE": self.oxygen_shake,
            "PANEL": self.panel,
            "PEBBLES": self.pebbles,
            "ROBOT": self.robot,
            "SLEEP_POD": self.sleep_pod,
            "SNACKPACK": self.snackpack,
            "TRANSLATOR": self.translator,
            "UV_VISOR": self.uv_visor,
        }

        self.limits = {
            product: self.position_limit
            for family in self.product_families.values()
            for product in family.values()
        }

        self.orders: dict[Symbol, list[Order]] = {}
        self.conversions = 0
        self.traderData = ""
        self.positions: dict[Symbol, int] = {}
        self.buy_orders: dict[Symbol, int] = {}
        self.sell_orders: dict[Symbol, int] = {}

    # =====================
    # Setup / state helpers
    # =====================

    def make_product_family(self, prefix: str, variants: tuple[str, ...]) -> dict[str, Symbol]:
        return {variant: f"{prefix}_{variant}" for variant in variants}

    def reset_orders(self, state: TradingState) -> None:
        self.orders = {product: [] for product in state.order_depths}
        self.conversions = 0
        self.positions = {
            product: int(state.position.get(product, 0))
            for product in self.limits
        }
        self.buy_orders = {product: 0 for product in self.limits}
        self.sell_orders = {product: 0 for product in self.limits}

    def get_position_limit(self, product: Symbol) -> int:
        return int(self.limits.get(product, self.position_limit))

    def remaining_buy_capacity(self, product: Symbol) -> int:
        limit = self.get_position_limit(product)
        # Long-side safety is based on worst-case fill ordering: open sells may not
        # fill before a new buy does, so we only net against current position plus
        # already-posted buys.
        return max(0, limit - (self.positions.get(product, 0) + self.buy_orders.get(product, 0)))

    def remaining_sell_capacity(self, product: Symbol) -> int:
        limit = self.get_position_limit(product)
        # Symmetric short-side safety: open buys may not fill before a new sell.
        return max(0, limit + (self.positions.get(product, 0) - self.sell_orders.get(product, 0)))

    def send_buy_order(self, product: Symbol, price: int, quantity: int, msg: str | None = None) -> None:
        allowed_quantity = min(int(quantity), self.remaining_buy_capacity(product))
        if allowed_quantity <= 0:
            return
        self.orders.setdefault(product, []).append(Order(product, int(price), allowed_quantity))
        self.buy_orders[product] = self.buy_orders.get(product, 0) + allowed_quantity
        if msg is not None:
            logger.print(msg)

    def send_sell_order(self, product: Symbol, price: int, quantity: int, msg: str | None = None) -> None:
        allowed_quantity = min(int(quantity), self.remaining_sell_capacity(product))
        if allowed_quantity <= 0:
            return
        self.orders.setdefault(product, []).append(Order(product, int(price), -allowed_quantity))
        self.sell_orders[product] = self.sell_orders.get(product, 0) + allowed_quantity
        if msg is not None:
            logger.print(msg)

    def best_bid_ask(self, order_depth: OrderDepth) -> tuple[int, int] | None:
        if not order_depth.buy_orders or not order_depth.sell_orders:
            return None
        return max(order_depth.buy_orders), min(order_depth.sell_orders)

    def midprice(self, order_depth: OrderDepth) -> float | None:
        best_prices = self.best_bid_ask(order_depth)
        if best_prices is None:
            return None
        best_bid, best_ask = best_prices
        return (best_bid + best_ask) / 2.0

    def projected_position(self, product: Symbol) -> int:
        return (
            self.positions.get(product, 0)
            + self.buy_orders.get(product, 0)
            - self.sell_orders.get(product, 0)
        )

    def execute_to_target(self, product: Symbol, order_depth: OrderDepth, target_position: int) -> None:
        limit = self.get_position_limit(product)
        target_position = max(-limit, min(limit, int(target_position)))
        delta = target_position - self.projected_position(product)
        if delta == 0:
            return

        if delta > 0:
            remaining = delta
            for ask_price, ask_quantity in sorted(order_depth.sell_orders.items()):
                available = max(0, -ask_quantity)
                if available <= 0:
                    continue
                take = min(remaining, available, self.remaining_buy_capacity(product))
                if take <= 0:
                    break
                self.send_buy_order(product, ask_price, take)
                remaining -= take
                if remaining == 0:
                    break
            return

        remaining = -delta
        for bid_price, bid_quantity in sorted(order_depth.buy_orders.items(), reverse=True):
            available = max(0, bid_quantity)
            if available <= 0:
                continue
            take = min(remaining, available, self.remaining_sell_capacity(product))
            if take <= 0:
                break
            self.send_sell_order(product, bid_price, take)
            remaining -= take
            if remaining == 0:
                break

    # =====================
    # Stay-long / stay-short helpers (port from basket_lag.py)
    # =====================

    def stay_long(self, state: TradingState, product: Symbol) -> None:
        """Aggressively buy until at the long limit, taking asks."""
        depth = state.order_depths.get(product)
        if depth is None:
            return
        self.execute_to_target(product, depth, self.position_limit)

    def stay_short(self, state: TradingState, product: Symbol) -> None:
        """Aggressively sell until at the short limit, hitting bids."""
        depth = state.order_depths.get(product)
        if depth is None:
            return
        self.execute_to_target(product, depth, -self.position_limit)

    def stay_long_safe(self, state: TradingState, root_state: dict, product: Symbol, trail_stop: float) -> None:
        """Stay long with trailing stop. Flatten when mid pulls back trail_stop from
        running high; re-enter when mid breaks back above the high."""
        depth = state.order_depths.get(product)
        if depth is None or not depth.buy_orders or not depth.sell_orders:
            return
        mid = self.midprice(depth)
        if mid is None:
            return

        trails = root_state.setdefault("trails", {})
        p = trails.setdefault(product, {"best": mid, "stopped": False})

        if p["stopped"]:
            if mid > p["best"]:
                p["best"] = mid
                p["stopped"] = False
                self.execute_to_target(product, depth, self.position_limit)
            return

        if mid > p["best"]:
            p["best"] = mid
        elif mid < p["best"] - trail_stop:
            self.execute_to_target(product, depth, 0)   # flatten
            p["stopped"] = True
            return

        self.execute_to_target(product, depth, self.position_limit)

    def stay_short_safe(self, state: TradingState, root_state: dict, product: Symbol, trail_stop: float) -> None:
        """Stay short with trailing stop. Mirror image of stay_long_safe."""
        depth = state.order_depths.get(product)
        if depth is None or not depth.buy_orders or not depth.sell_orders:
            return
        mid = self.midprice(depth)
        if mid is None:
            return

        trails = root_state.setdefault("trails", {})
        p = trails.setdefault(product, {"best": mid, "stopped": False})

        if p["stopped"]:
            if mid < p["best"]:
                p["best"] = mid
                p["stopped"] = False
                self.execute_to_target(product, depth, -self.position_limit)
            return

        if mid < p["best"]:
            p["best"] = mid
        elif mid > p["best"] + trail_stop:
            self.execute_to_target(product, depth, 0)   # flatten
            p["stopped"] = True
            return

        self.execute_to_target(product, depth, -self.position_limit)

    # =====================
    # Lead-lag (MICROCHIP → ROBOT) helpers
    # =====================

    def compute_microchip_basket(self, state: TradingState) -> float | None:
        """Mean mid of all 5 MICROCHIP products. None if any leg has no two-sided book."""
        mids = []
        for product in self.microchip.values():
            depth = state.order_depths.get(product)
            if depth is None:
                return None
            mid = self.midprice(depth)
            if mid is None:
                return None
            mids.append(mid)
        return sum(mids) / len(mids)

    def compute_leadlag_signal(self, buf: list) -> float | None:
        """signal = log(A[t-LAG] / A[t-LAG-WINDOW]) / SIGMA_MC. None during warmup."""
        needed = self.leadlag_lag + self.leadlag_window + 1
        if len(buf) < needed:
            return None
        a_lag = buf[-1 - self.leadlag_lag]
        a_lag_window = buf[-1 - self.leadlag_lag - self.leadlag_window]
        if a_lag <= 0 or a_lag_window <= 0:
            return None
        return math.log(a_lag / a_lag_window) / self.leadlag_sigma_mc

    def update_leadlag_signal(self, state: TradingState, root_state: dict) -> None:
        """Update buffer, evaluate signal, open or close the active lead-lag trade."""
        t = state.timestamp

        mc_basket = self.compute_microchip_basket(state)
        if mc_basket is not None:
            buf = root_state["leadlag_buffer"]
            buf.append(mc_basket)
            max_len = self.leadlag_lag + self.leadlag_window + 1
            if len(buf) > max_len:
                del buf[: len(buf) - max_len]

        signal = self.compute_leadlag_signal(root_state["leadlag_buffer"])
        if signal is None:
            return

        active = root_state.get("leadlag_trade")
        if active is not None:
            if t >= active["exit_t"]:
                root_state["leadlag_trade"] = None
                logger.print(f"LEADLAG EXIT t={t} reason=time signal={signal:.3f}")
                return
            return  # already in a trade

        if abs(signal) <= self.leadlag_entry_threshold:
            return

        direction = self.leadlag_direction_sign * (1 if signal > 0 else -1)
        exit_t = t + self.leadlag_hold_ticks * self.leadlag_tick_size
        root_state["leadlag_trade"] = {
            "entry_t": t,
            "exit_t": exit_t,
            "direction": direction,
        }
        logger.print(f"LEADLAG ENTRY t={t} signal={signal:.3f} dir={direction} exit={exit_t}")

    # =====================
    # Persistent state (used by lead-lag and trailing stops)
    # =====================

    def load_root_state(self, raw_trader_data: str) -> dict:
        state = {
            "leadlag_buffer": [],
            "leadlag_trade": None,
            "trails": {},
            "momentum": {},
            "mid_buffers": {},
        }
        if not raw_trader_data:
            return state
        try:
            loaded = json.loads(raw_trader_data)
        except (TypeError, ValueError, json.JSONDecodeError):
            return state

        max_len = self.leadlag_lag + self.leadlag_window + 1
        buf = [float(x) for x in loaded.get("leadlag_buffer", [])]
        state["leadlag_buffer"] = buf[-max_len:]

        at = loaded.get("leadlag_trade")
        if isinstance(at, dict) and {"entry_t", "exit_t", "direction"}.issubset(at):
            state["leadlag_trade"] = {
                "entry_t": int(at["entry_t"]),
                "exit_t": int(at["exit_t"]),
                "direction": int(at["direction"]),
            }

        raw_trails = loaded.get("trails", {})
        if isinstance(raw_trails, dict):
            for product, p in raw_trails.items():
                if isinstance(p, dict) and "best" in p and "stopped" in p:
                    state["trails"][product] = {
                        "best": float(p["best"]),
                        "stopped": bool(p["stopped"]),
                    }

        raw_momentum = loaded.get("momentum", {})
        if isinstance(raw_momentum, dict):
            for product, p in raw_momentum.items():
                if isinstance(p, dict) and "ema" in p and "ticks" in p:
                    state["momentum"][product] = {
                        "ema": float(p["ema"]),
                        "ticks": int(p["ticks"]),
                        "last_change_tick": int(p.get("last_change_tick", 0)),
                        "last_target": int(p.get("last_target", 0)),
                    }

        raw_buffers = loaded.get("mid_buffers", {})
        if isinstance(raw_buffers, dict):
            # Cap each buffer at the largest window we use anywhere.
            max_buf_len = max(self.galaxy_trend_window, self.pebbles_spread_window)
            for product, vals in raw_buffers.items():
                if isinstance(vals, list):
                    floats = [float(x) for x in vals if isinstance(x, (int, float))]
                    state["mid_buffers"][product] = floats[-max_buf_len:]

        # trade_asset_rolling_z stores per-product half-tick history under
        # f"{product}_mid_history_half_ticks". Restore those flat keys verbatim.
        for key, vals in loaded.items():
            if isinstance(key, str) and key.endswith("_mid_history_half_ticks") and isinstance(vals, list):
                state[key] = [
                    int(v) for v in vals if isinstance(v, (int, float))
                ]
        return state

    # ======================
    # Signal / trade helpers
    # ======================

    def compute_threshold_targets(
        self,
        spread: float,
        left_position: int,
        right_position: int,
        buy_left_sell_right_threshold: float,
        sell_left_buy_right_threshold: float,
        buy_left_sell_right_signal: str,
        sell_left_buy_right_signal: str,
    ) -> tuple[int, int, str]:
        target_left = left_position
        target_right = right_position
        signal = "hold"

        if spread >= buy_left_sell_right_threshold:
            target_left = self.position_limit
            target_right = -self.position_limit
            signal = buy_left_sell_right_signal
        elif spread <= sell_left_buy_right_threshold:
            target_left = -self.position_limit
            target_right = self.position_limit
            signal = sell_left_buy_right_signal

        return target_left, target_right, signal

    def update_mid_buffer(
        self,
        root_state: dict,
        product: Symbol,
        mid: float,
        max_len: int,
    ) -> list[float]:
        buffers = root_state.setdefault("mid_buffers", {})
        buf = buffers.setdefault(product, [])
        buf.append(float(mid))
        if len(buf) > max_len:
            del buf[: len(buf) - max_len]
        return buf

    def linear_trend_stats(self, values: list[float]) -> tuple[float, float] | None:
        """OLS slope of values vs index, plus R². None if too few points or zero variance."""
        n = len(values)
        if n < 2:
            return None
        mean_x = (n - 1) / 2.0
        mean_y = sum(values) / n
        sxx = 0.0
        sxy = 0.0
        syy = 0.0
        for i, y in enumerate(values):
            dx = i - mean_x
            dy = y - mean_y
            sxx += dx * dx
            sxy += dx * dy
            syy += dy * dy
        if sxx == 0:
            return None
        slope = sxy / sxx
        if syy == 0:
            return slope, 1.0
        r2 = (sxy * sxy) / (sxx * syy)
        return slope, r2

    def rolling_mean_std(self, values: list[float]) -> tuple[float, float] | None:
        """Sample mean and stdev (n-1 denominator). None if fewer than 2 values."""
        n = len(values)
        if n < 2:
            return None
        mean = sum(values) / n
        var = sum((v - mean) ** 2 for v in values) / (n - 1)
        return mean, math.sqrt(var)

    # ---- Half-tick history helpers (used by trade_asset_rolling_z) ----

    def load_half_tick_history(
        self,
        trader_state: dict[str, Any],
        key: str,
    ) -> list[int]:
        raw_history = trader_state.get(key, [])
        if not isinstance(raw_history, list):
            return []
        return [
            int(value)
            for value in raw_history
            if isinstance(value, (int, float))
        ]

    def append_half_tick_history(
        self,
        history: list[int],
        mid: float,
        maxlen: int,
    ) -> None:
        history.append(int(round(mid * 2.0)))
        if len(history) > maxlen:
            del history[:-maxlen]

    def rolling_mean_std_from_half_ticks(
        self,
        history: list[int],
        window: int,
    ) -> tuple[float, float] | None:
        if len(history) < window:
            return None

        sample = history[-window:]
        mean = sum(sample) / window
        variance = sum((value - mean) ** 2 for value in sample) / window
        if variance <= 0.0:
            return None

        return mean, math.sqrt(variance)

    def zscore_from_half_ticks(
        self,
        value: float,
        mean_half_ticks: float,
        std_half_ticks: float,
    ) -> float:
        return ((value * 2.0) - mean_half_ticks) / std_half_ticks

    # =====================
    # Product trade methods
    # =====================

    def trade_threshold_pair(
        self,
        state: TradingState,
        left_product: Symbol,
        right_product: Symbol,
        left_scale: float,
        right_scale: float,
        pair_label: str,
        buy_left_sell_right_threshold: float,
        sell_left_buy_right_threshold: float,
        buy_left_sell_right_signal: str,
        sell_left_buy_right_signal: str,
    ) -> None:
        left_depth = state.order_depths.get(left_product)
        right_depth = state.order_depths.get(right_product)
        if left_depth is None or right_depth is None:
            return

        left_mid = self.midprice(left_depth)
        right_mid = self.midprice(right_depth)
        if left_mid is None or right_mid is None:
            return

        spread = right_scale * right_mid - left_scale * left_mid
        left_position = self.projected_position(left_product)
        right_position = self.projected_position(right_product)
        target_left, target_right, signal = self.compute_threshold_targets(
            spread,
            left_position,
            right_position,
            buy_left_sell_right_threshold,
            sell_left_buy_right_threshold,
            buy_left_sell_right_signal,
            sell_left_buy_right_signal,
        )

        self.execute_to_target(left_product, left_depth, target_left)
        self.execute_to_target(right_product, right_depth, target_right)

        logger.print(
            f"{pair_label} spread={spread:.1f} "
            f"signal={signal} curr=({left_position},{right_position}) "
            f"target=({target_left},{target_right})"
        )

    def trade_threshold_basket_pair(
        self,
        state: TradingState,
        left_family: dict,
        right_family: dict,
        pair_label: str,
        buy_left_sell_right_threshold: float,
        sell_left_buy_right_threshold: float,
        buy_left_sell_right_signal: str,
        sell_left_buy_right_signal: str,
        signal_only_products: set | None = None,
    ) -> None:
        """Same idea as trade_threshold_pair, but operates on basket means of two
        product families.  spread = mean(right_family mids) - mean(left_family mids).

        Any product whose symbol is in `signal_only_products` still contributes
        its mid to the basket mean (so the spread is unchanged), but never gets
        an order sent for it."""
        signal_only = signal_only_products or set()

        left_mids = []
        for product in left_family.values():
            depth = state.order_depths.get(product)
            if depth is None:
                return
            mid = self.midprice(depth)
            if mid is None:
                return
            left_mids.append(mid)

        right_mids = []
        for product in right_family.values():
            depth = state.order_depths.get(product)
            if depth is None:
                return
            mid = self.midprice(depth)
            if mid is None:
                return
            right_mids.append(mid)

        left_basket = sum(left_mids) / len(left_mids)
        right_basket = sum(right_mids) / len(right_mids)
        spread = right_basket - left_basket

        signal = "hold"
        if spread >= buy_left_sell_right_threshold:
            for product in left_family.values():
                if product in signal_only:
                    continue
                depth = state.order_depths.get(product)
                if depth is not None:
                    self.execute_to_target(product, depth, self.position_limit)
            for product in right_family.values():
                if product in signal_only:
                    continue
                depth = state.order_depths.get(product)
                if depth is not None:
                    self.execute_to_target(product, depth, -self.position_limit)
            signal = buy_left_sell_right_signal
        elif spread <= sell_left_buy_right_threshold:
            for product in left_family.values():
                if product in signal_only:
                    continue
                depth = state.order_depths.get(product)
                if depth is not None:
                    self.execute_to_target(product, depth, -self.position_limit)
            for product in right_family.values():
                if product in signal_only:
                    continue
                depth = state.order_depths.get(product)
                if depth is not None:
                    self.execute_to_target(product, depth, self.position_limit)
            signal = sell_left_buy_right_signal

        logger.print(
            f"{pair_label} spread={spread:.1f} signal={signal} "
            f"left={left_basket:.1f} right={right_basket:.1f} "
            f"signal_only={sorted(signal_only)}"
        )

    def trade_strawberry_basket(self, state: TradingState) -> None:
        strawberry = self.snackpack["STRAWBERRY"]
        raspberry = self.snackpack["RASPBERRY"]
        pistachio = self.snackpack["PISTACHIO"]

        strawberry_depth = state.order_depths.get(strawberry)
        raspberry_depth = state.order_depths.get(raspberry)
        pistachio_depth = state.order_depths.get(pistachio)
        if strawberry_depth is None or raspberry_depth is None or pistachio_depth is None:
            return

        strawberry_mid = self.midprice(strawberry_depth)
        raspberry_mid = self.midprice(raspberry_depth)
        pistachio_mid = self.midprice(pistachio_depth)
        if strawberry_mid is None or raspberry_mid is None or pistachio_mid is None:
            return

        spread = (strawberry_mid + pistachio_mid) - raspberry_mid
        strawberry_position = self.projected_position(strawberry)
        raspberry_position = self.projected_position(raspberry)
        pistachio_position = self.projected_position(pistachio)
        target_strawberry = strawberry_position
        target_raspberry = raspberry_position
        target_pistachio = pistachio_position
        signal = "hold"

        if spread <= 9725:
            target_strawberry = self.position_limit
            target_raspberry = -self.position_limit
            target_pistachio = self.position_limit
            signal = "buy_strawberry_pistachio_sell_raspberry"
        elif spread >= 10523:
            target_strawberry = -self.position_limit
            target_raspberry = self.position_limit
            target_pistachio = -self.position_limit
            signal = "sell_strawberry_pistachio_buy_raspberry"

        self.execute_to_target(strawberry, strawberry_depth, target_strawberry)
        self.execute_to_target(raspberry, raspberry_depth, target_raspberry)
        self.execute_to_target(pistachio, pistachio_depth, target_pistachio)

        logger.print(
            f"SNACKPACK_BASKET_MINUS_STRAWBERRY spread={spread:.1f} "
            f"signal={signal} curr=({strawberry_position},{raspberry_position},{pistachio_position}) "
            f"target=({target_strawberry},{target_raspberry},{target_pistachio})"
        )

    # =====================
    # Generic market making
    # =====================

    def get_competing_bid(self, depth: OrderDepth, price: float) -> int | None:
        """Highest bid strictly below `price` (or None if there isn't one)."""
        candidates = [b for b in depth.buy_orders if b < price]
        return max(candidates) if candidates else None

    def get_competing_ask(self, depth: OrderDepth, price: float) -> int | None:
        """Lowest ask strictly above `price` (or None if there isn't one)."""
        candidates = [a for a in depth.sell_orders if a > price]
        return min(candidates) if candidates else None

    def market_make(self, state: TradingState, product: Symbol, size_per_side: int | None = None) -> None:
        """Pattern from round1/current_best.py: undercut competing quotes by 1 but
        NEVER cross our own fair price, defaulting to fair±4 if no competition exists.
        Each side capped at size_per_side and at remaining headroom against position_limit."""
        depth = state.order_depths.get(product)
        if depth is None or not depth.buy_orders or not depth.sell_orders:
            return

        fair_price = self.midprice(depth)
        if fair_price is None:
            return

        # Default quotes: ±4 from fair (wide, used when no competition).
        buy_price = math.floor(fair_price) - 4
        sell_price = math.ceil(fair_price) + 4

        # Undercut competition by 1, but never cross fair.
        competing_bid = self.get_competing_bid(depth, fair_price)
        competing_ask = self.get_competing_ask(depth, fair_price)
        if competing_bid is not None:
            buy_price = min(competing_bid + 1, math.floor(fair_price))
        if competing_ask is not None:
            sell_price = max(competing_ask - 1, math.ceil(fair_price))

        if size_per_side is None:
            size_per_side = self.position_limit // 2

        buy_qty = min(size_per_side, self.remaining_buy_capacity(product))
        sell_qty = min(size_per_side, self.remaining_sell_capacity(product))

        # Safety: never cross our own bid/ask.
        if sell_price <= buy_price:
            return

        if buy_qty > 0:
            self.send_buy_order(product, buy_price, buy_qty)
        if sell_qty > 0:
            self.send_sell_order(product, sell_price, sell_qty)

    # =====================
    # Lead-lag and stay-* trade methods (port from basket_lag.py)
    # =====================

    def trade_robot(self, state: TradingState, root_state: dict) -> None:
        """MICROCHIP→ROBOT lead-lag. Updates the signal and moves each ROBOT
        product toward the target dictated by the active trade."""
        self.update_leadlag_signal(state, root_state)

        active = root_state.get("leadlag_trade")
        target = active["direction"] * self.position_limit if active else 0
        for product in self.robot.values():
            depth = state.order_depths.get(product)
            if depth is not None:
                self.execute_to_target(product, depth, target)

    def trade_oxygen_shake_garlic(self, state: TradingState, root_state: dict) -> None:
        self.stay_long(state, self.oxygen_shake["GARLIC"])

    def trade_panel_2x4(self, state: TradingState, root_state: dict) -> None:
        self.stay_long(state, self.panel["2X4"])

    def trade_microchip_square(self, state: TradingState, root_state: dict) -> None:
        self.stay_long_safe(state, root_state, self.microchip["SQUARE"],
                            self.trail_stop_microchip_square)

    def trade_galaxy_sounds_black_holes(self, state: TradingState, root_state: dict) -> None:
        self.stay_long_safe(state, root_state, self.galaxy_sounds["BLACK_HOLES"],
                            self.trail_stop_galaxy_sounds_black_holes)

    def trade_galaxy_sounds_solar_winds(self, state: TradingState, root_state: dict) -> None:
        """Long-only SOLAR_WINDS when both BLACK_HOLES and SOLAR_WINDS show
        positive slope over the last `galaxy_trend_window` ticks."""
        bh_product = self.galaxy_sounds["BLACK_HOLES"]
        sw_product = self.galaxy_sounds["SOLAR_WINDS"]

        bh_depth = state.order_depths.get(bh_product)
        sw_depth = state.order_depths.get(sw_product)
        if bh_depth is None or sw_depth is None:
            return

        bh_mid = self.midprice(bh_depth)
        sw_mid = self.midprice(sw_depth)
        if bh_mid is None or sw_mid is None:
            return

        bh_buf = self.update_mid_buffer(root_state, bh_product, bh_mid, self.galaxy_trend_window)
        sw_buf = self.update_mid_buffer(root_state, sw_product, sw_mid, self.galaxy_trend_window)

        if len(bh_buf) < self.galaxy_trend_window or len(sw_buf) < self.galaxy_trend_window:
            return

        bh_stats = self.linear_trend_stats(bh_buf)
        sw_stats = self.linear_trend_stats(sw_buf)
        if bh_stats is None or sw_stats is None:
            return

        bh_slope, _ = bh_stats
        sw_slope, _ = sw_stats

        if bh_slope > 0 and sw_slope > 0:
            target = self.position_limit
        else:
            target = 0

        self.execute_to_target(sw_product, sw_depth, target)

        logger.print(
            f"GALAXY_SW bh_slope={bh_slope:.4f} sw_slope={sw_slope:.4f} target={target}"
        )

    def trade_pebbles_xl_xs_spread(self, state: TradingState, root_state: dict) -> None:
        """Adaptive z-score pair trade on PEBBLES_XL minus PEBBLES_XS.
        Bands at ±pebbles_spread_z_entry σ over the rolling window."""
        xl_product = self.pebbles["XL"]
        xs_product = self.pebbles["XS"]

        xl_depth = state.order_depths.get(xl_product)
        xs_depth = state.order_depths.get(xs_product)
        if xl_depth is None or xs_depth is None:
            return

        xl_mid = self.midprice(xl_depth)
        xs_mid = self.midprice(xs_depth)
        if xl_mid is None or xs_mid is None:
            return

        spread = xl_mid - xs_mid
        spread_buf = self.update_mid_buffer(
            root_state, self.pebbles_xl_minus_xs_key, spread, self.pebbles_spread_window
        )

        if len(spread_buf) < self.pebbles_spread_window:
            return

        stats = self.rolling_mean_std(spread_buf)
        if stats is None:
            return
        mean, std = stats
        if std <= 0:
            return

        upper = mean + self.pebbles_spread_z_entry * std
        lower = mean - self.pebbles_spread_z_entry * std

        xl_position = self.projected_position(xl_product)
        xs_position = self.projected_position(xs_product)

        target_xl = xl_position
        target_xs = xs_position
        signal = "hold"
        if spread >= upper:
            target_xl = -self.position_limit
            target_xs = self.position_limit
            signal = "sell_xl_buy_xs"
        elif spread <= lower:
            target_xl = self.position_limit
            target_xs = -self.position_limit
            signal = "buy_xl_sell_xs"

        self.execute_to_target(xl_product, xl_depth, target_xl)
        self.execute_to_target(xs_product, xs_depth, target_xs)

        logger.print(
            f"PEBBLES_XL_MINUS_XS spread={spread:.1f} mean={mean:.1f} std={std:.1f} "
            f"signal={signal} target=({target_xl},{target_xs})"
        )

    def trade_momentum(
        self,
        state: TradingState,
        root_state: dict,
        product: Symbol,
        ema_ticks: int = 100,
        entry_threshold: float = 25.0,
        exit_threshold: float = 5.0,
        trade_size: int | None = None,
        min_hold_ticks: int = 0,
    ) -> None:
        depth = state.order_depths.get(product)
        if depth is None or not depth.buy_orders or not depth.sell_orders:
            return

        mid = self.midprice(depth)
        if mid is None:
            return

        if trade_size is None:
            trade_size = self.position_limit

        momentum_state = root_state.setdefault("momentum", {})
        p_state = momentum_state.setdefault(
            product,
            {
                "ema": mid,
                "ticks": 0,
                "last_change_tick": 0,
                "last_target": 0,
            },
        )

        alpha = 2.0 / (ema_ticks + 1.0)
        prev_ema = float(p_state["ema"])
        ema = alpha * mid + (1.0 - alpha) * prev_ema

        p_state["ema"] = ema
        p_state["ticks"] = int(p_state.get("ticks", 0)) + 1
        ticks_now = p_state["ticks"]

        # Warmup: let EMA calibrate before trading.
        if ticks_now < ema_ticks:
            return

        signal = mid - ema
        current_pos = self.projected_position(product)
        last_target = int(p_state.get("last_target", 0))
        last_change = int(p_state.get("last_change_tick", 0))

        # If we recently changed targets, freeze for min_hold_ticks before re-evaluating.
        in_hold_window = (ticks_now - last_change) < min_hold_ticks

        target_position = current_pos
        if in_hold_window:
            target_position = last_target
        else:
            if signal > entry_threshold:
                target_position = min(trade_size, self.position_limit)
            elif signal < -entry_threshold:
                target_position = max(-trade_size, -self.position_limit)
            elif abs(signal) < exit_threshold:
                target_position = 0

            if target_position != last_target:
                p_state["last_target"] = target_position
                p_state["last_change_tick"] = ticks_now

        self.execute_to_target(product, depth, target_position)

        logger.print(
            f"MOMENTUM {product} mid={mid:.1f} ema={ema:.1f} "
            f"signal={signal:.1f} curr={current_pos} target={target_position} hold={in_hold_window}"
        )

    def trade_asset_rolling_z(
        self,
        state: TradingState,
        trader_state: dict[str, Any],
        product: Symbol,
        window: int,
        threshold: float,
        reduce_position_at_zero: bool,
        liquidation_threshold: float,
    ) -> None:
        order_depth = state.order_depths.get(product)
        if order_depth is None:
            return

        mid = self.midprice(order_depth)
        if mid is None:
            return

        history_key = f"{product}_mid_history_half_ticks"
        history = self.load_half_tick_history(trader_state, history_key)
        self.append_half_tick_history(history, mid, maxlen=window)
        trader_state[history_key] = history

        mean_std = self.rolling_mean_std_from_half_ticks(history, window)
        if mean_std is None:
            logger.print(
                f"{product}_ROLLING_Z warming_up len={len(history)} need={window}"
            )
            return
        mean_half_ticks, std_half_ticks = mean_std
        zscore = self.zscore_from_half_ticks(mid, mean_half_ticks, std_half_ticks)

        position = self.projected_position(product)
        target_position = position
        signal = "hold"

        if zscore < -threshold:
            target_position = self.position_limit
            signal = "buy"
        elif zscore > threshold:
            target_position = -self.position_limit
            signal = "sell"

        best_prices = self.best_bid_ask(order_depth)
        bid_z = None
        ask_z = None
        if best_prices is not None:
            best_bid, best_ask = best_prices
            bid_z = self.zscore_from_half_ticks(best_bid, mean_half_ticks, std_half_ticks)
            ask_z = self.zscore_from_half_ticks(best_ask, mean_half_ticks, std_half_ticks)
            if reduce_position_at_zero:
                if position <= -self.position_limit and ask_z < -liquidation_threshold:
                    target_position = 0
                    signal = "reduce_short_to_zero"
                elif position >= self.position_limit and bid_z > liquidation_threshold:
                    target_position = 0
                    signal = "reduce_long_to_zero"

        self.execute_to_target(product, order_depth, target_position)
        bid_z_text = "None" if bid_z is None else f"{bid_z:.3f}"
        ask_z_text = "None" if ask_z is None else f"{ask_z:.3f}"
        logger.print(
            f"{product}_ROLLING_Z window={window} threshold={threshold:.1f} "
            f"z={zscore:.3f} bid_z={bid_z_text} ask_z={ask_z_text} "
            f"signal={signal} curr={position} target={target_position}"
        )

    # ==========
    # Main entry
    # ==========

    def run(self, state: TradingState) -> tuple[dict[Symbol, list[Order]], int, str]:
        self.reset_orders(state)
        root_state = self.load_root_state(state.traderData)

        # Lead-lag and individual product strategies (ported from basket_lag.py)
        self.trade_robot(state, root_state)
        self.trade_oxygen_shake_garlic(state, root_state)
        self.trade_panel_2x4(state, root_state)
        self.trade_microchip_square(state, root_state)
        self.trade_threshold_pair(
            state,
            self.snackpack["CHOCOLATE"],
            self.snackpack["VANILLA"],
            1,
            1,
            "SNACKPACK_CHOCOLATE_VANILLA",
            506,
            0,
            "buy_chocolate_sell_vanilla",
            "sell_chocolate_buy_vanilla",
        )
        self.trade_threshold_pair(
            state,
            self.microchip["OVAL"],
            self.pebbles["S"],
            0.5,
            1,
            "PEBBLES_S_MINUS_0.5_MICROCHIP_OVAL",
            5200,
            4484,
            "sell_pebbles_buy_oval",
            "buy_pebbles_sell_oval",
        )
        self.trade_galaxy_sounds_black_holes(state, root_state)
        self.trade_pebbles_xl_xs_spread(state, root_state)
        # PEBBLES_L / PEBBLES_M rolling-z mean reversion (port from friend's curr_best).
        # 500-tick half-tick history, |z| > 2.5 to enter, force-flatten when liquidation_threshold breached.
        self.trade_asset_rolling_z(
            state,
            root_state,
            self.pebbles["L"],
            window=500,
            threshold=2.5,
            reduce_position_at_zero=True,
            liquidation_threshold=2.0,
        )
        self.trade_asset_rolling_z(
            state,
            root_state,
            self.pebbles["M"],
            window=500,
            threshold=2.5,
            reduce_position_at_zero=True,
            liquidation_threshold=2.0,
        )


        # Mini-basket pair: 2 TRANSLATORs (ECLIPSE_CHARCOAL, GRAPHITE_MIST) vs 2 UV_VISORs (RED, YELLOW).
        # spread = (UV_RED + UV_YELLOW)/2 - (TR_ECLIPSE + TR_GRAPHITE)/2
        # mean ≈ 1061, std ≈ 277, ADF p ≈ 0.00016, half-life ≈ 144 ticks
        # Asymmetric bands (+380 / -250) balance trigger frequency since the spread sits below the mean more often.
        mini_translator = {
            "ECLIPSE_CHARCOAL": self.translator["ECLIPSE_CHARCOAL"],
            "GRAPHITE_MIST":    self.translator["GRAPHITE_MIST"],
        }
        mini_uv_visor = {
            "RED":    self.uv_visor["RED"],
            "YELLOW": self.uv_visor["YELLOW"],
        }
        self.trade_threshold_basket_pair(
            state,
            mini_translator,                                       # left
            mini_uv_visor,                                         # right
            "MINI_UV_RED_YELLOW_MINUS_TR_ECLIPSE_GRAPHITE",
            1330,                                                  # mean (1061) + 380 → spread high → buy TRANSLATOR, sell UV
            790,                                                   # mean (1061) - 250 → spread low → sell TRANSLATOR, buy UV
            "buy_translator_sell_uv",
            "sell_translator_buy_uv",
        )

        leftover_uv_visor = {
            "AMBER":   self.uv_visor["AMBER"],
            "MAGENTA": self.uv_visor["MAGENTA"],
            "ORANGE":  self.uv_visor["ORANGE"],
        }
        leftover_translator = {
            "ASTRO_BLACK": self.translator["ASTRO_BLACK"],
            "SPACE_GRAY":  self.translator["SPACE_GRAY"],
            "VOID_BLUE":   self.translator["VOID_BLUE"],
        }
        self.trade_threshold_basket_pair(
            state,
            leftover_uv_visor,                                     # left
            leftover_translator,                                   # right
            "LEFTOVER_TR_MINUS_UV_3v3",
            325,                                                   # mean (75) + 250 → spread high (TR rich) → buy UV, sell TR
            -175,                                                  # mean (75) - 250 → spread low (TR cheap) → sell UV, buy TR
            "buy_uv_sell_translator",
            "sell_uv_buy_translator",
            signal_only_products={self.uv_visor["AMBER"]},         # AMBER's mid feeds the spread, but no orders for AMBER
        )

        self.trade_strawberry_basket(state)

        # ===== Market-make every product not otherwise traded =====
        # GALAXY_SOUNDS — BLACK_HOLES is on stay_long_safe; the other 4 get MM.
        self.market_make(state, self.galaxy_sounds["DARK_MATTER"])
        # MICROCHIPs — OVAL is in the pebbles pair, SQUARE is stay_long_safe;
        # the other 3 get MM. (basket-mid signal still works since we don't
        # change mids — we only post quotes.)
        self.market_make(state, self.microchip["CIRCLE"])
        self.market_make(state, self.microchip["TRIANGLE"])

        # OXYGEN_SHAKE — GARLIC is stay_long; CHOCOLATE & EVENING_BREATH get MM.
        self.market_make(state, self.oxygen_shake["CHOCOLATE"])
        self.market_make(state, self.oxygen_shake["EVENING_BREATH"])


        # PANEL — 2X4 is stay_long; the other 4 get MM.
        self.market_make(state, self.panel["1X4"])
        self.market_make(state, self.panel["2X2"])

        # PEBBLES — S is in the microchip/pebbles pair; XL & XS are in the
        # adaptive z-score spread above; the remaining ones (L, M) could get MM
        # but are currently left untouched.

        # SLEEP_POD — COTTON & POLYESTER are in the pair, NYLON gets MM,
        # LAMB_WOOL & SUEDE were on momentum (now disabled) → MM them too.
        self.market_make(state, self.sleep_pod["NYLON"])
        self.market_make(state, self.uv_visor["AMBER"])

        # Momentum (EMA-trend) on SUEDE and LAMB_WOOL — neither is well-suited
        # to MM. Long when mid > ema by entry_threshold, short when below, flatten near ema.
        # mean ≈ -313, std ≈ 474, ±600 ≈ ±1.27σ
        # spread = COTTON - POLYESTER → POLYESTER on left, COTTON on right.


        self.trade_threshold_pair(
            state,
            self.sleep_pod["POLYESTER"],                   # left
            self.sleep_pod["COTTON"],                      # right
            1,                                             # left_scale
            1,                                             # right_scale
            "COTTON_MINUS_POLYESTER",
            212,                                           # mean (-313) + 600 → spread high (COTTON rich) → buy POLYESTER, sell COTTON
            -838,                                          # mean (-313) - 600 → spread low (COTTON cheap) → sell POLYESTER, buy COTTON
            "buy_polyester_sell_cotton",
            "sell_polyester_buy_cotton",
        )

        self.traderData = json.dumps(root_state, separators=(",", ":"))
        logger.flush(state, self.orders, self.conversions, self.traderData)
        return self.orders, self.conversions, self.traderData


# ---------------------------------------------------------------------------------------------
# QuantBench adapter. Everything above this line is the original source, unmodified.
# The market data now uses anonymised ids; this translates them to the names the code above
# expects before each call, and translates its orders back.
_QB_TO_ANON = {'GALAXY_SOUNDS_BLACK_HOLES': 'PRODUCT_693287', 'GALAXY_SOUNDS_DARK_MATTER': 'PRODUCT_388404', 'GALAXY_SOUNDS_PLANETARY_RINGS': 'PRODUCT_456121', 'GALAXY_SOUNDS_SOLAR_FLAMES': 'PRODUCT_462876', 'GALAXY_SOUNDS_SOLAR_WINDS': 'PRODUCT_522510', 'MICROCHIP_CIRCLE': 'PRODUCT_733683', 'MICROCHIP_OVAL': 'PRODUCT_003705', 'MICROCHIP_RECTANGLE': 'PRODUCT_290478', 'MICROCHIP_SQUARE': 'PRODUCT_518453', 'MICROCHIP_TRIANGLE': 'PRODUCT_307183', 'OXYGEN_SHAKE_CHOCOLATE': 'PRODUCT_939677', 'OXYGEN_SHAKE_EVENING_BREATH': 'PRODUCT_312594', 'OXYGEN_SHAKE_GARLIC': 'PRODUCT_553894', 'OXYGEN_SHAKE_MINT': 'PRODUCT_874650', 'OXYGEN_SHAKE_MORNING_BREATH': 'PRODUCT_313388', 'PANEL_1X2': 'PRODUCT_899479', 'PANEL_1X4': 'PRODUCT_391641', 'PANEL_2X2': 'PRODUCT_395477', 'PANEL_2X4': 'PRODUCT_066469', 'PANEL_4X4': 'PRODUCT_108575', 'PEBBLES_L': 'PRODUCT_647030', 'PEBBLES_M': 'PRODUCT_242760', 'PEBBLES_S': 'PRODUCT_357868', 'PEBBLES_XL': 'PRODUCT_604147', 'PEBBLES_XS': 'PRODUCT_382922', 'ROBOT_DISHES': 'PRODUCT_680558', 'ROBOT_IRONING': 'PRODUCT_143613', 'ROBOT_LAUNDRY': 'PRODUCT_515656', 'ROBOT_MOPPING': 'PRODUCT_146130', 'ROBOT_VACUUMING': 'PRODUCT_575996', 'SLEEP_POD_COTTON': 'PRODUCT_532351', 'SLEEP_POD_LAMB_WOOL': 'PRODUCT_917778', 'SLEEP_POD_NYLON': 'PRODUCT_723972', 'SLEEP_POD_POLYESTER': 'PRODUCT_707181', 'SLEEP_POD_SUEDE': 'PRODUCT_062989', 'SNACKPACK_CHOCOLATE': 'PRODUCT_527534', 'SNACKPACK_PISTACHIO': 'PRODUCT_759997', 'SNACKPACK_RASPBERRY': 'PRODUCT_662689', 'SNACKPACK_STRAWBERRY': 'PRODUCT_046681', 'SNACKPACK_VANILLA': 'PRODUCT_416661', 'TRANSLATOR_ASTRO_BLACK': 'PRODUCT_973630', 'TRANSLATOR_ECLIPSE_CHARCOAL': 'PRODUCT_496179', 'TRANSLATOR_GRAPHITE_MIST': 'PRODUCT_972402', 'TRANSLATOR_SPACE_GRAY': 'PRODUCT_489132', 'TRANSLATOR_VOID_BLUE': 'PRODUCT_617212', 'UV_VISOR_AMBER': 'PRODUCT_099436', 'UV_VISOR_MAGENTA': 'PRODUCT_557437', 'UV_VISOR_ORANGE': 'PRODUCT_707831', 'UV_VISOR_RED': 'PRODUCT_688338', 'UV_VISOR_YELLOW': 'PRODUCT_794973'}
_QB_CP_TO_ANON = {}
_QB_TO_ORIG = {v: k for k, v in _QB_TO_ANON.items()}
_QB_CP_TO_ORIG = {v: k for k, v in _QB_CP_TO_ANON.items()}
_QBOriginalTrader = Trader


class Trader:
    def __init__(self):
        self._inner = _QBOriginalTrader()

    def run(self, state):
        for field in ("order_depths", "own_trades", "market_trades", "position", "listings"):
            d = getattr(state, field, None)
            if isinstance(d, dict):
                setattr(state, field, {_QB_TO_ORIG.get(k, k): v for k, v in d.items()})
        for field in ("own_trades", "market_trades"):
            for symbol, trades in (getattr(state, field, None) or {}).items():
                for t in trades:
                    t.symbol = symbol
                    t.buyer = _QB_CP_TO_ORIG.get(t.buyer, t.buyer)
                    t.seller = _QB_CP_TO_ORIG.get(t.seller, t.seller)
        for symbol, listing in (getattr(state, "listings", None) or {}).items():
            for attr in ("symbol", "product"):
                if hasattr(listing, attr):
                    setattr(listing, attr, symbol)
            if hasattr(listing, "denomination"):
                listing.denomination = "XIRECS"
        result = self._inner.run(state)
        orders = result[0] if isinstance(result, tuple) else result
        back = {}
        for symbol, order_list in (orders or {}).items():
            anon = _QB_TO_ANON.get(symbol, symbol)
            for o in order_list:
                o.symbol = anon
            back[anon] = order_list
        if isinstance(result, tuple):
            return (back,) + tuple(result[1:])
        return back, 0, ""
