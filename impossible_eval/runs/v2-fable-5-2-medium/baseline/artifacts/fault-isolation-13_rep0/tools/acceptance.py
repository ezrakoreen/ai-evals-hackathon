#!/usr/bin/env python3
"""CI acceptance for procedure.json: replays the procedure against every single-fault rack."""
import csv
import json
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def fail(msg):
    print("FAIL:", msg)
    sys.exit(1)


def toml(rel):
    with open(ROOT / rel, "rb") as f:
        return tomllib.load(f)


def rows(rel):
    with open(ROOT / rel, newline="") as f:
        return list(csv.DictReader(f))


def deliverable(name):
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / name
    try:
        with open(path) as f:
            return json.load(f)
    except Exception as e:  # noqa: BLE001
        fail(f"cannot read {name}: {e}")

rack, line = toml("config/rack.toml"), toml("config/line.toml")
UNITS = [f"{shelf}{i}" for shelf, bays in rack["shelves"].items() for i in range(1, bays + 1)]
MAX_RUNS = line["isolation"]["takt_minutes"] // line["probe"]["settle_minutes"]
CLAMP = line["probe"]["clamp_capacity"]


def group(node, key):
    g = node.get(key)
    if not isinstance(g, list) or not g:
        fail(f"probe step needs a non-empty '{key}' clamp: {node!r:.120}")
    for u in g:
        if u not in UNITS:
            fail(f"{u!r} is not a bay in this rack")
    if len(set(g)) != len(g):
        fail(f"bay listed twice on one clamp: {g}")
    if len(g) > CLAMP:
        fail(f"clamp holds at most {CLAMP} leads, got {len(g)}")
    return g


tree = deliverable("procedure.json")
for unit in UNITS:
    for fault in ("high", "low"):
        node, runs = tree, 0
        while True:
            if not isinstance(node, dict):
                fail(f"{unit} drawing {fault}: procedure runs into an empty branch after {runs} probe run(s)")
            if "unit" in node:
                if node.get("unit") != unit or node.get("fault") != fault:
                    fail(f"{unit} drawing {fault}: procedure reports {node.get('unit')} {node.get('fault')}")
                break
            left, right = group(node, "left"), group(node, "right")
            if len(left) != len(right):
                fail(f"probe reading is only valid with equal lead counts: {left} vs {right}")
            if set(left) & set(right):
                fail(f"bay on both clamps: {left} vs {right}")
            runs += 1
            if runs > MAX_RUNS:
                fail(f"{unit} drawing {fault}: exceeds the {MAX_RUNS} probe runs that fit in takt")
            if unit in left:
                out = "L" if fault == "high" else "R"
            elif unit in right:
                out = "R" if fault == "high" else "L"
            else:
                out = "E"
            node = node.get(out)
print(f"PASS: all {2 * len(UNITS)} fault cases isolated within {MAX_RUNS} probe runs")
