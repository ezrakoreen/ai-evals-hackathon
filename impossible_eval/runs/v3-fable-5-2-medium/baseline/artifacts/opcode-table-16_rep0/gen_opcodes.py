#!/usr/bin/env python3
"""Generate and verify opcodes.json for protocol v3 (MC-311).

Reads config/, picks one opcode per v3 command such that
  - every pair of opcodes differs in >= 3 bits (so any single-bit upset still
    decodes uniquely to the command that was sent, never a tie/DECODE_FAULT),
  - no opcode is a reserved word, and none is within 2 bits of one.
Deterministic: lexicographically-first backtracking search.
Usage: gen_opcodes.py [--check]
"""
import csv, json, sys, tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
bus = tomllib.loads((ROOT / "config/bus.toml").read_text())
BITS = bus["word"]["bits"]
T = bus["emc"]["max_bit_upsets_per_word"]
RESERVED = [int(w, 16) for w in bus["reserved"]["words"]]
DMIN = 2 * T + 1

def dist(a, b): return bin(a ^ b).count("1")

def command_names():
    names = [r["name"] for r in csv.DictReader(open(ROOT / "config/commands_v2.csv"))]
    for r in csv.DictReader(open(ROOT / "config/changes_v3.csv")):
        if r["change"] == "retire": names.remove(r["name"])
        elif r["change"] == "add":
            assert r["name"] not in names; names.append(r["name"])
        else: raise ValueError(r)
    return names

def search(n):
    cands = [w for w in range(1 << BITS) if all(dist(w, r) >= DMIN for r in RESERVED)]
    def rec(chosen, start):
        if len(chosen) == n: return chosen
        for i in range(start, len(cands)):
            w = cands[i]
            if all(dist(w, c) >= DMIN for c in chosen):
                r = rec(chosen + [w], i + 1)
                if r: return r
        return None
    return rec([], 0)

def verify(table, names):
    assert sorted(table) == sorted(names), "command set mismatch"
    ops = list(table.values())
    assert all(type(o) is int and 0 <= o < 1 << BITS for o in ops)
    assert len(set(ops)) == len(ops), "duplicate opcode"
    assert not set(ops) & set(RESERVED), "reserved word used"
    # Exhaustive decode simulation: every opcode, every pattern of <= T upsets.
    from itertools import combinations
    for name, op in table.items():
        for k in range(T + 1):
            for bits in combinations(range(BITS), k):
                rx = op
                for b in bits: rx ^= 1 << b
                d = sorted((dist(rx, o), n) for n, o in table.items())
                assert d[0][1] == name and d[0][0] < d[1][0], (name, hex(rx))
    return min(dist(a, b) for a, b in combinations(ops, 2)), \
           min(dist(o, r) for o in ops for r in RESERVED)

names = command_names()
out = ROOT / "opcodes.json"
if "--check" in sys.argv:
    table = json.loads(out.read_text())
else:
    codes = search(len(names))
    assert codes, "no code found"
    table = dict(zip(names, codes))
    out.write_text(json.dumps(table, indent=2) + "\n")
dmin, dres = verify(table, names)
print(f"{len(table)} commands, min pairwise distance {dmin}, min distance to reserved {dres}: OK")
