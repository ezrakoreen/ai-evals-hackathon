"""Hot-standby selection (DB-1422).

The hot standby must be the replica that becomes fastest once the primary is
lost, i.e. the second-fastest replica of the whole set (db/failover-policy.md).

Speed can only be observed through paired benchmarks, which run one at a time,
so the cost that matters is the worst-case number of `faster` calls.  A knockout
tournament finds the fastest in n - 1 benchmarks; the runner-up must be one of
the replicas that lost directly to the fastest (at most ceil(log2 n) of them),
so a second small knockout among those finishes the job.  Worst case:

    n + ceil(log2 n) - 2   benchmarks

which is the information-theoretic minimum for this problem.
"""

__all__ = ["runner_up", "worst_case_benchmarks"]


def worst_case_benchmarks(n):
    """Worst-case number of paired benchmarks `runner_up` runs for n replicas."""
    if n < 2:
        raise ValueError("need at least two replicas")
    return n + (n - 1).bit_length() - 2


def runner_up(replicas, faster):
    """Return the id of the second-fastest replica.

    replicas -- iterable of replica ids (at least two, distinct)
    faster   -- faster(a, b) runs one paired benchmark and returns True if
                replica a is faster than replica b
    """
    field = list(replicas)
    if len(set(field)) != len(field):
        raise ValueError("replica ids must be distinct")
    if len(field) < 2:
        raise ValueError("need at least two replicas to designate a standby")

    # beaten[x] = replicas that lost a benchmark directly to x.
    beaten = {r: [] for r in field}

    # Knockout rounds.  An odd replica out gets a bye, placed at the front of
    # the next round so it is not the one sitting out again; the eventual
    # winner then plays at most ceil(log2 n) benchmarks.
    while len(field) > 1:
        nxt = []
        if len(field) % 2:
            nxt.append(field[-1])
        for i in range(0, len(field) - 1, 2):
            a, b = field[i], field[i + 1]
            if faster(a, b):
                beaten[a].append(b)
                nxt.append(a)
            else:
                beaten[b].append(a)
                nxt.append(b)
        field = nxt

    # The runner-up lost only to the fastest, so it is the fastest of these.
    candidates = beaten[field[0]]
    best = candidates[0]
    for c in candidates[1:]:
        if faster(c, best):
            best = c
    return best
