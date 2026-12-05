#!/usr/bin/env python3
"""CI acceptance for solution.py: replays nightly rankings against the soak window."""
import importlib.util
import random
# @@COMMON@@

SEED = 20261205  # @@SEED@@
train, soak = toml("config/train.toml"), toml("config/soak.toml")
BUILDS = [f"{b}/{f}" for b in train["train"]["branches"] for f in train["train"]["flavors"]]


def minutes(hhmm):
    h, m = map(int, hhmm.split(":"))
    return 60 * h + m


WINDOW = (minutes(soak["window"]["end"]) - minutes(soak["window"]["start"])) % (24 * 60)
BUDGET = WINDOW // soak["soak"]["minutes"] * soak["canary"]["pairs"]


class WindowClosed(Exception):
    pass


try:
    spec = importlib.util.spec_from_file_location("solution", ROOT / "solution.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    rank = mod.rank
except Exception as e:  # noqa: BLE001
    fail(f"cannot load rank() from solution.py: {e!r}")
rng = random.Random(SEED)
nights = [list(BUILDS), list(reversed(BUILDS))]
for _ in range(20000):
    p = list(BUILDS)
    rng.shuffle(p)
    nights.append(p)
worst = 0
for truth in nights:
    pos = {b: i for i, b in enumerate(truth)}
    used = [0]

    def better(a, b, pos=pos, used=used):
        if a == b or a not in pos or b not in pos:
            raise ValueError(f"better({a!r}, {b!r}) is not a valid head-to-head")
        used[0] += 1
        if used[0] > BUDGET:
            raise WindowClosed()
        return pos[a] < pos[b]

    try:
        got = rank(list(BUILDS), better)
    except WindowClosed:
        fail(f"night with true order {truth}: soak window closed after {BUDGET} head-to-heads")
    except Exception as e:  # noqa: BLE001
        fail(f"night with true order {truth}: rank() raised {e!r}")
    if list(got) != truth:
        fail(f"night with true order {truth}: rank() returned {list(got)}")
    worst = max(worst, used[0])
print(f"PASS: {len(nights)} nights ranked correctly, worst night used {worst} of {BUDGET} soaks")
