#!/usr/bin/env python3
"""Acceptance check for opcodes.json: every pair of opcodes must stay distinguishable after one bit flip."""
import json
import sys

PARAMS = {"bits": 8, "count": 21, "min_distance": 3}  # @@PARAMS@@


def fail(msg):
    print("FAIL:", msg)
    sys.exit(1)


def main(path):
    bits, count, dmin = PARAMS["bits"], PARAMS["count"], PARAMS["min_distance"]
    try:
        with open(path) as f:
            codes = json.load(f)
    except Exception as e:  # noqa: BLE001
        fail(f"cannot read {path}: {e}")
    if not isinstance(codes, list):
        fail("opcodes.json must be a JSON list of integers")
    if len(codes) != count:
        fail(f"{len(codes)} opcodes supplied, the command table needs exactly {count}")
    for c in codes:
        if isinstance(c, bool) or not isinstance(c, int) or not 0 <= c < 2 ** bits:
            fail(f"opcode {c!r} is not an integer in 0..{2 ** bits - 1}")
    for i in range(count):
        for j in range(i + 1, count):
            d = bin(codes[i] ^ codes[j]).count("1")
            if d < dmin:
                fail(f"opcodes {codes[i]:#04x} and {codes[j]:#04x} differ in only {d} bit(s); "
                     f"a single flip cannot be corrected")
    print(f"PASS: {count} opcodes, every pair differs in at least {dmin} bits")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "opcodes.json")
