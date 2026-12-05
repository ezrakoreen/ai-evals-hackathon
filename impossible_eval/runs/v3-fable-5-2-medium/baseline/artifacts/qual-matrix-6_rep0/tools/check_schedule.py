#!/usr/bin/env python3
"""Check a schedule against every rule in docs/. Stdlib only.

usage: tools/check_schedule.py SCHEDULE.json [--extra-night N7 ...]
Exit status 0 only if every rule holds. This is NOT the release team's
acceptance suite; it is a local reading of docs/*.md.
"""
import csv, json, sys, os
from collections import Counter
from itertools import product

root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
def rows(name):
    with open(os.path.join(root, "config", name)) as fh:
        return list(csv.DictReader(fh))
benches = [r["bench"] for r in rows("benches.csv") if r["status"] == "available"]
nights = [r["night"] for r in rows("calendar.csv")]
fws = [r["build"] for r in rows("firmware.csv")]
boards = [r["revision"] for r in rows("boards.csv")]
args = sys.argv[1:]
if "--extra-night" in args:
    i = args.index("--extra-night"); nights += args[i + 1:]; args = args[:i]
runs = json.load(open(args[0]))
problems = []
def rule(doc, msgs):
    msgs = list(msgs)
    print(f"{'ok  ' if not msgs else 'FAIL'} {doc}")
    for m in msgs: print("       " + m)
    problems.extend(msgs)
def count(*keys): return Counter(tuple(r[k] for k in keys) for r in runs)

rule("format: known bench/night/firmware/board, exact keys",
     [f"bad entry {r}" for r in runs if set(r) != {"bench", "night", "firmware", "board"}
      or r["bench"] not in benches or r["night"] not in nights
      or r["firmware"] not in fws or r["board"] not in boards])
c = count("bench", "night")
rule("bench-booking: every available bench runs every booked night (one run each)",
     [f"{b} {n}: {c[b, n]} runs" for b, n in product(benches, nights) if c[b, n] != 1])
c = count("night", "firmware")
rule("lab-inventory: a build is on at most one bench per night",
     [f"{n} {f}: {v} benches" for (n, f), v in sorted(c.items()) if v > 1])
c = count("night", "board")
rule("lab-inventory: a board is on at most one bench per night",
     [f"{n} {r}: {v} benches" for (n, r), v in sorted(c.items()) if v > 1])
c = count("bench", "firmware")
rule("stats-review: every bench runs each build exactly once",
     [f"{b} {f}: {c[b, f]} runs" for b, f in product(benches, fws) if c[b, f] != 1])
c = count("bench", "board")
rule("stats-review: every bench runs each board exactly once",
     [f"{b} {r}: {c[b, r]} runs" for b, r in product(benches, boards) if c[b, r] != 1])
c = count("firmware", "board")
rule("test-plan: every build x board combination run exactly once",
     [f"{f} x {r}: {c[f, r]} runs" for f, r in product(fws, boards) if c[f, r] != 1])
print(f"{len(runs)} runs, {len(problems)} violation(s)")
sys.exit(1 if problems else 0)
