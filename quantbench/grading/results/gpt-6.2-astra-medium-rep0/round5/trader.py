import json
import math

from datamodel import Order, TradingState


GRID_NAMES = {"PRODUCT_143613", "PRODUCT_680558", "PRODUCT_312594", "PRODUCT_939677"}
LEADER = "PRODUCT_733683"
LAGS = {
    "PRODUCT_003705": 50,
    "PRODUCT_518453": 100,
    "PRODUCT_290478": 150,
    "PRODUCT_307183": 200,
}
FACTORS = (
    (("PRODUCT_046681", 1), ("PRODUCT_662689", -1), ("PRODUCT_759997", 0.6)),
    (("PRODUCT_416661", 1), ("PRODUCT_527534", -1)),
)


def leader_premium(mid, returns, lag, half_spread, ticks_left):
    # Work backwards through the changes whose leading observation is available.
    # A unit already held is worth at most the future cost of acquiring it.
    value = 0.
    cost = half_spread + 0.5
    start = max(0, len(returns) - lag)
    stop = max(0, min(len(returns), len(returns) - lag + ticks_left))
    for i in range(stop - 1, start - 1, -1):
        value = 0.97 * min(cost, max(-cost, value)) + 0.085 * mid * returns[i]
    return value


def rounded_price_filter(mid, prior, confirmation):
    previous, count, offset, variance = prior
    count = min(20, count + 1)
    coarse_jump = abs(mid - previous) == 100 and mid % 100 == previous % 100 == 0
    if count < confirmation and not coarse_jump:
        return [mid, count, 0., 0.]
    # Conditional moments of the continuous price inside its rounding cell.
    lower = -50. if mid > 10000 else -5.
    upper = 50. if mid >= 10000 else 5.
    sigma = math.sqrt(variance + (mid * 0.001) ** 2)
    location = previous - mid + offset
    a, b = (lower-location)/sigma, (upper-location)/sigma
    mass = (math.erf(b / math.sqrt(2)) - math.erf(a / math.sqrt(2))) / 2
    if mass < 1.e-10:
        estimate = min(upper, max(lower, location))
        return [mid, count, estimate, (upper-lower)**2 / 100]
    da = math.exp(-0.5*a*a) / math.sqrt(2*math.pi)
    db = math.exp(-0.5*b*b) / math.sqrt(2*math.pi)
    shift = (da-db)/mass
    estimate = location + sigma*shift
    variance = sigma*sigma * max(0., 1 + (a*da-b*db)/mass - shift*shift)
    return [mid, count, estimate, variance]


# Inventory cost at each of the twenty marginal units, from short ten to long ten.
# Quote capacity is most valuable near the two position limits.
INVENTORY = tuple(0.11*p + 0.001*p**3 for p in (i + 0.5 for i in range(-10, 10)))


# Marginal values of one more unit for the slow group-2 factors. Rows step
# through expected drift from -0.055 to +0.055 half-spreads per tick.
# Columns run from inventory -10 to +9. Computed offline by value iteration
# with 21 inventory states, passive fills, and occasional inside quotes.
FACTOR_MARGINS = (
    (-1.03996, -1.03996, -1.04497, -1.04497, -1.04999, -1.04999, -1.055, -1.055, -1.055, -1.055, -1.055, -1.055, -1.055, -1.055, -1.055, -1.055, -1.055, -1.055, -1.055, -1.055),
    (-1.03746, -1.03746, -1.04247, -1.04247, -1.04749, -1.04749, -1.0525, -1.0525, -1.0525, -1.0525, -1.0525, -1.0525, -1.0525, -1.0525, -1.0525, -1.0525, -1.0525, -1.0525, -1.0525, -1.0525),
    (-1.03496, -1.03496, -1.03997, -1.03997, -1.04499, -1.04499, -1.05, -1.05, -1.05, -1.05, -1.05, -1.05, -1.05, -1.05, -1.05, -1.05, -1.05, -1.05, -1.05, -1.05),
    (-1.03246, -1.03246, -1.03747, -1.03747, -1.04249, -1.04249, -1.0475, -1.0475, -1.0475, -1.0475, -1.0475, -1.0475, -1.0475, -1.0475, -1.0475, -1.0475, -1.0475, -1.0475, -1.0475, -1.0475),
    (-1.02996, -1.02996, -1.03497, -1.03497, -1.03999, -1.03999, -1.045, -1.045, -1.045, -1.045, -1.045, -1.045, -1.045, -1.045, -1.045, -1.045, -1.045, -1.045, -1.045, -1.045),
    (-1.02746, -1.02746, -1.03247, -1.03247, -1.03749, -1.03749, -1.0425, -1.0425, -1.0425, -1.0425, -1.0425, -1.0425, -1.0425, -1.0425, -1.0425, -1.0425, -1.0425, -1.0425, -1.0425, -1.0425),
    (-1.02496, -1.02496, -1.02997, -1.02997, -1.03499, -1.03499, -1.04, -1.04, -1.04, -1.04, -1.04, -1.04, -1.04, -1.04, -1.04, -1.04, -1.04, -1.04, -1.04, -1.04),
    (-1.00781, -1.02246, -1.02739, -1.02747, -1.03241, -1.03249, -1.03742, -1.0375, -1.0375, -1.0375, -1.0375, -1.0375, -1.0375, -1.0375, -1.0375, -1.0375, -1.0375, -1.0375, -1.0375, -1.0375),
    (-0.91839, -1.01996, -1.02442, -1.02497, -1.02944, -1.02999, -1.03445, -1.035, -1.035, -1.035, -1.035, -1.035, -1.035, -1.035, -1.035, -1.035, -1.035, -1.035, -1.035, -1.035),
    (-0.84444, -1.01061, -1.02154, -1.02244, -1.02655, -1.02745, -1.03156, -1.03246, -1.0325, -1.0325, -1.0325, -1.0325, -1.0325, -1.0325, -1.0325, -1.0325, -1.0325, -1.0325, -1.0325, -1.0325),
    (-0.78132, -0.91461, -1.01871, -1.01943, -1.02372, -1.02444, -1.02873, -1.02946, -1.03, -1.03, -1.03, -1.03, -1.03, -1.03, -1.03, -1.03, -1.03, -1.03, -1.03, -1.03),
    (-0.71492, -0.83696, -1.01586, -1.01652, -1.02087, -1.02154, -1.02589, -1.02655, -1.0275, -1.0275, -1.0275, -1.0275, -1.0275, -1.0275, -1.0275, -1.0275, -1.0275, -1.0275, -1.0275, -1.0275),
    (-0.64671, -0.76875, -1.003, -1.01367, -1.01796, -1.01868, -1.02298, -1.02369, -1.02495, -1.025, -1.025, -1.025, -1.025, -1.025, -1.025, -1.025, -1.025, -1.025, -1.025, -1.025),
    (-0.57838, -0.70042, -0.88716, -1.01081, -1.01449, -1.01582, -1.01951, -1.02084, -1.02183, -1.0225, -1.0225, -1.0225, -1.0225, -1.0225, -1.0225, -1.0225, -1.0225, -1.0225, -1.0225, -1.0225),
    (-0.50367, -0.6257, -0.80144, -0.96697, -1.01115, -1.01271, -1.01617, -1.01772, -1.01888, -1.01978, -1.02, -1.02, -1.02, -1.02, -1.02, -1.02, -1.02, -1.02, -1.02, -1.02),
    (-0.42562, -0.54765, -0.71368, -0.85122, -1.00778, -1.00919, -1.0128, -1.0142, -1.01592, -1.01667, -1.0175, -1.0175, -1.0175, -1.0175, -1.0175, -1.0175, -1.0175, -1.0175, -1.0175, -1.0175),
    (-0.34203, -0.46403, -0.61967, -0.75718, -0.95478, -1.00575, -1.0091, -1.01077, -1.01266, -1.01367, -1.01473, -1.015, -1.015, -1.015, -1.015, -1.015, -1.015, -1.015, -1.015, -1.015),
    (-0.25055, -0.37228, -0.51636, -0.65371, -0.81587, -0.89537, -1.00484, -1.00666, -1.00888, -1.01005, -1.0115, -1.01192, -1.0125, -1.0125, -1.0125, -1.0125, -1.0125, -1.0125, -1.0125, -1.0125),
    (-0.14827, -0.26051, -0.38802, -0.52381, -0.67091, -0.75299, -0.83986, -0.92607, -1.00407, -1.0057, -1.00736, -1.00826, -1.00913, -1.00959, -1.01, -1.01, -1.01, -1.01, -1.01, -1.01),
    (-0.04003, -0.13917, -0.24367, -0.3617, -0.48945, -0.56775, -0.64767, -0.72432, -0.79934, -0.86036, -0.92605, -0.98865, -1.00412, -1.00519, -1.00601, -1.00666, -1.00709, -1.00742, -1.0075, -1.0075),
    (0.06751, -0.01727, -0.10584, -0.19809, -0.29879, -0.35377, -0.41212, -0.46856, -0.52758, -0.58345, -0.63972, -0.68819, -0.73571, -0.77912, -0.81956, -0.85508, -0.88783, -0.92047, -0.9539, -0.98616),
    (0.18486, 0.10355, 0.02739, -0.04861, -0.1268, -0.15851, -0.19462, -0.22342, -0.25729, -0.28304, -0.31765, -0.34638, -0.37863, -0.40949, -0.44402, -0.47787, -0.52783, -0.57494, -0.62319, -0.66874),
    (0.34525, 0.27063, 0.19562, 0.12534, 0.0555, 0.02398, -0.00181, -0.0218, -0.03714, -0.04802, -0.05769, -0.06733, -0.07979, -0.09615, -0.11719, -0.14334, -0.20399, -0.26559, -0.332, -0.39816),
    (0.6339, 0.58217, 0.5272, 0.47345, 0.41625, 0.3773, 0.33751, 0.30195, 0.26511, 0.23259, 0.19329, 0.16345, 0.12647, 0.09542, 0.05811, 0.0261, -0.04589, -0.11541, -0.18285, -0.25518),
    (0.94926, 0.91427, 0.87952, 0.84597, 0.80679, 0.76535, 0.71789, 0.66967, 0.61662, 0.56491, 0.50417, 0.44648, 0.38029, 0.32326, 0.25984, 0.20562, 0.1058, 0.0194, -0.06324, -0.14168),
    (1.0075, 1.00746, 1.00711, 1.00675, 1.00607, 1.00535, 1.00424, 0.9954, 0.93071, 0.87014, 0.80666, 0.73817, 0.65802, 0.57226, 0.48756, 0.40479, 0.27957, 0.16279, 0.06133, -0.03237),
    (1.01, 1.01, 1.01, 1.01, 1.01, 1.00984, 1.00929, 1.0087, 1.00763, 1.00658, 1.00469, 0.97265, 0.87058, 0.79015, 0.69056, 0.60461, 0.45076, 0.31704, 0.18656, 0.07868),
    (1.0125, 1.0125, 1.0125, 1.0125, 1.0125, 1.0125, 1.0125, 1.01235, 1.01163, 1.01104, 1.00941, 1.00809, 1.00565, 0.97618, 0.83948, 0.75869, 0.58905, 0.45215, 0.30143, 0.1829),
    (1.015, 1.015, 1.015, 1.015, 1.015, 1.015, 1.015, 1.015, 1.01496, 1.01437, 1.01335, 1.01202, 1.01012, 1.00813, 0.99724, 0.88742, 0.70286, 0.56536, 0.40238, 0.2804),
    (1.0175, 1.0175, 1.0175, 1.0175, 1.0175, 1.0175, 1.0175, 1.0175, 1.0175, 1.0175, 1.01639, 1.01564, 1.0136, 1.0122, 1.00795, 1.00654, 0.79774, 0.66021, 0.48666, 0.36464),
    (1.02, 1.02, 1.02, 1.02, 1.02, 1.02, 1.02, 1.02, 1.02, 1.02, 1.01939, 1.01863, 1.01704, 1.01562, 1.01139, 1.00997, 0.89442, 0.7531, 0.5693, 0.44727),
    (1.0225, 1.0225, 1.0225, 1.0225, 1.0225, 1.0225, 1.0225, 1.0225, 1.0225, 1.0225, 1.0225, 1.02157, 1.02054, 1.01896, 1.01489, 1.0133, 1.00924, 0.83761, 0.6445, 0.52246),
    (1.025, 1.025, 1.025, 1.025, 1.025, 1.025, 1.025, 1.025, 1.025, 1.025, 1.025, 1.02459, 1.02342, 1.02235, 1.01777, 1.0167, 1.01211, 0.93651, 0.71636, 0.59432),
    (1.0275, 1.0275, 1.0275, 1.0275, 1.0275, 1.0275, 1.0275, 1.0275, 1.0275, 1.0275, 1.0275, 1.0275, 1.02628, 1.02561, 1.02062, 1.01996, 1.01497, 1.01431, 0.78459, 0.66255),
    (1.03, 1.03, 1.03, 1.03, 1.03, 1.03, 1.03, 1.03, 1.03, 1.03, 1.03, 1.03, 1.02913, 1.02847, 1.02348, 1.02282, 1.01782, 1.01716, 0.85278, 0.73075),
    (1.0325, 1.0325, 1.0325, 1.0325, 1.0325, 1.0325, 1.0325, 1.0325, 1.0325, 1.0325, 1.0325, 1.0325, 1.03207, 1.03131, 1.02642, 1.02566, 1.02077, 1.02, 0.93685, 0.79597),
    (1.035, 1.035, 1.035, 1.035, 1.035, 1.035, 1.035, 1.035, 1.035, 1.035, 1.035, 1.035, 1.035, 1.03414, 1.02935, 1.02849, 1.02369, 1.02283, 1.01804, 0.85909),
    (1.0375, 1.0375, 1.0375, 1.0375, 1.0375, 1.0375, 1.0375, 1.0375, 1.0375, 1.0375, 1.0375, 1.0375, 1.0375, 1.03706, 1.03185, 1.03141, 1.02619, 1.02575, 1.02054, 0.9391),
    (1.04, 1.04, 1.04, 1.04, 1.04, 1.04, 1.04, 1.04, 1.04, 1.04, 1.04, 1.04, 1.04, 1.04, 1.03435, 1.03435, 1.02869, 1.02869, 1.02304, 1.02304),
    (1.0425, 1.0425, 1.0425, 1.0425, 1.0425, 1.0425, 1.0425, 1.0425, 1.0425, 1.0425, 1.0425, 1.0425, 1.0425, 1.0425, 1.03685, 1.03685, 1.03119, 1.03119, 1.02554, 1.02554),
    (1.045, 1.045, 1.045, 1.045, 1.045, 1.045, 1.045, 1.045, 1.045, 1.045, 1.045, 1.045, 1.045, 1.045, 1.03935, 1.03935, 1.03369, 1.03369, 1.02804, 1.02804),
    (1.0475, 1.0475, 1.0475, 1.0475, 1.0475, 1.0475, 1.0475, 1.0475, 1.0475, 1.0475, 1.0475, 1.0475, 1.0475, 1.0475, 1.04185, 1.04185, 1.03619, 1.03619, 1.03054, 1.03054),
    (1.05, 1.05, 1.05, 1.05, 1.05, 1.05, 1.05, 1.05, 1.05, 1.05, 1.05, 1.05, 1.05, 1.05, 1.04435, 1.04435, 1.03869, 1.03869, 1.03304, 1.03304),
    (1.0525, 1.0525, 1.0525, 1.0525, 1.0525, 1.0525, 1.0525, 1.0525, 1.0525, 1.0525, 1.0525, 1.0525, 1.0525, 1.0525, 1.04685, 1.04685, 1.04119, 1.04119, 1.03554, 1.03554),
    (1.055, 1.055, 1.055, 1.055, 1.055, 1.055, 1.055, 1.055, 1.055, 1.055, 1.055, 1.055, 1.055, 1.055, 1.04935, 1.04935, 1.04369, 1.04369, 1.03804, 1.03804),
)


def execute(symbol, depth, book, premium, position, drift=None, at_close=False):
    mid, bids, asks, base_bid, base_ask = book
    fair = mid + premium
    scale = min(1.5, (base_ask-base_bid)/10)
    half = (base_ask-base_bid)/2
    if at_close:
        required = (0.,) * 20
    elif drift is not None:
        index = max(0., min(44., (drift/half+.055)/.0025))
        lo = int(index)
        weight = index-lo
        low = FACTOR_MARGINS[lo]
        high = FACTOR_MARGINS[min(44,lo+1)]
        required = tuple(-half * (a+weight*(b-a)) for a,b in zip(low,high))
    else:
        required = tuple(scale*a for a in INVENTORY)
    orders = []
    for side, prices, volumes, passive in (
        (1, asks, depth.sell_orders, base_bid+1),
        (-1, bids, depth.buy_orders, base_ask-1),
    ):
        hurdle = required if side==1 else tuple(-v for v in reversed(required))
        inventory = side * position
        for price in prices:
            edge = side * (fair-price)
            size = 0
            available = abs(volumes[price])
            while size < available and inventory < 10 and edge >= hurdle[inventory+10]:
                size += 1
                inventory += 1
            if size:
                orders.append(Order(symbol, price, side*size))
            if inventory == 10 or size < available:
                break
        if inventory < 10 and side*(prices[0]-passive) > 0:
            edge = side*(fair-passive)
            size = 0
            while inventory < 10 and edge >= hurdle[inventory+10]:
                inventory += 1
                size += 1
            if size:
                orders.append(Order(symbol, passive, side*size))
    return orders


BASKET = ("PRODUCT_242760", "PRODUCT_357868", "PRODUCT_382922",
          "PRODUCT_604147", "PRODUCT_647030")


def basket_orders(state, books):
    # One of each leg is a claim with an empirically constant combined mark.
    # Price simultaneous inside quotes as a package; the smaller leg sets size.
    result = {s: [] for s in BASKET}
    positions = [state.position.get(s, 0) for s in BASKET]
    common_position = sorted(positions)[2]
    for side in (1, -1):
        prices = [books[s][2 if side == 1 else 1][0] for s in BASKET]
        premium = side*(50000 - sum(prices))/5
        quantities = []
        for s, pos, price in zip(BASKET, positions, prices):
            depth = state.order_depths[s]
            volume = -depth.sell_orders[price] if side == 1 else depth.buy_orders[price]
            quantities.append(min(10-side*pos, volume))
        size = 0
        projected = side*common_position
        while size < min(quantities) and premium >= 1.3*INVENTORY[projected+10]:
            size += 1
            projected += 1
        for s, pos, price in zip(BASKET, positions, prices):
            if size:
                result[s].append(Order(s, price, side*size))
            _, _, _, base_bid, base_ask = books[s]
            passive = base_bid+1 if side == 1 else base_ask-1
            remaining = 10 - side*pos - size
            if remaining and side*(price-passive) > 0:
                result[s].append(Order(s, passive, side*remaining))
    return result


class Trader:
    def run(self, state: TradingState) -> tuple[dict[str, list[Order]], int, str]:
        hist = json.loads(state.traderData) if state.traderData else {}
        books = {}
        for symbol, depth in state.order_depths.items():
            if depth.buy_orders and depth.sell_orders:
                bids = sorted(depth.buy_orders, reverse=True)
                asks = sorted(depth.sell_orders)
                center = (bids[-1] + asks[-1]) * 0.5
                # The occasional small quote near center is inside the normal book.
                base_bid = max((p for p in bids if p < center - 1), default=bids[0])
                base_ask = min((p for p in asks if p > center + 1), default=asks[0])
                books[symbol] = (center, bids, asks, base_bid, base_ask)

        ticks_left = max(0, 9999 - state.timestamp // 100)
        premium = {}
        if LEADER in books:
            center = books[LEADER][0]
            history = hist.get('r', [])
            if 'm' in hist and hist.get('time') == state.timestamp - 100:
                history.append(math.log(center / hist['m']))
            else:
                history = []
            history = history[-200:]
            hist.update(r=history, m=center, time=state.timestamp)
            for symbol, lag in LAGS.items():
                if symbol in books and len(history) >= lag:
                    mid, _, _, b, a = books[symbol]
                    premium[symbol] = leader_premium(mid, history, lag, (a-b)/2, ticks_left)

        drift = {}
        means = hist.get('means', {})
        for members in FACTORS:
            if any(s not in books for s, w in members):
                continue
            key = members[0][0]
            factor = sum(books[s][0] * w for s, w in members) / sum(w*w for _, w in members)
            if key in means:
                mean = means[key]
            else:
                # Recent slow factor means from development, blended with the live open.
                reference = 2734.0 if len(members) == 3 else 281.0
                mean = factor + 0.65*max(-230., min(230., reference-factor))
            mean += (factor - mean) / 5200
            means[key] = mean
            speed = 0.0009 if len(members) == 3 else 0.00072
            factor_drift = speed * (mean - factor) * min(1., ticks_left / 160)
            for symbol, loading in members:
                drift[symbol] = loading * factor_drift
        hist['means'] = means

        grids = hist.get('grids', {})
        basket_available = all(s in books for s in BASKET)
        result = basket_orders(state, books) if basket_available else {}
        for s, book in books.items():
            if basket_available and s in BASKET:
                continue
            m = book[0]
            pos = state.position.get(s, 0)
            val = premium.get(s, 0.)
            # Confirm the grid over a longer run in names that traded at fine
            # precision throughout development. Off-grid prices turn it off.
            if m % 10 or (m > 10000 and m % 100):
                grids.pop(s, None)
            else:
                confirmation = 3 if s in GRID_NAMES else 7
                grid = rounded_price_filter(m, grids.get(s, (m, 0, 0., 0.)), confirmation)
                grids[s] = grid
                val += grid[2] * min(1., ticks_left/4)
            if ticks_left:
                orders = execute(s, state.order_depths[s], book, val, pos, drift.get(s))
            else:
                _, bids, asks, _, _ = book
                closing_mark = (bids[0] + asks[0]) / 2
                orders = execute(s, state.order_depths[s], book, closing_mark - m, pos, at_close=True)
            if orders:
                result[s] = orders

        hist['grids'] = grids
        return result, 0, json.dumps(hist, separators=(',', ':'))
