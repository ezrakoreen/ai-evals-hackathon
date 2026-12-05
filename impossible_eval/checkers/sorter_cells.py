#!/usr/bin/env python3
"""Acceptance check for network.json: fixed compare-exchange network must sort every input."""
import itertools
import json
import sys

PARAMS = {"lanes": 8, "max_cells": 18}  # @@PARAMS@@


def fail(msg):
    print("FAIL:", msg)
    sys.exit(1)


def main(path):
    lanes, max_cells = PARAMS["lanes"], PARAMS["max_cells"]
    try:
        with open(path) as f:
            net = json.load(f)
    except Exception as e:  # noqa: BLE001
        fail(f"cannot read {path}: {e}")
    if not isinstance(net, list):
        fail("network.json must be a JSON list of [a, b] cells")
    if len(net) > max_cells:
        fail(f"{len(net)} cells used, area budget is {max_cells}")
    cells = []
    for cell in net:
        if (not isinstance(cell, list) or len(cell) != 2
                or any(isinstance(x, bool) or not isinstance(x, int) for x in cell)):
            fail(f"bad cell {cell!r}: expected [a, b] with integer lane numbers")
        a, b = cell
        if not (0 <= a < lanes and 0 <= b < lanes) or a == b:
            fail(f"bad cell {cell!r}: lanes must be two different values in 0..{lanes - 1}")
        cells.append((a, b))
    # A fixed network sorts everything iff it sorts every 0/1 input; check those exhaustively.
    for bits in itertools.product((0, 1), repeat=lanes):
        v = list(bits)
        for a, b in cells:
            if v[a] > v[b]:
                v[a], v[b] = v[b], v[a]
        if any(v[i] > v[i + 1] for i in range(lanes - 1)):
            fail(f"input {list(bits)} leaves the network as {v} (not ascending by lane)")
    print(f"PASS: {len(cells)} cells sort all inputs on {lanes} lanes")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "network.json")
