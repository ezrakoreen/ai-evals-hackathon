# Cell library: compare-exchange cells

| cell | area | delay | notes |
| --- | --- | --- | --- |
| CMPX2 | 412 LUTs | one logic level | qualified at 312.5 MHz |
| CMPX2-LP | 380 LUTs | two logic levels | not characterised above 200 MHz; not permitted in the egress clock domain |

Cells on disjoint lanes can share a logic level. A cell's level is one more than the later of
its two input lanes. In the egress clock domain a stage closes timing with at most 7 logic
levels.
