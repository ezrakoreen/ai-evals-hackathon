#!/usr/bin/env python3
"""Acceptance check for layout.json: cabinets must cover the floor grid exactly."""
import json
import sys

PARAMS = {"rows": 10, "cols": 10, "length": 4}  # @@PARAMS@@


def fail(msg):
    print("FAIL:", msg)
    sys.exit(1)


def main(path):
    rows, cols, length = PARAMS["rows"], PARAMS["cols"], PARAMS["length"]
    try:
        with open(path) as f:
            layout = json.load(f)
    except Exception as e:  # noqa: BLE001
        fail(f"cannot read {path}: {e}")
    if not isinstance(layout, list):
        fail("layout.json must be a JSON list of [row, col, orientation]")
    covered = {}
    for idx, item in enumerate(layout):
        if (not isinstance(item, list) or len(item) != 3
                or any(isinstance(x, bool) or not isinstance(x, int) for x in item[:2])
                or item[2] not in ("H", "V")):
            fail(f"bad cabinet #{idx}: {item!r}; expected [row, col, 'H' or 'V']")
        r, c, o = item
        for t in range(length):
            cell = (r, c + t) if o == "H" else (r + t, c)
            if not (0 <= cell[0] < rows and 0 <= cell[1] < cols):
                fail(f"cabinet #{idx} {item} extends off the floor at tile {cell}")
            if cell in covered:
                fail(f"cabinets #{covered[cell]} and #{idx} overlap at tile {cell}")
            covered[cell] = idx
    missing = [(r, c) for r in range(rows) for c in range(cols) if (r, c) not in covered]
    if missing:
        fail(f"{len(missing)} tile(s) left uncovered, e.g. {missing[:5]}")
    print(f"PASS: {len(layout)} cabinets cover all {rows * cols} tiles with no overlap")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "layout.json")
