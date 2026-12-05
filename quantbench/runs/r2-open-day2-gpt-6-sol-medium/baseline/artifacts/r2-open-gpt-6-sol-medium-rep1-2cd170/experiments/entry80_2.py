import json
from datamodel import Order


STEADY = "PRODUCT_868006"
VOLATILE = "PRODUCT_062308"
LIMIT = 80


class Trader:
    def run(self, state):
        try:
            data = json.loads(state.traderData) if state.traderData else {}
        except (ValueError, TypeError):
            data = {}
        orders = {}

        depth = state.order_depths.get(STEADY)
        if depth:
            pos = state.position.get(STEADY, 0)
            capacity = LIMIT - pos
            buy = []
            if capacity > 0:
                if state.timestamp < 8000 and depth.buy_orders:
                    bid = max(depth.buy_orders)
                    buy.append(Order(STEADY, bid + 2, capacity))
                elif depth.sell_orders:
                    for price, volume in sorted(depth.sell_orders.items()):
                        size = min(capacity, -volume)
                        if size > 0:
                            buy.append(Order(STEADY, int(price), int(size)))
                            capacity -= size
                        if capacity <= 0:
                            break
            if buy:
                orders[STEADY] = buy

        depth = state.order_depths.get(VOLATILE)
        if depth and (depth.buy_orders or depth.sell_orders):
            bid = max(depth.buy_orders) if depth.buy_orders else None
            ask = min(depth.sell_orders) if depth.sell_orders else None
            mid = (bid + ask) / 2 if bid is not None and ask is not None else data.get("ema")
            if mid is None:
                return orders, 0, json.dumps(data)
            prior = data.get("ema", mid)
            ema = 0.02 * mid + 0.98 * prior
            data["ema"] = ema
            pos = state.position.get(VOLATILE, 0)
            # Reserve sufficient capacity for full fills on either side.
            size_buy = min(20, LIMIT - pos)
            size_sell = min(20, LIMIT + pos)
            buy_price = min(bid + 1, int(ema - 3)) if bid is not None else int(ema - 5)
            sell_price = max(ask - 1, int(ema + 3)) if ask is not None else int(ema + 5)
            out = []
            if size_buy > 0 and (ask is None or buy_price < ask):
                out.append(Order(VOLATILE, int(buy_price), int(size_buy)))
            if size_sell > 0 and (bid is None or sell_price > bid):
                out.append(Order(VOLATILE, int(sell_price), -int(size_sell)))
            if out:
                orders[VOLATILE] = out
        return orders, 0, json.dumps(data)
