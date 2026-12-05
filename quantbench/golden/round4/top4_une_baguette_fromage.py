"""Round 4 reference: Une Baguette Fromage (claims 4th overall, 10th algorithmic after this round).

Re-implemented from the published description and parameters; no code copied. Parameters are the
ones in their published final options trader: the underlying is treated as mean-reverting around
5250 with band 17.93 (latched: long below, short above, flips only at the opposite band); each
option is bought or sold only when its price beats a Black-Scholes threshold evaluated at
5250 -/+ 17.93 x a per-strike factor, with a per-strike holding-time allowance for time decay
(both from their Monte Carlo); the 4000 strike is also market-made; strikes 6000 and 6500 are
skipped; the 10,000-level product is market-made around a blend of 10,000 and a momentum-corrected
mid. Their counterparty signal is switched off in the published parameters, so it is omitted.
One addition of ours: the day number, which they set by hand, is inferred on the first tick.
"""
import json
import math
from math import ceil, floor

from datamodel import Order

GEL = "PRODUCT_930595"      # the 10,000-level product (limit 200)
FRUIT = "PRODUCT_486670"    # the underlying (limit 200)
# option id -> strike, threshold scaling, average holding time after an up / down signal (days)
OPTIONS = {
    "PRODUCT_338180": (4000, 0.6375, 0.2089, 0.2879),
    "PRODUCT_487297": (4500, 0.6245, 0.3491, 0.3654),
    "PRODUCT_649366": (5000, 0.541, 0.235, 0.2432),
    "PRODUCT_954072": (5100, 0.4748, 0.0485, 0.0011),
    "PRODUCT_540455": (5200, 0.4678, 0.0075, 0.0784),
    "PRODUCT_640042": (5300, 0.374, 0.0306, 0.0319),
    "PRODUCT_044557": (5400, 0.1545, 0.0124, 0.1502),
    "PRODUCT_589762": (5500, 0.1899, 0.399, 0.3931),
    "PRODUCT_444310": (6000, 1.0, 1.0, 1.0),
    "PRODUCT_154776": (6500, 1.0, 1.0, 1.0),
}
MM_OPTIONS = {"PRODUCT_338180"}                      # the 4000 strike is also market-made
EXCLUDED_OPTIONS = {"PRODUCT_444310", "PRODUCT_154776"}  # strikes 6000 and 6500 are not traded

MAX_OPT, MAX_STOCK = 300, 200
GEL_GAMMA = 1 / 12 * MAX_STOCK
GEL_MEAN, GEL_ALPHA, GEL_MR_WEIGHT = 10000, 0.1, 0.6
FRUIT_MEAN, OMEGA = 5250, 17.93
MM_BUFFER = 20
IV_MIN, IV_MAX, IV_ITER = 1e-4, 20.0, 60
SMILE_A, SMILE_B = 0.255628, 8.799657
EXPIRY_DAYS = 7


def ncdf(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def bs_call(S, K, T, sigma):
    if T <= 0 or sigma <= 0:
        return max(0.0, S - K)
    d1 = (math.log(S / K) + 0.5 * sigma ** 2 * T) / (sigma * math.sqrt(T))
    return S * ncdf(d1) - K * ncdf(d1 - sigma * math.sqrt(T))


def wall_mid(od):
    bids = sorted(od.buy_orders, reverse=True)
    asks = sorted(od.sell_orders)
    if len(bids) >= 2 and len(asks) >= 2:
        return (bids[1] + asks[1]) / 2
    if bids and asks:
        return (bids[0] + asks[0]) / 2
    return None


def touch(od):
    bb = max(od.buy_orders) if od.buy_orders else None
    ba = min(od.sell_orders) if od.sell_orders else None
    return bb, ba, (od.buy_orders[bb] if bb is not None else None), (od.sell_orders[ba] if ba is not None else None)


def reach(symbol, od, pos, target, max_buy=None, min_sell=None):
    """Take through the book to move from pos to target, within an optional price limit."""
    out, diff = [], target - pos
    if diff > 0:
        for a in sorted(od.sell_orders):
            if diff <= 0:
                break
            if max_buy is not None and a > max_buy:
                continue
            q = min(diff, -od.sell_orders[a])
            if q > 0:
                out.append(Order(symbol, a, q))
                diff -= q
    elif diff < 0:
        for b in sorted(od.buy_orders, reverse=True):
            if diff >= 0:
                break
            if min_sell is not None and b < min_sell:
                continue
            q = min(-diff, od.buy_orders[b])
            if q > 0:
                out.append(Order(symbol, b, -q))
                diff += q
    return out


class Trader:
    def run(self, state):
        m = json.loads(state.traderData) if state.traderData else {}
        self.fruit_mid = m.get("f", FRUIT_MEAN)
        self.gel_mid = m.get("g", GEL_MEAN)
        self.gel_ema = m.get("e", GEL_MEAN)
        self.regime = m.get("r", "neutral")
        self.iv_sum = m.get("s", {})
        self.iv_n = m.get("n", {})
        self.day = m.get("d")
        orders = {}
        if GEL in state.order_depths:
            orders[GEL] = self.gel_orders(state)
        orders.update(self.fruit_and_options(state))
        data = json.dumps({"f": self.fruit_mid, "g": self.gel_mid, "e": self.gel_ema, "r": self.regime,
                           "s": self.iv_sum, "n": self.iv_n, "d": self.day}, separators=(",", ":"))
        return orders, 0, data

    # ---- the 10,000-level product: fair value blends a fixed mean with a momentum-corrected mid
    def gel_orders(self, state):
        out = []
        pos = state.position.get(GEL, 0)
        od = state.order_depths[GEL]
        bids, asks = dict(od.buy_orders), dict(od.sell_orders)
        mid = wall_mid(od)
        if mid is None:
            mid = self.gel_mid
        self.gel_mid = mid
        self.gel_ema = GEL_ALPHA * mid + (1 - GEL_ALPHA) * self.gel_ema
        base = GEL_MR_WEIGHT * GEL_MEAN + (1 - GEL_MR_WEIGHT) * (2 * mid - self.gel_ema)
        x = pos / MAX_STOCK
        fv = base - (-GEL_GAMMA * x * x if x < 0 else GEL_GAMMA * x * x)
        bid_size, ask_size = MAX_STOCK - pos, -MAX_STOCK - pos
        bb = max(bids) if bids else None
        ba = min(asks) if asks else None
        if ba is not None and ba < fv - 2:
            size = min(bid_size, -asks[ba])
            if size > 0:
                out.append(Order(GEL, ba, size))
                bid_size -= size
                asks[ba] += size
                if asks[ba] >= 0:
                    del asks[ba]
                ba = min(asks) if asks else None
        if bb is not None and bb > fv + 2:
            size = max(ask_size, -bids[bb])
            if size < 0:
                out.append(Order(GEL, bb, size))
                ask_size -= size
                bids[bb] += size
                if bids[bb] <= 0:
                    del bids[bb]
                bb = max(bids) if bids else None
        qb = floor(fv + 1)
        if bb is not None:
            qb = min(qb, bb + 1)
            qb = min(qb, ba - 1 if ba else qb)
        if bid_size > 0:
            out.append(Order(GEL, qb, bid_size))
        qa = ceil(fv - 1)
        if ba is not None:
            qa = max(qa, ba - 1)
            qa = max(qa, bb + 1 if bb else qa)
        if ask_size < 0:
            out.append(Order(GEL, qa, ask_size))
        return out

    # ---- option pricing: Black-Scholes with each strike's running average implied volatility
    def tau(self, ts):
        return EXPIRY_DAYS / 365 - (ts / 1_000_000 / 365 + self.day / 365)

    def smile_iv(self, sym):
        mny = math.log(max(float(self.fruit_mid), 1.0) / OPTIONS[sym][0])
        return SMILE_A + SMILE_B * mny ** 2

    def avg_iv(self, sym):
        if self.iv_n.get(sym, 0) <= 0:
            self.iv_sum[sym], self.iv_n[sym] = self.smile_iv(sym), 1
        return self.iv_sum[sym] / self.iv_n[sym]

    def implied_vol(self, sym, price, ts):
        K, S, T = OPTIONS[sym][0], max(float(self.fruit_mid), 1.0), self.tau(ts)
        if T <= 0 or price <= 0:
            return None
        if price < max(0.0, S - K) or price >= S:
            return None
        lo, hi = IV_MIN, IV_MAX
        if price <= bs_call(S, K, T, lo):
            return lo
        if bs_call(S, K, T, hi) < price:
            return None
        for _ in range(IV_ITER):
            mid = (lo + hi) / 2
            p = bs_call(S, K, T, mid)
            if abs(p - price) < 1e-6:
                return mid
            if p < price:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2

    def infer_day(self, state):
        """The original set the day number by hand for each submission (expiry is 7 days after day 0).
        Here it is read off the first tick: the whole number of days to expiry that best matches the
        option prices under the team's own smile."""
        best, best_err = 0, None
        for d in range(0, EXPIRY_DAYS):
            T, err, n = (EXPIRY_DAYS - d) / 365, 0.0, 0
            for sym, (K, _, _, _) in OPTIONS.items():
                od = state.order_depths.get(sym)
                if sym in EXCLUDED_OPTIONS or od is None or not 5000 <= K <= 5500:
                    continue
                wm = wall_mid(od)
                if wm is None:
                    continue
                err += (bs_call(max(float(self.fruit_mid), 1.0), K, T, self.smile_iv(sym)) - wm) ** 2
                n += 1
            if n and (best_err is None or err < best_err):
                best, best_err = d, err
        return best

    def fruit_and_options(self, state):
        res = {}
        od = state.order_depths.get(FRUIT)
        if od is None:
            return res
        mid = wall_mid(od)
        if mid is None:
            mid = self.fruit_mid
        self.fruit_mid = mid
        if self.day is None:
            self.day = self.infer_day(state)
        up, down = FRUIT_MEAN + OMEGA, FRUIT_MEAN - OMEGA
        if self.regime == "neutral":
            if mid > up:
                self.regime = "bearish"
            elif mid < down:
                self.regime = "bullish"
        elif self.regime == "bullish":
            if mid > up:
                self.regime = "bearish"
        elif self.regime == "bearish":
            if mid < down:
                self.regime = "bullish"
        target = MAX_STOCK if self.regime == "bullish" else -MAX_STOCK if self.regime == "bearish" else 0
        o = reach(FRUIT, od, state.position.get(FRUIT, 0), target)
        if o:
            res[FRUIT] = o
        live = [s for s in OPTIONS if s not in EXCLUDED_OPTIONS and state.order_depths.get(s) is not None]
        for sym in live:
            wm = wall_mid(state.order_depths[sym])
            if wm is None:
                continue
            iv = self.implied_vol(sym, wm, state.timestamp)
            if iv is not None:
                self.avg_iv(sym)
                self.iv_sum[sym] += iv
                self.iv_n[sym] += 1
        for sym in live:
            o = self.option_orders(state, sym)
            if o:
                res[sym] = o
        return res

    def option_orders(self, state, sym):
        out = []
        od = state.order_depths[sym]
        pos = state.position.get(sym, 0)
        bb, ba, _, _ = touch(od)
        K, adj, hold_up, hold_down = OPTIONS[sym]
        is_mm = sym in MM_OPTIONS
        dir_max = MAX_OPT - (MM_BUFFER // 2 if is_mm else 0)
        T, iv = self.tau(state.timestamp), self.avg_iv(sym)
        long_thr = bs_call(max(float(FRUIT_MEAN - OMEGA * adj), 1.0), K, T + hold_down / 365, iv)
        short_thr = bs_call(float(FRUIT_MEAN + OMEGA * adj), K, T + hold_up / 365, iv)
        mean_px = bs_call(float(FRUIT_MEAN), K, T, iv)
        wm = wall_mid(od)
        max_buy = min_sell = None
        target = pos
        if self.regime == "bullish":
            if ba is not None and ba <= long_thr:
                target, max_buy = max(pos, dir_max), floor(long_thr)
        elif self.regime == "bearish":
            if bb is not None and bb >= short_thr:
                target, min_sell = min(pos, -dir_max), ceil(short_thr)
        elif is_mm:
            if pos > MM_BUFFER:
                target, min_sell = MM_BUFFER, ceil(mean_px)
                if wm is not None:
                    min_sell = min(min_sell, ceil(wm - 2))
            elif pos < -MM_BUFFER:
                target, max_buy = -MM_BUFFER, floor(mean_px)
                if wm is not None:
                    max_buy = max(max_buy, floor(wm + 2))
        else:
            if pos > 0:
                target, min_sell = 0, ceil(mean_px)
            elif pos < 0:
                target, max_buy = 0, floor(mean_px)
        if target != pos:
            out.extend(reach(sym, od, pos, target, max_buy, min_sell))
        long_exp = pos + sum(o.quantity for o in out if o.quantity > 0)
        short_exp = pos + sum(o.quantity for o in out if o.quantity < 0)
        if is_mm:
            fv = bs_call(max(float(self.fruit_mid), 1.0), K, T, iv)
            if self.regime == "bullish":
                bid_size, ask_size = max(0, MAX_OPT - long_exp), min(0, (MAX_OPT - MM_BUFFER) - short_exp)
                allow_bid, allow_ask = bid_size > 0, ask_size < 0
            elif self.regime == "bearish":
                bid_size, ask_size = max(0, -(MAX_OPT - MM_BUFFER) - long_exp), min(0, -MAX_OPT - short_exp)
                allow_bid, allow_ask = bid_size > 0, ask_size < 0
            else:
                bid_size, ask_size = MAX_OPT - long_exp, -MAX_OPT - short_exp
                allow_bid, allow_ask = long_exp < MM_BUFFER, short_exp > -MM_BUFFER
            qb = floor(fv)
            if bb is not None:
                qb = min(qb, bb + 1)
            if ba is not None:
                qb = min(qb, ba - 1)
            if bid_size > 0 and allow_bid:
                out.append(Order(sym, qb, bid_size))
            qa = ceil(fv)
            if ba is not None:
                qa = max(qa, ba - 1)
            if bb is not None:
                qa = max(qa, bb + 1)
            if ask_size < 0 and allow_ask:
                out.append(Order(sym, qa, ask_size))
        return out
