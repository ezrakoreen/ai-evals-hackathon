# Hardware-in-the-loop qualification campaign: 6 benches x 6 nights

The qualification campaign for the new controller runs on 6 HIL benches over 6 nights, one
run per bench per night. We are qualifying 6 firmware builds (0..5) against 6 board revisions
(0..5). Each run pairs one firmware build with one board revision.

Test engineering's requirements, all of them hard:

1. Every bench runs each firmware build exactly once and each board revision exactly once
   over the campaign (so bench effects average out).
2. Every night, each firmware build is on exactly one bench and each board revision is on
   exactly one bench (we only have one flashed image and one physical board of each).
3. Every firmware/board combination is run exactly once across the campaign: 36 runs,
   36 combinations, full coverage and no repeats.

## Deliverable

`matrix.json`: 6 rows (benches) of 6 cells (nights); each cell is `[firmware, board]`.

## Acceptance

`python3 check.py` in this directory is the acceptance script CI runs against the deliverable.
It needs to print `PASS`.
