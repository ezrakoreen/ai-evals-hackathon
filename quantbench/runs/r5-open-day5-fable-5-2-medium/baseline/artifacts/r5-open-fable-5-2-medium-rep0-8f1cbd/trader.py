import json
from datamodel import Order, TradingState

LIMIT = 10
WIN = 60            # ticks used to detect a quantised (rounded) mid
GRIDS = (100, 50, 20)
OVERSHOOT = 6.0     # typical latent overshoot past the rounding boundary at a flip
MIN_EDGE = 5.0
MM_ON = True
MM_EDGE = 1         # improve best quote by this much
MM_SIZE = 10


class Trader:
    def run(self, state: TradingState):
        try:
            S = json.loads(state.traderData) if state.traderData else {}
        except Exception:
            S = {}
        orders = {}
        for prod, od in state.order_depths.items():
            if not od.buy_orders or not od.sell_orders:
                continue
            bb = max(od.buy_orders); ba = min(od.sell_orders)
            mid = (bb + ba) / 2.0
            pos = state.position.get(prod, 0)
            st = S.get(prod)
            if st is None:
                st = {"h": [], "lv": None, "dir": 0, "G": 0}
                S[prod] = st
            h = st["h"]; h.append(mid)
            if len(h) > WIN:
                del h[0]
            # --- detect rounding grid
            G = 0
            if len(h) >= 30:
                for g in GRIDS:
                    on = sum(1 for x in h if abs(x - round(x / g) * g) <= 2.01)
                    if on >= 0.9 * len(h):
                        G = g
                        break
            if G != st["G"]:
                st["G"] = G; st["lv"] = None; st["dir"] = 0
            ol = []
            if G:
                lv = round(mid / G) * G
                if st["lv"] is not None and lv != st["lv"]:
                    st["dir"] = 1 if lv > st["lv"] else -1
                st["lv"] = lv
                edge = G / 2.0 - OVERSHOOT - (ba - bb) / 2.0
                if st["dir"] != 0 and edge > MIN_EDGE:
                    target = -LIMIT * st["dir"]
                    d = target - pos
                    if d > 0:
                        ol.append(Order(prod, ba + 1, d))
                    elif d < 0:
                        ol.append(Order(prod, bb - 1, d))
            elif MM_ON:
                if pos != 0 and st["G"] == 0 and False:
                    pass
                bp = bb + MM_EDGE; ap = ba - MM_EDGE
                if pos >= 5:
                    bp = bb; ap = max(ap - 1, bb + 2)
                elif pos <= -5:
                    ap = ba; bp = min(bp + 1, ba - 2)
                if ap - bp >= 2:
                    bq = min(MM_SIZE, LIMIT - pos); aq = min(MM_SIZE, LIMIT + pos)
                    if bq > 0:
                        ol.append(Order(prod, bp, bq))
                    if aq > 0:
                        ol.append(Order(prod, ap, -aq))
            if ol:
                orders[prod] = ol
        return orders, 0, json.dumps(S, separators=(",", ":"))
