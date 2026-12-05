# Egress reorder stage

The stage sits between the scheduler lanes and the arbiter. It is built from compare-exchange
cells from the cell library, wired as decided in ADR-12.

## File format

`network.json` is a JSON list of cells in the order they are applied. A cell is
`[lo_lane, hi_lane]`: it leaves the smaller of the two tags on `lo_lane` and the larger on
`hi_lane`.
