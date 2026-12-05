from datamodel import Order, TradingState

LIMITS = {"PRODUCT_486670": 200, "PRODUCT_930595": 200}
STRIKES = {"PRODUCT_338180": 4000, "PRODUCT_487297": 4500}
UND = "PRODUCT_486670"
SKIP = {"PRODUCT_154776", "PRODUCT_444310", "PRODUCT_540455", "PRODUCT_649366", "PRODUCT_954072"}
EDGE0 = 1.0
EDGES = {"PRODUCT_338180": 2, "PRODUCT_487297": 2, "PRODUCT_930595": 2}
SKEW = 0.05


def wall_mid(d):
    if not d.buy_orders or not d.sell_orders:
        return None
    bb = max(d.buy_orders.items(), key=lambda x: x[1])[0]
    ba = min(d.sell_orders.items(), key=lambda x: x[1])[0]
    return (bb + ba) / 2


class Trader:
    def run(self, state: TradingState):
        res = {}
        und_fair = None
        if UND in state.order_depths:
            und_fair = wall_mid(state.order_depths[UND])
        for p, d in state.order_depths.items():
            EDGE = EDGES.get(p, EDGE0)
            if p in SKIP or not d.buy_orders or not d.sell_orders:
                continue
            lim = LIMITS.get(p, 300)
            pos = state.position.get(p, 0)
            fair = wall_mid(d)
            if p in STRIKES and und_fair is not None:
                fair = und_fair - STRIKES[p] + OPT_PREM.get(p, 0.0)
            if fair is None:
                continue
            if GROUP and p in DELTA1:
                gpos = sum(state.position.get(q, 0) for q in DELTA1)
                fair_adj = fair - SKEW * (GW * gpos + (1 - GW) * pos) * (2 * EDGE)
            else:
                fair_adj = fair - SKEW * pos * (2 * EDGE)
            orders = []
            buy_cap = lim - pos
            sell_cap = lim + pos
            # take
            for a in sorted(d.sell_orders):
                if a < fair_adj - TAKE.get(p, 0.5) and buy_cap > 0:
                    q = min(-d.sell_orders[a], buy_cap)
                    orders.append(Order(p, a, q)); buy_cap -= q
            for b in sorted(d.buy_orders, reverse=True):
                if b > fair_adj + TAKE.get(p, 0.5) and sell_cap > 0:
                    q = min(d.buy_orders[b], sell_cap)
                    orders.append(Order(p, b, -q)); sell_cap -= q
            # make
            bb = max(d.buy_orders); ba = min(d.sell_orders)
            bid = min(bb + 1, int(fair_adj - EDGE + 0.999) if False else int(fair_adj - EDGE))
            ask = max(ba - 1, -int(-(fair_adj + EDGE)) )
            if bid < ask:
                if buy_cap > 0:
                    orders.append(Order(p, bid, min(buy_cap, QSIZE)))
                if sell_cap > 0:
                    orders.append(Order(p, ask, -min(sell_cap, QSIZE)))
            res[p] = orders
        return res, 0, ""


OPT_PREM = {}
TAKE = {}
QSIZE = 60

DELTA1 = (UND, 'PRODUCT_338180', 'PRODUCT_487297')
GROUP = True
GW = 0.5
