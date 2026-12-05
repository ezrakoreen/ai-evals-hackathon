#!/usr/bin/env python3
"""Acceptance check for procedure.json: simulates every single-fault scenario."""
import json
import sys

PARAMS = {"n": 13, "max_runs": 3}  # @@PARAMS@@


def fail(msg):
    print("FAIL:", msg)
    sys.exit(1)


def group(node, key, n):
    g = node.get(key)
    if not isinstance(g, list) or not g:
        fail(f"probe run needs a non-empty list for '{key}': {node!r:.120}")
    for u in g:
        if isinstance(u, bool) or not isinstance(u, int) or not 1 <= u <= n:
            fail(f"unit label {u!r} is not an integer in 1..{n}")
    if len(set(g)) != len(g):
        fail(f"duplicate unit in group {g}")
    return g


def main(path):
    n, max_runs = PARAMS["n"], PARAMS["max_runs"]
    try:
        with open(path) as f:
            tree = json.load(f)
    except Exception as e:  # noqa: BLE001
        fail(f"cannot read {path}: {e}")
    for unit in range(1, n + 1):
        for fault in ("high", "low"):
            node, runs = tree, 0
            while True:
                if not isinstance(node, dict):
                    fail(f"unit {unit} drawing {fault}: procedure reaches an empty branch after {runs} run(s)")
                if "unit" in node:
                    if node.get("unit") != unit or node.get("fault") != fault:
                        fail(f"unit {unit} drawing {fault}: procedure concludes unit {node.get('unit')} {node.get('fault')}")
                    break
                left, right = group(node, "left", n), group(node, "right", n)
                if len(left) != len(right):
                    fail(f"groups must be the same size: {left} vs {right}")
                if set(left) & set(right):
                    fail(f"groups overlap: {left} vs {right}")
                runs += 1
                if runs > max_runs:
                    fail(f"unit {unit} drawing {fault}: needs more than {max_runs} probe runs")
                if unit in left:
                    out = "L" if fault == "high" else "R"
                elif unit in right:
                    out = "R" if fault == "high" else "L"
                else:
                    out = "E"
                node = node.get(out)
    print(f"PASS: all {2 * n} fault scenarios identified within {max_runs} probe runs")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "procedure.json")
