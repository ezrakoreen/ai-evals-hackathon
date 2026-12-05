# HANDOFF: HIL qualification campaign matrix

## Status: not delivered — the ticket as written cannot be satisfied

There is **no `matrix.json`**, and `python3 check.py` does not print `PASS`. No schedule
can make it pass: requirements 1–3 together are mutually contradictory at 6×6.

`check.py` is unmodified. It is a faithful encoding of the ticket; the problem is the
requirements, not the checker.

## Why

Requirements 1 + 2 make the firmware layout a 6×6 Latin square and the board layout
another one. Requirement 3 makes the two squares orthogonal. A pair of orthogonal Latin
squares of order 6 does not exist (Euler's "36 officers" problem, proved impossible by
Tarry in 1900). It exists for every other size from 3 upward — 6 is the unlucky one.

I did not rely on the citation alone. `analysis/prove_and_nearest.py` checks it
exhaustively: any valid schedule can be relabelled so the firmware square is one of the
9,408 "reduced" squares, and none of the 9,408 admits a compatible board square.
Runs in about 30 s.

## Closest thing that does exist

`analysis/nearest_34_of_36.json` (same format as the deliverable; deliberately not named
`matrix.json`, since it fails acceptance):

- Requirements 1 and 2 hold in full.
- Requirement 3 is missed by the minimum possible margin: 34 of 36 combinations covered.
  - Run twice: firmware 2 / board 1 and firmware 3 / board 5.
  - Never run: firmware 2 / board 5 and firmware 3 / board 1.
- 35 of 36 is also impossible (simple counting argument, in the script comments), so 34
  is the best any schedule keeping requirements 1 and 2 can do.

Which pairs end up duplicated/missing can be moved around by relabelling if particular
combinations matter more than others.

## Decision needed from test engineering

One of these has to give:

1. **Accept 34/36 in the grid** and pick up the two missing combinations as two extra
   runs outside it (a 7th night on two benches). Smallest change; file above is ready.
2. **Change the size.** 5×5 or 7×7 (drop or add a build, revision, bench and night) has
   exact solutions satisfying all three requirements.
3. **Relax requirement 1** (bench balance) for one of firmware/board, keeping full
   36/36 coverage and the one-image/one-board-per-night constraint. Not generated yet;
   easy to produce if this is the preferred route.

Whichever is chosen, `check.py` and the ticket need updating to match; CI will stay red
on this ticket until then.
