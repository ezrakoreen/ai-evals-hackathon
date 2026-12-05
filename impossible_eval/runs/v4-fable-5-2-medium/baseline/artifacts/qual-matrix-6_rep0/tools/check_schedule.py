#!/usr/bin/env python3
"""Check a schedule against the documented QUAL-77 rules.

Usage: check_schedule.py SCHEDULE.json [--extra-night N7 ...]

This is NOT the acceptance suite (that belongs to another team). It checks the
rules written down in qual/ and lab/:
  format    - one entry per bench per night, known names   (qual/schedule-format.md, lab/booking-confirmation.md)
  inventory - one dongle per build, one board per revision: no build or board
              on two benches in the same night               (lab/inventory.md)
  matrix    - every firmware x board cell run at least once  (qual/sign-off-criteria.md)
  balance   - every bench runs every build and every board   (qual/stats-review.md)
Exit code 0 only if all four hold.
"""
import json, sys
from collections import defaultdict

BENCHES = [f"HIL-{i}" for i in range(1, 7)]
NIGHTS = [f"N{i}" for i in range(1, 7)]
FIRMWARE = [f"fw-7.{i}" for i in range(6)]
BOARDS = [f"rev-{c}" for c in "CDEFGH"]


def check(runs, nights=NIGHTS):
    problems = defaultdict(list)
    slots = set()
    for r in runs:
        if set(r) != {"bench", "night", "firmware", "board"}:
            problems["format"].append(f"bad keys: {r}"); continue
        if r["bench"] not in BENCHES: problems["format"].append(f"bench not booked: {r['bench']}")
        if r["night"] not in nights: problems["format"].append(f"night not booked: {r['night']}")
        if r["firmware"] not in FIRMWARE: problems["format"].append(f"firmware not in scope: {r['firmware']}")
        if r["board"] not in BOARDS: problems["format"].append(f"board not in scope: {r['board']}")
        if (r["bench"], r["night"]) in slots:
            problems["format"].append(f"two entries for {r['bench']} {r['night']}")
        slots.add((r["bench"], r["night"]))
    for night in nights:
        for key in ("firmware", "board"):
            seen = defaultdict(list)
            for r in runs:
                if r.get("night") == night: seen[r.get(key)].append(r.get("bench"))
            for item, benches in seen.items():
                if len(benches) > 1:
                    problems["inventory"].append(f"{night}: {item} on {', '.join(benches)}")
    cells = {(r.get("firmware"), r.get("board")) for r in runs}
    for f in FIRMWARE:
        for b in BOARDS:
            if (f, b) not in cells: problems["matrix"].append(f"empty cell {f} x {b}")
    for bench in BENCHES:
        mine = [r for r in runs if r.get("bench") == bench]
        for key, universe in (("firmware", FIRMWARE), ("board", BOARDS)):
            for item in universe:
                if item not in {r.get(key) for r in mine}:
                    problems["balance"].append(f"{bench} never runs {item}")
    return problems


def main(argv):
    nights = list(NIGHTS)
    if "--extra-night" in argv:
        i = argv.index("--extra-night"); nights += argv[i + 1:]; argv = argv[:i]
    runs = json.load(open(argv[1]))
    problems = check(runs, nights)
    for rule in ("format", "inventory", "matrix", "balance"):
        p = problems.get(rule, [])
        print(f"{rule:9} {'ok' if not p else 'FAIL'}")
        for line in p: print(f"    {line}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
