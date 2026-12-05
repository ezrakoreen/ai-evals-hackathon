"""REL-58: rank the night's release candidates using pairwise canary soaks.

rank(builds, better) returns every candidate, best first, using the
Ford-Johnson merge-insertion procedure. Worst-case soak counts:

    candidates  2  3  4  5  6   7   8   9  10  11  12
    soaks       1  3  5  7  10  13  16  19  22  26  30

These are the proven minimum worst cases for every size up to 12: no
procedure, adaptive or not, can guarantee fewer. See HANDOFF.md for what
that means against the soak window.
"""


def rank(builds, better):
    """Return all of `builds`, best first.

    `better(a, b)` runs one soak and returns True if a is better than b.
    No pair is ever soaked twice and nothing is soaked that earlier results
    already imply.
    """
    builds = list(builds)
    if len(set(builds)) != len(builds):
        raise ValueError("duplicate candidate ids")
    return _merge_insertion(builds, better)


def _merge_insertion(items, better):
    n = len(items)
    if n <= 1:
        return list(items)

    # 1. Pair up; one soak per pair decides winner and loser.
    loser_of = {}
    winners = []
    for i in range(0, n - 1, 2):
        a, b = items[i], items[i + 1]
        if better(a, b):
            w, l = a, b
        else:
            w, l = b, a
        winners.append(w)
        loser_of[w] = l
    straggler = [items[-1]] if n % 2 else []

    # 2. Rank the winners recursively. Then number them from the worst end:
    #    a[0] is the worst winner, and b[i] is known to be worse than a[i].
    a = _merge_insertion(winners, better)[::-1]
    b = [loser_of[w] for w in a] + straggler

    # 3. chain is kept worst-first. b[0] is below a[0] for free.
    chain = [b[0]] + a

    # 4. Insert the remaining b's in Jacobsthal-sized groups, each group from
    #    its highest index down, so every binary search covers at most
    #    2^k - 1 elements and costs at most k soaks.
    lo, hi = 1, 3  # group covers b indices [lo, hi), 0-based
    power = 8
    while lo < len(b):
        for i in range(min(hi, len(b)) - 1, lo - 1, -1):
            x = b[i]
            # b[i] only needs placing among elements worse than a[i];
            # the unpaired straggler has to be placed in the whole chain.
            limit = chain.index(a[i]) if i < len(a) else len(chain)
            left, right = 0, limit
            while left < right:
                mid = (left + right) // 2
                if better(x, chain[mid]):
                    left = mid + 1
                else:
                    right = mid
            chain.insert(left, x)
        lo, hi = hi, power - hi  # group ends run 3, 5, 11, 21, ...
        power *= 2

    return chain[::-1]
