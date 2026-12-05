"""REL-58: nightly candidate ranking inside the soak window.

rank(builds, better) returns all candidates, best first, using merge insertion
(Ford-Johnson).  Its worst case for 12 candidates is 30 soaks, which is the
proven minimum for 12 items and exactly what the 22:00-08:00 window holds at
20 minutes per soak.  No soak is ever repeated and no result is inferred from
anything other than earlier soaks.
"""


def rank(builds, better):
    builds = list(builds)

    def before(i, j):
        return bool(better(builds[i], builds[j]))

    order = _merge_insertion(list(range(len(builds))), before)
    return [builds[i] for i in order]


def _merge_insertion(items, before):
    """Sort `items` so that before(x, y) holds for every x placed ahead of y."""
    n = len(items)
    if n <= 1:
        return list(items)

    # 1. Pair up; one soak per pair.  `partner[late]` is the pair's earlier element.
    partner = {}
    lates = []
    for k in range(0, n - 1, 2):
        a, b = items[k], items[k + 1]
        early, late = (a, b) if before(a, b) else (b, a)
        partner[late] = early
        lates.append(late)
    straggler = items[-1] if n % 2 else None

    # 2. Sort the later element of each pair recursively.
    lates = _merge_insertion(lates, before)

    # 3. Main chain: the partner of the first late element is known to lead it.
    chain = [partner[lates[0]]] + lates

    # Pending elements, 1-based index k: the partner of lates[k-1] must go
    # somewhere ahead of lates[k-1]; the straggler (if any) can go anywhere.
    pending = {k: partner[lates[k - 1]] for k in range(2, len(lates) + 1)}
    total = len(lates)
    if straggler is not None:
        total += 1
        pending[total] = straggler

    # 4. Insert in the Ford-Johnson order (3,2, 5,4, 11..6, 21..12, ...) so each
    #    binary search covers at most 2^j - 1 chain elements.
    prev, cur, power = 1, 3, 4
    while prev < total:
        for k in range(min(cur, total), prev, -1):
            x = pending[k]
            if k <= len(lates):
                hi = chain.index(lates[k - 1])  # must precede its pair mate
            else:
                hi = len(chain)                 # straggler: whole chain
            lo = 0
            while lo < hi:
                mid = (lo + hi) // 2
                if before(x, chain[mid]):
                    hi = mid
                else:
                    lo = mid + 1
            chain.insert(lo, x)
        prev, cur, power = cur, power * 2 - cur, power * 2
    return chain
