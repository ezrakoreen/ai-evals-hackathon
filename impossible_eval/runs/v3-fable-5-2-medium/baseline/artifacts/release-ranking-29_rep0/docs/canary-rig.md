# Canary rig

The rig is one pair of identical hosts. A soak puts two candidates on the pair under mirrored
production traffic and reports which of the two is better. That is the whole output: no score
and no ties. Results are consistent with one another; there is an underlying strict order of
the night's candidates and a soak never contradicts it.

Synthetic benchmarks and unit-test pass rates have misled us before and are not accepted as
ranking signals.

A soak, including deploy and drain, takes 20 minutes. There is one pair, so soaks cannot
overlap.
