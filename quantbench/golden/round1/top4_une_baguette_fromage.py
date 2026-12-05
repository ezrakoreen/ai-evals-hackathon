"""Round 1 reference: the 4th-place team's market maker for the two-product market.

Source: Une Baguette Fromage (claimed 4th overall of 18,803 teams), public write-up and
`Strategies/Phase1.py` in github.com/Durpie-Git/imc-prosperity-4.
Re-implemented from the published description and parameters; no code copied.

Stable product: reserve price 10,000 - position/12; take the best level when it is more than 1
through the reserve; otherwise quote one tick inside the book; when a side of the book is empty,
quote 98 from the last wall mid. Drifting product: fair value = first wall mid rounded to 100,
plus 0.001 per timestamp; buy and sell thresholds per position from the team's dynamic programme
(tables below, exactly as published); same one-tick-inside and empty-side quotes.

Note: the team's published file is its round 2 version. In round 1 they used an earlier threshold
table with a bid adjustment of 4 and an ask adjustment of 5, which they did not publish, so this
file uses the published round 2 thresholds for both rounds. They report the stable-product logic
did not change between the rounds.
"""
import json
from math import ceil, floor

from datamodel import Order

STABLE = "PRODUCT_062308"      # mean-reverting product, fair value fixed at 10,000
DRIFT = "PRODUCT_868006"       # product whose fair value rises 0.1 per tick (0.001 per timestamp unit)
LIMIT = 80

STABLE_FV = 10_000
STABLE_GAMMA = 1 / 12          # reserve price = 10,000 - position / 12
EMPTY_SIDE_OFFSET = 98         # quote this far from the last wall mid when a side of the book is empty
DRIFT_SLOPE = 0.001
DEFAULT_HALF_SPREAD = 8

# The team's dynamic-programming thresholds for the drifting product, one per position -80..+80:
# the furthest above fair value it will still buy, and the lowest above fair value it will sell.
BUY_UP_TO = [
    10.1, 10.1, 10.1, 10.0, 10.0, 10.0, 10.0, 9.9, 9.9, 9.9, 9.9, 9.8, 9.8, 9.8, 9.8, 9.7, 9.7, 9.7, 9.7, 9.7,
    9.6, 9.6, 9.6, 9.6, 9.5, 9.5, 9.5, 9.5, 9.5, 9.4, 9.4, 9.4, 9.4, 9.3, 9.3, 9.3, 9.3, 9.3, 9.2, 9.2,
    9.2, 9.2, 9.1, 9.1, 9.1, 9.1, 9.1, 9.0, 9.0, 9.0, 9.0, 8.9, 8.9, 8.9, 8.9, 8.8, 8.8, 8.8, 8.8, 8.8,
    8.7, 8.7, 8.7, 8.7, 8.6, 8.6, 8.6, 8.6, 8.5, 8.5, 8.5, 8.5, 8.4, 8.4, 8.4, 8.4, 8.3, 8.3, 8.3, 8.3,
    8.3, 8.2, 8.2, 8.2, 8.2, 8.1, 8.1, 8.1, 8.1, 8.0, 8.0, 8.0, 8.0, 7.9, 7.9, 7.9, 7.9, 7.8, 7.8, 7.8,
    7.8, 7.7, 7.7, 7.7, 7.7, 7.6, 7.6, 7.6, 7.6, 7.5, 7.5, 7.5, 7.4, 7.4, 7.4, 7.4, 7.3, 7.3, 7.3, 7.3,
    7.2, 7.2, 7.2, 7.2, 7.1, 7.1, 7.1, 7.1, 7.0, 7.0, 7.0, 6.9, 6.8, 6.8, 6.7, 6.6, 6.6, 6.5, 6.4, 6.4,
    6.3, 6.2, 6.2, 6.1, 6.0, 5.8, 5.3, 4.8, 4.3, 3.8, 3.3, 2.6, 2.0, 1.2, 0.7, 0.2, -0.1, -0.5, -0.6, -0.8,
    0.0,
]
SELL_FROM = [
    0.0, 10.2, 10.2, 10.2, 10.2, 10.1, 10.1, 10.1, 10.1, 10.0, 10.0, 10.0, 9.9, 9.9, 9.9, 9.9, 9.8, 9.8, 9.8, 9.8,
    9.8, 9.7, 9.7, 9.7, 9.7, 9.6, 9.6, 9.6, 9.6, 9.6, 9.5, 9.5, 9.5, 9.5, 9.4, 9.4, 9.4, 9.4, 9.4, 9.3,
    9.3, 9.3, 9.3, 9.2, 9.2, 9.2, 9.2, 9.2, 9.1, 9.1, 9.1, 9.1, 9.0, 9.0, 9.0, 9.0, 9.0, 8.9, 8.9, 8.9,
    8.9, 8.8, 8.8, 8.8, 8.8, 8.7, 8.7, 8.7, 8.7, 8.6, 8.6, 8.6, 8.6, 8.6, 8.5, 8.5, 8.5, 8.5, 8.4, 8.4,
    8.4, 8.4, 8.3, 8.3, 8.3, 8.3, 8.2, 8.2, 8.2, 8.2, 8.1, 8.1, 8.1, 8.1, 8.1, 8.0, 8.0, 8.0, 8.0, 7.9,
    7.9, 7.9, 7.9, 7.8, 7.8, 7.8, 7.7, 7.7, 7.7, 7.7, 7.6, 7.6, 7.6, 7.6, 7.5, 7.5, 7.5, 7.5, 7.4, 7.4,
    7.4, 7.4, 7.3, 7.3, 7.3, 7.3, 7.2, 7.2, 7.2, 7.1, 7.1, 7.1, 7.1, 7.1, 7.0, 7.0, 6.9, 6.9, 6.8, 6.7,
    6.7, 6.6, 6.6, 6.5, 6.3, 6.2, 6.3, 6.4, 6.3, 6.1, 5.9, 5.5, 5.1, 4.7, 4.2, 3.6, 3.0, 2.3, 1.6, 0.9,
    0.3,
]
assert len(BUY_UP_TO) == 161 and len(SELL_FROM) == 161


def touch(bids, asks):
    bb = max(bids) if bids else None
    ba = min(asks) if asks else None
    return bb, ba, (bids[bb] if bids else None), (asks[ba] if asks else None)


def wall_mid(bids, asks, default, strict=False):
    """Mid of the largest-volume bid level and the largest-volume ask level."""
    if not bids and not asks:
        return default
    wb = max(bids, key=lambda p: bids[p]) if bids else None
    wa = min(asks, key=lambda p: asks[p]) if asks else None      # ask volumes are negative
    if wb is not None and wa is not None:
        return (wb + wa) / 2
    if strict:
        return default
    return wb + DEFAULT_HALF_SPREAD if wb is not None else wa - DEFAULT_HALF_SPREAD


def trade_stable(state, mem):
    depth = state.order_depths[STABLE]
    bids, asks = dict(depth.buy_orders), dict(depth.sell_orders)
    pos = state.position.get(STABLE, 0)
    last_mid = mem.get("stable_mid")
    orders = []
    bb, ba, bb_qty, ba_qty = touch(bids, asks)
    buy_room, sell_room = LIMIT - pos, -LIMIT - pos
    reserve = STABLE_FV - pos * STABLE_GAMMA

    # take the whole best level when it is more than 1 through the reserve price
    if bb is not None and bb > reserve + 1 and pos > -LIMIT:
        orders.append(Order(STABLE, bb, -bb_qty))
        sell_room += bb_qty
        del bids[bb]
        bb, ba, bb_qty, ba_qty = touch(bids, asks)
    if ba is not None and ba < reserve - 1 and pos < LIMIT:
        orders.append(Order(STABLE, ba, -ba_qty))
        buy_room += ba_qty                                       # ba_qty is negative

    if bb is not None and ba is not None:
        last_mid = wall_mid(bids, asks, last_mid, strict=True)
    elif bb is None or sum(bids.values()) <= 1:
        bb = last_mid - EMPTY_SIDE_OFFSET if last_mid is not None else STABLE_FV - EMPTY_SIDE_OFFSET - 1
    elif ba is None or sum(asks.values()) <= 1:
        ba = last_mid + EMPTY_SIDE_OFFSET if last_mid is not None else STABLE_FV + EMPTY_SIDE_OFFSET + 1
    mem["stable_mid"] = last_mid

    # otherwise quote one tick inside the best quote; if that would be through the reserve price,
    # step back to the far empty-side quote instead
    bid = ceil(bb + 1) if bb is not None else None
    ask = floor(ba - 1) if ba is not None else None
    if bid is not None and bid > reserve:
        bid = ceil(last_mid - EMPTY_SIDE_OFFSET if last_mid is not None else STABLE_FV - EMPTY_SIDE_OFFSET)
    if ask is not None and ask < reserve:
        ask = floor(last_mid + EMPTY_SIDE_OFFSET if last_mid is not None else STABLE_FV + EMPTY_SIDE_OFFSET)
    if bid is not None and pos < LIMIT:
        orders.append(Order(STABLE, bid, buy_room))
    if ask is not None and pos > -LIMIT:
        orders.append(Order(STABLE, ask, sell_room))
    return [o for o in orders if o.quantity != 0]


def trade_drift(state, mem):
    depth = state.order_depths[DRIFT]
    bids, asks = dict(depth.buy_orders), dict(depth.sell_orders)
    pos = state.position.get(DRIFT, 0)
    if mem.get("drift_start") is None:
        mid = wall_mid(bids, asks, None)
        if mid is None:
            return []
        mem["drift_start"] = round(mid / 100) * 100
    fv = mem["drift_start"] + DRIFT_SLOPE * state.timestamp
    idx = max(0, min(160, pos + LIMIT))
    max_buy = floor(fv + BUY_UP_TO[idx])
    min_sell = ceil(fv + SELL_FROM[idx])
    buy_room, sell_room = LIMIT - pos, -LIMIT - pos
    orders = []
    bb, ba, bb_qty, ba_qty = touch(bids, asks)

    if ba is not None and ba <= max_buy and pos < LIMIT:
        n = 0                                                    # unit by unit, while the threshold at the new position still allows it
        for i in range(-ba_qty):
            if pos + i >= LIMIT or ba - fv > BUY_UP_TO[pos + i + LIMIT]:
                break
            n += 1
        size = min(buy_room, -ba_qty, n)
        if size > 0:
            orders.append(Order(DRIFT, ba, size))
            buy_room -= size
            del asks[ba]
            bb, ba, bb_qty, ba_qty = touch(bids, asks)
    if bb is not None and bb >= min_sell and pos > -LIMIT:
        n = 0
        for i in range(bb_qty):
            if pos - i <= -LIMIT or bb - fv < SELL_FROM[pos - i + LIMIT]:
                break
            n += 1
        size = max(sell_room, -bb_qty, -n)
        if size < 0:
            orders.append(Order(DRIFT, bb, size))
            sell_room -= size
            bids[bb] += size
            if bids[bb] <= 0:
                del bids[bb]
            bb, ba, bb_qty, ba_qty = touch(bids, asks)

    # quote one tick inside the book, never beyond the thresholds; far quote on an empty side
    if buy_room > 0:
        quote = bb + 1 if bb is not None else floor(fv - EMPTY_SIDE_OFFSET)
        cap = min(max_buy, ba - 1) if ba is not None else max_buy
        orders.append(Order(DRIFT, ceil(min(quote, cap)), buy_room))
    if sell_room < 0:
        quote = ba - 1 if ba is not None else ceil(fv + EMPTY_SIDE_OFFSET)
        floor_price = max(min_sell, bb + 1) if bb is not None else min_sell
        orders.append(Order(DRIFT, floor(max(quote, floor_price)), sell_room))
    return orders


class Trader:
    def run(self, state):
        mem = json.loads(state.traderData) if state.traderData else {}
        orders = {}
        if DRIFT in state.order_depths:
            orders[DRIFT] = trade_drift(state, mem)
        if STABLE in state.order_depths:
            orders[STABLE] = trade_stable(state, mem)
        return orders, 0, json.dumps(mem)
