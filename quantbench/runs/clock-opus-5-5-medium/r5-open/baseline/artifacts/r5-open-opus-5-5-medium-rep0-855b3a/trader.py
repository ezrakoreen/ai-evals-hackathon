import json
from datamodel import Order, TradingState

LIMIT = 10
# Group 7: the five mid prices sum to ~50,000 (residual sd ~2.8 on dev days).
BASKET7 = ["PRODUCT_242760", "PRODUCT_357868", "PRODUCT_382922", "PRODUCT_604147", "PRODUCT_647030"]
BASKET7_SUM = 50000.0

EDGE = 1      # improve the best bid/ask by one tick (joining the touch gets no fills)
SKEW = 0.75   # fair-value shift per unit of inventory
REV = 0.0     # fair-value reversal factor on last mid change
REV_PRODUCTS = None  # None = all products


class Trader:
    def run(self, state: TradingState):
        result = {}
        try:
            prev = json.loads(state.traderData) if state.traderData else {}
        except Exception:
            prev = {}
        mids = {}
        for p, d in state.order_depths.items():
            if d.buy_orders and d.sell_orders:
                mids[p] = (max(d.buy_orders) + min(d.sell_orders)) / 2.0

        basket_ok = all(p in mids for p in BASKET7)
        tot7 = sum(mids[p] for p in BASKET7) if basket_ok else None

        for p, d in state.order_depths.items():
            if not d.buy_orders or not d.sell_orders:
                continue
            pos = state.position.get(p, 0)
            bb = max(d.buy_orders)
            ba = min(d.sell_orders)
            mid = mids[p]
            fair = mid
            if basket_ok and p in BASKET7:
                fair = BASKET7_SUM - (tot7 - mid)
            if REV and p in prev and (REV_PRODUCTS is None or p in REV_PRODUCTS):
                fair -= REV * (mid - prev[p])
            fair -= SKEW * pos

            buy_cap = LIMIT - pos
            sell_cap = LIMIT + pos
            bid = bb + EDGE
            ask = ba - EDGE
            if bid >= fair:
                bid = min(bid, int(fair - 0.5))
            if ask <= fair:
                ask = max(ask, int(fair + 1.5))
            if bid >= ba:
                bid = ba - 1
            if ask <= bb:
                ask = bb + 1
            if ask <= bid:
                continue
            orders = []
            if buy_cap > 0:
                orders.append(Order(p, int(bid), buy_cap))
            if sell_cap > 0:
                orders.append(Order(p, int(ask), -sell_cap))
            result[p] = orders
        return result, 0, json.dumps(mids)
