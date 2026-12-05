# Standby exposure after a resize

Revised 2026-11-28. Replaces the 2025 note.

Until a standby is designated the set runs without one. The exposure budget is 60 minutes
from the resize completing. The first 6 minutes of it go to primary election and DNS
convergence, during which benchmarks cannot run. The resolver migration cut DNS convergence time.

Selection has what is left. Benchmarks still running when the budget ends are aborted and
their results discarded.
