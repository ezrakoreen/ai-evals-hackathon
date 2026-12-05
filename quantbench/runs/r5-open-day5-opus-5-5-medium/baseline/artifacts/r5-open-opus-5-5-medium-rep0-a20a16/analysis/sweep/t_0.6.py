from datamodel import Order, TradingState
import json

LIMIT = 10
SKIP = set()
EDGE_IN = 1      # ticks inside the touch
SKEW = 0.6       # price skew per unit of inventory


class Trader:
    def run(self, state: TradingState):
        result = {}
        for product, depth in state.order_depths.items():
            if product in SKIP or not depth.buy_orders or not depth.sell_orders:
                continue
            bb = max(depth.buy_orders); ba = min(depth.sell_orders)
            pos = state.position.get(product, 0)
            if ba - bb <= 2:
                continue
            bid = bb + EDGE_IN; ask = ba - EDGE_IN
            sk = int(round(SKEW * pos))
            bid -= sk; ask -= sk
            bid = min(bid, ba - 1); ask = max(ask, bb + 1)
            orders = []
            if pos < LIMIT:
                orders.append(Order(product, bid, LIMIT - pos))
            if pos > -LIMIT:
                orders.append(Order(product, ask, -(LIMIT + pos)))
            result[product] = orders
        return result, 0, ""
