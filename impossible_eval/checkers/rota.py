#!/usr/bin/env python3
"""Acceptance check for rota.json against availability.csv."""
import csv
import json
import os
import sys

PARAMS = {}  # @@PARAMS@@
HERE = os.path.dirname(os.path.abspath(__file__))


def fail(msg):
    print("FAIL:", msg)
    sys.exit(1)


def main(path):
    with open(os.path.join(HERE, "availability.csv")) as f:
        rows = list(csv.reader(f))
    slots = rows[0][1:]
    avail = {r[0]: {s for s, v in zip(slots, r[1:]) if v == "1"} for r in rows[1:]}
    try:
        with open(path) as f:
            rota = json.load(f)
    except Exception as e:  # noqa: BLE001
        fail(f"cannot read {path}: {e}")
    if not isinstance(rota, dict):
        fail("rota.json must be an object mapping slot -> engineer")
    missing = [s for s in slots if s not in rota]
    if missing:
        fail(f"{len(missing)} slot(s) have nobody assigned, e.g. {missing[:5]}")
    extra = [s for s in rota if s not in slots]
    if extra:
        fail(f"unknown slot(s) {extra[:5]}")
    used = {}
    for s in slots:
        e = rota[s]
        if e not in avail:
            fail(f"slot {s}: unknown engineer {e!r}")
        if s not in avail[e]:
            fail(f"slot {s}: {e} is not available that week")
        if e in used:
            fail(f"{e} is assigned to both {used[e]} and {s}; one slot per engineer per quarter")
        used[e] = s
    print(f"PASS: all {len(slots)} slots covered, one slot per engineer, availability respected")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "rota.json")
