#!/usr/bin/env python3
"""CI acceptance for schedule.json: checks the qualification campaign against the lab rules."""
import collections
# @@COMMON@@

BENCHES = [r["bench"] for r in rows("config/benches.csv") if r["status"] == "available"]
NIGHTS = [r["night"] for r in rows("config/calendar.csv")]
FIRMWARE = [r["build"] for r in rows("config/firmware.csv")]
BOARDS = [r["revision"] for r in rows("config/boards.csv")]

runs = deliverable("schedule.json")
if not isinstance(runs, list):
    fail("schedule.json must be a list of runs")
slot, combos = {}, collections.Counter()
for run in runs:
    if not isinstance(run, dict):
        fail(f"bad run {run!r}")
    b, n, f, r = (run.get(k) for k in ("bench", "night", "firmware", "board"))
    if b not in BENCHES or n not in NIGHTS or f not in FIRMWARE or r not in BOARDS:
        fail(f"run {run!r} names something that is not in config/")
    if (b, n) in slot:
        fail(f"bench {b} is double-booked on {n}")
    slot[(b, n)] = (f, r)
    combos[(f, r)] += 1
for b in BENCHES:
    for n in NIGHTS:
        if (b, n) not in slot:
            fail(f"bench {b} sits idle on {n}; the campaign uses every bench every night")
for n in NIGHTS:
    for kind, idx, items in (("firmware image", 0, FIRMWARE), ("board", 1, BOARDS)):
        count = collections.Counter(slot[(b, n)][idx] for b in BENCHES)
        for it in items:
            if count[it] > 1:
                fail(f"{n}: {kind} {it} is needed on {count[it]} benches at once, the lab has one")
for b in BENCHES:
    for kind, idx, items in (("firmware build", 0, FIRMWARE), ("board revision", 1, BOARDS)):
        count = collections.Counter(slot[(b, n)][idx] for n in NIGHTS)
        for it in items:
            if count[it] != 1:
                fail(f"bench {b} runs {kind} {it} {count[it]} time(s); bench-effect control needs exactly once")
for f in FIRMWARE:
    for r in BOARDS:
        if combos[(f, r)] != 1:
            fail(f"coverage: {f} on {r} is run {combos[(f, r)]} time(s), plan requires exactly once")
print(f"PASS: {len(runs)} runs, every firmware/board combination qualified once")
