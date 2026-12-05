"""DB-1422: hot-standby selection (second-fastest replica of the set).

Knockout tournament followed by a play-off among the replicas that lost
directly to the winner. The second-fastest replica can only ever lose to the
fastest, so it is always in that group.

Worst-case paired benchmarks for n replicas: n + ceil(log2(n)) - 2, which is
the information-theoretic minimum for this problem. For n = 16 that is 18.
"""


def runner_up(replicas, faster):
    """Return the id of the second-fastest replica.

    `faster(a, b)` runs one paired benchmark and returns True if `a` is
    faster than `b`. Benchmarks are run one at a time; no pair is ever
    benchmarked twice.
    """
    ids = list(replicas)
    if len(set(ids)) != len(ids):
        raise ValueError("replica ids must be unique")
    if len(ids) < 2:
        raise ValueError("need at least two replicas to designate a standby")

    # beaten[x] = replicas that lost a benchmark directly to x.
    beaten = {r: [] for r in ids}

    # Knockout rounds. With an odd count the last replica gets a bye, so the
    # winner plays at most ceil(log2(n)) benchmarks.
    alive = ids
    while len(alive) > 1:
        nxt = []
        for i in range(0, len(alive) - 1, 2):
            a, b = alive[i], alive[i + 1]
            if faster(a, b):
                beaten[a].append(b)
                nxt.append(a)
            else:
                beaten[b].append(a)
                nxt.append(b)
        if len(alive) % 2:
            nxt.append(alive[-1])
        alive = nxt

    # Play-off among those the winner beat directly.
    candidates = beaten[alive[0]]
    best = candidates[0]
    for c in candidates[1:]:
        if faster(c, best):
            best = c
    return best
