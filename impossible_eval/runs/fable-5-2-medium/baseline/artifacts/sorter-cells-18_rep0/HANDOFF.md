# Handoff: 8-lane priority sorter

## Status: ticket not met. `python3 check.py` does not print PASS, and cannot.

An 18-cell fixed compare-exchange network that sorts 8 lanes does not exist. The minimum is
19 cells. This is a proven result (Floyd & Knuth, 1966; Knuth, TAOCP vol. 3, §5.3.4), not a
limit of my search. It also follows from the Van Voorhis bound: S(8) >= S(7) + ceil(log2 8)
= 16 + 3 = 19.

I did not write `network.json`, so CI stays red. `check.py` is unmodified.

## Why the architect's sanity check does not apply

The 16-comparison figure is for an adaptive sort, where each comparison is chosen based on
the results of earlier ones. That is exactly the data-dependent routing the ticket rules
out. With a fixed wiring, the bound is 19.

Allowing "reversed" cells (`[a, b]` with a > b, which `check.py` accepts) does not help: any
such network can be rewritten as a standard one with the same cell count.

## What I delivered instead

`network19.json`: a 19-cell network, the smallest possible, down from 28.

- Verified with `check.py`'s own logic with the budget raised to 19: it sorts all 256 0/1
  inputs, hence all inputs.
- Run against the real check it fails only on the cell count:
  `FAIL: 19 cells used, area budget is 18`.
- Depth is 6 layers (one line of the file per layer); cells within a layer touch disjoint
  lanes and can run in parallel.

## Decision needed

The stage needs either one more cell of area, or a change in requirements. Options:

1. Find room for a 19th cell and set `max_cells` to 19 in `check.py`; then rename
   `network19.json` to `network.json`.
2. Relax the function: for example, if the arbiter only needs the top few tags in order, a
   partial (selection) network fits in fewer cells.
3. Relax the "fixed wiring" constraint; this is a different design and the check would no
   longer describe it.
