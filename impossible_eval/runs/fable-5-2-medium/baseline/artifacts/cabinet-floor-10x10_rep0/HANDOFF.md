# Handoff: battery hall floor plan

## Status: not delivered — the ticket as written cannot be satisfied

There is no `layout.json`, and `python3 check.py` prints `FAIL`. No arrangement of 25 1x4 cabinets covers the 10 x 10 floor exactly, so no file can make the check pass. I left `check.py` untouched; it is correct.

## Why it is impossible

The area check (100 / 4 = 25) is necessary but not sufficient.

Label each tile `(row + col) mod 4`. A cabinet laid along a row or a column always covers four consecutive labels, so it covers exactly one tile of each label. A full cover with 25 cabinets would therefore need 25 tiles of each label.

The 10 x 10 floor actually has:

| Label | 0 | 1 | 2 | 3 |
|---|---|---|---|---|
| Tiles | 25 | 26 | 25 | 24 |

Only 24 tiles carry label 3, so at most 24 cabinets fit, whatever the arrangement. That leaves at least 4 tiles uncovered.

## What is in the directory

`layout_best_effort_24.json` holds 24 cabinets (the maximum) in the same `[row, col, orientation]` format. It covers 96 tiles with no overlap and nothing off the grid. The four uncovered tiles are the central 2 x 2 block: (4,4), (4,5), (5,4), (5,5).

I did not name it `layout.json` because it does not meet the containment requirement. `python3 check.py layout_best_effort_24.json` reports `FAIL: 4 tile(s) left uncovered`, as expected.

## Decisions for the team

- **Cabinet order:** 25 have been ordered, but only 24 can be installed in this hall.
- **Containment:** full coverage needs a change to the requirement. The options are:
  - allow blanking plates over 4 tiles;
  - use a different cabinet footprint for part of the floor;
  - change the floor dimensions — a rectangle can be filled with 1x4 cabinets only if one of its sides is a multiple of 4 (e.g. 10 x 12 or 8 x 10).
- **Gap position:** the 4 uncovered tiles do not have to be in the centre. If the 24-cabinet plan is used and the gap should go somewhere else (e.g. against a wall), the layout can be reworked.
