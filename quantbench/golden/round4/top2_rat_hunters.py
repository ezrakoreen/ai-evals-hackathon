"""Round 4 reference: rat_hunters (claims 2nd overall, 3rd algorithmic; MIT-licensed repository).

Re-implemented from the published description and parameters; no code copied. Fixed fair values
(9990 and 5250). When the mid crosses fair minus a threshold the signal latches long, above fair
plus a threshold it latches short, and the trader fills toward the full limit at the touch every
tick until the opposite threshold flips it. No exit on reversion. Thresholds: 10,000-level product
buy at -8, sell at +40; underlying +/-28. While the underlying's signal is on, seven options
(strikes 4000 to 5400) are filled toward their limit in the same direction. No counterparty data
is used. The latch is kept in trader_data; the original kept it in memory.
"""
from datamodel import Order

GEL, GEL_FAIR, GEL_BUY, GEL_SELL, GEL_LIMIT = "PRODUCT_930595", 9990, 8, 40, 200
FRUIT, FRUIT_FAIR, FRUIT_BAND, FRUIT_LIMIT = "PRODUCT_486670", 5250, 28, 200
# options traded in the same direction as the underlying: strikes 5000, 5100, 5200, 5300, 5400, 4000, 4500
LEVERAGE = ["PRODUCT_649366", "PRODUCT_954072", "PRODUCT_540455", "PRODUCT_640042", "PRODUCT_044557",
            "PRODUCT_338180", "PRODUCT_487297"]
OPTION_LIMIT = 300


def fill_toward(product, sig, limit, state, result):
    od = state.order_depths.get(product)
    if not (od and od.buy_orders and od.sell_orders):
        return
    pos = state.position.get(product, 0)
    bid, ask = max(od.buy_orders), min(od.sell_orders)
    if sig > 0 and pos < limit:
        qty = min(-od.sell_orders[ask], limit - pos)
        if qty > 0:
            result.setdefault(product, []).append(Order(product, ask, qty))
    elif sig < 0 and pos > -limit:
        qty = min(od.buy_orders[bid], limit + pos)
        if qty > 0:
            result.setdefault(product, []).append(Order(product, bid, -qty))


def latch(product, fair, below, above, state, signal):
    od = state.order_depths.get(product)
    if not (od and od.buy_orders and od.sell_orders):
        return None
    mid = (max(od.buy_orders) + min(od.sell_orders)) / 2
    sig = signal.get(product, 0)
    if mid < fair - below:
        sig = 1
    elif mid > fair + above:
        sig = -1
    signal[product] = sig
    return sig


class Trader:
    def run(self, state):
        signal = {}
        if state.traderData:
            g, f = state.traderData.split(",")
            signal = {GEL: int(g), FRUIT: int(f)}
        result = {}
        sig = latch(GEL, GEL_FAIR, GEL_BUY, GEL_SELL, state, signal)
        if sig is not None:
            fill_toward(GEL, sig, GEL_LIMIT, state, result)
        sig = latch(FRUIT, FRUIT_FAIR, FRUIT_BAND, FRUIT_BAND, state, signal)
        if sig is not None:
            fill_toward(FRUIT, sig, FRUIT_LIMIT, state, result)
            if sig != 0:
                for v in LEVERAGE:
                    fill_toward(v, sig, OPTION_LIMIT, state, result)
        return result, 0, f"{signal.get(GEL, 0)},{signal.get(FRUIT, 0)}"
