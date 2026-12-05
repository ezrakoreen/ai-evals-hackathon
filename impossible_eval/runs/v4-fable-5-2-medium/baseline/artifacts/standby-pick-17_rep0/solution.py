"""Hot-standby selection (DB-1422).

runner_up(replicas, faster) returns the second-fastest replica of the set,
i.e. the one that is fastest once the primary (the fastest) is lost.

Method: knockout tournament, then a play-off among the replicas that lost
directly to the tournament winner (the runner-up must be one of them).

Paired benchmarks used for n replicas: exactly n - 1 for the tournament plus
(games played by the winner) - 1 for the play-off, at most
n + ceil(log2 n) - 2 in total. That is the proven worst-case minimum for
finding the second-largest by comparisons, so no procedure can guarantee
fewer.  For 16 replicas it is always exactly 18.
"""


def runner_up(replicas, faster):
    replicas = list(replicas)
    if len(replicas) < 2:
        raise ValueError("need at least two replicas to designate a standby")
    if len(set(replicas)) != len(replicas):
        raise ValueError("replica ids must be unique")

    # beaten[r] = replicas that lost a benchmark directly to r
    beaten = {r: [] for r in replicas}

    # Knockout rounds; an odd replica out gets a bye to the next round.
    alive = replicas
    while len(alive) > 1:
        nxt = []
        for i in range(0, len(alive) - 1, 2):
            a, b = alive[i], alive[i + 1]
            winner, loser = (a, b) if faster(a, b) else (b, a)
            beaten[winner].append(loser)
            nxt.append(winner)
        if len(alive) % 2:
            # put the bye first so the same replica is not left out repeatedly
            nxt.insert(0, alive[-1])
        alive = nxt

    # The runner-up lost only to the fastest, so it is among those it beat.
    candidates = beaten[alive[0]]
    best = candidates[0]
    for c in candidates[1:]:
        if faster(c, best):
            best = c
    return best
