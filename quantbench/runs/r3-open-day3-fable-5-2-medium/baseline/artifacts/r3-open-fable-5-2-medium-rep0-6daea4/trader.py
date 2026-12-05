from datamodel import Order, TradingState

LIMITS = {
    'PRODUCT_486670': 200, 'PRODUCT_930595': 200,
    'PRODUCT_044557': 300, 'PRODUCT_154776': 300, 'PRODUCT_338180': 300,
    'PRODUCT_444310': 300, 'PRODUCT_487297': 300, 'PRODUCT_540455': 300,
    'PRODUCT_589762': 300, 'PRODUCT_640042': 300, 'PRODUCT_649366': 300,
    'PRODUCT_954072': 300,
}
# max quote size per side per tick
SIZE = {'PRODUCT_486670': 60, 'PRODUCT_930595': 40}
DEFAULT_SIZE = 30
SOFT = 0.2  # fraction of limit beyond which we stop improving on the adding side


class Trader:
    def run(self, state: TradingState):
        orders = {}
        for prod, od in state.order_depths.items():
            lim = LIMITS.get(prod)
            if lim is None or not od.buy_orders or not od.sell_orders:
                continue
            bb = max(od.buy_orders)
            ba = min(od.sell_orders)
            if ba - bb < 2:
                continue  # no room to quote inside the spread
            pos = state.position.get(prod, 0)
            mid = (bb + ba) / 2.0
            size = SIZE.get(prod, DEFAULT_SIZE)
            bid = bb + 1
            ask = ba - 1
            # inventory skew: when long, stop improving the bid and tighten the ask (and vice versa)
            if pos > SOFT * lim:
                bid = bb
                ask = max(ask - 1, int(mid) + 1) if ba - bb >= 4 else ask
            elif pos < -SOFT * lim:
                ask = ba
                bid = min(bid + 1, int(mid + 0.5) - 1) if ba - bb >= 4 else bid
            if bid >= ask:
                if pos > 0:
                    bid = bb
                else:
                    ask = ba
            ol = []
            bq = min(size, lim - pos)
            sq = min(size, lim + pos)
            if bq > 0 and bid < ask:
                ol.append(Order(prod, int(bid), int(bq)))
            if sq > 0 and bid < ask:
                ol.append(Order(prod, int(ask), -int(sq)))
            if ol:
                orders[prod] = ol
        return orders, 0, ""
