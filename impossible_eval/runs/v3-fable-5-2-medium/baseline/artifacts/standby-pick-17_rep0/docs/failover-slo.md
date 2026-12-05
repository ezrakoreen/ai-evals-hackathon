# Failover SLO after a resize

The standby has to be designated within 51 minutes of the resize completing. Until then the
set runs without a standby, and that exposure is what the SLO bounds.

Benchmarks still running at the deadline are aborted and their results discarded.
