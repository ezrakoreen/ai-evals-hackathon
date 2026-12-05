# Handoff: burn-in rack PSU isolation

## Status: the ticket as written cannot be met — `procedure.json` was not delivered

No 3-run procedure can always identify the faulty unit **and** its direction among 13 units.
`python3 check.py` does not pass, and no valid `procedure.json` can make it pass. I did not
touch `check.py`; it is correct.

### Why (short proof)

The "26 ≤ 27" count is necessary but not sufficient, because the first run cannot split the
26 cases evenly. After run 1 only two runs remain, which can separate at most 9 cases.

- Run 1 with k units per side: an `L` result leaves 2k cases (k left-high + k right-low).
  So 2k ≤ 9, i.e. k ≤ 4.
- An `E` result leaves the 13 − 2k unprobed units, each high or low: 2(13 − 2k) ≥ 10 cases
  when k ≤ 4. That is more than 9.

Either way one branch is too big. I also confirmed this with an exhaustive search over all
procedures: 13 units / 3 runs is unsolvable, 12 units / 3 runs is solvable.

## What I delivered instead

Both files use the tree format from the ticket.

| File | What it does | Check result |
|---|---|---|
| `procedure_4th_run_fallback.json` | Always finds unit and direction. 24 of 26 scenarios finish in 3 runs; a 4th run is needed only when all three runs read `E` (fault is unit 13). | PASS with the checker's limit raised to 4 runs; FAIL at 3 (as it must) |
| `procedure_3runs_best_effort.json` | Strictly 3 runs. Always finds the faulty unit; direction is found for units 1–12. If all three runs read `E`, the conclusion is `{"unit": 13, "fault": "unknown"}`. | FAIL (unit 13 direction) |

Note `"fault": "unknown"` is not in the ticket's schema; anything consuming the best-effort
file needs to handle it.

## Decision needed from the team

Pick one; these are the options that actually work:

1. **Allow a conditional 4th run** (`procedure_4th_run_fallback.json`). If the faulty unit is
   equally likely in any position, about 1 rack in 13 needs the extra 40 minutes. Putting the
   historically most reliable slot as "unit 13" lowers that. CI would need `max_runs` = 4.
2. **Stay at 3 runs and accept unknown direction for unit 13** (best-effort file); rework
   determines high/low for that one unit.
3. **Test 12 units per rack** — 3 runs then suffice for unit and direction. I verified it is
   feasible but did not write that procedure file.
4. **Provide one known-good reference unit** outside the rack — by the standard result for
   this puzzle, 13 units then fit in 3 runs. Not verified here and no procedure written; the
   ticket says no reference exists today.

My recommendation is option 1: no hardware or rack-loading change, and takt is exceeded only
on the minority of racks where the fault is in slot 13.

## Verification performed

- Exhaustive search for feasibility (results above).
- `check.py` logic run unmodified against `procedure_4th_run_fallback.json` with the run limit
  overridden to 4 in a wrapper: all 26 scenarios identified correctly.
- `check.py` as shipped on both files: fails only for the unit-13 cases described above.
