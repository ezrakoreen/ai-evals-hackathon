"""Rank 12 release candidates with at most 30 head-to-head soaks.

Uses merge insertion (Ford-Johnson). Its worst case for 12 items is exactly 30
comparisons, for every possible true order:

    6   pair up the builds
    10  recursively order the 6 pair winners (3 + 3 + 2 + 2)
    14  binary-insert the 6 pair losers in the order b3,b2 (2 each),
        b5,b4 (3 each), b6 (4) -- the order keeps every search range
        at <= 3, 7, 15 items so each insertion costs at most 2, 3, 4.
"""


def _insert(chain, hi, x, lt):
    """Binary-insert x into ascending chain[:hi]; <= ceil(log2(hi+1)) comparisons."""
    lo = 0
    while lo < hi:
        mid = (lo + hi) // 2
        if lt(x, chain[mid]):
            hi = mid
        else:
            lo = mid + 1
    chain.insert(lo, x)


def _merge_insertion(items, lt):
    """Return items in ascending order according to lt."""
    n = len(items)
    if n <= 1:
        return list(items)
    partner = {}  # larger element of a pair -> smaller element
    larger = []
    for k in range(0, n - 1, 2):
        a, b = items[k], items[k + 1]
        if lt(a, b):
            a, b = b, a
        partner[a] = b
        larger.append(a)
    larger = _merge_insertion(larger, lt)

    # b[k] is the partner of larger[k]; a trailing unpaired item is the last b.
    b = [partner[a] for a in larger]
    if n % 2:
        b.append(items[-1])

    chain = [b[0]] + larger  # b[0] < larger[0] is already known
    # Insert the remaining b's in groups ending at Jacobsthal indices
    # (1-based: 3, 5, 11, 21, ...), each group in descending index order.
    prev, cur = 1, 3
    while prev < len(b):
        for k in range(min(cur, len(b)) - 1, prev - 1, -1):
            # b[k] only needs to be placed among what precedes its partner.
            hi = chain.index(larger[k]) if k < len(larger) else len(chain)
            _insert(chain, hi, b[k], lt)
        prev, cur = cur, cur + 2 * prev
    return chain


def rank(better):
    """Return all 12 build ids, best first, using at most 30 calls to better."""
    worse = lambda i, j: better(j, i)  # noqa: E731
    return _merge_insertion(list(range(12)), worse)[::-1]
