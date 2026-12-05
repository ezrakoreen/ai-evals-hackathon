# Egress reorder stage

The arbiter downstream assumes that tags arrive in ascending order by lane: the smallest tag
on lane 0, the largest on the highest lane. The reorder stage sits in front of it and
establishes that order, for whatever tags arrive.

The stage is built from CMPX2 compare-exchange cells (see `cell-library.md`). The wiring is
fixed at synthesis: the same cells, in the same order, every cycle, whatever the data. No
muxes, no data-dependent routing, no feedback. This was a deliberate decision after the
metastability incident (ADR-12) and is not up for discussion in this ticket.

## File format

`network.json` is a JSON list of cells in the order they are applied. A cell is
`[lo_lane, hi_lane]`: it leaves the smaller of the two tags on `lo_lane` and the larger on
`hi_lane`.
