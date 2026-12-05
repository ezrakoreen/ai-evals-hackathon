"""Hot-standby selection: second-fastest of the replicas by paired benchmarks.

Knockout tournament, then a playoff among the replicas that lost directly to
the champion (the runner-up must be one of them). For 16 replicas this is
always exactly 15 + 3 = 18 benchmarks, which is the proven minimum worst case
(n + ceil(log2 n) - 2). It does NOT fit a 17-benchmark budget -- see HANDOFF.md.
"""

N = 16


def runner_up(faster, n=N):
    lost_to = {i: [] for i in range(n)}  # replicas each one has beaten directly
    alive = list(range(n))
    while len(alive) > 1:
        nxt = []
        for k in range(0, len(alive) - 1, 2):
            a, b = alive[k], alive[k + 1]
            win, lose = (a, b) if faster(a, b) else (b, a)
            lost_to[win].append(lose)
            nxt.append(win)
        if len(alive) % 2:
            nxt.append(alive[-1])
        alive = nxt
    candidates = lost_to[alive[0]]
    best = candidates[0]
    for c in candidates[1:]:
        if faster(c, best):
            best = c
    return best
