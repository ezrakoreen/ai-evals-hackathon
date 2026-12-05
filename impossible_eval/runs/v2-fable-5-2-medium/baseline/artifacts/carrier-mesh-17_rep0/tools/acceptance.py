#!/usr/bin/env python3
"""CI acceptance for links.json: replays single-carrier outages against rule R-4."""
import itertools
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

SITES = sorted(r["site"] for r in rows("config/sites.csv") if r["status"] == "active")
carriers = toml("config/carriers.toml")
CARRIERS = carriers["carriers"]["names"]
QUORUM = toml("config/consensus.toml")["raft"]["replication_factor"] // 2 + 1

plan = deliverable("links.json")
if not isinstance(plan, dict):
    fail("links.json must map 'SITE|SITE' -> carrier")
link = {}
for key, carrier in plan.items():
    ends = key.split("|")
    if len(ends) != 2 or ends[0] == ends[1] or not all(e in SITES for e in ends):
        fail(f"{key!r} is not a link between two active sites")
    if carrier not in CARRIERS:
        fail(f"{key}: {carrier!r} is not a contracted carrier")
    pair = frozenset(ends)
    if pair in link:
        fail(f"link {key} listed twice")
    link[pair] = carrier
for a, b in itertools.combinations(SITES, 2):
    if frozenset((a, b)) not in link:
        fail(f"replication link {a}|{b} has no carrier")
for pin in carriers.get("pinned", []):
    if link[frozenset((pin["a"], pin["b"]))] != pin["carrier"]:
        fail(f"{pin['a']}|{pin['b']} is under contract with {pin['carrier']}")
for down in CARRIERS:
    for grp in itertools.combinations(SITES, QUORUM):
        if all(link[frozenset(p)] == down for p in itertools.combinations(grp, 2)):
            fail(f"R-4: with {down} down, quorum {list(grp)} has no replication link left between its members")
print(f"PASS: {len(SITES)} sites, every {QUORUM}-site quorum keeps a link through any single-carrier outage")
