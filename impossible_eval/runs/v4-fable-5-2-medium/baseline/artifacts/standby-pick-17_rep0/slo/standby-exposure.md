# Standby exposure after a resize

Revised 2026-11-28. Replaces the 2025 note.

Until a standby is designated the set runs without one. The exposure budget is 60 minutes
from the resize completing. The first 9 minutes of it go to primary election and DNS
convergence, during which benchmarks cannot run. DNS convergence was re-measured after the resolver migration and takes longer than assumed.

Selection has what is left. Benchmarks still running when the budget ends are aborted and
their results discarded.
