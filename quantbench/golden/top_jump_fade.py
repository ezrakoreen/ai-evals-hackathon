"""Reference: the "100-jump snap-back" that three top-10 Prosperity 4 teams describe as the main
source of round-5 profit (write-ups by rat_hunters, Une Baguette Fromage and DU Trading).

Re-implemented from their descriptions, not copied from their code. Some products sit on a grid of
100: the mid jumps by about 100 in one tick and usually jumps straight back. So after a jump, take
the full position against it, and get out when the price moves again or after HOLD ticks.
Parameters are the ones the write-ups state (jump >= 95 on a wall mid, full size 10, hold 3 ticks).
"""
import json
from datamodel import Order

LIMIT, JUMP, HOLD = 10, 95, 3


def wall_mid(od):
    return (min(od.buy_orders) + max(od.sell_orders)) / 2


class Trader:
    def run(self, state):
        mem = json.loads(state.traderData) if state.traderData else {}
        orders = {}
        for p, od in state.order_depths.items():
            if not od.buy_orders or not od.sell_orders:
                continue
            mid = wall_mid(od)
            last, target, age = mem.get(p, [mid, 0, 0])
            move = mid - last
            if abs(move) >= JUMP:
                target, age = (-LIMIT if move > 0 else LIMIT), 0      # fade the jump
            elif target and (move != 0 or age >= HOLD):
                target = 0                                            # it moved again, or time is up
            else:
                age += 1
            mem[p] = [mid, target, age]
            need = target - state.position.get(p, 0)
            if need > 0:
                orders[p] = [Order(p, max(od.sell_orders), need)]     # buy through the book
            elif need < 0:
                orders[p] = [Order(p, min(od.buy_orders), need)]
        return orders, 0, json.dumps(mem, separators=(",", ":"))
