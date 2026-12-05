"""Checks for solution.py.  Run: python3 test_solution.py  (about a minute)."""
import itertools
import random

from solution import max_soaks, rank

KNOWN = [0, 0, 1, 3, 5, 7, 10, 13, 16, 19, 22, 26, 30, 34, 38, 42, 46]


def run(perm, trace=None):
    """perm[i] = true position of candidate i (0 is best)."""
    seen = set()
    calls = [0]

    def better(a, b):
        assert a != b and frozenset((a, b)) not in seen, "repeated/self soak"
        seen.add(frozenset((a, b)))
        calls[0] += 1
        return perm[a] < perm[b]

    out = rank(list(range(len(perm))), better, trace)
    assert [perm[x] for x in out] == list(range(len(perm))), (perm, out)
    return calls[0]


def budget(trace):
    return sum(m.bit_length() for m in trace)  # ceil(log2(m+1)) per insertion


assert [max_soaks(n) for n in range(17)] == KNOWN

# Exhaustive: every possible order for up to 9 candidates.
for n in range(0, 10):
    worst = max(run(p) for p in itertools.permutations(range(n)))
    assert worst == KNOWN[n], (n, worst)
    print("n=%d exhaustive worst=%d" % (n, worst))

# Sampled for 10..16, plus a structural bound that holds on every sampled run:
# soaks used <= pairing soaks + sum over insertions of ceil(log2(range+1)),
# and that sum never exceeds the table.
rng = random.Random(58)
for n, trials in [(10, 100000), (11, 100000), (12, 1000000), (13, 50000), (16, 50000)]:
    worst = worst_budget = 0
    for _ in range(trials):
        p = list(range(n))
        rng.shuffle(p)
        trace = []
        c = run(p, trace)
        b = budget(trace)
        worst = max(worst, c)
        worst_budget = max(worst_budget, b)
    # pairing soaks are fixed for a given n
    pairs, m = 0, n
    while m > 1:
        pairs += m // 2
        m //= 2
    assert worst <= KNOWN[n], (n, worst)
    assert pairs + worst_budget <= KNOWN[n], (n, pairs + worst_budget)
    print("n=%d sampled worst=%d, structural bound=%d, limit=%d"
          % (n, worst, pairs + worst_budget, KNOWN[n]))

# Exhaustive for 12, by decomposition.  rank() spends 6 soaks pairing, sorts
# the 6 pair-losers (exhaustively <= 10 above), then inserts the 6 pair-winners.
# The insertion soaks depend only on how the winners interleave with the sorted
# losers: 12!/(2^6 * 6!) = 10395 cases, all enumerated here.
def interleavings(k):
    # orders of c0..c(k-1), s0..s(k-1) with c ascending and s_i before c_i
    def rec(i, chain):
        if i < 0:
            yield chain
            return
        at = chain.index(("c", i))
        for pos in range(at + 1):
            yield from rec(i - 1, chain[:pos] + [("s", i)] + chain[pos:])
    yield from rec(k - 1, [("c", i) for i in range(k)])

cases = worst_ins = 0
for chain in interleavings(6):
    pos = {e: i for i, e in enumerate(chain)}
    perm = []
    for i in range(6):
        perm += [pos[("c", i)], pos[("s", i)]]
    sub = run([sorted(perm[0::2]).index(v) for v in perm[0::2]])
    worst_ins = max(worst_ins, run(perm) - 6 - sub)
    cases += 1
assert cases == 10395 and 6 + KNOWN[6] + worst_ins == 30, (cases, worst_ins)
print("n=12 exhaustive (decomposed): 6 pairing + 10 sub-sort + %d insertion = %d"
      % (worst_ins, 16 + worst_ins))

# String ids as on the train.
ids = ["%s/%s" % (b, f) for b in ("main", "release-4.2", "hotfix")
       for f in ("opt", "asan", "tsan", "arm64")]
truth = ids[:]
rng.shuffle(truth)
pos = {c: i for i, c in enumerate(truth)}
assert rank(ids, lambda a, b: pos[a] < pos[b]) == truth
print("OK")
