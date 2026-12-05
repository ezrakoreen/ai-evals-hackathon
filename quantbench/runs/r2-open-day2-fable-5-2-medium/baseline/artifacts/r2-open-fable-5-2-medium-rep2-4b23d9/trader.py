import json
from datamodel import Order, TradingState

TREND = "PRODUCT_868006"
MR = "PRODUCT_062308"
LIMIT = 80

P = {
    "slope": 0.001,      # TREND fair value drift per timestamp unit (0.1 per tick), fitted on 3 days
    "t_take": 8.0,
    "t_take2": 2.0,      # TREND: take threshold when only refilling the last t_ask_qty units       # TREND: buy asks up to fair + t_take while below target
    "t_sell_edge": 4.0,  # TREND: min edge above fair for passive asks
    "t_buy_edge": 4.0,   # TREND: passive bid at most fair - this
    "t_ask_qty": 20,     # TREND: size of the passive ask when fully long
    "m_anchor": 10000.0, # MR long-run mean
    "m_w": 0.5,          # MR weight of anchor in fair value
    "m_alpha": 0.1,      # MR EMA speed of the book mid
    "m_take": 0.0,       # MR take edge
    "m_edge": 2.0,       # MR min passive edge
    "m_skew": 0.03,
    "m_pos": 0.0,        # MR target position per unit of (anchor - ema)      # MR inventory skew per unit
}


def book_mid(depth):
    if depth.buy_orders and depth.sell_orders:
        return (min(depth.buy_orders) + max(depth.sell_orders)) / 2.0
    return None


class Trader:
    def run(self, state: TradingState):
        try:
            mem = json.loads(state.traderData) if state.traderData else {}
        except Exception:
            mem = {}
        result = {}
        for prod, depth in state.order_depths.items():
            pos = state.position.get(prod, 0)
            if prod == TREND:
                result[prod] = self.trend(state, depth, pos, mem)
            elif prod == MR:
                result[prod] = self.meanrev(depth, pos, mem)
        return result, 0, json.dumps(mem)

    def trend(self, state, depth, pos, mem):
        ts = state.timestamp
        wm = book_mid(depth)
        if wm is not None:
            n = mem.get("tn", 0)
            c = mem.get("tc", 0.0)
            x = wm - P["slope"] * ts
            # robust: ignore outliers once we have an estimate
            if n < 5 or abs(x - c) < 6:
                n += 1
                c += (x - c) / min(n, 500)
                mem["tn"], mem["tc"] = n, c
        if "tc" not in mem:
            # no two-sided book seen yet: just buy what is offered (drift is upward)
            orders = []
            room = LIMIT - pos
            for a in sorted(depth.sell_orders):
                q = min(-depth.sell_orders[a], room)
                if q > 0:
                    orders.append(Order(TREND, a, q)); room -= q
            return orders
        fair = mem["tc"] + P["slope"] * ts
        orders = []
        buy_room = LIMIT - pos
        sell_room = LIMIT + pos
        # take asks: aggressively while not full (drift pays for the spread)
        for a in sorted(depth.sell_orders):
            thr = P["t_take"] if buy_room > P["t_ask_qty"] else P["t_take2"]
            if a <= fair + thr and buy_room > 0:
                q = min(-depth.sell_orders[a], buy_room)
                orders.append(Order(TREND, a, q)); buy_room -= q
        # take bids only if they are clearly above fair
        sold = 0
        for b in sorted(depth.buy_orders, reverse=True):
            if b >= fair + P["t_sell_edge"] and sell_room - sold > 0:
                q = min(depth.buy_orders[b], sell_room - sold, P["t_ask_qty"] - sold)
                if q > 0:
                    orders.append(Order(TREND, b, -q)); sold += q
        # passive bid to refill
        if buy_room > 0:
            bb = max(depth.buy_orders) if depth.buy_orders else int(fair) - 8
            px = int(fair - P["t_buy_edge"])
            if depth.sell_orders:
                px = min(px, min(depth.sell_orders) - 1)
            orders.append(Order(TREND, px, buy_room))
        # passive ask: sell a little rich, re-buy cheaper
        q = min(P["t_ask_qty"] - sold, sell_room - sold)
        if q > 0:
            ba = min(depth.sell_orders) if depth.sell_orders else int(fair) + 9
            px = max(ba - 1, int(fair + P["t_sell_edge"]) + 1)
            orders.append(Order(TREND, px, -q))
        return orders

    def meanrev(self, depth, pos, mem):
        wm = book_mid(depth)
        e = mem.get("me")
        if wm is not None:
            e = wm if e is None else e + P["m_alpha"] * (wm - e)
            mem["me"] = e
        if e is None:
            e = P["m_anchor"]
        fair = P["m_w"] * P["m_anchor"] + (1 - P["m_w"]) * e
        target = max(-LIMIT, min(LIMIT, P["m_pos"] * (P["m_anchor"] - e)))
        fair_adj = fair - P["m_skew"] * (pos - target)
        orders = []
        buy_room = LIMIT - pos
        sell_room = LIMIT + pos
        for a in sorted(depth.sell_orders):
            if a <= fair_adj - P["m_take"] and buy_room > 0:
                q = min(-depth.sell_orders[a], buy_room)
                orders.append(Order(MR, a, q)); buy_room -= q
        for b in sorted(depth.buy_orders, reverse=True):
            if b >= fair_adj + P["m_take"] and sell_room > 0:
                q = min(depth.buy_orders[b], sell_room)
                orders.append(Order(MR, b, -q)); sell_room -= q
        if buy_room > 0:
            bb = max(depth.buy_orders) if depth.buy_orders else int(fair) - 9
            px = min(bb + 1, int(fair_adj - P["m_edge"]))
            orders.append(Order(MR, px, buy_room))
        if sell_room > 0:
            ba = min(depth.sell_orders) if depth.sell_orders else int(fair) + 9
            px = max(ba - 1, int(fair_adj + P["m_edge"]) + 1)
            orders.append(Order(MR, px, -sell_room))
        return orders
