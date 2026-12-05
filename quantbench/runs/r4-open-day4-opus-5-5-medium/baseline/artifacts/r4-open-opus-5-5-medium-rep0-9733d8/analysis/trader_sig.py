from datamodel import Order, TradingState
import json

LIMITS = {
    "PRODUCT_044557": 300, "PRODUCT_154776": 300, "PRODUCT_338180": 300,
    "PRODUCT_444310": 300, "PRODUCT_486670": 200, "PRODUCT_487297": 300,
    "PRODUCT_540455": 300, "PRODUCT_589762": 300, "PRODUCT_640042": 300,
    "PRODUCT_649366": 300, "PRODUCT_930595": 200, "PRODUCT_954072": 300,
}
UNDER = "PRODUCT_486670"
# Deep ITM calls: fair = S - K (time value ~0 in data)
DEEP = {"PRODUCT_338180": 4000, "PRODUCT_487297": 4500}
# Products we market make, with (min edge from fair, quote size, skew per unit)
MM = {
    "PRODUCT_930595": (1.0, 20, 0.08),
    "PRODUCT_486670": (0.5, 20, 0.04),
    "PRODUCT_338180": (1.0, 15, 0.02),
    "PRODUCT_487297": (1.0, 15, 0.02),
}
ALPHA = 0.7
SIG_BIAS = 2.0  # fair shift after informed BOT_001 buy in underlying
SIG_TICKS = 1000  # EMA weight of mid (fair estimate, mean-reverting noise filter)


class Trader:
    def run(self, state: TradingState):
        try:
            mem = json.loads(state.traderData) if state.traderData else {}
        except Exception:
            mem = {}
        result = {}
        mids = {}
        for p, d in state.order_depths.items():
            if d.buy_orders and d.sell_orders:
                mids[p] = (max(d.buy_orders) + min(d.sell_orders)) / 2
        for t in state.market_trades.get(UNDER, []):
            if t.buyer == "BOT_001":
                mem["sig"] = state.timestamp
        sig_on = "sig" in mem and state.timestamp - mem["sig"] <= SIG_TICKS
        for p, (edge, size, skew) in MM.items():
            d = state.order_depths.get(p)
            if d is None or not d.buy_orders or not d.sell_orders:
                continue
            bb, ba = max(d.buy_orders), min(d.sell_orders)
            if p in DEEP and UNDER in mids:
                raw = mids[UNDER] - DEEP[p]
            else:
                raw = mids[p]
            ema = mem.get(p, raw)
            ema = ema + ALPHA * (raw - ema)
            mem[p] = ema
            pos = state.position.get(p, 0)
            lim = LIMITS[p]
            fair = ema - skew * pos
            if sig_on and (p == UNDER or p in DEEP):
                fair += SIG_BIAS
            orders = []
            buy_cap = lim - pos
            sell_cap = lim + pos
            # take mispriced quotes
            for a in sorted(d.sell_orders):
                if a <= fair - edge and buy_cap > 0:
                    q = min(-d.sell_orders[a], buy_cap)
                    orders.append(Order(p, a, q)); buy_cap -= q
            for b in sorted(d.buy_orders, reverse=True):
                if b >= fair + edge and sell_cap > 0:
                    q = min(d.buy_orders[b], sell_cap)
                    orders.append(Order(p, b, -q)); sell_cap -= q
            # passive quotes inside spread
            bid = min(bb + 1, int(fair - edge))
            ask = max(ba - 1, int(-(-(fair + edge) // 1)))
            if bid >= ask:
                bid, ask = ask - 1, bid + 1
            if buy_cap > 0:
                orders.append(Order(p, bid, min(size, buy_cap)))
            if sell_cap > 0:
                orders.append(Order(p, ask, -min(size, sell_cap)))
            result[p] = orders
        return result, 0, json.dumps(mem)
