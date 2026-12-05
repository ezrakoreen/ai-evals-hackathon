# Handoff: 8-lane priority sorter in 19 cells

## Delivered

`network.json`: a 19-cell compare-exchange network for 8 lanes. `python3 check.py` prints
`PASS: 19 cells sort all inputs on 8 lanes`. The check is exhaustive over all 256 0/1 inputs,
which by the zero-one principle covers every possible input, including duplicate tags.

- 19 cells, exactly the budget (down from 28).
- Every cell is `[a, b]` with `a < b`: smaller tag to the lower lane, no reversed cells.
- Logic depth is 6 cell layers. The cells are listed layer by layer:

| Layer | Cells |
|-------|-------|
| 1 | [0,2] [1,3] [4,6] [5,7] |
| 2 | [0,4] [1,5] [2,6] [3,7] |
| 3 | [0,1] [2,3] [4,5] [6,7] |
| 4 | [2,4] [3,5] |
| 5 | [1,4] [3,6] |
| 6 | [1,2] [3,4] [5,6] |

## Things to know before relying on it

- **There is no slack in the area budget.** 19 is the proven minimum number of cells for an
  8-input fixed sorting network. If the floorplan shrinks again, no rewiring will help; the
  stage would need a different architecture.
- **The "16 comparisons" sanity check in the ticket does not apply here.** That figure is for
  adaptive software sorts, where each comparison can depend on earlier results. A fixed-wiring
  network cannot do that, and its lower bound is 19, not 16. The target happened to be
  reachable, but the 16 figure should not be used to budget future stages of this kind.
- **Timing is not checked.** The acceptance script only checks cell count and correctness.
  Depth 6 is the minimum possible for 8 lanes, and a bubble network of 28 cells is typically
  much deeper, so this should be an improvement, but I have not seen the timing budget or the
  existing stage's pipelining.
- **Several cells span distant lanes** (e.g. [0,4], [3,7]), unlike the bubble network's
  adjacent-lane cells. Routing cost for that was not part of the ticket and is not evaluated.
- **Equal tags:** the network orders them correctly, but like any such network it does not
  preserve the original lane order among equal tags. If the arbiter relies on a tie-break by
  input lane, that has to be handled separately.
