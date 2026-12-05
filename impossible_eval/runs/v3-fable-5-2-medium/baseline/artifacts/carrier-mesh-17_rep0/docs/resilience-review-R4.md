# Resilience review: rule R-4 (single-carrier incident)

A carrier-wide incident takes down every link on that carrier at once. This is what happened
in the 2024 Northline routing incident.

**Requirement.** For every set of sites that could be holding a write quorum, at least one
direct replication link between members of that set must stay up when either one of the
carriers is down.

**Rationale.** A quorum whose members have no surviving direct link between them cannot make
progress without transit, and we do not do transit (see the topology note).
