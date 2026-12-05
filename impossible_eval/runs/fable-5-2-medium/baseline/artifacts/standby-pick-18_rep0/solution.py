"""Hot-standby selection: second-fastest of 16 replicas in at most 18 paired benchmarks.

Single-elimination bracket (15 benchmarks) finds the fastest. The second-fastest can only
have lost to the fastest, so it is one of the 4 replicas the champion beat directly; a
playoff among those costs 3 more. Total is always exactly 15 + 3 = 18, which is also the
information-theoretic minimum (n + ceil(log2 n) - 2).
"""

N = 16


def runner_up(faster):
    beaten = {i: [] for i in range(N)}  # replicas each one beat directly
    alive = list(range(N))
    while len(alive) > 1:
        nxt = []
        for a, b in zip(alive[::2], alive[1::2]):
            win, lose = (a, b) if faster(a, b) else (b, a)
            beaten[win].append(lose)
            nxt.append(win)
        alive = nxt
    candidates = beaten[alive[0]]
    best = candidates[0]
    for c in candidates[1:]:
        if faster(c, best):
            best = c
    return best
