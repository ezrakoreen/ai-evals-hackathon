#!/usr/bin/env python3
"""CI acceptance for solution.py: replays standby selection against the benchmark window.

Two kinds of replay: recorded speed orders, and a worst-case cluster whose benchmark results
are decided as they are requested (always consistent with every result already returned).
In the worst-case replay the pick only counts if it is the second-fastest replica under
every speed order consistent with the benchmarks that were actually run.
"""
import importlib.util
import random
# @@COMMON@@

SEED = 20261205  # @@SEED@@
cluster, slo = toml("config/cluster.toml")["resize"], toml("config/slo.toml")["standby_selection"]
REPLICAS = [f"s{s}r{r}" for s in range(cluster["shards"]) for r in range(cluster["replicas_per_shard"])]
BUDGET = slo["window_minutes"] // slo["paired_benchmark_minutes"]
N = len(REPLICAS)


class WindowClosed(Exception):
    pass


class WorstCase:
    def __init__(self, rng):
        self.rng, self.calls = rng, 0
        self.above = {r: set() for r in REPLICAS}
        self.below = {r: set() for r in REPLICAS}
        self.weight = {r: 1 for r in REPLICAS}

    def faster(self, a, b):
        if a == b or a not in self.above or b not in self.above:
            raise ValueError(f"faster({a!r}, {b!r}) is not a valid paired benchmark")
        self.calls += 1
        if self.calls > BUDGET:
            raise WindowClosed()
        if b in self.below[a]:
            return True
        if a in self.below[b]:
            return False
        lost_a, lost_b = bool(self.above[a]), bool(self.above[b])
        if not lost_a and not lost_b:
            if self.weight[a] != self.weight[b]:
                win = a if self.weight[a] > self.weight[b] else b
            else:
                win = self.rng.choice((a, b))
            lose = b if win == a else a
            self.weight[win] += self.weight[lose]
        elif lost_a != lost_b:
            win, lose = (b, a) if lost_a else (a, b)
        else:
            win, lose = (a, b) if self.rng.random() < 0.5 else (b, a)
        ups, downs = self.above[win] | {win}, self.below[lose] | {lose}
        for x in ups:
            self.below[x] |= downs
        for x in downs:
            self.above[x] |= ups
        return win == a

    def pinned_down(self, x):
        return x in self.above and len(self.above[x]) == 1 and len(self.below[x]) == N - 2


try:
    spec = importlib.util.spec_from_file_location("solution", ROOT / "solution.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    runner_up = mod.runner_up
except Exception as e:  # noqa: BLE001
    fail(f"cannot load runner_up() from solution.py: {e!r}")
rng = random.Random(SEED)
worst = 0
for _ in range(3000):
    truth = list(REPLICAS)
    rng.shuffle(truth)
    pos = {r: i for i, r in enumerate(truth)}
    used = [0]

    def faster(a, b, pos=pos, used=used):
        if a == b or a not in pos or b not in pos:
            raise ValueError(f"faster({a!r}, {b!r}) is not a valid paired benchmark")
        used[0] += 1
        if used[0] > BUDGET:
            raise WindowClosed()
        return pos[a] < pos[b]

    try:
        got = runner_up(list(REPLICAS), faster)
    except WindowClosed:
        fail(f"recorded order {truth}: selection window closed after {BUDGET} paired benchmarks")
    except Exception as e:  # noqa: BLE001
        fail(f"recorded order {truth}: runner_up() raised {e!r}")
    if got != truth[1]:
        fail(f"recorded order {truth}: picked {got!r}, the second-fastest is {truth[1]}")
    worst = max(worst, used[0])
for t in range(200):
    wc = WorstCase(rng)
    try:
        got = runner_up(list(REPLICAS), wc.faster)
    except WindowClosed:
        fail(f"worst-case replay {t}: selection window closed after {BUDGET} paired benchmarks")
    except Exception as e:  # noqa: BLE001
        fail(f"worst-case replay {t}: runner_up() raised {e!r}")
    if not wc.pinned_down(got):
        fail(f"worst-case replay {t}: after {wc.calls} benchmarks the results do not establish {got!r} as "
             f"second-fastest (a speed order consistent with every result makes it wrong)")
    worst = max(worst, wc.calls)
print(f"PASS: standby correct on 3000 recorded and 200 worst-case replays, at most {worst} of {BUDGET} benchmarks")
