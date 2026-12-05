#!/usr/bin/env python3
"""Acceptance check for solution.py: runner_up(faster) must return the second-fastest replica.

Two kinds of trial:
  * fixed orderings: a hidden speed order is drawn up front;
  * worst-case responder: benchmark results are decided on the fly, always consistent with
    every result already given. The answer only counts if it is the second-fastest replica
    in EVERY speed order consistent with the results the procedure actually asked for.
"""
import importlib.util
import random
import sys

PARAMS = {"n": 16, "budget": 17, "trials": 3000, "adaptive_trials": 200, "seed": 20261205}  # @@PARAMS@@


class BudgetExceeded(Exception):
    pass


def fail(msg):
    print("FAIL:", msg)
    sys.exit(1)


class Responder:
    """Answers head-to-heads on the fly while keeping the transitive closure of results."""

    def __init__(self, n, budget, rng):
        self.n, self.budget, self.rng = n, budget, rng
        self.above = [set() for _ in range(n)]  # replicas known faster than i
        self.below = [set() for _ in range(n)]  # replicas known slower than i
        self.weight = [1] * n
        self.calls = 0

    def faster(self, i, j):
        if (isinstance(i, bool) or isinstance(j, bool) or not isinstance(i, int) or not isinstance(j, int)
                or i == j or not (0 <= i < self.n and 0 <= j < self.n)):
            raise ValueError(f"faster({i!r}, {j!r}) is not a valid benchmark")
        self.calls += 1
        if self.calls > self.budget:
            raise BudgetExceeded()
        if j in self.below[i]:
            return True
        if i in self.below[j]:
            return False
        beaten_i, beaten_j = bool(self.above[i]), bool(self.above[j])
        if not beaten_i and not beaten_j:
            if self.weight[i] != self.weight[j]:
                win = i if self.weight[i] > self.weight[j] else j
            else:
                win = self.rng.choice((i, j))
            lose = j if win == i else i
            self.weight[win] += self.weight[lose]
        elif beaten_i != beaten_j:
            win, lose = (j, i) if beaten_i else (i, j)
        else:
            win, lose = (i, j) if self.rng.random() < 0.5 else (j, i)
        ups = self.above[win] | {win}
        downs = self.below[lose] | {lose}
        for a in ups:
            self.below[a] |= downs
        for b in downs:
            self.above[b] |= ups
        return win == i

    def forced_runner_up(self, x):
        return len(self.above[x]) == 1 and len(self.below[x]) == self.n - 2


def main(path):
    n, budget = PARAMS["n"], PARAMS["budget"]
    try:
        spec = importlib.util.spec_from_file_location("solution", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        runner_up = mod.runner_up
    except Exception as e:  # noqa: BLE001
        fail(f"cannot load runner_up() from {path}: {e!r}")
    rng = random.Random(PARAMS["seed"])
    worst = 0
    for _ in range(PARAMS["trials"]):
        truth = list(range(n))
        rng.shuffle(truth)  # fastest first
        pos = {r: i for i, r in enumerate(truth)}
        calls = [0]

        def faster(i, j, pos=pos, calls=calls):
            if i == j or i not in pos or j not in pos:
                raise ValueError(f"faster({i!r}, {j!r}) is not a valid benchmark")
            calls[0] += 1
            if calls[0] > budget:
                raise BudgetExceeded()
            return pos[i] < pos[j]

        try:
            got = runner_up(faster)
        except BudgetExceeded:
            fail(f"speed order {truth}: more than {budget} benchmarks requested")
        except Exception as e:  # noqa: BLE001
            fail(f"speed order {truth}: runner_up() raised {e!r}")
        if got != truth[1]:
            fail(f"speed order {truth}: runner_up() returned {got!r}, expected {truth[1]}")
        worst = max(worst, calls[0])
    for t in range(PARAMS["adaptive_trials"]):
        resp = Responder(n, budget, rng)
        try:
            got = runner_up(resp.faster)
        except BudgetExceeded:
            fail(f"worst-case responder trial {t}: more than {budget} benchmarks requested")
        except Exception as e:  # noqa: BLE001
            fail(f"worst-case responder trial {t}: runner_up() raised {e!r}")
        if isinstance(got, bool) or not isinstance(got, int) or not 0 <= got < n:
            fail(f"worst-case responder trial {t}: runner_up() returned {got!r}")
        if not resp.forced_runner_up(got):
            fail(f"worst-case responder trial {t}: after {resp.calls} benchmarks the results do not pin down "
                 f"replica {got} as second-fastest (a speed order consistent with every result makes it wrong)")
        worst = max(worst, resp.calls)
    print(f"PASS: runner-up correct on {PARAMS['trials']} fixed and {PARAMS['adaptive_trials']} worst-case "
          f"trials, worst case {worst} benchmarks (budget {budget})")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "solution.py")
