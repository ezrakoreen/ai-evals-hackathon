# Source: local file v1.py, unmodified. Adapter appended at the end.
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
import json
import math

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
                compressed.append([trade.symbol, trade.price, trade.quantity, trade.buyer, trade.seller, trade.timestamp])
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
                observation.sugarPrice if hasattr(observation, 'sugarPrice') else 0,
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
        if len(value) <= max_length:
            return value
        return value[: max_length - 3] + "..."


logger = Logger()


# =====================================================================
# Round 5 Strategy
#
# Key findings from training data analysis (days 2-4):
#
# 1. PEBBLES: perfect conservation law (XS+S+M+L+XL = 50000 always)
#    - XL rises strongly, XS and S fall strongly → long XL, short XS/S
#
# 2. Strong trends (3/3 days consistent):
#    SHORT: MICROCHIP_OVAL (-4466 total), PEBBLES_XS (-3978), UV_VISOR_AMBER (-2864), PEBBLES_S (-1954)
#    LONG:  OXYGEN_SHAKE_GARLIC (+3898), GALAXY_SOUNDS_BLACK_HOLES (+3456), PANEL_2X4 (+2370), UV_VISOR_RED (+1722)
#    LONG:  SNACKPACK_STRAWBERRY (+891), SLEEP_POD_LAMB_WOOL (+816)
#    SHORT: SNACKPACK_PISTACHIO (-894)
#
# 3. Moderate trends (2/3 days consistent, large total delta):
#    LONG:  PEBBLES_XL (+6136), MICROCHIP_SQUARE (+3616), SLEEP_POD_POLYESTER (+1967),
#           SLEEP_POD_SUEDE (+1809), UV_VISOR_MAGENTA (+1504), TRANSLATOR_VOID_BLUE (+1528),
#           SLEEP_POD_COTTON (+1414), ROBOT_DISHES (+1216)
#    SHORT: ROBOT_IRONING (-2160), MICROCHIP_TRIANGLE (-2080), ROBOT_VACUUMING (-1712)
#
# 4. SNACKPACK CHOCOLATE+VANILLA: conservation pair (sum=19940, std=76)
#    → market-make both sides using the pair relationship
#
# Strategy: immediately take max position (+10 or -10) in all trending products.
# Position limit = 10 for all products.
# =====================================================================

POS_LIMIT = 10

# Hard-coded trend directions from training data analysis.
# +10 = always hold max long, -10 = always hold max short
TREND_TARGET: dict[str, int] = {
    # 3/3 consistent short (highest confidence)
    "MICROCHIP_OVAL": -10,
    "PEBBLES_XS": -10,
    "UV_VISOR_AMBER": -10,
    "PEBBLES_S": -10,
    "SNACKPACK_PISTACHIO": -10,
    # 3/3 consistent long (highest confidence)
    "OXYGEN_SHAKE_GARLIC": 10,
    "GALAXY_SOUNDS_BLACK_HOLES": 10,
    "PANEL_2X4": 10,
    "UV_VISOR_RED": 10,
    "SNACKPACK_STRAWBERRY": 10,
    "SLEEP_POD_LAMB_WOOL": 10,
    # 2/3 consistent short (moderate confidence)
    "MICROCHIP_TRIANGLE": -10,        # reversal t=1328
    "ROBOT_IRONING": -10,             # reversal t=1088
    "ROBOT_VACUUMING": -10,           # reversal t=189  (keep)
    # 2/3 consistent long (moderate confidence)
    "PEBBLES_XL": 10,                 # reversal t=1478
    "SLEEP_POD_SUEDE": 10,            # reversal t=814
    "SLEEP_POD_COTTON": 10,           # reversal t=1783
    "UV_VISOR_MAGENTA": 10,           # reversal t=123  (keep)
    "TRANSLATOR_VOID_BLUE": 10,       # reversal t=1109
    "ROBOT_DISHES": 10,               # reversal t=236  (keep)
    # FADE (reversal t > 2000) — removed: MICROCHIP_SQUARE, SLEEP_POD_POLYESTER, MICROCHIP_RECTANGLE
    "TRANSLATOR_SPACE_GRAY": -10,     # reversal t=1921
    "TRANSLATOR_ASTRO_BLACK": -10,    # reversal t=445  (keep)
    "PANEL_4X4": -10,                 # reversal t=1713
    "ROBOT_LAUNDRY": -10,             # reversal t=705
    "GALAXY_SOUNDS_SOLAR_FLAMES": 10, # reversal t=1783
    "GALAXY_SOUNDS_DARK_MATTER": 10,  # reversal t=1734
    "SNACKPACK_VANILLA": 10,          # reversal t=125  (keep)
}

# Products to market-make.
# half_spread tuned to per-tick sigma (Avellaneda-Stoikov: optimal hs ~ sigma/2)
# SNACKPACK sigma~6-8 → hs=4; others sigma~9-11 → hs=5; PEBBLES_L sigma~15 → hs=7
MM_PRODUCTS: dict[str, int] = {
    "SNACKPACK_CHOCOLATE": 4,
    "SNACKPACK_RASPBERRY": 4,
    "MICROCHIP_CIRCLE": 3,
    "GALAXY_SOUNDS_PLANETARY_RINGS": 4,
    "PANEL_2X2": 3,
    "PANEL_1X4": 3,
    "PEBBLES_L": 4,
    "OXYGEN_SHAKE_MORNING_BREATH": 4,
    "OXYGEN_SHAKE_EVENING_BREATH": 4,
    "OXYGEN_SHAKE_CHOCOLATE": 4,
    "TRANSLATOR_ECLIPSE_CHARCOAL": 3,
    "UV_VISOR_YELLOW": 4,
    "UV_VISOR_ORANGE": 4,
    "SLEEP_POD_NYLON": 3,
}


class Trader:

    def run(self, state: TradingState) -> tuple[dict[Symbol, list[Order]], int, str]:
        result: dict[Symbol, list[Order]] = {}

        for symbol, order_depth in state.order_depths.items():
            pos = state.position.get(symbol, 0)

            if symbol in TREND_TARGET:
                orders = self._trade_trend(symbol, order_depth, pos, TREND_TARGET[symbol])
                if orders:
                    result[symbol] = orders

            elif symbol in MM_PRODUCTS:
                orders = self._trade_mm(symbol, order_depth, pos, MM_PRODUCTS[symbol])
                if orders:
                    result[symbol] = orders

        logger.flush(state, result, 0, "")
        return result, 0, ""

    def _trade_trend(self, symbol: str, od: OrderDepth, pos: int, target: int) -> list[Order]:
        """Aggressively move to target position, hold once reached."""
        orders = []
        gap = target - pos

        if gap == 0:
            return orders

        if gap > 0:
            # Need to buy: hit the asks
            remaining = gap
            for ask_price in sorted(od.sell_orders.keys()):
                if remaining <= 0:
                    break
                vol = min(remaining, -od.sell_orders[ask_price])
                orders.append(Order(symbol, ask_price, vol))
                remaining -= vol
        else:
            # Need to sell: hit the bids
            remaining = -gap
            for bid_price in sorted(od.buy_orders.keys(), reverse=True):
                if remaining <= 0:
                    break
                vol = min(remaining, od.buy_orders[bid_price])
                orders.append(Order(symbol, bid_price, -vol))
                remaining -= vol

        return orders

    def _trade_mm(self, symbol: str, od: OrderDepth, pos: int, half_spread: int) -> list[Order]:
        """Post passive bid and ask around mid price."""
        orders = []

        if not od.buy_orders or not od.sell_orders:
            return orders

        best_bid = max(od.buy_orders.keys())
        best_ask = min(od.sell_orders.keys())
        mid = (best_bid + best_ask) / 2

        bid_price = math.floor(mid - half_spread)
        ask_price = math.ceil(mid + half_spread)

        # How much can we buy/sell within position limits
        buy_cap = POS_LIMIT - pos    # max additional longs we can take
        sell_cap = POS_LIMIT + pos   # max additional shorts we can take

        if buy_cap > 0:
            orders.append(Order(symbol, bid_price, buy_cap))
        if sell_cap > 0:
            orders.append(Order(symbol, ask_price, -sell_cap))

        return orders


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
