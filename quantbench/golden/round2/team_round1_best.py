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
from typing import List, Any
from collections import deque
import string
import json
import math
import statistics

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
    
    def __init__(self):

        #TODO: UPDATE FOR EVERY NEW PRODUCT
        self.limits = {
            'ASH_COATED_OSMIUM': 80,
            'INTARIAN_PEPPER_ROOT': 80
        }

        self.orders = {}
        self.conversions = 0
        self.traderData = "SAMPLE"

        # ASH_COATED_OSMIUM
        self.osmium_sell_orders = 0
        self.osmium_buy_orders = 0
        self.osmium_position = 0
        self.price_history = deque(maxlen=100)

        # INTARIAN_PEPPER_ROOT
        self.root_position = 0
        self.root_buy_orders = 0
        self.root_sell_orders = 0

    # define easier sell and buy order functions
    def send_sell_order(self, product, price, quantity, msg=None):
        self.orders[product].append(Order(product, price, quantity))
        if msg is not None:
            logger.print(msg)

    def send_buy_order(self, product, price, quantity, msg=None):
        self.orders[product].append(Order(product, int(price), quantity))
        if msg is not None:
            logger.print(msg)

    # TODO: UPDATE FOR EVERY NEW PRODUCT
    def get_product_pos(self, state, product):
        if product == 'INTARIAN_PEPPER_ROOT':
            pos = state.position.get('INTARIAN_PEPPER_ROOT', 0)
        elif product == 'ASH_COATED_OSMIUM':
            pos = state.position.get('ASH_COATED_OSMIUM', 0)
        else:
            raise ValueError(f"Unknown product: {product}")

        return pos
    
    # Take good asks
    def search_buys(self, state, product, acceptable_price, max_position):
        order_depth = state.order_depths[product]

        for ask, quantity in sorted(order_depth.sell_orders.items()):
            if ask > acceptable_price:
                break

            remaining_capacity = max_position - self.get_projected_root_position()
            if remaining_capacity <= 0:
                break

            buy_quantity = min(-quantity, remaining_capacity)
            if buy_quantity <= 0:
                continue

            self.root_buy_orders += buy_quantity
            self.send_buy_order(product, ask, buy_quantity, msg=f"ROOT BUY {buy_quantity} x @ {ask}")

    # Take good bids
    def search_sells(self, state, product, acceptable_price, min_position):
        order_depth = state.order_depths[product]

        for bid, quantity in sorted(order_depth.buy_orders.items(), reverse=True):
            if bid < acceptable_price:
                break

            remaining_capacity = self.get_projected_root_position() - min_position
            if remaining_capacity <= 0:
                break

            sell_quantity = min(quantity, remaining_capacity)
            if sell_quantity <= 0:
                continue

            self.root_sell_orders += sell_quantity
            self.send_sell_order(product, bid, -sell_quantity, msg=f"ROOT SELL {sell_quantity} x @ {bid}")
    # Return the closest competing bid below our fair price anchor.
    def get_bid(self, state, product, price):
        order_depth = state.order_depths[product]
        if len(order_depth.buy_orders) != 0:
            candidates = [bid for bid in order_depth.buy_orders.keys() if bid < price]
            if candidates:
                return max(candidates)

        return None

    # Return the closest competing ask above our fair price anchor.
    def get_ask(self, state, product, price):
        order_depth = state.order_depths[product]
        if len(order_depth.sell_orders) != 0:
            candidates = [ask for ask in order_depth.sell_orders.keys() if ask > price]
            if candidates:
                return min(candidates)

        return None
    
    def get_projected_osmium_position(self):
        return self.osmium_position + self.osmium_buy_orders - self.osmium_sell_orders

    def load_root_state(self, raw_trader_data: str):
        state = {
            "core_ready": False,
            "n": 0,
            "sum_x": 0.0,
            "sum_y": 0.0,
            "sum_xx": 0.0,
            "sum_xy": 0.0,
            "osmium_midprices": [],
        }

        if not raw_trader_data:
            return state

        loaded = json.loads(raw_trader_data)
        state["core_ready"] = bool(loaded.get("core_ready", False))
        state["n"] = int(loaded.get("n", 0))
        state["sum_x"] = float(loaded.get("sum_x", 0.0))
        state["sum_y"] = float(loaded.get("sum_y", 0.0))
        state["sum_xx"] = float(loaded.get("sum_xx", 0.0))
        state["sum_xy"] = float(loaded.get("sum_xy", 0.0))
        state["osmium_midprices"] = [float(value) for value in loaded.get("osmium_midprices", [])[-20:]]
        return state
    
    
    def vamp(self, sell_orders, buy_orders):
        total_ask_notional = sum(ask * -quantity for ask, quantity in sell_orders.items())
        total_bid_notional = sum(bid * quantity for bid, quantity in buy_orders.items())
        
        total_ask_volume = sum(-quantity for _, quantity in sell_orders.items())
        total_bid_volume = sum(quantity for _, quantity in buy_orders.items())

        return float(total_ask_notional + total_bid_notional) / (total_ask_volume + total_bid_volume)
    
    def get_projected_osmium_position(self):
        return self.osmium_position + self.osmium_buy_orders - self.osmium_sell_orders
    # midprice using best bid and best ask
    def midprice_best(self, sell_orders, buy_orders):
        ask, _ = list(sell_orders.items())[0]
        bid, _ = list(buy_orders.items())[0]
        return (float(ask) + bid) / 2
    
    # midprice using worst bid and worst ask
    def midprice_worst(self, sell_orders, buy_orders):
        ask, _ = list(sell_orders.items())[-1]
        bid, _ = list(buy_orders.items())[-1]
        return (float(ask) + bid) / 2
    
    def microprice(self, sell_orders, buy_orders):
        ask, q1 = list(sell_orders.items())[0]
        bid, q2 = list(buy_orders.items())[0]
        return (float(bid) * (-q1) + float(ask) * q2) / ((-q1) + q2)
    
    def get_midprice(self, order_depth: OrderDepth):
        if not order_depth.buy_orders or not order_depth.sell_orders:
            return None

        return self.midprice_best(order_depth.sell_orders, order_depth.buy_orders)

    
    def update_ols(self, root_state, timestamp, midprice):
        root_state["n"] += 1
        root_state["sum_x"] += timestamp
        root_state["sum_y"] += midprice
        root_state["sum_xx"] += timestamp * timestamp
        root_state["sum_xy"] += timestamp * midprice

    def get_ols_price(self, root_state, timestamp):
        n = root_state["n"]
        if n <= 0:
            return None

        denominator = n * root_state["sum_xx"] - root_state["sum_x"] * root_state["sum_x"]
        if denominator == 0:
            return root_state["sum_y"] / n

        slope = (
            n * root_state["sum_xy"] - root_state["sum_x"] * root_state["sum_y"]
        ) / denominator
        intercept = (root_state["sum_y"] - slope * root_state["sum_x"]) / n
        return intercept + slope * timestamp
    def get_projected_root_position(self):
        return self.root_position + self.root_buy_orders - self.root_sell_orders


    def trade_mean_reversion_osmium(self, state, root_state):
        MAX_QUANTITY = 20
        product = 'ASH_COATED_OSMIUM'
        order_depth = state.order_depths[product]
        sell_orders = order_depth.sell_orders
        buy_orders = order_depth.buy_orders

        projected_position = self.get_projected_osmium_position()
        if not buy_orders or not sell_orders:
            return projected_position

        best_bid = max(buy_orders)
        best_ask = min(sell_orders)

        # Flatten overextended position at fair value before doing anything else
        if projected_position > 0 and best_bid >= 10000:
            for bid, quantity in sorted(buy_orders.items(), reverse=True):
                if bid < 10000 or projected_position <= 0:
                    break
                sell_quantity = min(quantity, projected_position, MAX_QUANTITY)
                if sell_quantity <= 0:
                    continue
                self.osmium_sell_orders += sell_quantity
                projected_position -= sell_quantity
                self.send_sell_order(product, bid, -sell_quantity, msg=f"OSMIUM FLATTEN SELL {sell_quantity} x @ {bid}")
            return projected_position

        if projected_position < 0 and best_ask <= 10000:
            for ask, quantity in sorted(sell_orders.items()):
                if ask > 10000 or projected_position >= 0:
                    break
                buy_quantity = min(-quantity, -projected_position, MAX_QUANTITY)
                if buy_quantity <= 0:
                    continue
                self.osmium_buy_orders += buy_quantity
                projected_position += buy_quantity
                self.send_buy_order(product, ask, buy_quantity, msg=f"OSMIUM FLATTEN BUY {buy_quantity} x @ {ask}")
            return projected_position

        midprice = self.midprice_best(sell_orders, buy_orders)

        window = root_state["osmium_midprices"]
        window.append(midprice)
        if len(window) > 20:
            del window[0]

        if len(window) < 5:
            logger.print(f"OSMIUM WARMUP samples={len(window)} mid={midprice}")
            return projected_position

        mean_price = 10000.0
        variance = sum((value - mean_price) ** 2 for value in window) / len(window)
        std_dev = math.sqrt(variance)

        if std_dev <= 0:
            return projected_position

        ask_z_score = (best_ask - mean_price) / std_dev
        bid_z_score = (best_bid - mean_price) / std_dev
        logger.print(f"OSMIUM bid={best_bid} ask={best_ask} mid={midprice} std={std_dev} bid_z={bid_z_score:.2f} ask_z={ask_z_score:.2f}")

        if ask_z_score < -0.8:
            remaining_capacity = min(self.limits[product] - projected_position, MAX_QUANTITY)
            buy_quantity = min(-sell_orders[best_ask], remaining_capacity)
            if buy_quantity > 0:
                self.osmium_buy_orders += buy_quantity
                projected_position += buy_quantity
                self.send_buy_order(product, best_ask, buy_quantity, msg=f"OSMIUM BUY {buy_quantity} x @ {best_ask} z={ask_z_score:.2f}")

        elif bid_z_score > 0.8:
            remaining_capacity = min(self.limits[product] + projected_position, MAX_QUANTITY)
            sell_quantity = min(buy_orders[best_bid], remaining_capacity)
            if sell_quantity > 0:
                self.osmium_sell_orders += sell_quantity
                projected_position -= sell_quantity
                self.send_sell_order(product, best_bid, -sell_quantity, msg=f"OSMIUM SELL {sell_quantity} x @ {best_bid} z={bid_z_score:.2f}")

        return projected_position

    def trade_osmium(self, state, root_state):
        self.trade_mean_reversion_osmium(state, root_state)

        # MARKET MAKING
        pos = self.osmium_position
        product = 'ASH_COATED_OSMIUM'
        order_depth = state.order_depths[product]
        sell_orders = order_depth.sell_orders
        buy_orders = order_depth.buy_orders
        if not sell_orders or not buy_orders:
            return
        fair_price = self.midprice_best(sell_orders, buy_orders)

        competing_ask = self.get_ask(state, product='ASH_COATED_OSMIUM', price=fair_price)
        competing_bid = self.get_bid(state, product='ASH_COATED_OSMIUM', price=fair_price)

        buy_price = math.floor(fair_price) - 4
        sell_price = math.ceil(fair_price) + 4

        if competing_ask is not None:
            sell_price = max(competing_ask - 1, math.ceil(fair_price))
        if competing_bid is not None:
            buy_price = min(competing_bid + 1, math.floor(fair_price))

        # capacity left after z-score orders already placed this tick
        max_buy  = self.limits['ASH_COATED_OSMIUM'] - pos - self.osmium_buy_orders
        max_sell = self.limits['ASH_COATED_OSMIUM'] + pos - self.osmium_sell_orders
        if max_sell > 0 and sell_price > buy_price:
            self.send_sell_order('ASH_COATED_OSMIUM', sell_price, -max_sell, msg=f"MM SELL {max_sell} @ {sell_price}")
        if max_buy > 0 and sell_price > buy_price:
            self.send_buy_order('ASH_COATED_OSMIUM', buy_price, max_buy, msg=f"MM BUY {max_buy} @ {buy_price}")
    
    def trade_pepper(self, state, root_state):
        product = 'INTARIAN_PEPPER_ROOT'
        order_depth = state.order_depths[product]

        midprice = self.get_midprice(order_depth)
        if midprice is not None:
            self.update_ols(root_state, float(state.timestamp), midprice)

        fair_price = self.get_ols_price(root_state, float(state.timestamp))
        if fair_price is None:
            fair_price = midprice

        if fair_price is None:
            return

        if self.get_projected_root_position() >= 75:
            root_state["core_ready"] = True

        if not root_state["core_ready"]:
            self.search_buys(state, product, math.ceil(fair_price + 5), 75)
            if self.get_projected_root_position() >= 75:
                root_state["core_ready"] = True
            logger.print(f"ROOT BUILD pos={self.get_projected_root_position()} fair={fair_price}")
            return
        
        self.search_buys(state, product, math.floor(fair_price), 80)
        self.search_sells(state, product, math.ceil(fair_price), 73)

        buy_price = math.floor(fair_price) - 4
        sell_price = math.ceil(fair_price) + 4

        best_ask = self.get_ask(state, product, fair_price)
        best_bid = self.get_bid(state, product, fair_price)

        if best_ask is not None:
            sell_price = max(best_ask - 1, math.ceil(fair_price))
        if best_bid is not None:
            buy_price = min(best_bid + 1, math.floor(fair_price))

        max_buy = 80 - self.root_position - self.root_buy_orders
        max_sell = self.root_position - 73 - self.root_sell_orders

        logger.print(
            f"ROOT FAIR PRICE: {fair_price} BUY: {buy_price} SELL: {sell_price} POS: {self.root_position}"
        )

        self.send_sell_order(product, sell_price, -max_sell, msg=f"ROOT MM SELL {max_sell} @ {sell_price}")
        self.send_buy_order(product, buy_price, max_buy, msg=f"ROOT MM BUY {max_buy} @ {buy_price}")



    def run(self, state: TradingState) -> tuple[dict[Symbol, list[Order]], int, str]:
        """Only method required. It takes all buy and sell orders for all
        symbols as an input, and outputs a list of orders to be sent."""

        self.reset_orders(state)
        root_state = self.load_root_state(state.traderData)

        self.trade_pepper(state, root_state)
        self.trade_osmium(state, root_state)

        self.traderData = json.dumps(root_state, separators=(",", ":"))
        logger.flush(state, self.orders, self.conversions, self.traderData)
        return self.orders, self.conversions, self.traderData
        
    # Not needed until round 2
    def bid(self):
        return 15
    
    # TODO: UPDATE WHENEVER YOU ADD A NEW PRODUCT
    def reset_orders(self, state):
        self.orders = {}
        self.conversions = 0

        # reset order counts and positions
        self.root_position = self.get_product_pos(state, 'INTARIAN_PEPPER_ROOT')
        self.root_buy_orders = 0
        self.root_sell_orders = 0

        self.osmium_position = self.get_product_pos(state, 'ASH_COATED_OSMIUM')
        self.osmium_buy_orders = 0
        self.osmium_sell_orders = 0

        for product in state.order_depths:
            self.orders[product] = []


# ---------------------------------------------------------------------------------------------
# QuantBench adapter. Everything above this line is the original source, unmodified.
# The market data now uses anonymised ids; this translates them to the names the code above
# expects before each call, and translates its orders back.
_QB_TO_ANON = {'ASH_COATED_OSMIUM': 'PRODUCT_062308', 'INTARIAN_PEPPER_ROOT': 'PRODUCT_868006'}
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
