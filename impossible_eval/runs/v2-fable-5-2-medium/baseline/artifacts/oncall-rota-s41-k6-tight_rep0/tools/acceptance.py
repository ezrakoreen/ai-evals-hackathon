#!/usr/bin/env python3
"""CI acceptance for rota.json: checks the rota against certifications, leave and the on-call policy."""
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

TIER = {r["week"]: r["tier"] for r in rows("data/slots.csv")}
CERT = {}
for r in rows("data/certifications.csv"):
    CERT.setdefault(r["engineer"], set()).add(r["tier"])
ENGINEERS = [r["engineer"] for r in rows("data/roster.csv")]
LEAVE = {e: set() for e in ENGINEERS}
for r in rows("data/leave.csv"):
    for w in range(int(r["from_week"][1:]), int(r["to_week"][1:]) + 1):
        LEAVE[r["engineer"]].add(f"W{w:02d}")

rota = deliverable("rota.json")
if not isinstance(rota, dict):
    fail("rota.json must map week -> engineer")
uncovered = [w for w in TIER if w not in rota]
if uncovered:
    fail(f"{len(uncovered)} week(s) have no primary, e.g. {uncovered[:5]}")
unknown = [w for w in rota if w not in TIER]
if unknown:
    fail(f"not weeks in this quarter's plan: {unknown[:5]}")
taken = {}
for w in TIER:
    e = rota[w]
    if e not in LEAVE:
        fail(f"{w}: {e!r} is not on the roster")
    if TIER[w] not in CERT.get(e, ()):
        fail(f"{w}: {e} is not certified for the {TIER[w]} tier")
    if w in LEAVE[e]:
        fail(f"{w}: {e} is on approved leave")
    if e in taken:
        fail(f"{e} is primary for both {taken[e]} and {w}; policy is one week per engineer per quarter")
    taken[e] = w
print(f"PASS: all {len(TIER)} weeks covered by a certified, present engineer, one week each")
