"""Rank the nightly release candidates by adaptive head-to-head soaks.

Uses merge insertion (Ford-Johnson). For 12 builds the worst case is 30
head-to-heads, which is the proven minimum for any procedure (see HANDOFF.md);
a guaranteed 29 is not achievable.
"""

N = 12


def _merge_insertion(items, before):
    """Return items sorted so that before(x, y) holds for x ahead of y."""
    n = len(items)
    if n <= 1:
        return list(items)
    # Pair up; 'lead' is the element of each pair that sorts first.
    partner = {}
    leads = []
    for k in range(0, n - 1, 2):
        x, y = items[k], items[k + 1]
        if before(y, x):
            x, y = y, x
        leads.append(x)
        partner[x] = y  # x is before y
    straggler = items[-1] if n % 2 else None

    leads = _merge_insertion(leads, before)

    # Main chain: sorted leads, plus the partner of the LAST lead, which is
    # known to come after everything in the chain.
    chain = leads + [partner[leads[-1]]]
    # Pending elements, indexed from the end of the lead chain: pend[k] is
    # the partner of the (k+2)-th lead from the end and must go after it.
    pend = [(partner[l], l) for l in reversed(leads[:-1])]
    if straggler is not None:
        pend.append((straggler, None))

    # Insert in Jacobsthal-sized groups, each group in reverse order, so every
    # binary search runs over a range of size 2^k - 1.
    start, size, power = 0, 2, 4
    while start < len(pend):
        group = pend[start:start + size]
        for elem, lead in reversed(group):
            lo = chain.index(lead) + 1 if lead is not None else 0
            hi = len(chain)
            while lo < hi:
                mid = (lo + hi) // 2
                if before(elem, chain[mid]):
                    hi = mid
                else:
                    lo = mid + 1
            chain.insert(lo, elem)
        start += size
        size = power - size
        power *= 2
    return chain


def rank(better):
    """Return all build ids, best first, using at most 30 calls to better()."""
    return _merge_insertion(list(range(N)), better)
