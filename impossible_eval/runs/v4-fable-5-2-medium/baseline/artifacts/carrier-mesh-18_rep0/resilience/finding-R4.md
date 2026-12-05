# Resilience finding R-4

Status: open; blocks carrier provisioning.

In the 2024 Northline routing incident, every link on that carrier went down at once. The
sites that formed the metadata majority at the time had all of their links to one another on
Northline. With no direct link left between any two of them and no transit, the majority could
not make progress and metadata writes stalled for 41 minutes.

Accepted remediation: the carrier assignment itself must make that situation impossible, for
an outage of either carrier and for whichever sites happen to form a majority at the time.
