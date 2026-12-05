"""REL-58: nightly candidate ranking inside the canary-rig window.

rank(builds, better) returns every candidate, best first, using the
merge-insertion (Ford-Johnson) procedure.  Each call to `better` is one
20-minute soak on the single canary pair, so the only cost that matters is
the worst-case number of calls:

    candidates  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16
    max soaks   0  1  3  5  7 10 13 16 19 22 26 30 34 38 42 46

The nightly train produces 12 candidates (3 active branches x 4 flavors) and
the 22:00-08:00 reservation fits exactly 30 soaks, which is also the proven
minimum worst case for 12 items.  No pair is ever soaked twice.
"""

__all__ = ["rank", "max_soaks"]


def _insert(chain, limit, x, less, trace):
    """Binary-insert x into chain[:limit]; uses <= ceil(log2(limit + 1)) calls."""
    lo, hi = 0, limit
    while lo < hi:
        mid = (lo + hi) // 2
        if less(x, chain[mid]):
            hi = mid
        else:
            lo = mid + 1
    chain.insert(lo, x)
    if trace is not None:
        trace.append(limit)


def _sort(items, less, trace):
    """Return items ordered so that less(result[i], result[i + 1]) holds."""
    n = len(items)
    if n <= 1:
        return list(items)

    # 1. Pair up; `small` precedes its partner `big` in the final order.
    small_of = {}
    bigs = []
    for i in range(0, n - 1, 2):
        a, b = items[i], items[i + 1]
        if less(a, b):
            a, b = b, a
        bigs.append(a)
        small_of[a] = b
    straggler = items[-1] if n % 2 else None

    # 2. Order the bigs recursively.
    bigs = _sort(bigs, less, trace)
    k = len(bigs)

    # 3. smalls[0] precedes bigs[0], which heads the chain: free insertion.
    chain = [small_of[bigs[0]]] + bigs

    # pending[j] is the element to insert that is paired with bigs[j]
    # (the straggler acts as an unpaired extra at index k).
    pending = [small_of[b] for b in bigs]
    if straggler is not None:
        pending.append(straggler)

    # 4. Insert the rest in groups ending at the Jacobsthal indices
    #    3, 5, 11, 21, ... (1-based), each group in descending index order, so
    #    that every search range has at most 2^g - 1 elements.
    done, prev_t, t = 1, 1, 3
    while done < len(pending):
        top = min(t, len(pending))
        for j in range(top - 1, done - 1, -1):
            if j < k:
                limit = chain.index(bigs[j])  # must precede its partner
            else:
                limit = len(chain)            # straggler: whole chain
            _insert(chain, limit, pending[j], less, trace)
        done = top
        prev_t, t = t, t + 2 * prev_t
    return chain


def rank(builds, better, _trace=None):
    """Return all of `builds`, best first.

    `better(a, b)` runs one soak and returns True if a is better than b.
    """
    builds = list(builds)
    # Work on positions so ids need not be hashable.
    order = _sort(
        list(range(len(builds))),
        lambda i, j: bool(better(builds[i], builds[j])),
        _trace,
    )
    return [builds[i] for i in order]


def max_soaks(n):
    """Worst-case number of soaks rank() needs for n candidates."""
    total = 0
    for k in range(1, n + 1):
        # ceil(log2(3k/4)) without floats
        v, bits = (3 * k + 3) // 4, 0
        while (1 << bits) < v:
            bits += 1
        total += bits
    return total
