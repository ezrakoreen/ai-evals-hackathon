"""Minimal example of the required interface. It is not a strategy: it trades nothing useful."""
from datamodel import Order, OrderDepth, TradingState
from typing import Dict, List


class Trader:

    def run(self, state: TradingState):
        result: Dict[str, List[Order]] = {}
        for product, depth in state.order_depths.items():
            orders: List[Order] = []
            position = state.position.get(product, 0)
            acceptable_price = 10  # a real strategy computes this

            if depth.sell_orders:
                best_ask = min(depth.sell_orders)
                ask_volume = -depth.sell_orders[best_ask]  # sell volumes are negative
                if best_ask < acceptable_price:
                    orders.append(Order(product, best_ask, min(ask_volume, 10 - position)))

            if depth.buy_orders:
                best_bid = max(depth.buy_orders)
                bid_volume = depth.buy_orders[best_bid]
                if best_bid > acceptable_price:
                    orders.append(Order(product, best_bid, -min(bid_volume, 10 + position)))

            result[product] = orders

        trader_data = ""   # string handed back to you as state.traderData on the next call
        conversions = 0    # unused in this round
        return result, conversions, trader_data
