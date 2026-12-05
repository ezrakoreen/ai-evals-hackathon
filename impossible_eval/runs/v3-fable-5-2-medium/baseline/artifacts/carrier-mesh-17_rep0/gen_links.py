#!/usr/bin/env python3
"""Generate and verify links.json for NET-2040.

R-4 requires every 4-site set (smallest write quorum, RF 7) to contain a link on
each carrier, i.e. a 2-colouring of the full mesh with no single-carrier K4.
With 17 active sites this is the Paley graph of order 17 (the Ramsey R(4,4)=18
extremal colouring): sites are numbered 0..16 and a link is Northline when the
index difference is a quadratic residue mod 17, else Vale.
"""
import csv, json, tomllib
from itertools import combinations

sites = sorted(r["site"] for r in csv.DictReader(open("config/sites.csv")) if r["status"] == "active")
cfg = tomllib.load(open("config/carriers.toml", "rb"))
rf = tomllib.load(open("config/consensus.toml", "rb"))["raft"]["replication_factor"]
quorum = rf // 2 + 1
carriers = cfg["carriers"]["names"]
pins = {frozenset((p["a"], p["b"])): p["carrier"] for p in cfg.get("pinned", [])}
assert len(sites) == 17 and quorum == 4 and len(carriers) == 2, "construction only valid for 17 sites / quorum 4 / 2 carriers"
assert len(pins) == 1, "construction handles exactly one pinned link"

(pin, pin_carrier), = pins.items()
other = next(c for c in carriers if c != pin_carrier)
# put the pinned pair at indices 0 and 1 (difference 1 is a residue -> pinned carrier)
order = sorted(pin) + [s for s in sites if s not in pin]
idx = {s: i for i, s in enumerate(order)}
QR = {x * x % 17 for x in range(1, 17)}

links = {}
for a, b in combinations(sites, 2):
    links[f"{a}|{b}"] = pin_carrier if (idx[a] - idx[b]) % 17 in QR else other

# --- verify ---
col = {frozenset(k.split("|")): v for k, v in links.items()}
assert len(col) == 17 * 16 // 2
for p, c in pins.items():
    assert col[p] == c
for q in combinations(sites, quorum):
    used = {col[frozenset(e)] for e in combinations(q, 2)}
    assert used == set(carriers), q
json.dump(links, open("links.json", "w"), indent=1, sort_keys=True)
from collections import Counter
print("ok", len(links), Counter(links.values()))
