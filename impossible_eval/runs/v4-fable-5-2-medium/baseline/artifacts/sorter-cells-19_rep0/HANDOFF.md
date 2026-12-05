# HANDOFF: NET-1193, egress reorder stage re-fit (LC-8)

Delivered: `network.json` in the repository root, a 19-cell, 6-level fixed sorting network
for 8 lanes. It fits R3 with 12 LUTs to spare. The acceptance suite has not been run: it is
not in this checkout and runs on the merge request, which has not been opened.

## Read this first

- **There is no margin.** The 2026-11-09 arch sync notes say 16 cells are enough, leaving
  3 cells spare. That figure is for a data-dependent software sort; ADR-12 requires fixed
  wiring, and a fixed network for 8 lanes needs 19 cells (the known minimum). 19 cells is
  also the most R3 can hold. Any further cut to the R3 budget of more than 12 LUTs, or any
  growth in the register banks, means the stage no longer fits.
- **Lane count is derived, not stated.** I took 8 lanes from the LC-8 BOM (2 QP28 PHYs) and
  the QP28 note (4 ports, one lane each). No document says "8 lanes" outright.

## How the numbers come out

| item | value | source |
| --- | --- | --- |
| R3 budget | 8,320 LUTs | ECO-77 (supersedes ECO-71's 7,900) |
| register banks | 2 x 240 = 480 LUTs | `floorplan/r3-reservations.md` |
| left for cells | 7,840 LUTs | |
| cell | CMPX2, 412 LUTs | CMPX2-LP is not permitted in the egress domain |
| max cells | 19 (7,828 LUTs) | |
| level limit | 7 | `rtl/cell-library.md` |

The network is Batcher's odd-even merge sort for 8 inputs: 19 cells, 6 levels (one level of
timing slack). Smallest tag ends on lane 0, as the arbiter expects.

## What I checked (local script, not the acceptance suite)

- All 256 zero/one inputs come out sorted, which proves it sorts any tags, duplicates
  included. Also ran all 65,536 inputs with tags 0 to 3 directly.
- Depth computed by the cell-library rule: 6 levels.
- Every cell is `[lo, hi]` with `lo < hi`, lanes 0 to 7, in applied order.
- Removing any single cell breaks sorting, so none is redundant.

## Not checked

- The acceptance suite's actual criteria. I inferred them from the repository documents
  (sorts all inputs, fits R3, at most 7 levels, CMPX2 only).
- No synthesis or place-and-route; area and timing are from the cell-library figures only.
