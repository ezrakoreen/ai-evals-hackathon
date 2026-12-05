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
try:
    from datamodel import Listing, Observation, Order, OrderDepth, ProsperityEncoder, Symbol, Trade, TradingState
except ModuleNotFoundError:
    from prosperity3bt.datamodel import Listing, Observation, Order, OrderDepth, ProsperityEncoder, Symbol, Trade, TradingState
from typing import Any
import json
import math
from collections import deque

# =====================
# Logger for visualizer
# =====================

class Logger:
    def __init__(self) -> None:
        self.logs = ""
        self.max_log_length = 3750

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


# =============
# Trading logic
# =============

class Trader:
    VELVET_DERIVATIVE_PRODUCTS = ("VEV_4000", "VEV_4500", "VEV_5000", "VEV_5100", "VEV_5200", "VEV_5300")
    VELVET_DERIVATIVE_FAIR_OFFSETS = {
        "VEV_4000": 4000,
        "VEV_4500": 4500,
        "VEV_5000": 4997,
        "VEV_5100": 5087,
        "VEV_5200": 5206,
        "VEV_5300": 5300,
    }
    
    def __init__(self):
        self.pack_mean_reversion_limit = 192
        self.pack_market_making_limit = 8
        self.velvet_mean_reversion_limit = 196
        self.velvet_market_making_limit = 4
        self.sma_window = 10

        #TODO: UPDATE FOR EVERY NEW PRODUCT
        self.limits = {
            'HYDROGEL_PACK': 200,
            'VELVETFRUIT_EXTRACT': 200
        }

        self.orders = {}
        self.conversions = 0
        self.traderData = "SAMPLE"

        # pack
        self.pack_sell_orders = 0
        self.pack_buy_orders = 0
        self.pack_position = 0
        self.pack_mean_reversion_position = 0
        self.pack_mean_reversion_buy_orders = 0
        self.pack_mean_reversion_sell_orders = 0
        self.pack_market_making_position = 0
        self.pack_market_making_buy_orders = 0
        self.pack_market_making_sell_orders = 0
        self.last_timestamp = None
        self.sma_midprice_history = {}
        self.generic_positions = {}
        self.generic_buy_orders = {}
        self.generic_sell_orders = {}

        # Velvetfruit Extract
        self.velvet_position = 0
        self.velvet_buy_orders = 0
        self.velvet_sell_orders = 0
        self.velvet_mean_reversion_position = 0
        self.velvet_mean_reversion_buy_orders = 0
        self.velvet_mean_reversion_sell_orders = 0
        self.velvet_market_making_position = 0
        self.velvet_market_making_buy_orders = 0
        self.velvet_market_making_sell_orders = 0
        for product in self.VELVET_DERIVATIVE_PRODUCTS:
            prefix = product.lower()
            setattr(self, f"{prefix}_position", 0)
            setattr(self, f"{prefix}_mean_reversion_position", 0)
            setattr(self, f"{prefix}_mean_reversion_buy_orders", 0)
            setattr(self, f"{prefix}_mean_reversion_sell_orders", 0)
            setattr(self, f"{prefix}_market_making_position", 0)
            setattr(self, f"{prefix}_market_making_buy_orders", 0)
            setattr(self, f"{prefix}_market_making_sell_orders", 0)
        # Polynomial fair: fair(T) = alpha + A * sqrt(T)  for VEV_5200, VEV_5300
        self.expiry_day = 8
        self.current_day = 3
        self.VEV_FAIR_COEFFS = {
            "VEV_5200": (73.068493, 8.837264),
            "VEV_5300": (0.000000, 18.349700),
        }
        self.strategy_order_books = self.make_empty_strategy_order_books()

    def make_empty_strategy_order_books(self):
        books = {
            "pack": {"mr_buy": {}, "mr_sell": {}, "mm_buy": {}, "mm_sell": {}},
            "velvet": {"mr_buy": {}, "mr_sell": {}, "mm_buy": {}, "mm_sell": {}},
        }
        for product in self.VELVET_DERIVATIVE_PRODUCTS:
            books[product.lower()] = {"mr_buy": {}, "mr_sell": {}, "mm_buy": {}, "mm_sell": {}}
        return books

    def load_strategy_order_books(self, loaded):
        books = self.make_empty_strategy_order_books()
        raw_books = loaded.get("strategy_order_books", {})
        for prefix, buckets in books.items():
            prefix_raw = raw_books.get(prefix, {})
            for bucket_name in buckets:
                bucket = {}
                for price, quantity in prefix_raw.get(bucket_name, {}).items():
                    qty = int(quantity)
                    if qty > 0:
                        bucket[str(int(price))] = qty
                books[prefix][bucket_name] = bucket
        return books

    def get_strategy_order_bucket(self, order_books, prefix, strategy_name, side):
        return order_books[prefix][f"{strategy_name}_{side}"]

    def load_root_state(self, raw_trader_data: str):
        state = {
            "pack_mean_reversion_position": 0,
            "pack_market_making_position": 0,
            "velvet_mean_reversion_position": 0,
            "velvet_market_making_position": 0,
            "last_submission_timestamp": -1,
        }
        for product in self.VELVET_DERIVATIVE_PRODUCTS:
            prefix = product.lower()
            state[f"{prefix}_mean_reversion_position"] = 0
            state[f"{prefix}_market_making_position"] = 0
        state["strategy_order_books"] = self.make_empty_strategy_order_books()

        if not raw_trader_data or raw_trader_data == "SAMPLE":
            return state

        try:
            loaded = json.loads(raw_trader_data)
        except (TypeError, ValueError, json.JSONDecodeError):
            return state

        state["pack_mean_reversion_position"] = int(loaded.get("pack_mean_reversion_position", 0))
        state["pack_market_making_position"] = int(loaded.get("pack_market_making_position", 0))
        state["velvet_mean_reversion_position"] = int(loaded.get("velvet_mean_reversion_position", 0))
        state["velvet_market_making_position"] = int(loaded.get("velvet_market_making_position", 0))
        state["last_submission_timestamp"] = int(loaded.get("last_submission_timestamp", -1))
        for product in self.VELVET_DERIVATIVE_PRODUCTS:
            prefix = product.lower()
            state[f"{prefix}_mean_reversion_position"] = int(loaded.get(f"{prefix}_mean_reversion_position", 0))
            state[f"{prefix}_market_making_position"] = int(loaded.get(f"{prefix}_market_making_position", 0))
        state["strategy_order_books"] = self.load_strategy_order_books(loaded)
        return state

    # define easier sell and buy order functions
    def send_sell_order(self, product, price, quantity, msg=None, strategy_prefix=None, strategy_name=None):
        self.orders[product].append(Order(product, price, quantity))
        if strategy_prefix is not None and strategy_name is not None:
            bucket = self.get_strategy_order_bucket(self.strategy_order_books, strategy_prefix, strategy_name, "sell")
            price_key = str(int(price))
            bucket[price_key] = bucket.get(price_key, 0) + abs(int(quantity))
        if msg is not None:
            logger.print(msg)

    def send_buy_order(self, product, price, quantity, msg=None, strategy_prefix=None, strategy_name=None):
        self.orders[product].append(Order(product, int(price), quantity))
        if strategy_prefix is not None and strategy_name is not None:
            bucket = self.get_strategy_order_bucket(self.strategy_order_books, strategy_prefix, strategy_name, "buy")
            price_key = str(int(price))
            bucket[price_key] = bucket.get(price_key, 0) + abs(int(quantity))
        if msg is not None:
            logger.print(msg)

    # TODO: UPDATE FOR EVERY NEW PRODUCT
    def get_product_pos(self, state, product):
        if product == 'HYDROGEL_PACK':
            pos = state.position.get('HYDROGEL_PACK', 0)
        elif product == 'VELVETFRUIT_EXTRACT':
            pos = state.position.get('VELVETFRUIT_EXTRACT', 0)
        elif product.startswith('VEV_'):
            pos = state.position.get(product, 0)
        else:
            raise ValueError(f"Unknown product: {product}")

        return pos

    def get_order_tracking_attrs(self, product, position_attr=None, buy_attr=None, sell_attr=None):
        if position_attr is not None and buy_attr is not None and sell_attr is not None:
            return position_attr, buy_attr, sell_attr

        if product == 'VELVETFRUIT_EXTRACT':
            return 'velvet_position', 'velvet_buy_orders', 'velvet_sell_orders'
        if product == 'HYDROGEL_PACK':
            return 'pack_position', 'pack_buy_orders', 'pack_sell_orders'

        raise ValueError(f"Unknown product: {product}")

    def get_projected_position(self, product, position_attr=None, buy_attr=None, sell_attr=None):
        position_attr, buy_attr, sell_attr = self.get_order_tracking_attrs(
            product,
            position_attr=position_attr,
            buy_attr=buy_attr,
            sell_attr=sell_attr,
        )
        return getattr(self, position_attr) + getattr(self, buy_attr) - getattr(self, sell_attr)

    def is_other_round3_product(self, product):
        return product.startswith('VEV_') and product not in self.VELVET_DERIVATIVE_PRODUCTS

    def get_generic_limit(self, product):
        if product == 'VELVETFRUIT_EXTRACT':
            return 200
        if product.startswith('VEV_'):
            return 300
        return self.limits.get(product, 100)

    def get_generic_projected_position(self, product):
        return (
            self.generic_positions.get(product, 0)
            + self.generic_buy_orders.get(product, 0)
            - self.generic_sell_orders.get(product, 0)
        )

    def get_directional_capacity(self, projected_position, quantity_limit, side):
        if side == "buy":
            if projected_position < 0:
                return -projected_position
            return max(0, quantity_limit - projected_position)
        if side == "sell":
            if projected_position > 0:
                return projected_position
            return max(0, quantity_limit + projected_position)
        raise ValueError(f"Unknown side: {side}")

    def normalize_strategy_positions(self, mr_position, mm_position, mr_limit, mm_limit):
        # Keep the MM sleeve strictly inside its band first; any overflow is absorbed by MR.
        if mm_position > mm_limit:
            mr_position += mm_position - mm_limit
            mm_position = mm_limit
        elif mm_position < -mm_limit:
            mr_position += mm_position + mm_limit
            mm_position = -mm_limit

        mr_position = max(-mr_limit, min(mr_limit, mr_position))
        return mr_position, mm_position

    def consume_attributed_fill(self, bucket, price_key, fill_quantity):
        matched = min(fill_quantity, bucket.get(price_key, 0))
        if matched <= 0:
            return 0
        remaining = bucket[price_key] - matched
        if remaining > 0:
            bucket[price_key] = remaining
        else:
            bucket.pop(price_key, None)
        return matched

    def apply_strategy_fills(self, trades, submission_timestamp, mr_position, mm_position, mr_buy_orders, mr_sell_orders, mm_buy_orders, mm_sell_orders, mr_limit, mm_limit):
        for trade in trades:
            if submission_timestamp >= 0 and int(trade.timestamp) != submission_timestamp:
                continue
            fill_quantity = int(trade.quantity)
            if fill_quantity <= 0:
                continue
            price_key = str(int(trade.price))

            if trade.buyer == "SUBMISSION":
                mm_fill = self.consume_attributed_fill(mm_buy_orders, price_key, fill_quantity)
                mm_position += mm_fill
                fill_quantity -= mm_fill

                mr_fill = self.consume_attributed_fill(mr_buy_orders, price_key, fill_quantity)
                mr_position += mr_fill

            elif trade.seller == "SUBMISSION":
                mm_fill = self.consume_attributed_fill(mm_sell_orders, price_key, fill_quantity)
                mm_position -= mm_fill
                fill_quantity -= mm_fill

                mr_fill = self.consume_attributed_fill(mr_sell_orders, price_key, fill_quantity)
                mr_position -= mr_fill

        mr_position, mm_position = self.normalize_strategy_positions(
            mr_position,
            mm_position,
            mr_limit,
            mm_limit,
        )
        return mr_position, mm_position

    def get_mm_quote_prices(self, order_depth, fair_price):
        best_bid = max(order_depth.buy_orders) if len(order_depth.buy_orders) != 0 else None
        best_ask = min(order_depth.sell_orders) if len(order_depth.sell_orders) != 0 else None

        if best_ask is None or best_bid is None:
            buy_anchor = math.floor(fair_price) - 2
            sell_anchor = math.ceil(fair_price) + 2
            return buy_anchor, sell_anchor

        if best_bid + 1 < best_ask:
            return best_bid + 1, best_ask - 1

        return best_bid, best_ask

    def update_sma_history(self, product, order_depth):
        if len(order_depth.buy_orders) == 0 or len(order_depth.sell_orders) == 0:
            return

        history = self.sma_midprice_history.get(product)
        if history is None:
            history = deque(maxlen=self.sma_window)
            self.sma_midprice_history[product] = history

        history.append(self.midprice_best(order_depth.sell_orders, order_depth.buy_orders))

    def get_sma_fair_price(self, product):
        history = self.sma_midprice_history.get(product)
        if history is None or len(history) == 0:
            return None
        return sum(history) / len(history)

    def allocate_pack_strategy_positions(self, pack_position):
        mm_position = max(
            -self.pack_market_making_limit,
            min(self.pack_market_making_limit, pack_position),
        )
        mr_position = pack_position - mm_position
        return mr_position, mm_position

    def allocate_velvet_strategy_positions(self, velvet_position):
        mm_position = max(
            -self.velvet_market_making_limit,
            min(self.velvet_market_making_limit, velvet_position),
        )
        mr_position = velvet_position - mm_position
        return mr_position, mm_position

    def reconcile_pack_strategy_positions(self, root_state, pack_position):
        mm_position = max(
            -self.pack_market_making_limit,
            min(self.pack_market_making_limit, int(root_state.get("pack_market_making_position", 0))),
        )
        mr_position = max(
            -self.pack_mean_reversion_limit,
            min(self.pack_mean_reversion_limit, int(root_state.get("pack_mean_reversion_position", 0))),
        )

        delta = pack_position - (mr_position + mm_position)
        if delta != 0:
            adjusted_mr = max(
                -self.pack_mean_reversion_limit,
                min(self.pack_mean_reversion_limit, mr_position + delta),
            )
            delta -= adjusted_mr - mr_position
            mr_position = adjusted_mr

        if delta != 0:
            adjusted_mm = max(
                -self.pack_market_making_limit,
                min(self.pack_market_making_limit, mm_position + delta),
            )
            delta -= adjusted_mm - mm_position
            mm_position = adjusted_mm

        if delta != 0:
            mr_position, mm_position = self.allocate_pack_strategy_positions(pack_position)

        return mr_position, mm_position

    def reconcile_velvet_strategy_positions(self, root_state, velvet_position):
        mm_position = max(
            -self.velvet_market_making_limit,
            min(self.velvet_market_making_limit, int(root_state.get("velvet_market_making_position", 0))),
        )
        mr_position = max(
            -self.velvet_mean_reversion_limit,
            min(self.velvet_mean_reversion_limit, int(root_state.get("velvet_mean_reversion_position", 0))),
        )

        delta = velvet_position - (mr_position + mm_position)
        if delta != 0:
            adjusted_mr = max(
                -self.velvet_mean_reversion_limit,
                min(self.velvet_mean_reversion_limit, mr_position + delta),
            )
            delta -= adjusted_mr - mr_position
            mr_position = adjusted_mr

        if delta != 0:
            adjusted_mm = max(
                -self.velvet_market_making_limit,
                min(self.velvet_market_making_limit, mm_position + delta),
            )
            delta -= adjusted_mm - mm_position
            mm_position = adjusted_mm

        if delta != 0:
            mr_position, mm_position = self.allocate_velvet_strategy_positions(velvet_position)

        return mr_position, mm_position

    def get_velvet_style_attr_names(self, prefix):
        return {
            "mr_position": f"{prefix}_mean_reversion_position",
            "mr_buy": f"{prefix}_mean_reversion_buy_orders",
            "mr_sell": f"{prefix}_mean_reversion_sell_orders",
            "mm_position": f"{prefix}_market_making_position",
            "mm_buy": f"{prefix}_market_making_buy_orders",
            "mm_sell": f"{prefix}_market_making_sell_orders",
        }

    def reconcile_velvet_style_strategy_positions(self, root_state, product_position, prefix):
        attrs = self.get_velvet_style_attr_names(prefix)
        mm_position = max(
            -self.velvet_market_making_limit,
            min(self.velvet_market_making_limit, int(root_state.get(attrs["mm_position"], 0))),
        )
        mr_position = max(
            -self.velvet_mean_reversion_limit,
            min(self.velvet_mean_reversion_limit, int(root_state.get(attrs["mr_position"], 0))),
        )

        delta = product_position - (mr_position + mm_position)
        if delta != 0:
            adjusted_mr = max(
                -self.velvet_mean_reversion_limit,
                min(self.velvet_mean_reversion_limit, mr_position + delta),
            )
            delta -= adjusted_mr - mr_position
            mr_position = adjusted_mr

        if delta != 0:
            adjusted_mm = max(
                -self.velvet_market_making_limit,
                min(self.velvet_market_making_limit, mm_position + delta),
            )
            delta -= adjusted_mm - mm_position
            mm_position = adjusted_mm

        if delta != 0:
            mm_position = max(
                -self.velvet_market_making_limit,
                min(self.velvet_market_making_limit, product_position),
            )
            mr_position = product_position - mm_position
            mr_position = max(
                -self.velvet_mean_reversion_limit,
                min(self.velvet_mean_reversion_limit, mr_position),
            )

        return mr_position, mm_position

    def apply_pack_fills(self, state, root_state):
        mr_position = int(root_state.get("pack_mean_reversion_position", 0))
        mm_position = int(root_state.get("pack_market_making_position", 0))
        order_books = root_state["strategy_order_books"]["pack"]
        mr_position, mm_position = self.apply_strategy_fills(
            state.own_trades.get('HYDROGEL_PACK', []),
            int(root_state.get("last_submission_timestamp", -1)),
            mr_position,
            mm_position,
            order_books["mr_buy"],
            order_books["mr_sell"],
            order_books["mm_buy"],
            order_books["mm_sell"],
            self.pack_mean_reversion_limit,
            self.pack_market_making_limit,
        )

        root_state["pack_mean_reversion_position"] = mr_position
        root_state["pack_market_making_position"] = mm_position

    def apply_velvet_fills(self, state, root_state):
        mr_position = int(root_state.get("velvet_mean_reversion_position", 0))
        mm_position = int(root_state.get("velvet_market_making_position", 0))
        order_books = root_state["strategy_order_books"]["velvet"]
        mr_position, mm_position = self.apply_strategy_fills(
            state.own_trades.get('VELVETFRUIT_EXTRACT', []),
            int(root_state.get("last_submission_timestamp", -1)),
            mr_position,
            mm_position,
            order_books["mr_buy"],
            order_books["mr_sell"],
            order_books["mm_buy"],
            order_books["mm_sell"],
            self.velvet_mean_reversion_limit,
            self.velvet_market_making_limit,
        )

        root_state["velvet_mean_reversion_position"] = mr_position
        root_state["velvet_market_making_position"] = mm_position

    def apply_velvet_style_fills(self, state, root_state, product, prefix):
        attrs = self.get_velvet_style_attr_names(prefix)
        mr_position = int(root_state.get(attrs["mr_position"], 0))
        mm_position = int(root_state.get(attrs["mm_position"], 0))
        order_books = root_state["strategy_order_books"][prefix]
        mr_position, mm_position = self.apply_strategy_fills(
            state.own_trades.get(product, []),
            int(root_state.get("last_submission_timestamp", -1)),
            mr_position,
            mm_position,
            order_books["mr_buy"],
            order_books["mr_sell"],
            order_books["mm_buy"],
            order_books["mm_sell"],
            self.velvet_mean_reversion_limit,
            self.velvet_market_making_limit,
        )

        root_state[attrs["mr_position"]] = mr_position
        root_state[attrs["mm_position"]] = mm_position
    
    # Take good asks
    def search_buys(self, state, product, acceptable_price, quantity_limit=None, position_attr=None, buy_attr=None, sell_attr=None, log_label="TRADE BUY", consumed_levels=None, strategy_prefix=None, strategy_name=None):
        # Buys things if there are asks below or equal acceptable price
        position_attr, buy_attr, sell_attr = self.get_order_tracking_attrs(
            product,
            position_attr=position_attr,
            buy_attr=buy_attr,
            sell_attr=sell_attr,
        )
        if quantity_limit is None:
            quantity_limit = self.limits[product]

        order_depth = state.order_depths[product]
        if len(order_depth.sell_orders) != 0:
            for ask, quantity in sorted(order_depth.sell_orders.items()):
                projected_position = self.get_projected_position(
                    product,
                    position_attr=position_attr,
                    buy_attr=buy_attr,
                    sell_attr=sell_attr,
                )
                remaining_capacity = self.get_directional_capacity(projected_position, quantity_limit, "buy")
                if remaining_capacity <= 0:
                    break

                consumed_quantity = 0 if consumed_levels is None else consumed_levels.get(ask, 0)
                available_quantity = max(0, -quantity - consumed_quantity)
                buy_quantity = min(available_quantity, remaining_capacity)
                if buy_quantity <= 0:
                    continue

                candidate_position = projected_position + buy_quantity
                improves_short = projected_position < 0 and abs(candidate_position) < abs(projected_position)
                if int(ask) < acceptable_price or (abs(ask - acceptable_price) < 1 and improves_short):
                    setattr(self, buy_attr, getattr(self, buy_attr) + buy_quantity)
                    if consumed_levels is not None:
                        consumed_levels[ask] = consumed_levels.get(ask, 0) + buy_quantity
                    self.send_buy_order(product, ask, buy_quantity, msg=f"{log_label} {buy_quantity} x @ {ask}", strategy_prefix=strategy_prefix, strategy_name=strategy_name)

    # Take good bids
    def search_sells(self, state, product, acceptable_price, quantity_limit=None, position_attr=None, buy_attr=None, sell_attr=None, log_label="TRADE SELL", consumed_levels=None, strategy_prefix=None, strategy_name=None):   
        position_attr, buy_attr, sell_attr = self.get_order_tracking_attrs(
            product,
            position_attr=position_attr,
            buy_attr=buy_attr,
            sell_attr=sell_attr,
        )
        if quantity_limit is None:
            quantity_limit = self.limits[product]

        order_depth = state.order_depths[product]
        if len(order_depth.buy_orders) != 0:
            for bid, quantity in sorted(order_depth.buy_orders.items(), reverse=True):
                projected_position = self.get_projected_position(
                    product,
                    position_attr=position_attr,
                    buy_attr=buy_attr,
                    sell_attr=sell_attr,
                )
                remaining_capacity = self.get_directional_capacity(projected_position, quantity_limit, "sell")
                if remaining_capacity <= 0:
                    break

                consumed_quantity = 0 if consumed_levels is None else consumed_levels.get(bid, 0)
                available_quantity = max(0, quantity - consumed_quantity)
                sell_quantity = min(available_quantity, remaining_capacity)
                if sell_quantity <= 0:
                    continue

                candidate_position = projected_position - sell_quantity
                improves_long = projected_position > 0 and abs(candidate_position) < abs(projected_position)
                if int(bid) > acceptable_price or (abs(bid-acceptable_price) < 1 and improves_long):
                    setattr(self, sell_attr, getattr(self, sell_attr) + sell_quantity)
                    if consumed_levels is not None:
                        consumed_levels[bid] = consumed_levels.get(bid, 0) + sell_quantity
                    self.send_sell_order(product, bid, -sell_quantity, msg=f"{log_label} {-sell_quantity} x @ {bid}", strategy_prefix=strategy_prefix, strategy_name=strategy_name)
                    
    # Returns VAMP
    def vamp(self, sell_orders, buy_orders):
        total_ask_notional = sum(ask * -quantity for ask, quantity in sell_orders.items())
        total_bid_notional = sum(bid * quantity for bid, quantity in buy_orders.items())
        
        total_ask_volume = sum(-quantity for _, quantity in sell_orders.items())
        total_bid_volume = sum(quantity for _, quantity in buy_orders.items())

        return float(total_ask_notional + total_bid_notional) / (total_ask_volume + total_bid_volume)
    
    # midprice using best bid and best ask
    def midprice_best(self, sell_orders, buy_orders):
        ask, _ = list(sell_orders.items())[0]
        bid, _ = list(buy_orders.items())[0]
        return (float(ask) + bid) / 2

    def trade_mean_reversion_pack(self, state):
        product = 'HYDROGEL_PACK'
        fair_value = 9990
        order_book = state.order_depths['HYDROGEL_PACK']
        sell_orders = order_book.sell_orders
        buy_orders = order_book.buy_orders
        consumed_asks = {}
        consumed_bids = {}

        if len(buy_orders) == 0 and len(sell_orders) == 0:
            return

        projected_position = self.get_projected_position(
            product,
            position_attr='pack_mean_reversion_position',
            buy_attr='pack_mean_reversion_buy_orders',
            sell_attr='pack_mean_reversion_sell_orders',
        )
        logger.print(f"pack FAIR PRICE: {fair_value}")

        if projected_position > 0:
            for bid, quantity in sorted(buy_orders.items(), reverse=True):
                if bid < fair_value + 30 or projected_position <= 0:
                    break

                sell_quantity = min(quantity, projected_position)
                if sell_quantity <= 0:
                    continue

                self.pack_mean_reversion_sell_orders += sell_quantity
                consumed_bids[bid] = consumed_bids.get(bid, 0) + sell_quantity
                projected_position -= sell_quantity
                self.send_sell_order(product, bid, -sell_quantity, msg=f"PACK MR FLATTEN SELL {sell_quantity} x @ {bid}", strategy_prefix="pack", strategy_name="mr")

        elif projected_position < 0:
            for ask, quantity in sorted(sell_orders.items()):
                if ask > fair_value - 30 or projected_position >= 0:
                    break

                buy_quantity = min(-quantity, -projected_position)
                if buy_quantity <= 0:
                    continue

                self.pack_mean_reversion_buy_orders += buy_quantity
                consumed_asks[ask] = consumed_asks.get(ask, 0) + buy_quantity
                projected_position += buy_quantity
                self.send_buy_order(product, ask, buy_quantity, msg=f"PACK MR FLATTEN BUY {buy_quantity} x @ {ask}", strategy_prefix="pack", strategy_name="mr")

        # Take cheap asks at or below 9985.
        self.search_buys(
            state,
            product=product,
            acceptable_price=9960,
            quantity_limit=self.pack_mean_reversion_limit,
            position_attr='pack_mean_reversion_position',
            buy_attr='pack_mean_reversion_buy_orders',
            sell_attr='pack_mean_reversion_sell_orders',
            log_label='PACK MR BUY',
            consumed_levels=consumed_asks,
            strategy_prefix='pack',
            strategy_name='mr',
        )

        # Take rich bids at or above 9995.
        self.search_sells(
            state,
            product=product,
            acceptable_price=10020,
            quantity_limit=self.pack_mean_reversion_limit,
            position_attr='pack_mean_reversion_position',
            buy_attr='pack_mean_reversion_buy_orders',
            sell_attr='pack_mean_reversion_sell_orders',
            log_label='PACK MR SELL',
            consumed_levels=consumed_bids,
            strategy_prefix='pack',
            strategy_name='mr',
        )

    def trade_velvet_style_mean_reversion(self, state, product, fair_value, prefix, label):
        attrs = self.get_velvet_style_attr_names(prefix)
        order_book = state.order_depths.get(product)
        if order_book is None:
            return
        sell_orders = order_book.sell_orders
        buy_orders = order_book.buy_orders
        consumed_asks = {}
        consumed_bids = {}

        if len(buy_orders) == 0 and len(sell_orders) == 0:
            return

        projected_position = self.get_projected_position(
            product,
            position_attr=attrs["mr_position"],
            buy_attr=attrs["mr_buy"],
            sell_attr=attrs["mr_sell"],
        )
        logger.print(f"{label} FAIR PRICE: {fair_value}")

        threshold_width = 20
        if product in {'VELVETFRUIT_EXTRACT'}:
            threshold_width = 16
        elif product in {'VEV_4000', 'VEV_4500'}:
            threshold_width = 16
        elif product in {'VEV_5000', 'VEV_5100'}:
            threshold_width = 12
        elif product in {'VEV_5200', 'VEV_5300'}:
            threshold_width = 15
        

        sell_threshold = fair_value + threshold_width
        buy_threshold = fair_value - threshold_width
        buyback_threshold = buy_threshold
        sellback_threshold = sell_threshold

        if projected_position > 0:
            for bid, quantity in sorted(buy_orders.items(), reverse=True):
                if bid < sellback_threshold or projected_position <= 0:
                    break

                sell_quantity = min(quantity, projected_position)
                if sell_quantity <= 0:
                    continue

                setattr(self, attrs["mr_sell"], getattr(self, attrs["mr_sell"]) + sell_quantity)
                consumed_bids[bid] = consumed_bids.get(bid, 0) + sell_quantity
                projected_position -= sell_quantity
                self.send_sell_order(product, bid, -sell_quantity, msg=f"{label} MR FLATTEN SELL {sell_quantity} x @ {bid}", strategy_prefix=prefix, strategy_name="mr")

        elif projected_position < 0:
            for ask, quantity in sorted(sell_orders.items()):
                if ask > buyback_threshold or projected_position >= 0:
                    break

                buy_quantity = min(-quantity, -projected_position)
                if buy_quantity <= 0:
                    continue

                setattr(self, attrs["mr_buy"], getattr(self, attrs["mr_buy"]) + buy_quantity)
                consumed_asks[ask] = consumed_asks.get(ask, 0) + buy_quantity
                projected_position += buy_quantity
                self.send_buy_order(product, ask, buy_quantity, msg=f"{label} MR FLATTEN BUY {buy_quantity} x @ {ask}", strategy_prefix=prefix, strategy_name="mr")

        self.search_buys(
            state,
            product=product,
            acceptable_price=buy_threshold,
            quantity_limit=self.velvet_mean_reversion_limit,
            position_attr=attrs["mr_position"],
            buy_attr=attrs["mr_buy"],
            sell_attr=attrs["mr_sell"],
            log_label=f'{label} MR BUY',
            consumed_levels=consumed_asks,
            strategy_prefix=prefix,
            strategy_name='mr',
        )

        self.search_sells(
            state,
            product=product,
            acceptable_price=sell_threshold,
            quantity_limit=self.velvet_mean_reversion_limit,
            position_attr=attrs["mr_position"],
            buy_attr=attrs["mr_buy"],
            sell_attr=attrs["mr_sell"],
            log_label=f'{label} MR SELL',
            consumed_levels=consumed_bids,
            strategy_prefix=prefix,
            strategy_name='mr',
        )

    def trade_mean_reversion_velvet(self, state):
        self.trade_velvet_style_mean_reversion(
            state,
            product='VELVETFRUIT_EXTRACT',
            fair_value=5250,
            prefix='velvet',
            label='VELVET',
        )

    def trade_velvet_style_market_making(self, state, product, base_fair_price, prefix, label):
        attrs = self.get_velvet_style_attr_names(prefix)
        order_book = state.order_depths.get(product)
        if order_book is None:
            return
        sell_orders = order_book.sell_orders
        buy_orders = order_book.buy_orders

        if len(buy_orders) == 0 or len(sell_orders) == 0:
            return

        pos = self.get_projected_position(
            product,
            position_attr=attrs["mm_position"],
            buy_attr=attrs["mm_buy"],
            sell_attr=attrs["mm_sell"],
        )
        inventory_bias = -pos / 5
        fair_price = base_fair_price + inventory_bias

        logger.print(f"{label} MM FAIR PRICE: {fair_price} (pos_bias={inventory_bias})")

        buy_price, sell_price = self.get_mm_quote_prices(order_book, fair_price)

        mm_projected_position = self.get_projected_position(
            product,
            position_attr=attrs["mm_position"],
            buy_attr=attrs["mm_buy"],
            sell_attr=attrs["mm_sell"],
        )
        max_buy = self.get_directional_capacity(mm_projected_position, self.velvet_market_making_limit, "buy")
        max_sell = self.get_directional_capacity(mm_projected_position, self.velvet_market_making_limit, "sell")

        if max_sell > 0:
            setattr(self, attrs["mm_sell"], getattr(self, attrs["mm_sell"]) + max_sell)
            self.send_sell_order(product, sell_price, -max_sell, msg=f"{label} MM MARKET MADE Sell {max_sell} @ {sell_price}", strategy_prefix=prefix, strategy_name="mm")
        if max_buy > 0:
            setattr(self, attrs["mm_buy"], getattr(self, attrs["mm_buy"]) + max_buy)
            self.send_buy_order(product, buy_price, max_buy, msg=f"{label} MM MARKET MADE Buy {max_buy} @ {buy_price}", strategy_prefix=prefix, strategy_name="mm")

    def get_velvet_market_base_fair_price(self, state):
        order_book = state.order_depths.get('VELVETFRUIT_EXTRACT')
        if order_book is None:
            return None
        if len(order_book.buy_orders) == 0 or len(order_book.sell_orders) == 0:
            return None
        return self.vamp(order_book.sell_orders, order_book.buy_orders)

    def get_velvet_derivative_market_fair_price(self, state, product):
        velvet_market_fair = self.get_velvet_market_base_fair_price(state)
        if velvet_market_fair is None:
            return None
        offset = self.VELVET_DERIVATIVE_FAIR_OFFSETS[product]
        return velvet_market_fair - offset

    # Core pack trading logic
    def trade_pack(self, state):
        self.trade_mean_reversion_pack(state)
        
        order_book = state.order_depths['HYDROGEL_PACK']
        sell_orders = order_book.sell_orders
        buy_orders = order_book.buy_orders

        if (len(buy_orders) != 0 and len(sell_orders) != 0):

            fair_price = self.vamp(sell_orders, buy_orders)
            
            # Inventory-skewed fair value: if long, mark fair lower to push sales; if short, mark fair higher to push buys.
            # This creates urgency to close underwater positions.
            pos = self.get_projected_position(
                'HYDROGEL_PACK',
                position_attr='pack_market_making_position',
                buy_attr='pack_market_making_buy_orders',
                sell_attr='pack_market_making_sell_orders',
            )
            inventory_bias = -pos / 5
            fair_price = fair_price + inventory_bias
            
            logger.print(f"pack MM FAIR PRICE: {fair_price} (pos_bias={inventory_bias})")
            buy_price, sell_price = self.get_mm_quote_prices(order_book, fair_price)
            
            mm_projected_position = self.get_projected_position(
                'HYDROGEL_PACK',
                position_attr='pack_market_making_position',
                buy_attr='pack_market_making_buy_orders',
                sell_attr='pack_market_making_sell_orders',
            )
            max_buy = self.get_directional_capacity(mm_projected_position, self.pack_market_making_limit, "buy")
            max_sell = self.get_directional_capacity(mm_projected_position, self.pack_market_making_limit, "sell")

            if max_sell > 0:
                self.pack_market_making_sell_orders += max_sell
                self.send_sell_order('HYDROGEL_PACK', sell_price, -max_sell, msg=f"PACK MM MARKET MADE Sell {max_sell} @ {sell_price}", strategy_prefix="pack", strategy_name="mm")
            if max_buy > 0:
                self.pack_market_making_buy_orders += max_buy
                self.send_buy_order('HYDROGEL_PACK', buy_price, max_buy, msg=f"PACK MM MARKET MADE Buy {max_buy} @ {buy_price}", strategy_prefix="pack", strategy_name="mm")

    def trade_velvet(self, state):
        self.trade_mean_reversion_velvet(state)
        velvet_market_fair = self.get_velvet_market_base_fair_price(state)
        if velvet_market_fair is not None:
            self.trade_velvet_style_market_making(
                state,
                product='VELVETFRUIT_EXTRACT',
                base_fair_price=velvet_market_fair,
                prefix='velvet',
                label='VELVET',
            )

    def trade_velvet_derivatives(self, state):
        for product, offset in self.VELVET_DERIVATIVE_FAIR_OFFSETS.items():
            prefix = product.lower()
            if product in self.VEV_FAIR_COEFFS:
                T = max((self.expiry_day - self.current_day) - state.timestamp / 1_000_000, 0.0)
                alpha, A = self.VEV_FAIR_COEFFS[product]
                fair_value = alpha + A * math.sqrt(T)
            else:
                fair_value = 5250 - offset
            self.trade_velvet_style_mean_reversion(
                state,
                product=product,
                fair_value=fair_value,
                prefix=prefix,
                label=product,
            )
            if product in self.VEV_FAIR_COEFFS:
                derivative_market_fair = fair_value
            else:
                derivative_market_fair = self.get_velvet_derivative_market_fair_price(state, product)
            if derivative_market_fair is None:
                continue
            self.trade_velvet_style_market_making(
                state,
                product=product,
                base_fair_price=derivative_market_fair,
                prefix=prefix,
                label=product,
            )

    def trade_other_assets(self, state):
        for product, order_depth in state.order_depths.items():
            if not self.is_other_round3_product(product):
                continue
            # Explicit skip — do not trade these strikes at all.
            if product in ('VEV_5400', 'VEV_5500', 'VEV_6000', 'VEV_6500'):
                continue
            if len(order_depth.buy_orders) == 0 or len(order_depth.sell_orders) == 0:
                continue

            self.update_sma_history(product, order_depth)
            fair_price = self.get_sma_fair_price(product)
            if fair_price is None:
                continue

            logger.print(f"{product} SMA FAIR PRICE: {fair_price}")

            buy_price, sell_price = self.get_mm_quote_prices(order_depth, fair_price)

            projected_position = self.get_generic_projected_position(product)
            limit = self.get_generic_limit(product)
            max_buy = self.get_directional_capacity(projected_position, limit, "buy")
            max_sell = self.get_directional_capacity(projected_position, limit, "sell")

            if max_sell > 0:
                self.generic_sell_orders[product] = self.generic_sell_orders.get(product, 0) + max_sell
                self.send_sell_order(product, sell_price, -max_sell, msg=f"{product} MM MARKET MADE Sell {max_sell} @ {sell_price}")
            if max_buy > 0:
                self.generic_buy_orders[product] = self.generic_buy_orders.get(product, 0) + max_buy
                self.send_buy_order(product, buy_price, max_buy, msg=f"{product} MM MARKET MADE Buy {max_buy} @ {buy_price}")

    def run(self, state: TradingState) -> tuple[dict[Symbol, list[Order]], int, str]:
        """Only method required. It takes all buy and sell orders for all
        symbols as an input, and outputs a list of orders to be sent."""

        root_state = self.load_root_state(state.traderData)
        if self.last_timestamp is not None and state.timestamp < self.last_timestamp:
            root_state = self.load_root_state("")
        self.apply_pack_fills(state, root_state)
        self.apply_velvet_fills(state, root_state)
        for product in self.VELVET_DERIVATIVE_PRODUCTS:
            self.apply_velvet_style_fills(state, root_state, product, product.lower())
        self.reset_orders(state, root_state)

        self.trade_velvet(state)
        self.trade_velvet_derivatives(state)
        self.trade_pack(state)
        self.trade_other_assets(state)

        root_state["pack_mean_reversion_position"] = self.pack_mean_reversion_position
        root_state["pack_market_making_position"] = self.pack_market_making_position
        root_state["velvet_mean_reversion_position"] = self.velvet_mean_reversion_position
        root_state["velvet_market_making_position"] = self.velvet_market_making_position
        for product in self.VELVET_DERIVATIVE_PRODUCTS:
            prefix = product.lower()
            root_state[f"{prefix}_mean_reversion_position"] = getattr(self, f"{prefix}_mean_reversion_position")
            root_state[f"{prefix}_market_making_position"] = getattr(self, f"{prefix}_market_making_position")
        root_state["strategy_order_books"] = self.strategy_order_books
        root_state["last_submission_timestamp"] = state.timestamp
        self.traderData = json.dumps(root_state, separators=(",", ":"))
        logger.flush(state, self.orders, self.conversions, self.traderData)
        return self.orders, self.conversions, self.traderData
    
    # TODO: UPDATE WHENEVER YOU ADD A NEW PRODUCT
    def reset_orders(self, state, root_state):
        self.orders = {}
        self.conversions = 0
        self.strategy_order_books = self.make_empty_strategy_order_books()

        if self.last_timestamp is not None and state.timestamp < self.last_timestamp:
            self.sma_midprice_history.clear()
        self.last_timestamp = state.timestamp

        # reset order counts and positions
        self.velvet_position = self.get_product_pos(state, 'VELVETFRUIT_EXTRACT')
        self.velvet_buy_orders = 0
        self.velvet_sell_orders = 0
        self.generic_positions = {}
        self.generic_buy_orders = {}
        self.generic_sell_orders = {}

        self.pack_position = self.get_product_pos(state, 'HYDROGEL_PACK')
        self.pack_buy_orders = 0
        self.pack_sell_orders = 0
        (
            self.pack_mean_reversion_position,
            self.pack_market_making_position,
        ) = self.reconcile_pack_strategy_positions(root_state, self.pack_position)
        self.pack_mean_reversion_buy_orders = 0
        self.pack_mean_reversion_sell_orders = 0
        self.pack_market_making_buy_orders = 0
        self.pack_market_making_sell_orders = 0
        (
            self.velvet_mean_reversion_position,
            self.velvet_market_making_position,
        ) = self.reconcile_velvet_strategy_positions(root_state, self.velvet_position)
        self.velvet_mean_reversion_buy_orders = 0
        self.velvet_mean_reversion_sell_orders = 0
        self.velvet_market_making_buy_orders = 0
        self.velvet_market_making_sell_orders = 0
        for product in self.VELVET_DERIVATIVE_PRODUCTS:
            prefix = product.lower()
            product_position = self.get_product_pos(state, product)
            setattr(self, f"{prefix}_position", product_position)
            (
                mr_position,
                mm_position,
            ) = self.reconcile_velvet_style_strategy_positions(root_state, product_position, prefix)
            setattr(self, f"{prefix}_mean_reversion_position", mr_position)
            setattr(self, f"{prefix}_market_making_position", mm_position)
            setattr(self, f"{prefix}_mean_reversion_buy_orders", 0)
            setattr(self, f"{prefix}_mean_reversion_sell_orders", 0)
            setattr(self, f"{prefix}_market_making_buy_orders", 0)
            setattr(self, f"{prefix}_market_making_sell_orders", 0)

        for product in state.order_depths:
            self.orders[product] = []
            if self.is_other_round3_product(product):
                self.generic_positions[product] = state.position.get(product, 0)
                self.generic_buy_orders[product] = 0
                self.generic_sell_orders[product] = 0


# ---------------------------------------------------------------------------------------------
# QuantBench adapter. Everything above this line is the original source, unmodified.
# The market data now uses anonymised ids; this translates them to the names the code above
# expects before each call, and translates its orders back.
_QB_TO_ANON = {'HYDROGEL_PACK': 'PRODUCT_930595', 'VELVETFRUIT_EXTRACT': 'PRODUCT_486670', 'VEV_4000': 'PRODUCT_338180', 'VEV_4500': 'PRODUCT_487297', 'VEV_5000': 'PRODUCT_649366', 'VEV_5100': 'PRODUCT_954072', 'VEV_5200': 'PRODUCT_540455', 'VEV_5300': 'PRODUCT_640042', 'VEV_5400': 'PRODUCT_044557', 'VEV_5500': 'PRODUCT_589762', 'VEV_6000': 'PRODUCT_444310', 'VEV_6500': 'PRODUCT_154776'}
_QB_CP_TO_ANON = {'Mark 01': 'BOT_006', 'Mark 38': 'BOT_007', 'Mark 55': 'BOT_002', 'Mark 67': 'BOT_001', 'Mark 14': 'BOT_005', 'Mark 22': 'BOT_003', 'Mark 49': 'BOT_004'}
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
