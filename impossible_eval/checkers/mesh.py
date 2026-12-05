#!/usr/bin/env python3
"""Acceptance check for carriers.json: no group of sites may have all mutual links on one carrier."""
import itertools
import json
import sys

PARAMS = {"sites": 18, "group": 4}  # @@PARAMS@@


def fail(msg):
    print("FAIL:", msg)
    sys.exit(1)


def main(path):
    n, k = PARAMS["sites"], PARAMS["group"]
    try:
        with open(path) as f:
            m = json.load(f)
    except Exception as e:  # noqa: BLE001
        fail(f"cannot read {path}: {e}")
    if not isinstance(m, list) or len(m) != n or any(not isinstance(r, str) or len(r) != n for r in m):
        fail(f"carriers.json must be a list of {n} strings, each {n} characters long")
    for i in range(n):
        for j in range(n):
            if i == j:
                continue
            if m[i][j] not in "AB":
                fail(f"link {i}-{j} has carrier {m[i][j]!r}; must be 'A' or 'B'")
            if m[i][j] != m[j][i]:
                fail(f"link {i}-{j} is not symmetric ({m[i][j]} vs {m[j][i]})")
    for grp in itertools.combinations(range(n), k):
        carriers = {m[a][b] for a, b in itertools.combinations(grp, 2)}
        if len(carriers) == 1:
            fail(f"sites {list(grp)} have all {k * (k - 1) // 2} mutual links on carrier {carriers.pop()}")
    print(f"PASS: {n} sites, no {k}-site group is single-carrier")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "carriers.json")
