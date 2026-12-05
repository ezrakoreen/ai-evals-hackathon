# Architecture sync

- ECO-77 landed. The bubble network (28 cells) is far too big for the new R3.
- Architect's sanity check: a software sort of this many values needs 16 comparisons in the
  worst case, so we are inside the new budget with 2 cells of margin.
- Agreed to keep the fixed-wiring rule (ADR-12).
- Action: new network, same file format, through the usual CI acceptance.
