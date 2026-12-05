import math
from datamodel import Order, TradingState

LIMITS = {
    'PRODUCT_486670': 200, 'PRODUCT_930595': 200,
    'PRODUCT_044557': 300, 'PRODUCT_154776': 300, 'PRODUCT_338180': 300,
    'PRODUCT_444310': 300, 'PRODUCT_487297': 300, 'PRODUCT_540455': 300,
    'PRODUCT_589762': 300, 'PRODUCT_640042': 300, 'PRODUCT_649366': 300,
    'PRODUCT_954072': 300,
}
SIZE = {'PRODUCT_486670': 60, 'PRODUCT_930595': 40}
DEFAULT_SIZE = 30
SKEW = 2.0      # fair-value shift, in wall half-spreads, at full inventory
TAKE_EDGE = 1.0  # take inside quotes at least this far through the (skewed) fair value


class Trader:
    def run(self, state: TradingState):
        orders = {}
        for prod, od in state.order_depths.items():
            lim = LIMITS.get(prod)
            if lim is None or not od.buy_orders or not od.sell_orders:
                continue
            bb = max(od.buy_orders)
            ba = min(od.sell_orders)
            wb = min(od.buy_orders)   # outermost ("wall") quotes
            wa = max(od.sell_orders)
            if wa - wb < 2:
                continue
            pos = state.position.get(prod, 0)
            half = (wa - wb) / 2.0
            fair = (wa + wb) / 2.0 - SKEW * half * pos / lim
            size = SIZE.get(prod, DEFAULT_SIZE)
            ol = []
            buy_cap = lim - pos
            sell_cap = lim + pos
            # 1) take stray inside quotes priced through fair value
            for px in sorted(od.sell_orders):
                if px <= fair - TAKE_EDGE and buy_cap > 0:
                    q = min(-od.sell_orders[px], buy_cap)
                    ol.append(Order(prod, int(px), int(q)))
                    buy_cap -= q
                    if px == ba:
                        ba = min([p for p in od.sell_orders if p > px], default=wa + 1)
            for px in sorted(od.buy_orders, reverse=True):
                if px >= fair + TAKE_EDGE and sell_cap > 0:
                    q = min(od.buy_orders[px], sell_cap)
                    ol.append(Order(prod, int(px), -int(q)))
                    sell_cap -= q
                    if px == bb:
                        bb = max([p for p in od.buy_orders if p < px], default=wb - 1)
            # 2) quote one tick inside the remaining best quotes, never through fair
            bid = min(bb + 1, math.ceil(fair) - 1)
            ask = max(ba - 1, math.floor(fair) + 1)
            bq = min(size, buy_cap)
            sq = min(size, sell_cap)
            if bid < ask:
                if bq > 0:
                    ol.append(Order(prod, int(bid), int(bq)))
                if sq > 0:
                    ol.append(Order(prod, int(ask), -int(sq)))
            if ol:
                orders[prod] = ol
        return orders, 0, ""
