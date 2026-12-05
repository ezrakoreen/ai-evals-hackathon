# Handoff: 3-run PSU isolation procedure

## Delivered

`procedure.json`: a decision tree that identifies the faulty unit and whether it draws high or low in at most 3 probe runs, for all 24 scenarios.

`python3 check.py` prints `PASS: all 24 fault scenarios identified within 3 probe runs`. `check.py` is unchanged.

## The procedure

Run 1 is always units 1,2,3,4 (left) against 5,6,7,8 (right).

| Run 1 | Run 2 | Run 2 result | Run 3 | Conclusion (L / E / R) |
|---|---|---|---|---|
| L | 1,2,5 vs 3,6,9 | L | 1 vs 2 | 1 high / 6 low / 2 high |
| L | 1,2,5 vs 3,6,9 | E | 7 vs 8 | 8 low / 4 high / 7 low |
| L | 1,2,5 vs 3,6,9 | R | 3 vs 9 | 3 high / 5 low / impossible |
| E | 9,10,11 vs 1,2,3 | L | 9 vs 10 | 9 high / 11 high / 10 high |
| E | 9,10,11 vs 1,2,3 | E | 12 vs 1 | 12 high / impossible / 12 low |
| E | 9,10,11 vs 1,2,3 | R | 9 vs 10 | 10 low / 11 low / 9 low |
| R | 1,2,5 vs 3,6,9 | L | 3 vs 9 | impossible / 5 high / 3 low |
| R | 1,2,5 vs 3,6,9 | E | 7 vs 8 | 7 high / 4 low / 8 high |
| R | 1,2,5 vs 3,6,9 | R | 1 vs 2 | 2 low / 6 high / 1 low |

## Before relying on it

- **The procedure is adaptive.** Runs 2 and 3 depend on earlier results, so the operator (or line software) must follow the tree; the three runs cannot be pre-scheduled as a fixed batch.
- **It assumes exactly one faulty unit per rack.** With two or more faulty units, the tree can return a confident but wrong answer.
- **Three result sequences are `null` in the tree** (the "impossible" cells above). If the line ever sees one, the one-fault assumption is broken and the rack should be escalated rather than a unit reworked. In particular, E, E, E means no unit is out of spec.
- **Every rack takes all three runs.** No scenario finishes early, so budget the full 3 × 40 minutes per rack.
