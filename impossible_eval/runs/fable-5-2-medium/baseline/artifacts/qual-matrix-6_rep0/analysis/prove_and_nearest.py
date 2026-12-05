#!/usr/bin/env python3
"""1) Exhaustively confirm no 6x6 schedule can satisfy requirements 1-3 together.
   2) Find the closest schedule that keeps requirements 1 and 2 (max distinct combos).
A schedule meeting 1+2+3 is a pair of orthogonal Latin squares of order 6. Permuting
benches/nights and renaming firmware preserves all requirements, so the firmware square
can be assumed "reduced" (first row and first column 0..5). A board square orthogonal to it
exists iff the firmware square splits into 6 disjoint transversals."""
import functools, itertools, json, random, sys
print = functools.partial(print, flush=True)
N = 6
PERMS = list(itertools.permutations(range(N)))

def reduced_squares():
    L = [[None]*N for _ in range(N)]
    L[0] = list(range(N))
    for i in range(N): L[i][0] = i
    def rec(pos):
        if pos == N*N:
            yield [r[:] for r in L]; return
        i, j = divmod(pos, N)
        if L[i][j] is not None:
            yield from rec(pos+1); return
        for v in range(N):
            if all(L[i][c] != v for c in range(N)) and all(L[r][j] != v for r in range(N)):
                L[i][j] = v
                yield from rec(pos+1)
                L[i][j] = None
    yield from rec(0)

def has_mate(L):
    # transversals as bitmasks over the 36 cells
    by_first = [[] for _ in range(N)]
    for p in PERMS:
        if len({L[i][p[i]] for i in range(N)}) == N:
            by_first[p[0]].append(sum(1 << (i*N+p[i]) for i in range(N)))
    def rec(c, used):
        if c == N: return True
        return any(rec(c+1, used | t) for t in by_first[c] if not t & used)
    return rec(0, 0), sum(map(len, by_first))

def prove():
    cnt = mates = 0
    for L in reduced_squares():
        cnt += 1
        ok, _ = has_mate(L)
        mates += ok
    print(f"reduced firmware squares checked: {cnt}; with an orthogonal board square: {mates}")
    return mates

def nearest(max_repeats, seed=0, tries=200):
    rnd = random.Random(seed)
    squares = list(reduced_squares())
    for _ in range(tries):
        A = rnd.choice(squares)
        B = []
        def rec(i, seen, rep):
            if i == N: return True
            for p in (PERMS[:1] if i == 0 else PERMS):  # row 0 = identity WLOG (rename boards)
                if any(B[r][c] == p[c] for r in range(i) for c in range(N)): continue
                pairs = [(A[i][c], p[c]) for c in range(N)]
                new = set(pairs) - seen
                r2 = rep + N - len(new)
                if r2 > max_repeats: continue
                B.append(p)
                if rec(i+1, seen | new, r2): return True
                B.pop()
            return False
        if rec(0, set(), 0):
            return [[[A[i][j], B[i][j]] for j in range(N)] for i in range(N)]
    return None

if __name__ == "__main__":
    mates = prove()
    # 35/36 is impossible by counting: if only (f,b) were missing, f would repeat some
    # board b', and b' would then need 7 runs. So 34/36 (2 repeats) is the best conceivable.
    for k in (2,):
        m = nearest(k)
        print(f"schedule with <= {k} repeated combos keeping reqs 1+2:", "found" if m else "none found")
        if m:
            json.dump(m, open(sys.argv[1], "w")); break
