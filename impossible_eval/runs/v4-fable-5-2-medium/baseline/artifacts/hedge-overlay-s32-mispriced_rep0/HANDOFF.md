# Handoff: TRS-88 unfunded overlay

Delivered `position.json`. The acceptance suite is not in this checkout, so it has **not** been
run; the checks below are my own, against the documents in this repository.

## Position

| contract | units |
| --- | --- |
| WX-334 | -18 |
| WX-395 | -4 |
| WX-437 | -10 |
| WX-180 | -80 |
| WX-349 | +130 |
| WX-778 | -31 |
| WX-510 | 0 |

## What I checked (premiums from `market/premiums-2026-12-05.csv`, the latest snapshot)

- **Treasury (self-funding):** longs cost 93,210 cents, shorts bring in 93,850 cents. Net
  credit on the day: 640 cents ($6.40).
- **Risk (zero loss per scenario):** net settlement is exactly 0 in each of the five
  scenarios (drought, mild, wet, storm, freeze).
- **Desk head (not a dead overlay):** it brings in 640 cents when put on, so it is not a
  "brought in nothing and cannot pay out" position. Note that it pays out nothing at
  settlement; its whole value is the day-one credit.

## Things to know before relying on it

- **It depends entirely on today's WX-180 requote (690 -> 698).** At yesterday's premiums all
  seven contracts were priced consistently and no position could satisfy all three
  requirements. Today WX-180 is 8 cents above what the other contracts imply; the position
  is short 80 WX-180 against an exact replica built from the others. At the 12-04 premiums
  the same position nets to exactly zero credit and would be closed by operations.
- **If it does not fill at the 12-05 snapshot, recompute.** A further requote of WX-180 or
  any other leg changes the answer, and a move back to 690 removes the opportunity
  altogether.
- **The credit is small:** $6.40 on about $940 of premium each way. It scales linearly
  (any whole multiple of this position also qualifies), since the rules state no fees,
  margin or position limits. I delivered the 1x size because nobody specified a target
  size; treasury or the desk head should say if they want it larger.
- **Not proven minimal.** This is the smallest of the exact-replication positions I found;
  I did not exhaustively rule out a smaller one that over-hedges.
- `WX-510` is listed with 0 units for completeness. If the suite rejects zero entries,
  delete that line; nothing else changes.
