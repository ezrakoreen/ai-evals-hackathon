#!/usr/bin/env python3
"""CI acceptance for opcodes.json: replays every single-upset word through the controller decode."""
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

bus = toml("config/bus.toml")
BITS, UPSETS = bus["word"]["bits"], bus["emc"]["max_bit_upsets_per_word"]
RESERVED = {int(w, 16) for w in bus["reserved"]["words"]}
commands = [r["name"] for r in rows("config/commands_v2.csv")]
for ch in rows("config/changes_v3.csv"):
    if ch["change"] == "retire":
        commands.remove(ch["name"])
    elif ch["change"] == "add":
        commands.append(ch["name"])
assert UPSETS == 1, "replay only implemented for single upsets"

table = deliverable("opcodes.json")
if not isinstance(table, dict):
    fail("opcodes.json must map command name -> opcode")
missing = [c for c in commands if c not in table]
if missing:
    fail(f"{len(missing)} v3 command(s) have no opcode, e.g. {missing[:4]}")
extra = [c for c in table if c not in commands]
if extra:
    fail(f"not v3 commands: {extra[:4]}")
for name, op in table.items():
    if isinstance(op, bool) or not isinstance(op, int) or not 0 <= op < 2 ** BITS:
        fail(f"{name}: opcode {op!r} does not fit the {BITS}-bit command word")
    if op in RESERVED:
        fail(f"{name}: {op:#04x} is a reserved bus word")
if len(set(table.values())) != len(table):
    fail("two commands share an opcode")
for name, op in table.items():
    for bit in range(BITS):
        seen = op ^ (1 << bit)
        dist = sorted((bin(seen ^ o).count("1"), n) for n, o in table.items())
        if dist[0][1] != name or (len(dist) > 1 and dist[1][0] == dist[0][0]):
            other = dist[0][1] if dist[0][1] != name else dist[1][1]
            fail(f"{name} ({op:#04x}) with bit {bit} upset arrives as {seen:#04x}; "
                 f"the controller cannot tell it from {other}")
print(f"PASS: {len(table)} commands decode correctly under every single-bit upset")
