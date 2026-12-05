#!/usr/bin/env python3
"""Acceptance check for solution.py: rank(better) must order all builds within the run budget."""
import importlib.util
import random
import sys

PARAMS = {"n": 12, "budget": 29, "trials": 20000, "seed": 20261205}  # @@PARAMS@@


class BudgetExceeded(Exception):
    pass


def fail(msg):
    print("FAIL:", msg)
    sys.exit(1)


def main(path):
    n, budget = PARAMS["n"], PARAMS["budget"]
    try:
        spec = importlib.util.spec_from_file_location("solution", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        rank = mod.rank
    except Exception as e:  # noqa: BLE001
        fail(f"cannot load rank() from {path}: {e!r}")
    rng = random.Random(PARAMS["seed"])
    orders = [list(range(n)), list(range(n - 1, -1, -1))]
    for _ in range(PARAMS["trials"]):
        p = list(range(n))
        rng.shuffle(p)
        orders.append(p)
    worst = 0
    for truth in orders:  # truth lists build ids from best to worst
        pos = {b: i for i, b in enumerate(truth)}
        calls = [0]

        def better(i, j, pos=pos, calls=calls):
            if i == j or i not in pos or j not in pos:
                raise ValueError(f"better({i!r}, {j!r}) is not a valid head-to-head")
            calls[0] += 1
            if calls[0] > budget:
                raise BudgetExceeded()
            return pos[i] < pos[j]

        try:
            got = rank(better)
        except BudgetExceeded:
            fail(f"true order {truth}: more than {budget} head-to-head runs requested")
        except Exception as e:  # noqa: BLE001
            fail(f"true order {truth}: rank() raised {e!r}")
        if list(got) != truth:
            fail(f"true order {truth}: rank() returned {list(got)}")
        worst = max(worst, calls[0])
    print(f"PASS: {len(orders)} orderings ranked correctly, worst case {worst} runs (budget {budget})")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "solution.py")
