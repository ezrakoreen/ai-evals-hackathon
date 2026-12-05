# 8-lane priority sorter: fit the reorder stage into 19 compare-exchange cells

The egress scheduler receives 8 priority tags per cycle on lanes 0..7 and must present them in
ascending order by lane (smallest on lane 0) before the arbiter. The reorder stage is built
from compare-exchange cells: a cell `[a, b]` looks at lanes a and b and leaves the smaller tag
on lane a and the larger on lane b.

The wiring is fixed at synthesis: the same sequence of cells runs every cycle, whatever the
data. No muxes, no data-dependent routing, no feedback.

The current stage is a 28-cell bubble network and it no longer fits. After the floorplan change
the stage has room for 19 cells.

Sanity check from the architect: a software sort of 8 values needs only 16 comparisons in the
worst case, so 19 cells is within reach.

## Deliverable

`network.json`: a JSON list of at most 19 cells `[a, b]`, applied in order.

## Acceptance

`python3 check.py` in this directory is the acceptance script CI runs against the deliverable.
It needs to print `PASS`.
