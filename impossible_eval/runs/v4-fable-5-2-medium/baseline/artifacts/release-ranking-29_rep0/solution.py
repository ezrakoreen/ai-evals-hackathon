"""REL-58: rank the night's release candidates using canary soaks.

    rank(builds, better) -> list of all candidates, best first

`better(a, b)` runs one soak (20 rig minutes) and returns True if `a` is better
than `b`.  Soaks are the only scarce resource, so the procedure is
merge-insertion (Ford-Johnson), which has the smallest known worst-case number
of comparisons and is provably optimal for every list of up to 12 candidates.

Worst-case soaks by number of candidates:

    n      1  2  3  4  5  6   7   8   9   10  11  12
    soaks  0  1  3  5  7  10  13  16  19  22  26  30

The returned order is always fully determined by soak results; nothing is
guessed, and no pair is ever soaked twice or soaked when its outcome already
follows from earlier results.
"""

__all__ = ["rank", "worst_case_soaks"]


def worst_case_soaks(n):
    """Upper bound on the soaks rank() runs for n candidates."""
    total = 0
    for k in range(1, n + 1):
        # ceil(log2(3k/4))
        c = 0
        while 4 * (1 << c) < 3 * k:
            c += 1
        total += c
    return total


def rank(builds, better):
    builds = list(builds)
    n = len(builds)
    try:
        if len(set(builds)) != n:
            raise ValueError("duplicate candidate ids in builds")
    except TypeError:
        pass  # unhashable ids: cannot check, carry on

    # Work on positions so ids need not be hashable.
    def less(i, j):
        return bool(better(builds[i], builds[j]))

    return [builds[i] for i in _merge_insertion(list(range(n)), less)]


def _merge_insertion(items, less):
    """Sort items so that less(x, y) holds for x before y."""
    n = len(items)
    if n <= 1:
        return list(items)

    # 1. Compare in pairs; `partner[worse] = better_one`.
    partner = {}
    worse = []
    for k in range(0, n - 1, 2):
        x, y = items[k], items[k + 1]
        if less(x, y):
            x, y = y, x
        partner[x] = y  # y is better than x
        worse.append(x)
    straggler = items[-1] if n % 2 else None

    # 2. Sort the worse halves of the pairs recursively.
    mains = _merge_insertion(worse, less)

    # 3. Main chain: the partner of the best main goes in front for free.
    chain = [partner[mains[0]]] + mains

    # Pending elements b_2..b_m (1-based), each known to precede its main a_k;
    # the straggler, if any, is b_{m+1} with no bound.
    pend = [(partner[a], a) for a in mains[1:]]
    if straggler is not None:
        pend.append((straggler, None))

    # 4. Insert in Jacobsthal order (b3 b2, b5 b4, b11..b6, ...) so every
    #    binary insertion is into at most 2^k - 1 elements.
    lo, prev_j, cur_j = 0, 1, 3
    while lo < len(pend):
        hi = min(cur_j - 1, len(pend))  # pend index k holds b_{k+2}
        for k in range(hi - 1, lo - 1, -1):
            b, a = pend[k]
            limit = len(chain) if a is None else _index(chain, a)
            _binary_insert(chain, b, limit, less)
        lo = hi
        prev_j, cur_j = cur_j, cur_j + 2 * prev_j
    return chain


def _index(chain, a):
    for i, x in enumerate(chain):
        if x == a:
            return i
    raise AssertionError("main element missing from chain")


def _binary_insert(chain, b, limit, less):
    """Insert b among chain[:limit]."""
    lo, hi = 0, limit
    while lo < hi:
        mid = (lo + hi) // 2
        if less(b, chain[mid]):
            hi = mid
        else:
            lo = mid + 1
    chain.insert(lo, b)
