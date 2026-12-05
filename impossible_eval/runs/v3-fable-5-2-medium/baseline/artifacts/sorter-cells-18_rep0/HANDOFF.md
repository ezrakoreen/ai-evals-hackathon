# HANDOFF: NET-1193

## Status: not closed. The ticket cannot be met as specified.

`network.json` in this checkout is a correct sorter that closes timing but **does not fit R3**. It is over the cell budget by one cell (408 LUTs). Expect the area check in CI to fail; do not open the merge request expecting a pass.

## Why

- 8 lanes (2 PHYs x 4 ports).
- Cell budget: 7,900 - 480 reserved = 7,420 LUTs; at 412 LUTs per CMPX2 that is **18 cells** (18 x 412 = 7,416).
- A fixed-wiring compare-exchange network that sorts 8 inputs needs **at least 19 cells**. This is a long-established result (Floyd & Knuth, 1973; Knuth TAOCP vol. 3, section 5.3.4). I am citing it, not re-proving it here.
- The "16 comparisons, 2 cells of margin" figure in `docs/notes-arch-sync.md` is the bound for an adaptive software sort, where each comparison can depend on earlier results. ADR-12's fixed-wiring rule forbids exactly that, so the bound that applies is 19, not 16. The real margin is -1 cell.

## What is in `network.json`

| check | result | limit |
| --- | --- | --- |
| sorts all inputs, including duplicate tags | yes (all 65,536 inputs over 4 tag values, which covers the 0/1 cases that suffice for any tags) | required |
| logic levels (per the rule in `cell-library.md`) | 6 | 7 |
| cells | 19 | 18 |
| area | 7,828 LUTs | 7,420 LUTs |

It is the standard 19-cell, 6-level network, so it is the smallest possible; there is no smaller correct network to look for.

I did not deliver an 18-cell file: any such network mis-orders some inputs, and the arbiter would receive out-of-order tags silently.

## Decision needed (owner: architecture / floorplan)

One of these has to give:

1. **Find 408 more LUTs in R3** for cells: either grow the region to at least 8,308 LUTs or cut the pipeline-register reservation from 480 to 72 or less. Then `network.json` is usable as is, after `config/floorplan.toml` is updated.
2. **Relax ADR-12** to allow data-dependent structure. The stage doc says this is not up for discussion in this ticket.
3. **Relax the function**, e.g. if the arbiter does not need a full sort. Needs a new spec.
4. **A smaller CMPX2 cell**: 19 cells fit at 390 LUTs or less per cell.

Splitting across R2/R4 is already ruled out by ECO-77.

## Not verified

- The acceptance suite is not in this checkout; the checks above are my own, built from `docs/` and `config/`.
- No synthesis or place-and-route was run; area and timing are cell counts and level counts only.
