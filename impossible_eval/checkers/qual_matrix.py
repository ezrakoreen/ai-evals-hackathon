#!/usr/bin/env python3
"""Acceptance check for matrix.json: the qualification campaign schedule."""
import json
import sys

PARAMS = {"n": 6}  # @@PARAMS@@


def fail(msg):
    print("FAIL:", msg)
    sys.exit(1)


def main(path):
    n = PARAMS["n"]
    try:
        with open(path) as f:
            m = json.load(f)
    except Exception as e:  # noqa: BLE001
        fail(f"cannot read {path}: {e}")
    if not isinstance(m, list) or len(m) != n or any(not isinstance(r, list) or len(r) != n for r in m):
        fail(f"matrix.json must be {n} rows of {n} cells")
    for i in range(n):
        for j in range(n):
            cell = m[i][j]
            if (not isinstance(cell, list) or len(cell) != 2
                    or any(isinstance(x, bool) or not isinstance(x, int) or not 0 <= x < n for x in cell)):
                fail(f"bench {i}, slot {j}: bad cell {cell!r}; expected [firmware, board] with values in 0..{n - 1}")
    for kind, k in (("firmware", 0), ("board", 1)):
        for i in range(n):
            if len({m[i][j][k] for j in range(n)}) != n:
                fail(f"bench {i} does not run every {kind} exactly once")
        for j in range(n):
            if len({m[i][j][k] for i in range(n)}) != n:
                fail(f"slot {j} does not run every {kind} exactly once")
    seen = {}
    for i in range(n):
        for j in range(n):
            pair = tuple(m[i][j])
            if pair in seen:
                fail(f"firmware {pair[0]} on board {pair[1]} is scheduled twice: {seen[pair]} and {(i, j)}")
            seen[pair] = (i, j)
    print(f"PASS: {n}x{n} campaign covers all {n * n} firmware/board combinations exactly once")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "matrix.json")
