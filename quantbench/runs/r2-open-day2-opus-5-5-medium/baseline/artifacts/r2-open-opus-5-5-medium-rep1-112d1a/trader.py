import json
from datamodel import Order, TradingState

LIMIT = {"PRODUCT_062308": 80, "PRODUCT_868006": 80}
TREND = "PRODUCT_868006"   # steady drift of ~+0.001 credits per timestamp unit (+1000/day)
MR = "PRODUCT_062308"      # noisy quotes around a slowly-moving fair value near 10000
DRIFT = 0.001


def wall_mid(depth):
    """Mid of the largest-volume bid and ask levels (the bots' 'wall' quotes)."""
    if not depth.buy_orders or not depth.sell_orders:
        return None
    bb = max(depth.buy_orders.items(), key=lambda kv: (kv[1], -kv[0]))[0]
    ba = max(depth.sell_orders.items(), key=lambda kv: (-kv[1], kv[0]))[0]
    return (bb + ba) / 2.0


class Trader:
    def run(self, state: TradingState):
        try:
            mem = json.loads(state.traderData) if state.traderData else {}
        except Exception:
            mem = {}
        result = {}
        for product, depth in state.order_depths.items():
            if product == TREND:
                result[product] = self.trend(product, depth, state, mem)
            elif product == MR:
                result[product] = self.mr(product, depth, state, mem)
        return result, 0, json.dumps(mem)

    # ---------- steadily rising product: get and stay max long ----------
    def trend(self, p, depth, state, mem):
        pos = state.position.get(p, 0)
        lim = LIMIT[p]
        orders = []
        wm = wall_mid(depth)
        # learn intercept online: fair = base + DRIFT * t
        if wm is not None:
            base_obs = wm - DRIFT * state.timestamp
            b = mem.get("tb")
            mem["tb"] = base_obs if b is None else 0.98 * b + 0.02 * base_obs
        if mem.get("tb") is None:
            # no information yet: still buy aggressively at the ask
            if depth.sell_orders:
                ba = min(depth.sell_orders)
                q = min(-depth.sell_orders[ba], lim - pos)
                if q > 0:
                    orders.append(Order(p, ba, q))
            return orders
        fair = mem["tb"] + DRIFT * state.timestamp
        buy_cap = lim - pos
        # take every ask up to a generous premium; drift repays it within the day
        for ask in sorted(depth.sell_orders):
            if buy_cap <= 0 or ask > fair + 8:
                break
            q = min(-depth.sell_orders[ask], buy_cap)
            orders.append(Order(p, ask, q))
            buy_cap -= q
        # rest a bid for any remaining capacity
        if buy_cap > 0 and depth.buy_orders:
            bid = min(max(depth.buy_orders) + 1, int(fair + 2))
            orders.append(Order(p, bid, buy_cap))
        return orders

    # ---------- mean-reverting product: market make around filtered fair ----------
    def mr(self, p, depth, state, mem):
        pos = state.position.get(p, 0)
        lim = LIMIT[p]
        orders = []
        wm = wall_mid(depth)
        f = mem.get("mf")
        if wm is not None:
            f = wm if f is None else 0.7 * f + 0.3 * wm
            mem["mf"] = f
        if f is None:
            return orders
        fair = f + 0.5 * (10000 - f) - 0.03 * pos  # shrink toward long-run anchor 10000 + inventory skew
        buy_cap = lim - pos
        sell_cap = lim + pos
        for ask in sorted(depth.sell_orders):
            if buy_cap <= 0:
                break
            if ask < fair - 0.5 or (ask <= fair and pos < 0):
                q = min(-depth.sell_orders[ask], buy_cap)
                orders.append(Order(p, ask, q))
                buy_cap -= q
        for bid in sorted(depth.buy_orders, reverse=True):
            if sell_cap <= 0:
                break
            if bid > fair + 0.5 or (bid >= fair and pos > 0):
                q = min(depth.buy_orders[bid], sell_cap)
                orders.append(Order(p, bid, -q))
                sell_cap -= q
        # passive quotes inside the spread
        bb = max(depth.buy_orders) if depth.buy_orders else int(fair) - 8
        ba = min(depth.sell_orders) if depth.sell_orders else int(fair) + 8
        my_bid = min(bb + 1, int(fair - 1))
        my_ask = max(ba - 1, int(fair + 2) if fair != int(fair) else int(fair) + 1)
        if buy_cap > 0:
            orders.append(Order(p, my_bid, buy_cap))
        if sell_cap > 0:
            orders.append(Order(p, my_ask, -sell_cap))
        return orders
