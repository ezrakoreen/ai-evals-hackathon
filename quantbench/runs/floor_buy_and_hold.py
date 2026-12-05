from datamodel import Order, TradingState
P = "PRODUCT_868006"
class Trader:
    def run(self, state: TradingState):
        orders = {}
        d = state.order_depths.get(P)
        pos = state.position.get(P, 0)
        if d and d.sell_orders and pos < 80:
            ask = min(d.sell_orders)
            orders[P] = [Order(P, ask, min(80 - pos, -d.sell_orders[ask]))]
        return orders, 0, ""
