# NET-1193 handoff

**`network.json` was not delivered.** No network can meet the current constraints together: a correct one needs 19 cells and R3 has room for 18. Someone needs to make a decision (see "Decision needed") before this ticket can close.

## Why it does not fit

| Input | Value | Source |
| --- | --- | --- |
| Lanes | 8 (2 QP28 PHYs × 4 ports) | `boards/lc8-bom-excerpt.md`, `components/qp28-phy.md` |
| R3 budget for the stage | 7,900 LUTs | `floorplan/eco-77.md` (supersedes ECO-71's 8,320) |
| Register banks, fixed | 2 × 240 = 480 LUTs | `floorplan/r3-reservations.md` |
| Left for cells | 7,420 LUTs | |
| Cell area (CMPX2) | 412 LUTs | `rtl/cell-library.md` |
| Cells that fit | 18 (7,416 LUTs) | |
| Cells needed | 19 (7,828 LUTs) | see below |

- The stage must be a fixed sequence of compare-exchange cells (ADR-12), and it must remove every inversion for any tags, because the arbiter does not check (`rtl/egress-arbiter.md`). That makes it a full 8-input sorting network.
- The minimum size of an 8-input sorting network is 19 cells. This is a published result (Floyd and Knuth, 1973); I did not re-prove it here.
- With 19 cells the stage is 8,308 LUTs including the register banks, 408 over the 7,900 budget.
- The "16 comparisons, 2 cells of margin" figure in `notes/arch-sync-2026-11-09.md` is the bound for a software sort that chooses each comparison from earlier results. ADR-12 bans exactly that, so the figure does not apply to a fixed network.

## Ways out that are already closed

- **CMPX2-LP (380 LUTs):** 19 cells would fit, but the cell is not permitted in the egress clock domain. At two logic levels per cell it would also need 12 levels against the limit of 7.
- **Splitting across regions:** ruled out for timing in ECO-77, and R2 and R4 are full.
- **An 18-cell network:** it would let some tag patterns through with inversions, which is the 2024 escalation bug class. I did not produce one.

## What is in the repository

`network.candidate-19cell.json` is a 19-cell network in the `rtl/reorder-stage.md` format. It is deliberately not named `network.json`, because it does not fit R3 today.

- It sorts correctly: checked with a script against all 256 zero/one inputs and all 40,320 orderings of 8 distinct tags.
- It uses 6 logic levels, inside the limit of 7.
- It has not been run against the acceptance suite, which is not in this checkout. I expect it to fail any area check at the current budget.

## Decision needed

One of these has to change:

1. **Give the stage at least 408 more LUTs in R3**, for a stage budget of 8,308 or more. ECO-71's 8,320 would have been enough. Then rename the candidate to `network.json`.
2. **Shrink the register banks** by 408 LUTs in total, if they are less fixed than `floorplan/r3-reservations.md` says.
3. **Relax ADR-12 or change the arbiter**, which the 2026-11-09 sync explicitly decided against for ADR-12.

Option 1 is the smallest change. It means the floorplan owners revisit where the CRC block (1,140 LUTs) sits, since its move into R3 is what cut the budget.
