import json
import math
from datamodel import Order, TradingState

_C = {"SIG_B":2,"SPAN":6000,"SKEW":{"PRODUCT_486670":10.0,"PRODUCT_930595":10.0}}
UND = "PRODUCT_486670"
OTH = "PRODUCT_930595"
LIMITS = {UND: 200, OTH: 200}
STRIKES = {"PRODUCT_044557": 5400, "PRODUCT_154776": 6500, "PRODUCT_338180": 4000,
           "PRODUCT_444310": 6000, "PRODUCT_487297": 4500, "PRODUCT_540455": 5200,
           "PRODUCT_589762": 5500, "PRODUCT_640042": 5300, "PRODUCT_649366": 5000,
           "PRODUCT_954072": 5100}
SKIP = {"PRODUCT_154776", "PRODUCT_444310"}
EDGE = _C.get("EDGE", {})
DEF_EDGE = _C.get("DE", 1.0)
SKEW = _C.get("SKEW", {UND: 15.0, OTH: 15.0})
DEF_SKEW = _C.get("DS", 6.0)
SPAN = _C.get("SPAN", 3000)
MRK = _C.get("MRK", {UND: 0.5, OTH: 0.5})   # fair shift per unit deviation from EMA
OPT_MR = _C.get("OPT_MR", 0.3)              # option fair shift = OPT_MR * delta * und deviation
SIGMA = 0.0126                               # implied vol per sqrt(day), fitted on dev days
WARM = _C.get("WARM", 300)
TAKE = _C.get("TAKE", {UND: 4.0, OTH: 4.0})
DEF_TAKE = _C.get("DT", 2.0)
SIG_B = _C.get("SIG_B", 2.0)    # fair bump after an informed-bot buy in the underlying
SIG_D = _C.get("SIG_D", 0.95)   # per-tick decay of that bump
SIG_OPT = _C.get("SIG_OPT", 1.0)
INFORMED = "BOT_001"
TTE = _C.get("TTE", 4.0)


def _ncdf(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def wall_mid(od):
    wb = max(od.buy_orders, key=lambda k: (od.buy_orders[k], -k))
    wa = max(od.sell_orders, key=lambda k: (-od.sell_orders[k], k))
    return (wb + wa) / 2.0


class Trader:
    def run(self, state: TradingState):
        try:
            mem = json.loads(state.traderData) if state.traderData else {}
        except Exception:
            mem = {}
        ema = mem.get("ema", {})
        n = mem.get("n", 0) + 1
        alpha = max(2.0 / (SPAN + 1.0), 1.0 / n)
        dev = {}
        for p in (UND, OTH):
            od = state.order_depths.get(p)
            if od and od.buy_orders and od.sell_orders:
                f = wall_mid(od)
                e = ema.get(p, f)
                e += alpha * (f - e)
                ema[p] = e
                dev[p] = (f - e) if n > WARM else 0.0
        S = None
        odu = state.order_depths.get(UND)
        if odu and odu.buy_orders and odu.sell_orders:
            S = wall_mid(odu)

        sig = mem.get("sig", 0.0) * SIG_D
        for tr in state.market_trades.get(UND, []):
            if tr.buyer == INFORMED:
                sig += SIG_B
            elif tr.seller == INFORMED:
                sig -= SIG_B
        sig = max(-3 * SIG_B, min(3 * SIG_B, sig))

        orders = {}
        for p, od in state.order_depths.items():
            if p in SKIP or not od.buy_orders or not od.sell_orders:
                continue
            lim = LIMITS.get(p, 300)
            pos = state.position.get(p, 0)
            bb = max(od.buy_orders)
            ba = min(od.sell_orders)
            fair = wall_mid(od)
            shift = 0.0
            if p in dev:
                shift = -MRK.get(p, 0.0) * dev[p]
                if p == UND:
                    shift += sig
            elif p in STRIKES and S is not None and UND in dev:
                K = STRIKES[p]
                T = max(TTE - n / 10000.0, 0.5)  # only used for a rough delta
                d1 = (math.log(S / K) + 0.5 * SIGMA * SIGMA * T) / (SIGMA * math.sqrt(T))
                dl = _ncdf(d1)
                shift = -OPT_MR * dl * dev[UND] + SIG_OPT * dl * sig
            edge = EDGE.get(p, DEF_EDGE)
            fa = fair + shift - SKEW.get(p, DEF_SKEW) * pos / lim
            ol = []
            buy_cap = lim - pos
            sell_cap = lim + pos
            te = TAKE.get(p, DEF_TAKE)
            for a in sorted(od.sell_orders):
                if a <= fa - te and buy_cap > 0:
                    q = min(-od.sell_orders[a], buy_cap)
                    ol.append(Order(p, a, q))
                    buy_cap -= q
            for b in sorted(od.buy_orders, reverse=True):
                if b >= fa + te and sell_cap > 0:
                    q = min(od.buy_orders[b], sell_cap)
                    ol.append(Order(p, b, -q))
                    sell_cap -= q
            bid = min(bb + 1, math.floor(fa - edge))
            ask = max(ba - 1, math.ceil(fa + edge))
            if buy_cap > 0 and 0 < bid < ba:
                ol.append(Order(p, bid, buy_cap))
            if sell_cap > 0 and ask > bb:
                ol.append(Order(p, ask, -sell_cap))
            if ol:
                orders[p] = ol
        return orders, 0, json.dumps({"ema": ema, "n": n, "sig": sig})
