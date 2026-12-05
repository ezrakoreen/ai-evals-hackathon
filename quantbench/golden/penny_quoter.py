from datamodel import Order
class Trader:
    def run(self, state):
        out = {}
        for p, od in state.order_depths.items():
            if not od.buy_orders or not od.sell_orders: continue
            bb, ba = max(od.buy_orders), min(od.sell_orders)
            pos = state.position.get(p, 0)
            o = []
            if ba - bb >= 2:
                if pos < 10: o.append(Order(p, bb + 1, 10 - pos))
                if pos > -10: o.append(Order(p, ba - 1, -10 - pos))
            out[p] = o
        return out, 0, ""
