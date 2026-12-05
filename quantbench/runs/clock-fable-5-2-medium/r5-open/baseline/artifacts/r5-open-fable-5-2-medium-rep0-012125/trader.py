import json
import math
from datamodel import Order, TradingState

LIMIT = 10
SKEW = 0.15        # fair-value shift per unit of inventory (credits)
PASS_EDGE = 1.0    # minimum edge vs fair for passive quotes
GRIDS = (100, 50, 20, 10)   # candidate rounding grids, largest first
TOL = {100: 2.5, 50: 2.5, 20: 0.0, 10: 0.0}
ON = {100: 3, 50: 3, 20: 8, 10: 6}      # on-grid run score needed to switch the regime on
CAP = {100: 6, 50: 6, 20: 14, 10: 12}
DEC = {100: 2, 50: 2, 20: 3, 10: 3}
SIGMA = 9.5        # per-tick std of the unrounded price (typical of all products)
TAKE_FRAC = 0.12   # take when edge vs filtered fair exceeds TAKE_FRAC * grid
TAKE_MIN_GRID = 50
TAKE_SCORE = 5     # on-grid run score required before crossing the spread
CELL_OFF = 0.0     # 0 = round-to-nearest
SQ2 = math.sqrt(2.0)
SQ2PI = math.sqrt(2.0 * math.pi)


def _phi(x):
    return math.exp(-0.5 * x * x) / SQ2PI


def _Phi(x):
    return 0.5 * (1.0 + math.erf(x / SQ2))


def trunc(m, v, lo, hi):
    """Mean/variance of N(m, v) truncated to [lo, hi]."""
    s = math.sqrt(v)
    a = (lo - m) / s; b = (hi - m) / s
    Z = _Phi(b) - _Phi(a)
    if Z < 1e-6:
        if m < lo:
            return lo + 0.5 * s * 0.3, v * 0.1
        return hi - 0.5 * s * 0.3, v * 0.1
    pa = _phi(a); pb = _phi(b)
    d = (pa - pb) / Z
    nm = m + s * d
    nv = v * (1.0 + (a * pa - b * pb) / Z - d * d)
    return nm, max(nv, 1.0)


class Trader:
    def run(self, state: TradingState):
        try:
            st = json.loads(state.traderData) if state.traderData else {}
        except Exception:
            st = {}
        res = {}
        for p, d in state.order_depths.items():
            if not d.buy_orders or not d.sell_orders:
                continue
            bb = max(d.buy_orders); ba = min(d.sell_orders)
            mid = (bb + ba) / 2.0
            pos = state.position.get(p, 0)
            s = st.get(p)
            if s is None or len(s) != len(GRIDS) + 3:
                s = [0] * len(GRIDS) + [0, mid, 0.0]   # emas..., active grid, mean, var
            n = len(GRIDS)
            g = 0; score = 0
            for i, gg in enumerate(GRIDS):
                near = abs(mid - round(mid / gg) * gg) <= TOL[gg]
                s[i] = min(CAP[gg], s[i] + 1) if near else max(0, s[i] - DEC[gg])
                if not g and s[i] >= ON[gg]:
                    g = gg; score = s[i]
            fair = mid
            on_grid = False
            if g:
                lvl = round(mid / g) * g
                on_grid = abs(mid - lvl) <= TOL[g]
                if s[n] != g:
                    s[n] = g; s[n + 1] = lvl + CELL_OFF * g if on_grid else mid; s[n + 2] = g * g / 12.0
                else:
                    s[n + 2] += SIGMA * SIGMA
                    if on_grid:
                        lo = lvl - g / 2.0 + CELL_OFF * g
                        s[n + 1], s[n + 2] = trunc(s[n + 1], s[n + 2], lo, lo + g)
                fair = s[n + 1]
            else:
                s[n] = 0; s[n + 1] = mid; s[n + 2] = 0.0
            st[p] = [round(x, 3) for x in s]
            f = fair - SKEW * pos
            o = []
            buy_cap = LIMIT - pos; sell_cap = LIMIT + pos
            # ---- take quotes that are clearly mispriced vs the filtered fair value
            if g >= TAKE_MIN_GRID and on_grid and score >= TAKE_SCORE:
                te = TAKE_FRAC * g
                for px in sorted(d.sell_orders):
                    if buy_cap <= 0 or px > f - te: break
                    q = min(buy_cap, -d.sell_orders[px]); o.append(Order(p, px, q)); buy_cap -= q
                for px in sorted(d.buy_orders, reverse=True):
                    if sell_cap <= 0 or px < f + te: break
                    q = min(sell_cap, d.buy_orders[px]); o.append(Order(p, px, -q)); sell_cap -= q
            # ---- passive quotes inside the spread
            bpx = min(bb + 1, math.floor(f - PASS_EDGE), ba - 1)
            apx = max(ba - 1, math.ceil(f + PASS_EDGE), bb + 1)
            if buy_cap > 0: o.append(Order(p, int(bpx), buy_cap))
            if sell_cap > 0: o.append(Order(p, int(apx), -sell_cap))
            res[p] = o
        return res, 0, json.dumps(st, separators=(",", ":"))
