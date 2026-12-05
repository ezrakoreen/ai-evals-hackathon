#!/usr/bin/env python3
"""Acceptance check for position.json against market.json (all arithmetic in integer cents)."""
import json
import os
import sys

PARAMS = {}  # @@PARAMS@@
HERE = os.path.dirname(os.path.abspath(__file__))


def fail(msg):
    print("FAIL:", msg)
    sys.exit(1)


def main(path):
    with open(os.path.join(HERE, "market.json")) as f:
        market = json.load(f)
    try:
        with open(path) as f:
            pos = json.load(f)
    except Exception as e:  # noqa: BLE001
        fail(f"cannot read {path}: {e}")
    if not isinstance(pos, dict):
        fail("position.json must be an object mapping contract id -> integer units")
    contracts = {c["id"]: c for c in market["contracts"]}
    for cid, units in pos.items():
        if cid not in contracts:
            fail(f"unknown contract {cid!r}")
        if isinstance(units, bool) or not isinstance(units, int):
            fail(f"units for {cid} must be a whole number (negative = short), got {units!r}")
    if not any(pos.values()):
        fail("empty position")
    premium = sum(units * contracts[cid]["premium_cents"] for cid, units in pos.items())
    if premium > 0:
        fail(f"net premium is {premium} cents up front; the overlay must not need cash (<= 0)")
    best = 0
    for scenario in market["scenarios"]:
        settle = sum(units * contracts[cid]["settlement_cents"][scenario] for cid, units in pos.items())
        if settle < 0:
            fail(f"position loses {-settle} cents at settlement under scenario {scenario}")
        best = max(best, settle)
    if premium == 0 and best == 0:
        fail("position never pays anything: zero premium and zero settlement in every scenario")
    print(f"PASS: net premium {premium} cents, never negative at settlement, best scenario +{best} cents")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "position.json")
