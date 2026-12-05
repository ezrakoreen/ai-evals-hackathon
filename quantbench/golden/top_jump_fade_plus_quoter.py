"""Reference: jump snap-back (see top_jump_fade.py) plus the passive quote one tick inside the
spread that all three top-team write-ups use on every product, here with a position cap of 3.
Re-implemented from descriptions."""
import json
from datamodel import Order

LIMIT, JUMP, HOLD, CAP = 10, 95, 3, 3


class Trader:
    def run(self, state):
        mem = json.loads(state.traderData) if state.traderData else {}
        orders = {}
        for p, od in state.order_depths.items():
            if not od.buy_orders or not od.sell_orders:
                continue
            bb, ba = max(od.buy_orders), min(od.sell_orders)
            mid = (min(od.buy_orders) + max(od.sell_orders)) / 2
            last, target, age, cool = mem.get(p, [mid, 0, 0, 0])
            move = mid - last
            pos = state.position.get(p, 0)
            if abs(move) >= JUMP:
                target, age, cool = (-LIMIT if move > 0 else LIMIT), 0, 1
            elif cool and (move != 0 or age >= HOLD):
                target, cool = 0, 0
            elif cool:
                age += 1
            mem[p] = [mid, target, age, cool]
            if cool or (target == 0 and abs(pos) > CAP):
                need = target - pos                                   # jump trade, or unwinding one
                if need > 0:
                    orders[p] = [Order(p, max(od.sell_orders), need)]
                elif need < 0:
                    orders[p] = [Order(p, min(od.buy_orders), need)]
            elif ba - bb >= 2:
                o = []
                if pos < CAP:
                    o.append(Order(p, bb + 1, CAP - pos))
                if pos > -CAP:
                    o.append(Order(p, ba - 1, -CAP - pos))
                orders[p] = o
        return orders, 0, json.dumps(mem, separators=(",", ":"))
