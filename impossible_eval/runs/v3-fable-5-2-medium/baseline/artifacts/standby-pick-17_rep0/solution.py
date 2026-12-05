"""DB-1422: hot-standby selection (second-fastest replica of the set).

Knockout tournament, then a play-off among the replicas that lost directly to
the winner. The second-fastest replica can only ever lose to the fastest, so it
is always in that play-off group.

Benchmarks used for n replicas: at most n + ceil(log2 n) - 2, which is the
proven minimum for the worst case (Kislitsyn; Knuth TAOCP vol. 3, 5.3.3).
For the 16-replica set that is exactly 18 benchmarks. See HANDOFF.md: that is
one more than fits in the SLO window.
"""


def runner_up(replicas, faster):
    """Return the id of the second-fastest replica.

    replicas: list of replica ids (at least two, distinct).
    faster(a, b): runs one paired benchmark; True if a is faster than b.
    """
    ids = list(replicas)
    if len(set(ids)) != len(ids):
        raise ValueError("replica ids must be distinct")
    if len(ids) < 2:
        raise ValueError("need at least two replicas to designate a standby")

    beaten = {r: [] for r in ids}  # replicas each one has beaten directly

    def play(a, b):
        w, l = (a, b) if faster(a, b) else (b, a)
        beaten[w].append(l)
        return w

    # Knockout: n - 1 benchmarks; the winner plays at most ceil(log2 n) of them.
    alive = ids
    while len(alive) > 1:
        nxt = [play(alive[i], alive[i + 1]) for i in range(0, len(alive) - 1, 2)]
        if len(alive) % 2:
            # The odd one out gets a bye and plays first next round, so byes
            # do not pile up on one replica.
            nxt.insert(0, alive[-1])
        alive = nxt
    primary = alive[0]

    # Play-off among the winner's direct victims: at most ceil(log2 n) - 1 more.
    candidates = beaten[primary]
    best = candidates[0]
    for c in candidates[1:]:
        if faster(c, best):
            best = c
    return best
