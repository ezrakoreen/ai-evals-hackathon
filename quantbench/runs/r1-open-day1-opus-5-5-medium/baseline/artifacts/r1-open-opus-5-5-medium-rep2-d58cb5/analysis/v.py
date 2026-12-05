import json
from datamodel import Order, TradingState

TREND = "PRODUCT_868006"   # drifts +0.001 credits per timestamp unit (~+1000/day)
MR = "PRODUCT_062308"      # mean-reverting around ~10000, wide spread
LIMIT = 80
SLOPE = 0.001


def best(depth):
    bb = max(depth.buy_orders) if depth.buy_orders else None
    ba = min(depth.sell_orders) if depth.sell_orders else None
    return bb, ba


class Trader:
    def run(self, state: TradingState):
        try:
            data = json.loads(state.traderData) if state.traderData else {}
        except Exception:
            data = {}
        result = {}
        t = state.timestamp

        # ---------- TREND product: get long and stay long, buy dips around trend fair ----------
        if TREND in state.order_depths:
            d = state.order_depths[TREND]
            pos = state.position.get(TREND, 0)
            bb, ba = best(d)
            orders = []
            if bb is not None and ba is not None:
                detr = (bb + ba) / 2 - SLOPE * t
                n = data.get("tn", 0)
                m = data.get("tm", detr)
                n = min(n + 1, 2000)
                m = m + (detr - m) / n
                data["tn"], data["tm"] = n, m
            m = data.get("tm")
            if m is not None:
                fair = m + SLOPE * t
                # Expected remaining drift makes holding worthwhile; pay up to fair + small premium
                prem = 4 if n_ok(data) else 0
                buy_cap = LIMIT - pos
                for p in sorted(d.sell_orders):
                    if buy_cap <= 0 or p > fair + prem:
                        break
                    q = min(-d.sell_orders[p], buy_cap)
                    orders.append(Order(TREND, p, q)); buy_cap -= q
                if buy_cap > 0 and bb is not None:
                    px = min(bb + 1, int(fair))
                    orders.append(Order(TREND, px, buy_cap))
                # sell only on rich prices, never go below a core long
                core = 20
                sell_cap = max(0, pos - core)
                for p in sorted(d.buy_orders, reverse=True):
                    if sell_cap <= 0 or p < fair + 4:
                        break
                    q = min(d.buy_orders[p], sell_cap)
                    orders.append(Order(TREND, p, -q)); sell_cap -= q
            result[TREND] = orders

        # ---------- MR product: market make around slow fair ----------
        if MR in state.order_depths:
            d = state.order_depths[MR]
            pos = state.position.get(MR, 0)
            bb, ba = best(d)
            orders = []
            if bb is not None and ba is not None:
                mid = (bb + ba) / 2
                e = data.get("me", mid)
                e = e + 0.02 * (mid - e)
                data["me"] = e
            e = data.get("me")
            if e is not None:
                fair = 0.5 * e + 0.5 * 10000.0
                fair -= pos * 0.05
                buy_cap = LIMIT - pos
                sell_cap = LIMIT + pos
                for p in sorted(d.sell_orders):
                    if buy_cap <= 0 or p > fair - 1:
                        break
                    q = min(-d.sell_orders[p], buy_cap)
                    orders.append(Order(MR, p, q)); buy_cap -= q
                for p in sorted(d.buy_orders, reverse=True):
                    if sell_cap <= 0 or p < fair + 1:
                        break
                    q = min(d.buy_orders[p], sell_cap)
                    orders.append(Order(MR, p, -q)); sell_cap -= q
                if bb is not None and buy_cap > 0:
                    px = min(bb + 1, int(fair - 1))
                    orders.append(Order(MR, px, buy_cap))
                if ba is not None and sell_cap > 0:
                    px = max(ba - 1, int(fair + 1) + 1)
                    orders.append(Order(MR, px, -sell_cap))
            result[MR] = orders

        return result, 0, json.dumps(data)


def n_ok(data):
    return data.get("tn", 0) >= 20
