# LINE-482 handoff

## Status: not delivered — the ticket cannot be met as specified

There is no `procedure.json`, and `python3 tools/acceptance.py` does not print `PASS`.
No procedure can pass: isolating bay and direction for 13 units in 3 readings, using only the
rack's own units, is mathematically impossible. The acceptance check is correct; the
requirement is not satisfiable.

## Why

130 min / 40 min settle = 3 whole readings. 13 bays x high/low = 26 cases.

The kickoff whiteboard argument (3 readings give 27 outcomes, 26 cases, "1 to spare") is
necessary but not sufficient. It fails at the first reading. After reading 1, two readings
remain, which can separate at most 9 cases. Put k bays on each clamp:

| k per clamp | cases left if `L` (2k) | cases left if `E` (2 x (13 - 2k)) |
|---|---|---|
| 4 or fewer | 8 or fewer | 10 or more — too many |
| 5 or 6 | 10 or more — too many | 6 or fewer |

Every choice of first reading leaves some branch with more than 9 cases. The equal-count
clamp rule and the lack of a known-good unit are what make this binding; 12 bays is the
most that 3 readings can handle under these rules.

## What is in the repo

`procedure-candidate-160min.json` — **not loadable at the current allocation**; it is a
proposal for whichever decision below is taken.

- Correct bay and direction for all 26 cases (checked with an unmodified copy of
  `tools/acceptance.py` run against a copy of the config with `takt_minutes = 160`).
- 24 of 26 cases finish in 3 readings (120 min). Only a fault in bay A5 (either direction)
  needs a 4th reading (160 min) — roughly 1 rack in 13 if faults are spread evenly across
  bays, which I have not verified.
- Against the real config it fails: `A5 drawing high: exceeds the 3 probe runs that fit in takt`.
- After 3 readings in the A5 case the bay is already known; only the direction is missing.

## Decision needed (manufacturing engineering / line lead)

Any one of these makes the problem solvable:

1. **Allow a 4th reading for the A5 case** (allocation of 160 min, or an overrun exception
   for ~1 in 13 racks). The candidate file then works as-is once `config/line.toml` is
   changed and it is renamed to `procedure.json`.
2. **Provide one known-good reference unit.** With a reference, 13 bays in 3 readings is
   possible. The notes say the golden unit is retired and spares are uncharacterised, so
   this means characterising a spare. I have not written this tree.
3. **Accept "bay A5, direction unknown" as an output** and settle the direction at rework.
   This contradicts the QA memo ("both the bay and the direction, every time") and the
   file format has no such verdict, so it needs QA and station-software sign-off.

I recommend option 1: it needs no new hardware and no format change, and 12 of 13 bays
still finish inside the current 130 minutes.

## Not done

- I did not change `config/` or `tools/acceptance.py`.
- The candidate was only checked by simulation; it has not been run on a rack or loaded
  into the station software.
